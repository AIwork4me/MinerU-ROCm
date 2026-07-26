#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""Portable MinerU-ROCm smoke test.

Layered so an ordinary user can confirm a successful install WITHOUT running
the full OmniDocBench benchmark. No host-specific paths (uses --img-dir /
--out-dir / temp dirs). Designed to run on CI without an AMD GPU via
``--check-only``.

Levels:
  0  environment information (OS, Python, mineru_rocm, torch/HIP, GPU, cuda)
  1  device availability (torch.cuda.is_available / device_count / name)
  2  owned CLI (``mineru-rocm --help`` + ``doctor``); advisory upstream ``mineru``
  3  minimal inference via the GPU-free ``smoke`` backend (the adapter contract)
  4  (optional) VLM HTTP health check, only when --vlm-url is given

Note on torch.cuda: a ROCm PyTorch still exposes the ``torch.cuda.*`` API (ROCm
mirrors the CUDA surface), so ``torch.cuda.is_available()`` reports the AMD GPU.
This is expected, not a sign that NVIDIA CUDA is in use.

Exit code: 0 if every RUN level is OK (SKIP is not a failure); 1 on any FAIL.
``--check-only`` skips GPU-dependent and inference steps and never claims a GPU
run.
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VALIDATED_MINERU = "3.4.4"


def _ok(name, detail=""):
    return ("OK", name, detail)


def _skip(name, detail=""):
    return ("SKIP", name, detail)


def _fail(name, detail=""):
    return ("FAIL", name, detail)


