---
model_id: mineru2.5
backend: vlm-vllm
hardware:
  gpu: "AMD gfx1100 (Radeon PRO W7900)"
  vram_min_gb: 48
environment:
  type: venv
  rocm: "7.2"
  mineru: "3.4.4"
  mineru_vl_utils: "1.0.5"
  vllm: "vLLM-on-ROCm"
validated_software:
  mineru: "3.4.4 (validated)"
  mineru_4: "not_validated"
command: |
  # 1. Serve MinerU2.5-Pro via vLLM-on-ROCm on GPU 0 (needs the VLM venv python).
  VLM_VENV_BIN=/path/to/vlm-venv/bin/python bash examples/serve_vlm_vllm.sh
  # 2. Predict (infer venv).
  mineru-rocm predict --backend vlm-vllm --platform linux-rocm \
    --gt-json "$GT_JSON" --images-dir "$IMAGES_DIR" --pred-dir "$PRED_DIR" \
    --server-url http://127.0.0.1:8265/v1 --api-model-name mineru-pro
  # 3. Score (separate scorer venv).
  mineru-rocm score --gt-json "$GT_JSON" --pred-dir "$PRED_DIR" --label vlm-vllm \
    --omnidocbench-repo "$OMNIDOCBENCH_REPO" --venv-python "$SCORER_PY"
expected_overall:
  value: 95.56
  tolerance: 0.5
---

# Reproduce MinerU2.5-Pro VLM 95.56 on AMD ROCm

> Validated with MinerU **3.4.4** (commit `0dfc9460`, pinned in `REPRO.yaml`).
> MinerU 4.x has **not** been validated; results must not be extrapolated to
> untested MinerU releases. See `docs/reproducibility-attestation.md` for who
> ran what.

## Prerequisites

```bash
rocminfo | grep -E "Name:|VRAM"    # must show gfx1100 + >=48 GB
ls -la /dev/kfd                     # must exist
```

Set your own paths (no machine-private defaults are assumed):

```bash
export GT_JSON=/path/to/OmniDocBench.json
export IMAGES_DIR=/path/to/OmniDocBench/images
export OMNIDOCBENCH_REPO=/path/to/OmniDocBench     # the scorer checkout (REPRO.yaml: omnidocbench.scorer_commit)
export SCORER_PY=/path/to/OmniDocBench/.venv/bin/python   # separate scorer venv
export PRED_DIR=/path/to/out-vlm
```

## Quickstart

```bash
# 1. Serve MinerU2.5-Pro (vLLM-on-ROCm). The script honors MODEL_DIR / HF_HOME
#    overrides and requires VLM_VENV_BIN (the VLM venv python).
VLM_VENV_BIN=/path/to/vlm-venv/bin/python bash examples/serve_vlm_vllm.sh
bash examples/wait_vlm.sh

# 2. Predict (infer venv).
mineru-rocm predict --backend vlm-vllm --platform linux-rocm \
  --gt-json "$GT_JSON" --images-dir "$IMAGES_DIR" --pred-dir "$PRED_DIR" \
  --server-url http://127.0.0.1:8265/v1 --api-model-name mineru-pro
mineru-rocm validate --gt-json "$GT_JSON" --pred-dir "$PRED_DIR"
mineru-rocm manifest verify --pred-dir "$PRED_DIR"

# 3. Score (scorer venv).
mineru-rocm score --gt-json "$GT_JSON" --pred-dir "$PRED_DIR" --label vlm-vllm \
  --omnidocbench-repo "$OMNIDOCBENCH_REPO" --venv-python "$SCORER_PY"
```

## Expected output

Overall **95.56** (±0.5). Text accuracy (1−EditDist) 96.41, Table TEDS 93.54%,
Formula CDM 96.73%. (`vlm-transformers` is sample-only and not part of this
recipe.)

## If it fails

Run `mineru-rocm doctor` for an environment probe, then see
[`docs/reproducibility.md`](docs/reproducibility.md) and
[`docs/smoke-test.md`](docs/smoke-test.md).
