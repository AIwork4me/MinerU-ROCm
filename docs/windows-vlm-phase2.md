<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Copyright 2026 AIwork4me -->

# Windows-HIP VLM Phase 2 evidence

Status: single-page Transformers inference is verified on Windows ROCm. Full
1,651-page VLM inference and CDM scoring have not been run yet.

## Pinned inputs

- Model: `opendatalab/MinerU2.5-Pro-2605-1.2B`
- Revision: `bff20d4ae2bf202df9f45284b4d43681555a97ed`
- `model.safetensors`: 2,312,126,640 bytes
- `model.safetensors` SHA-256:
  `abf8681ca63b8dec7b67de257af47b821f179442f72998d0696ae2ed9232a5f0`
- `config.json` SHA-256:
  `22097df08750242647a513043636a8dff16820a09757e9271e220bdea378df28`
- OmniDocBench dataset revision for the later full run: `2b161d0`

The resumable range downloader used for the 2.3 GB weight file is
`scripts/download_hf_ranges.ps1`. It validates Range support, exact byte count,
and SHA-256 before removing its part files.

## Verified runtime

- Windows 11, AMD Radeon(TM) 8060S Graphics
- Python 3.12.13
- PyTorch `2.9.1+rocm7.2.1`
- HIP `7.2.53211-158bd99533`
- Transformers `4.57.6`
- `mineru-vl-utils` `1.0.5`
- Backend: `vlm-transformers`

Phase 1 remains the product default and uses ONNX Runtime DirectML. Phase 2 uses
the Windows ROCm PyTorch build directly; it does not install or select
`torch-directml`.

## Single-page result

Input:
`book_en_[搬书匠#20][HTML5 Canvas].2011.英文版_page_208.png`

- `count=1`, `ok=1`, `fail=0`, `fallback=0`
- Wall time recorded by the adapter: 368.912 seconds
- Generated Markdown: 1,393 bytes, non-empty
- Model parameters: 1,156,026,624
- Parameter devices: `{"cuda:0": 1156026624}`
- Non-GPU parameters: 0
- Transformers device map: `{"": "0"}`

The ROCm runtime warned that flash- and memory-efficient attention are
experimental on this AMD GPU. Inference still completed through PyTorch SDPA;
there was no model-parameter CPU placement or adapter fallback.

## Reproduction command

```powershell
python -m mineru_rocm.dispatcher `
  --img-dir <single-page-input-dir> `
  --out-dir <new-output-dir> `
  --platform windows-hip `
  --backend vlm-transformers `
  --vlm-model-path C:\Models\MinerU2.5-Pro-2605-1.2B\bff20d4ae2bf202df9f45284b4d43681555a97ed
```

The adapter writes the PyTorch/HIP identity, GPU name, exact revision, parameter
device counts, and Hugging Face device map into `_run_stats.json._extra`.

## Next gate

Run the same 10-page canary used by Phase 1 into a new output directory. If all
10 pages succeed with zero non-GPU parameters, estimate the 1,651-page runtime
from measured per-page latency before deciding whether to run the full VLM set
or optimize attention/batching first.