def _run_mineru_rocm(args: list[str]) -> subprocess.CompletedProcess:
    """Invoke the owned CLI; prefer the console script, fall back to the module."""
    exe = shutil.which("mineru-rocm")
    if exe:
        return subprocess.run([exe, *args], capture_output=True, text=True, check=False)
    return subprocess.run(
        [sys.executable, "-m", "mineru_rocm.cli", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def level0_env() -> tuple[str, str, str]:
    """Informational only — never fails."""
    import mineru_rocm

    bits = {
        "os": platform.platform(),
        "python": sys.version.split()[0],
        "mineru_rocm": getattr(mineru_rocm, "__version__", "?"),
    }
    try:
        import torch

        bits["torch"] = getattr(torch, "__version__", "?")
        bits["hip"] = getattr(torch.version, "hip", None) or "n/a"
        bits["torch_cuda_available"] = bool(torch.cuda.is_available())
        bits["device_count"] = torch.cuda.device_count()
        if torch.cuda.is_available():
            bits["device_name_0"] = torch.cuda.get_device_name(0)
    except Exception as exc:  # noqa: BLE001 — torch is optional for the core package
        bits["torch"] = f"not importable: {exc}"
    try:
        import mineru

        bits["upstream_mineru"] = getattr(
            mineru, "__version__", "(importable, no __version__)"
        )
    except Exception:  # noqa: BLE001
        bits["upstream_mineru"] = "not installed"
    return _ok("env", json.dumps(bits, sort_keys=True))


def level1_device(check_only: bool) -> tuple[str, str, str]:
    try:
        import torch
    except Exception as exc:  # noqa: BLE001
        if check_only:
            return _skip(
                "device", f"torch not importable ({exc}); dry-run, no GPU check"
            )
        return _fail(
            "device",
            f"torch not importable ({exc}); a ROCm PyTorch is required for GPU levels",
        )
    if not torch.cuda.is_available():
        if check_only:
            return _skip(
                "device", "torch.cuda.is_available() is False; dry-run, no GPU claimed"
            )
        return _fail(
            "device",
            "torch.cuda.is_available() is False — no AMD GPU visible to this ROCm PyTorch",
        )
    n = torch.cuda.device_count()
    name = torch.cuda.get_device_name(0) if n else "(no device)"
    return _ok(
        "device",
        f"cuda_available=True count={n} name={name!r} (ROCm via the torch.cuda API)",
    )


def level2_cli() -> tuple[str, str, str]:
    help_cp = _run_mineru_rocm(["--help"])
    if help_cp.returncode != 0:
        return _fail(
            "cli",
            f"`mineru-rocm --help` rc={help_cp.returncode}: {(help_cp.stderr or '').strip()[:200]}",
        )
    doc_cp = _run_mineru_rocm(["doctor"])
    if doc_cp.returncode != 0:
        return _fail(
            "cli",
            f"`mineru-rocm doctor` rc={doc_cp.returncode}: {(doc_cp.stderr or '').strip()[:200]}",
        )
    note = ""
    mu = shutil.which("mineru")
    if mu:
        v_cp = subprocess.run(
            [mu, "--version"], capture_output=True, text=True, check=False
        )
        ver = (v_cp.stdout or v_cp.stderr).strip()
        note = f"upstream mineru: {ver}"
        if VALIDATED_MINERU not in ver:
            note += f"  (WARN: validated MinerU is {VALIDATED_MINERU}; results must not be extrapolated)"
    else:
        note = "upstream `mineru` not on PATH (optional; the GPU runtime installs it separately)"
    return _ok("cli", "mineru-rocm --help + doctor OK. " + note)


def level3_inference(
    check_only: bool, img_dir: Path, out_dir: Path | None
) -> tuple[str, str, str]:
    adapter = REPO / "adapter" / "run_adapter.py"
    if not adapter.is_file():
        return _fail("inference", f"adapter script missing: {adapter}")
    if not img_dir.is_dir():
        return _fail("inference", f"--img-dir not found: {img_dir}")
    imgs = [
        p for p in img_dir.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg")
    ]
    if not imgs:
        return _fail(
            "inference", f"no .png/.jpg images in {img_dir} to run the smoke backend on"
        )
    if check_only:
        return _skip(
            "inference",
            f"check-only: adapter + {len(imgs)} test image(s) present; no inference executed (dry-run)",
        )
    out = out_dir or Path(tempfile.mkdtemp(prefix="mineru-rocm-smoke-"))
    out.mkdir(parents=True, exist_ok=True)
    cp = subprocess.run(
        [
            sys.executable,
            str(adapter),
            "--img-dir",
            str(img_dir),
            "--out-dir",
            str(out),
            "--platform",
            "linux-rocm",
            "--backend",
            "smoke",
        ],
        capture_output=True,
        text=True,
        check=False,
        cwd=str(REPO),
    )
    if cp.returncode != 0:
        return _fail(
            "inference",
            f"smoke backend rc={cp.returncode}: {(cp.stderr or '').strip()[:300]}",
        )
    mds = sorted(out.glob("*.md"))
    if not mds:
        return _fail("inference", f"smoke backend produced no .md files in {out}")
    empty = [p.name for p in mds if p.stat().st_size == 0]
    if len(empty) == len(mds):
        return _fail(
            "inference", f"all {len(mds)} smoke .md outputs are empty in {out}"
        )
    return _ok(
        "inference",
        f"backend=smoke produced {len(mds)} non-empty .md file(s) in {out} (placeholder text, not real OCR)",
    )


def level4_vlm(vlm_url: str | None) -> tuple[str, str, str]:
    if not vlm_url:
        return _skip(
            "vlm", "no --vlm-url given (optional; no assumption of vLLM or llama.cpp)"
        )
    import urllib.request

    try:
        with urllib.request.urlopen(vlm_url.rstrip("/") + "/models", timeout=5) as resp:
            body = resp.read(200)
    except Exception as exc:  # noqa: BLE001
        return _fail("vlm", f"VLM health check failed for {vlm_url}: {exc}")
    return _ok(
        "vlm",
        f"VLM endpoint {vlm_url}/models reachable: {body[:80]!r} (server backend not assumed)",
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--check-only",
        action="store_true",
        help="no GPU / no inference; verify imports, CLI, test data, arg parsing only",
    )
    ap.add_argument(
        "--level",
        type=int,
        default=4,
        choices=(0, 1, 2, 3, 4),
        help="highest level to run (default 4)",
    )
    ap.add_argument(
        "--img-dir",
        default=str(REPO / "examples"),
        help="image dir for the smoke backend (default: examples/)",
    )
    ap.add_argument(
        "--out-dir",
        default=None,
        help="output dir for smoke predictions (default: a fresh temp dir)",
    )
    ap.add_argument(
        "--vlm-url",
        default=None,
        help="VLM OpenAI-compatible base URL for the optional Level 4 health check",
    )
    ap.add_argument("--json", action="store_true", help="emit results as JSON")
    args = ap.parse_args(argv)

    results = []
    if args.level >= 0:
        results.append((0, *level0_env()))
    if args.level >= 1:
        results.append((1, *level1_device(args.check_only)))
    if args.level >= 2:
        results.append((2, *level2_cli()))
    if args.level >= 3:
        results.append(
            (
                3,
                *level3_inference(
                    args.check_only,
                    Path(args.img_dir),
                    Path(args.out_dir) if args.out_dir else None,
                ),
            )
        )
    if args.level >= 4:
        results.append((4, *level4_vlm(args.vlm_url)))

    if args.json:
        print(
            json.dumps(
                [
                    {"level": lv, "status": st, "name": nm, "detail": d}
                    for lv, st, nm, d in results
                ],
                indent=2,
            )
        )
    else:
        for lv, st, nm, d in results:
            print(f"[L{lv}] {st:4} {nm}: {d}")
        if args.check_only:
            print(
                "\nDRY-RUN (--check-only): no GPU inference executed; this is not a GPU runtime verification."
            )

    failed = [r for r in results if r[1] == "FAIL"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
