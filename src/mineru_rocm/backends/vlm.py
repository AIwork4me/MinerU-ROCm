# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""VLM adapter (MinerU2.5-Pro-2605-1.2B). Drives mineru-vl-utils two-step inference
(layout -> per-block extract) against a vLLM-on-ROCm server OR an in-process
transformers engine.

The dispatcher calls infer_page(img, platform, cfg) per page; we lazily create one
MinerUClient and reuse it. Per-page failures propagate to the dispatcher's
try/except (R2).

Three runtimes, same two-step (MinerUClient.two_step_extract → json2md):
  * vlm-vllm         → MinerUClient(backend="http-client", server_url, model_name)
  * vlm-llamacpp     → same OpenAI-compatible client, distinct auditable engine
  * vlm-transformers → MinerUClient(backend="transformers", model_path=<snapshot|HF id>)

no-repeat-100-gram: the vLLM path uses MinerULogitsProcessor (server-side); the
transformers path gets it for free via the default DEFAULT_SAMPLING_PARAMS, whose
MinerUSamplingParams(no_repeat_ngram_size=100, ...) the transformers backend maps
to HF generate(no_repeat_ngram_size=100) (verified Task 6 Step 1 — see load()).
"""
from __future__ import annotations
import hashlib
import json
import re
import subprocess
import urllib.request
from pathlib import Path

# Safety markers mineru-vl-utils may emit around/inside the markdown (spike §2):
# <|md_start|>/<|md_end|> wrap the doc; <|txt_contd|>/<|paratext|> are cross-page tokens.
_MARKER_RE = re.compile(r"<\|(?:md_start|md_end|txt_contd|paratext)\|>")


def normalize_vlm_markdown(md: str) -> str:
    """Strip mineru control markers; keep LaTeX ($...$/$$...$$) and HTML tables intact (R4)."""
    return _MARKER_RE.sub("", md)


_runner = None  # lazy singleton


def _sha256(path: str) -> str:
    if not path or not Path(path).is_file():
        return ""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _llamacpp_base_url(server_url: str) -> str:
    value = server_url.rstrip("/")
    return value[:-3] if value.endswith("/v1") else value


def _read_url(url: str, *, timeout: int = 10) -> str:
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return response.read().decode("utf-8")


def _read_json(url: str, *, timeout: int = 10):
    return json.loads(_read_url(url, timeout=timeout))


def _parse_prometheus_metrics(text: str) -> dict[str, float]:
    keep = {
        "llamacpp:prompt_tokens_total",
        "llamacpp:prompt_seconds_total",
        "llamacpp:tokens_predicted_total",
        "llamacpp:tokens_predicted_seconds_total",
        "llamacpp:prompt_tokens_seconds",
        "llamacpp:predicted_tokens_seconds",
        "llamacpp:n_busy_slots_per_decode",
        "llamacpp:requests_processing",
        "llamacpp:requests_deferred",
    }
    result = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        name, _, raw = line.partition(" ")
        if name in keep:
            result[name.removeprefix("llamacpp:")] = float(raw)
    return result


def infer_page(img: Path, platform: str, cfg: dict) -> str:
    """Return Markdown for one page image via the VLM two-step path."""
    global _runner
    if _runner is None:
        _runner = MineruVLRunner(platform=platform, cfg=cfg)
        _runner.load()
    return normalize_vlm_markdown(_runner.extract(img))


def finalize_run(cfg: dict) -> None:
    """Capture final llama.cpp counters after all page requests have drained."""
    if _runner is not None and _runner.backend == "vlm-llamacpp":
        _runner.record_llamacpp_metrics()


class MineruVLRunner:
    """Wraps mineru_vl_utils.MinerUClient against either a vLLM server (http-client)
    or an in-process transformers engine. Backend selected by cfg["backend"]."""

    # Pinned snapshot revision of opendatalab/MinerU2.5-Pro-2605-1.2B (matches
    # REPRO.yaml model.vlm.hf_revision). The local snapshot path is derived from
    # the HF cache at runtime (see _default_vlm_model_path) — no host-specific
    # path is hardcoded. The HF repo id also works (slower first call). Override
    # via cfg["vlm_model_path"].
    _DEFAULT_VLM_MODEL_ID = "opendatalab/MinerU2.5-Pro-2605-1.2B"
    _DEFAULT_VLM_MODEL_REVISION = "bff20d4ae2bf202df9f45284b4d43681555a97ed"

    @classmethod
    def _default_vlm_model_path(cls):
        """The local snapshot path derived from the HF cache ($HF_HOME, then the
        default ~/.cache/huggingface). Portable — no hardcoded home dir."""
        import os
        from pathlib import Path

        cache_root = Path(os.environ.get("HF_HOME", str(Path.home() / ".cache" / "huggingface")))
        return cache_root / "models--opendatalab--MinerU2.5-Pro-2605-1.2B" / "snapshots" / cls._DEFAULT_VLM_MODEL_REVISION

    def __init__(self, platform: str, cfg: dict):
        self.platform = platform
        self.cfg = cfg
        # The dispatcher routes all VLM engines here. Default to vlm-vllm for
        # backwards compatibility if invoked directly.
        self.backend = cfg.get("backend", "vlm-vllm")
        self.server_url = cfg.get("server_url") or "http://127.0.0.1:8265/v1"
        # http-client: served model name (NOT the HF id). Default "mineru-pro" is the
        # serve_vlm_vllm.sh --served-model-name.
        self.model_name = cfg.get("api_model_name") or "mineru-pro"

    def _resolve_transformers_model_path(self) -> str:
        """Pick the transformers model_path: cfg override > local snapshot (if
        present) > HF repo id (will download if offline cache missing)."""
        from pathlib import Path
        override = self.cfg.get("vlm_model_path")
        if override:
            return override
        snap = Path(self._default_vlm_model_path())
        if (snap / "model.safetensors").is_file():
            return str(snap)
        return self._DEFAULT_VLM_MODEL_ID

    def load(self):
        # Lazy: mineru_vl_utils + transformers only import when this backend runs
        # (keeps the unit-test/CI env — which has neither installed — clean).
        from mineru_vl_utils import MinerUClient  # noqa: F401 (re-exported symbol)

        if self.backend == "vlm-transformers":
            # transformers path loads Qwen2VLForConditionalGeneration in-process on
            # the ROCm GPU. The default DEFAULT_SAMPLING_PARAMS carries
            # MinerUSamplingParams(no_repeat_ngram_size=100), which the transformers
            # backend maps to HF generate(no_repeat_ngram_size=100)
            # (mineru_vl_utils/vlm_client/transformers_client.py build_generate_kwargs).
            #
            # The MinerU2.5-Pro snapshot ships NO chat_template in its processor/
            # tokenizer config (verified: tokenizer_config.json chat_template count = 0),
            # so apply_chat_template raises. We load the processor ourselves and inject
            # the vendored Qwen2-VL chat template (Task 1's qwen2vl_chat_template.jinja)
            # before handing the processor to MinerUClient (which then loads only the
            # model). Model loading is left to MinerUClient (device_map="auto" → GPU).
            model_path = self._resolve_transformers_model_path()
            processor = self._load_processor_with_template(model_path)
            self._client = MinerUClient(
                backend="transformers",
                model_path=model_path,
                processor=processor,
            )
            self._record_transformers_runtime(model_path)
        else:  # OpenAI-compatible persistent vLLM or llama.cpp server
            self._client = MinerUClient(
                backend="http-client",
                server_url=self.server_url,
                model_name=self.model_name,
            )
            if self.backend == "vlm-llamacpp":
                self._record_llamacpp_runtime()

    def _record_llamacpp_runtime(self) -> None:
        """Attach immutable inputs plus live llama.cpp server identity."""
        base_url = _llamacpp_base_url(self.server_url)
        health = _read_json(f"{base_url}/health")
        slots = _read_json(f"{base_url}/slots")
        models = _read_json(f"{base_url}/v1/models")
        slot_items = slots if isinstance(slots, list) else slots.get("data", [])
        if not slot_items and isinstance(slots, dict):
            slot_items = slots.get("value", [])
        model_items = []
        if isinstance(models, dict):
            model_items = models.get("models") or models.get("data") or []

        binary_path = self.cfg.get("llamacpp_binary_path", "")
        binary_version = ""
        if binary_path and Path(binary_path).is_file():
            completed = subprocess.run(
                [binary_path, "--version"],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            binary_version = "\n".join(
                value.strip()
                for value in (completed.stdout, completed.stderr)
                if value.strip()
            )

        text_model = self.cfg.get("llamacpp_text_model_path", "")
        mmproj = self.cfg.get("llamacpp_mmproj_path", "")
        self.cfg.update({
            "llamacpp_server_url": self.server_url,
            "llamacpp_model_name": self.model_name,
            "llamacpp_health_status": health.get("status", ""),
            "llamacpp_slot_count": len(slot_items),
            "llamacpp_slot_context_sizes": [
                int(item.get("n_ctx", 0)) for item in slot_items
            ],
            "llamacpp_models": [
                {
                    "id": item.get("id", ""),
                    "name": item.get("name", item.get("model", "")),
                    "owned_by": item.get("owned_by", ""),
                    "capabilities": item.get("capabilities", []),
                    "meta": item.get("meta", {}),
                }
                for item in model_items
            ],
            "llamacpp_binary_path": binary_path,
            "llamacpp_binary_sha256": _sha256(binary_path),
            "llamacpp_binary_version": binary_version,
            "llamacpp_build_commit": self.cfg.get(
                "llamacpp_build_commit", ""
            ),
            "llamacpp_text_model_path": text_model,
            "llamacpp_text_model_sha256": _sha256(text_model),
            "llamacpp_mmproj_path": mmproj,
            "llamacpp_mmproj_sha256": _sha256(mmproj),
        })
        self.record_llamacpp_metrics()

    def record_llamacpp_metrics(self) -> None:
        base_url = _llamacpp_base_url(self.server_url)
        self.cfg["llamacpp_metrics"] = _parse_prometheus_metrics(
            _read_url(f"{base_url}/metrics")
        )

    def _record_transformers_runtime(self, model_path: str) -> None:
        """Attach auditable device placement to the dispatcher's run stats."""
        import torch

        model = self._client.client.model
        parameter_devices: dict[str, int] = {}
        parameter_count = 0
        non_gpu_parameter_count = 0
        for parameter in model.parameters():
            count = int(parameter.numel())
            device = str(parameter.device)
            parameter_count += count
            parameter_devices[device] = parameter_devices.get(device, 0) + count
            if not device.startswith("cuda"):
                non_gpu_parameter_count += count

        path_name = Path(model_path).name
        revision = path_name if re.fullmatch(r"[0-9a-fA-F]{40}", path_name) else ""
        device_map = {
            str(key): str(value)
            for key, value in getattr(model, "hf_device_map", {}).items()
        }
        gpu_available = bool(torch.cuda.is_available())
        self.cfg.update({
            "pytorch_device_mode": "cuda" if gpu_available else "cpu",
            "pytorch_version": torch.__version__,
            "pytorch_hip_version": torch.version.hip,
            "pytorch_gpu_available": gpu_available,
            "pytorch_gpu_name": (
                torch.cuda.get_device_name(0) if gpu_available else ""
            ),
            "vlm_model_path": str(model_path),
            "vlm_model_revision": revision,
            "vlm_parameter_count": parameter_count,
            "vlm_parameter_devices": parameter_devices,
            "vlm_non_gpu_parameter_count": non_gpu_parameter_count,
            "vlm_hf_device_map": device_map,
        })

    @staticmethod
    def _load_processor_with_template(model_path: str):
        """AutoProcessor.from_pretrained + inject the vendored Qwen2-VL chat
        template (the snapshot ships none). Returns the processor; raises a clear
        error if the vendored template file is missing."""
        from pathlib import Path
        from transformers import AutoProcessor
        processor = AutoProcessor.from_pretrained(model_path, use_fast=True)
        template_path = Path(__file__).resolve().parent / "qwen2vl_chat_template.jinja"
        if not template_path.is_file():
            raise FileNotFoundError(
                f"vlm-transformers needs the vendored Qwen2-VL chat template at "
                f"{template_path} (absent)."
            )
        processor.chat_template = template_path.read_text(encoding="utf-8")
        return processor

    def extract(self, img: Path) -> str:
        from PIL import Image
        # json2md lives in the post_process submodule, NOT at mineru_vl_utils top-level
        # (verified Task 2 Step 1: top-level __all__ = MinerUClient, MinerUSamplingParams,
        #  MinerULogitsProcessor, __version__; the spike harness test_twostep.py uses
        #  `from mineru_vl_utils.post_process.json2markdown import json2md`).
        from mineru_vl_utils.post_process.json2markdown import json2md
        pil = Image.open(img).convert("RGB")
        result = self._client.two_step_extract(pil)
        return json2md(result)
