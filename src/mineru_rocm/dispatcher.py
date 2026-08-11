# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""MinerU-ROCm adapter dispatcher 鈥?implements the omnidocbench-rocm contract.
 
Routes --backend to the right sub-adapter (pipeline | vlm-*). Keeps the
contract signature and the out_dir/<image_stem>.md + _run_stats.json output
convention. Per-page failures are caught and recorded (R2) 鈥?never raised.
"""
from __future__ import annotations

import argparse
import importlib
import os
import time
from pathlib import Path

from mineru_rocm import config as adapter_config
from mineru_rocm.types import PageStatus, RunSummary

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
PLATFORMS = ("linux-rocm", "windows-hip")
SUB_ADAPTERS = {"pipeline": "pipeline",
                "vlm-vllm": "vlm", "vlm-transformers": "vlm",
                "vlm-llamacpp": "vlm"}

BACKENDS = ("smoke", "pipeline", "vlm-vllm", "vlm-transformers",
            "vlm-llamacpp")


def _import_sub(name: str):
    """Import a backend module from mineru_rocm.backends (package-relative)."""
    return importlib.import_module(f"mineru_rocm.backends.{name}")


def run_adapter(img_dir: Path, out_dir: Path, *, platform: str, config: dict,
                skip_existing: bool = False) -> dict:
    assert platform in PLATFORMS, f"unknown platform: {platform}"
    cfg = {**adapter_config.as_dict(), **config}
    out_dir.mkdir(parents=True, exist_ok=True)

    _lock_path = out_dir / '_run.lock'
    _my_pid = str(os.getpid())
    if _lock_path.exists():
        try:
            _stale_pid = _lock_path.read_text(encoding='ascii').strip()
            if _stale_pid and _stale_pid != _my_pid:
                import ctypes
                _h = ctypes.windll.kernel32.OpenProcess(0x0400, False, int(_stale_pid))
                if _h:
                    ctypes.windll.kernel32.CloseHandle(_h)
                    raise SystemExit('Another dispatcher (PID ' + _stale_pid + ') is already writing to ' + str(out_dir) + '.')
        except (ValueError, SystemExit):
            raise
        except Exception:
            pass
    _lock_path.write_text(_my_pid, encoding='ascii')
    import atexit
    atexit.register(lambda: _lock_path.unlink(missing_ok=True))
    imgs = sorted(p for p in Path(img_dir).iterdir() if p.suffix.lower() in IMG_EXT)
    count = len(imgs)
    stats: list[PageStatus] = []
    resumed_existing = 0
    backend = cfg.get("backend", "smoke")
    try:
        sub = None if backend == "smoke" else _import_sub(SUB_ADAPTERS[backend])
    except KeyError:
        raise ValueError(
            f"unknown backend: {backend!r} (expected {'|'.join(BACKENDS)})"
        ) from None

    for img in imgs:
        out_md = out_dir / f"{img.stem}.md"
        t0 = time.time()

        if skip_existing and out_md.exists():
            try:
                out_md.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as e:
                stats.append(PageStatus(img.name, f"failed: existing file unreadable: {e}",
                                        error=str(e), seconds=0.0))
                continue
            # An existing empty .md is a legitimate blank-page prediction (see
            # the infer path below): resume counts it as ok.
            stats.append(PageStatus(img.name, "ok",
                                    seconds=0.0, attempts=0))
            resumed_existing += 1
            continue

        try:
            directml_fallbacks_before = int(
                cfg.get("onnxruntime_directml_fallback_count", 0)
            )
            if sub is None:
                md = f"# {img.stem}\n\n(smoke output 鈥?backend=smoke)\n"
            else:
                md = sub.infer_page(img, platform, cfg)
            if not isinstance(md, str):
                raise TypeError(f"prediction is not a string (got {type(md).__name__})")
            # An empty prediction returned by a *successful* inference is a
            # legitimate blank / image-only page (the model correctly found no
            # text) -- not a failure. Real inference errors raise, caught below.
            # Write the (possibly empty) .md so the page can be scored, and
            # audit the legitimate-empty outcome for visibility.
            out_md.write_text(md, encoding="utf-8")
            if not md.strip():
                cfg["empty_markdown_blank_page_count"] = int(
                    cfg.get("empty_markdown_blank_page_count", 0)) + 1
                cfg.setdefault(
                    "empty_markdown_blank_page_events", []).append({"image": img.name})
            directml_fallbacks_after = int(
                cfg.get("onnxruntime_directml_fallback_count", 0)
            )
            status = "ok"
            if directml_fallbacks_after > directml_fallbacks_before:
                status = "fallback: onnxruntime directml runtime fallback"
            stats.append(PageStatus(
                img.name, status, seconds=time.time() - t0, attempts=1
            ))
        except Exception as e:
            stats.append(PageStatus(img.name, f"failed: {e}", error=str(e), seconds=time.time() - t0))
            if out_md.exists():
                try:
                    out_md.unlink()
                except OSError:
                    pass

    if sub is not None and hasattr(sub, "finalize_run"):
        try:
            sub.finalize_run(cfg)
        except Exception as exc:
            cfg["backend_finalization_error"] = str(exc)

    ok = sum(1 for s in stats if s.status == "ok")
    fail = sum(1 for s in stats if s.status.startswith("failed"))
    fallback = sum(1 for s in stats if s.status.startswith("fallback"))

    if ok + fail + fallback != count:
        raise RuntimeError(
            f"stats conservation violation: ok={ok} fail={fail} fallback={fallback} "
            f"!= count={count} len(stats)={len(stats)}"
        )
    if len(stats) != count:
        raise RuntimeError(
            f"stats length mismatch: len(stats)={len(stats)} != count={count}"
        )

    extra = {}
    if resumed_existing > 0:
        extra["resumed_existing"] = resumed_existing
    for key in (
        "onnxruntime_provider_requested",
        "onnxruntime_providers_available",
        "onnxruntime_providers_active",
        "onnxruntime_cpu_fallback_enabled",
        "onnxruntime_directml_fallback_count",
        "onnxruntime_directml_fallback_reasons",
        "onnxruntime_directml_fallback_events",
        "onnxruntime_directml_run_counts_by_model",
        "onnxruntime_cpu_overrides_configured",
        "onnxruntime_cpu_overrides_active",
        "onnxruntime_cpu_override_run_counts_by_model",
        "pytorch_device_mode",
        "pytorch_version",
        "pytorch_hip_version",
        "pytorch_gpu_available",
        "pytorch_gpu_name",
        "vlm_model_path",
        "vlm_model_revision",
        "vlm_parameter_count",
        "vlm_parameter_devices",
        "vlm_non_gpu_parameter_count",
        "vlm_hf_device_map",
        "llamacpp_server_url",
        "llamacpp_model_name",
        "llamacpp_health_status",
        "llamacpp_slot_count",
        "llamacpp_slot_context_sizes",
        "llamacpp_models",
        "llamacpp_binary_path",
        "llamacpp_binary_sha256",
        "llamacpp_binary_version",
        "llamacpp_build_commit",
        "llamacpp_text_model_path",
        "llamacpp_text_model_sha256",
        "llamacpp_mmproj_path",
        "llamacpp_mmproj_sha256",
        "llamacpp_metrics",
        "backend_finalization_error",
        "pipeline_empty_markdown_recovery_count",
        "pipeline_empty_markdown_recovery_events",
        "empty_markdown_blank_page_count",
        "empty_markdown_blank_page_events",
    ):
        if key in cfg:
            extra[key] = cfg[key]

    rs = RunSummary(count, ok, fail, fallback,
                    cfg.get("limit_pages"), stats, engine=backend)
    d = rs.to_run_stats()
    if extra:
        d["_extra"] = extra
    (out_dir / "_run_stats.json").parent.mkdir(parents=True, exist_ok=True)
    import json
    (out_dir / "_run_stats.json").write_text(
        json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    return d


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--img-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--platform", required=True, choices=PLATFORMS)
    p.add_argument("--backend", default=None)
    p.add_argument("--server-url", default=None)
    p.add_argument("--api-model-name", default=None)
    p.add_argument("--vlm-model-path", default=None)
    p.add_argument("--llamacpp-binary-path", default=None)
    p.add_argument("--llamacpp-text-model-path", default=None)
    p.add_argument("--llamacpp-mmproj-path", default=None)
    p.add_argument("--llamacpp-build-commit", default=None)
    p.add_argument("--skip-existing", action="store_true",
                   help="resume: skip images whose .md already exists in out-dir (non-empty only)")
    a = p.parse_args(argv)
    cfg = adapter_config.as_dict()
    if a.backend is not None:
        if a.backend != "smoke" and a.backend not in SUB_ADAPTERS:
            raise SystemExit(
                f"unknown backend: {a.backend!r} "
                f"(expected {'|'.join(BACKENDS)})"
            )
        cfg["backend"] = a.backend
    if a.server_url is not None:
        cfg["server_url"] = a.server_url
    if a.api_model_name is not None:
        cfg["api_model_name"] = a.api_model_name
    if a.vlm_model_path is not None:
        cfg["vlm_model_path"] = a.vlm_model_path
    if a.llamacpp_binary_path is not None:
        cfg["llamacpp_binary_path"] = a.llamacpp_binary_path
    if a.llamacpp_text_model_path is not None:
        cfg["llamacpp_text_model_path"] = a.llamacpp_text_model_path
    if a.llamacpp_mmproj_path is not None:
        cfg["llamacpp_mmproj_path"] = a.llamacpp_mmproj_path
    if a.llamacpp_build_commit is not None:
        cfg["llamacpp_build_commit"] = a.llamacpp_build_commit
    run_adapter(Path(a.img_dir), Path(a.out_dir), platform=a.platform, config=cfg,
                skip_existing=a.skip_existing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
