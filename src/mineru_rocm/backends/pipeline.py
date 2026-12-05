# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""MinerU 3.4 pipeline adapter (backend=pipeline).

Wraps upstream mineru[all] in-process on ROCm cuda. Loads the pipeline ONCE
(first page) and reuses it for every page via `ModelSingleton`. Per-page
images are run through `do_parse` (one stem per call) and the resulting
`<stem>.md` is returned. See docs/spike-mineru-api.md for the full API
contract (§3 in-process, §4 Option A — the chosen sketch).

Contract R4 is enforced by `normalize_markdown`, run on every page's output
before it is handed back to the dispatcher.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from mineru_rocm.backends.directml import (
    configure_onnxruntime_directml,
    directml_runtime_metadata,
)

# --- Env BEFORE mineru import -----------------------------------------------
# Both import surfaces used below (`pipeline_analyze.ModelSingleton` in load()
# and `cli.common.do_parse` in extract()) converge on the same module-level
# singleton inside mineru; device-mode is read at first model init. Configure
# it in `load()` because only the runner knows the explicit platform. Both
# Linux and the official Windows ROCm wheels use PyTorch's CUDA-compatible
# surface; Windows ONNX sub-models are configured through DirectML first.
# An operator-provided MINERU_DEVICE_MODE still wins.
# Public HF endpoint by default. `setdefault` still respects an already-exported
# HF_ENDPOINT (e.g. an eval host exporting the internal mirror), so this is both
# an OPSEC fix (no internal IP in source) and a correctness fix (public users
# reach huggingface.co, not an unreachable private mirror).
os.environ.setdefault("HF_ENDPOINT", "https://huggingface.co")

_runner = None  # lazy singleton, created on first infer_page call


_DIV_RE = re.compile(r"</?div[^>]*>")


def _parse_stem(img: Path, platform: str) -> str:
    """Return a short internal stem on Windows to avoid MAX_PATH failures."""
    if platform == "windows-hip":
        return hashlib.sha256(img.name.encode("utf-8")).hexdigest()[:16]
    return img.stem


def _content_list_text_fallback(data: object) -> tuple[str, list[str]]:
    """Recover model-recognized text when MinerU's Markdown is empty.

    MinerU intentionally excludes discarded page headers and footers from its
    Markdown output, while its content-list output retains them. OmniDocBench
    can contain pages whose only ground-truth text is such a header. Restrict
    this fallback to top-level textual content-list blocks so it never changes
    an otherwise non-empty prediction.
    """
    if not isinstance(data, list):
        return "", []

    parts: list[str] = []
    block_types: list[str] = []
    for block in data:
        if not isinstance(block, dict):
            continue
        text = block.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        parts.append(text.strip())
        block_type = block.get("type")
        if isinstance(block_type, str) and block_type not in block_types:
            block_types.append(block_type)
    return "\n\n".join(parts), block_types


def normalize_markdown(md: str) -> str:
    """Enforce contract R4: keep LaTeX/HTML/pipe tables, drop <div> wrappers.

    mineru already emits LaTeX (`$$...$$` / `$...$`) and HTML `<table>`s, so
    this is a safety pass — the only transform is stripping `<div>` figure
    wrappers that survive md_tex_filter (a known R4 pitfall). Extend here if
    the spike surfaces other normalization needs.
    """
    return _DIV_RE.sub("", md)


def infer_page(img: Path, platform: str, cfg: dict) -> str:
    """Return Markdown for one page image. Raises on per-page failure (caller catches).

    Uses a module-level `_runner` singleton so the first call pays the one-time
    model load on cuda; every subsequent call reuses `ModelSingleton`.
    """
    global _runner
    if _runner is None:
        _runner = MineruPipelineRunner(platform=platform, cfg=cfg)
        _runner.load()
    md = _runner.extract(img)
    if platform == "windows-hip":
        if os.environ.get("FIN012_AMDGPU_ROUTE") == "1":
            cfg["ort_route"] = "amdgpu-ep (fin012 hook; DML default skipped)"
        else:
            cfg.update(directml_runtime_metadata())
    return normalize_markdown(md)


