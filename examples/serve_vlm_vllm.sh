#!/usr/bin/env bash
# Launch the MinerU2.5-Pro vLLM-on-ROCm server (GPU 0). Background; poll /v1/models.
set -euo pipefail
export HIP_VISIBLE_DEVICES="${HIP_VISIBLE_DEVICES:-0}"
export HSA_OVERRIDE_GFX_VERSION=11.0.0          # gfx1100 / W7900 RDNA3
export VLLM_USE_V1=1                             # MANDATORY: v1 logits-processor API
export HF_ENDPOINT="${HF_ENDPOINT:-https://huggingface.co}"
export LD_LIBRARY_PATH="/opt/rocm/lib:${LD_LIBRARY_PATH:-}"

# MODEL_DIR may be set explicitly; otherwise derive it from the HF cache
# ($HF_HOME, then the default ~/.cache/huggingface). No host-specific path is
# hardcoded — this works on any machine that has the snapshot cached.
_HF_CACHE="${HF_HOME:-$HOME/.cache/huggingface}"
if [ -z "${MODEL_DIR:-}" ]; then
  MODEL_DIR="$(ls -d "${_HF_CACHE}/models--opendatalab--MinerU2.5-Pro-2605-1.2B/snapshots/"*/ 2>/dev/null | head -1)"
fi
if [ -z "${MODEL_DIR:-}" ]; then
  echo "[serve_vlm_vllm] MinerU2.5-Pro snapshot not found under ${_HF_CACHE}." >&2
  echo "[serve_vlm_vllm] Set MODEL_DIR explicitly, or pre-cache the repo with:" >&2
  echo "[serve_vlm_vllm]   huggingface-cli download opendatalab/MinerU2.5-Pro-2605-1.2B" >&2
  exit 1
fi
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${PORT:-8265}"
LOG="${LOG:-/tmp/vlm-vllm.log}"

# VLM scorer/python lives in a separate venv; supply its interpreter.
VLM_PY="${VLM_VENV_BIN:?set VLM_VENV_BIN to the VLM venv python (e.g. /path/to/venv/bin/python)}"
nohup "$VLM_PY" -m vllm.entrypoints.openai.api_server \
  --model "$MODEL_DIR" \
  --served-model-name mineru-pro \
  --trust-remote-code \
  --dtype bfloat16 \
  --chat-template "$REPO/src/mineru_rocm/backends/qwen2vl_chat_template.jinja" \
  --logits-processors mineru_vl_utils:MinerULogitsProcessor \
  --host 127.0.0.1 --port "$PORT" \
  --gpu-memory-utilization 0.70 \
  --max-model-len 8192 \
  --limit-mm-per-prompt '{"image": 1}' \
  --enforce-eager \
  > "$LOG" 2>&1 &
echo $! > /tmp/vlm-vllm.pid
echo "[serve_vlm_vllm] launched pid $(cat /tmp/vlm-vllm.pid), log $LOG"
