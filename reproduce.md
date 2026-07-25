---
model_id: mineru2.5
backend: vllm
hardware:
  gpu: "AMD gfx1100"
  vram_min_gb: 48
environment:
  type: docker
  rocm: "7.2"
command: |
  python -m mineru_rocm runner \
    --backend vlm-vllm --platform linux-rocm \
    --server-url http://127.0.0.1:8265/v1 --api-model-name mineru-pro \
    --img-dir /root/datasets/OmniDocBench_data/images \
    --out-dir /tmp/mineru-predictions

  omnidocbench-rocm run --stage score --platform linux-rocm --cdm \
    --predictions-dir /tmp/mineru-predictions \
    --run-stats /tmp/mineru-predictions/_run_stats.json --version v16
expected_overall:
  value: 95.56
  tolerance: 0.5
---

# Reproduce MinerU2.5-Pro VLM 95.56 on AMD ROCm

## Prerequisites

```bash
rocminfo | grep -E "Name:|VRAM"    # must show gfx1100 + ≥48 GB
ls -la /dev/kfd                     # must exist
```

## Quickstart

```bash
# Start mineru-pro server
python -m mineru_rocm serve-vlm --port 8265

# Run adapter
python -m mineru_rocm runner --backend vlm-vllm --platform linux-rocm \
  --server-url http://127.0.0.1:8265/v1 --api-model-name mineru-pro \
  --img-dir /root/datasets/OmniDocBench_data/images \
  --out-dir /tmp/mineru-predictions

# Score
omnidocbench-rocm run --stage score --platform linux-rocm --cdm \
  --predictions-dir /tmp/mineru-predictions \
  --run-stats /tmp/mineru-predictions/_run_stats.json --version v16
```

## Expected output

Overall **95.56** (±0.5). Text 96.41, Table TEDS 93.54%, Formula CDM 96.73%.

## If it fails

See [OmniDocBench-ROCm pitfalls](https://github.com/AIwork4me/OmniDocBench-ROCm/docs/pitfalls.md).