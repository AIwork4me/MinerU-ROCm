---
model_id: mineru-pipeline
backend: pipeline
hardware:
  gpu: "AMD gfx1100 (Radeon PRO W7900)"
  vram_min_gb: 48
environment:
  type: venv
  rocm: "7.2"
  mineru: "3.4.4"
validated_software:
  mineru: "3.4.4 (validated)"
  mineru_4: "not_validated"
command: |
  mineru-rocm predict --backend pipeline --platform linux-rocm \
    --gt-json "$GT_JSON" --images-dir "$IMAGES_DIR" --pred-dir "$PRED_DIR"
  mineru-rocm score --gt-json "$GT_JSON" --pred-dir "$PRED_DIR" --label pipeline \
    --omnidocbench-repo "$OMNIDOCBENCH_REPO" --venv-python "$SCORER_PY"
expected_overall:
  value: 86.48
  tolerance: 0.5
---

# Reproduce MinerU 3.4 Pipeline 86.48 on AMD ROCm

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
export PRED_DIR=/path/to/out-pipeline
```

## Quickstart

```bash
# Predict (infer venv). HSA_OVERRIDE_GFX_VERSION is harmless for the pipeline
# backend; it is required by the VLM (vLLM-on-ROCm) build, not by the pipeline.
mineru-rocm predict --backend pipeline --platform linux-rocm \
  --gt-json "$GT_JSON" --images-dir "$IMAGES_DIR" --pred-dir "$PRED_DIR"
mineru-rocm validate --gt-json "$GT_JSON" --pred-dir "$PRED_DIR"
mineru-rocm manifest verify --pred-dir "$PRED_DIR"

# Score (scorer venv).
mineru-rocm score --gt-json "$GT_JSON" --pred-dir "$PRED_DIR" --label pipeline \
  --omnidocbench-repo "$OMNIDOCBENCH_REPO" --venv-python "$SCORER_PY"
```

## Expected output

Overall **86.48** (±0.5). Text accuracy (1−EditDist) 94.34, Table TEDS 82.04%,
Formula CDM 83.07%. (Windows-HIP pipeline Overall 86.59 is a separate platform
result — see `model_card.pipeline.windows-hip.json`.)

## If it fails

Run `mineru-rocm doctor` for an environment probe, then see
[`docs/reproducibility.md`](docs/reproducibility.md) and
[`docs/smoke-test.md`](docs/smoke-test.md).