class MineruPipelineRunner:
    def __init__(self, platform: str, cfg: dict):
        self.platform = platform
        self.cfg = cfg
        self._lang = cfg.get("lang", "ch")
        self._tmp_out = Path(cfg.get("mineru_out_root", "/tmp/mineru-adapter-out"))

    def load(self):
        """Warm the pipeline sub-models on cuda.

        Uses the in-process API from docs/spike-mineru-api.md §3. `ModelSingleton`
        is module-level inside mineru, so the model init paid here is reused by
        every later `do_parse` in extract() within this process.
        """
        os.environ.setdefault("MINERU_DEVICE_MODE", "cuda")

        if self.platform == "windows-hip":
            # Import DirectML before torch. With the Windows ROCm 7.2.1 wheel,
            # importing torch first and DirectML ORT second can deadlock during
            # DLL/runtime initialization; the reverse order is stable.
            # FA07: on the FIN01.2 production profile the AMDGPU EP route owns
            # ORT provider selection (fin012_amdgpu_hook, policy-gated); the
            # legacy DML-first default is incompatible there and is skipped.
            if os.environ.get("FIN012_AMDGPU_ROUTE") == "1":
                self.cfg["ort_route"] = "amdgpu-ep (fin012 hook; DML default skipped)"
            else:
                self.cfg.update(configure_onnxruntime_directml())

            device_mode = os.environ["MINERU_DEVICE_MODE"]
            if device_mode.startswith("cuda"):
                import torch

                if not torch.cuda.is_available() or not torch.version.hip:
                    raise RuntimeError(
                        "windows-hip defaults PyTorch models to AMD ROCm, but "
                        "this Python environment has no usable HIP device. "
                        "Install AMD's Windows ROCm PyTorch wheel or explicitly "
                        "set MINERU_DEVICE_MODE=cpu."
                    )
                self.cfg.update({
                    "pytorch_device_mode": device_mode,
                    "pytorch_version": torch.__version__,
                    "pytorch_hip_version": torch.version.hip,
                    "pytorch_gpu_available": True,
                    "pytorch_gpu_name": torch.cuda.get_device_name(0),
                })
            else:
                self.cfg["pytorch_device_mode"] = device_mode

        # Lazy import so the platform-specific env is in place first.
        from mineru.backend.pipeline.pipeline_analyze import ModelSingleton
        # Force model init now. ROCm lays layout/OCR/UniMERNet onto cuda:0.
        ModelSingleton().get_model(
            lang=self._lang, formula_enable=True, table_enable=True)
        if self.platform == "windows-hip":
            self.cfg.update(directml_runtime_metadata())

    def extract(self, img: Path) -> str:
        """Run the warmed pipeline on one image → Markdown string.

        Writes to a per-run tmp dir (`run-<pid>`) so parallel adapter processes
        don't collide, then reads back the `<stem>/auto/<stem>.md` produced by
        `do_parse` (the deliverable — `f_dump_md=True`).
        """
        # Lazy import — see load(). `infer_page`/`load`/`extract` stay
        # importable functions (no top-level do_parse call) so spawn workers
        # in mineru.utils.pdf_image_tools don't re-enter this code (the spike
        # documents BrokenProcessPool if violated).
        from mineru.cli.common import do_parse, read_fn
        stem = _parse_stem(img, self.platform)
        out_dir = self._tmp_out / f"run-{os.getpid()}"
        out_dir.mkdir(parents=True, exist_ok=True)
        do_parse(
            output_dir=str(out_dir),
            pdf_file_names=[stem],
            pdf_bytes_list=[read_fn(img)],
            p_lang_list=[self._lang],
            backend="pipeline",
            parse_method="auto",
            formula_enable=True,
            table_enable=True,
            f_draw_layout_bbox=False,
            f_draw_span_bbox=False,
            f_dump_md=True,                    # the deliverable
            f_dump_middle_json=False,
            f_dump_model_output=False,
            f_dump_orig_pdf=False,
            f_dump_content_list=True,
        )
        md_path = out_dir / stem / "auto" / f"{stem}.md"
        md = md_path.read_text(encoding="utf-8")
        if md.strip():
            return md

        content_list_path = (
            out_dir / stem / "auto" / f"{stem}_content_list.json"
        )
        try:
            content_list = json.loads(
                content_list_path.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            return md

        recovered, block_types = _content_list_text_fallback(content_list)
        if not recovered:
            return md

        self.cfg["pipeline_empty_markdown_recovery_count"] = int(
            self.cfg.get("pipeline_empty_markdown_recovery_count", 0)
        ) + 1
        self.cfg.setdefault(
            "pipeline_empty_markdown_recovery_events", []
        ).append({
            "image": img.name,
            "source": "content_list",
            "block_types": block_types,
        })
        return recovered + "\n"
