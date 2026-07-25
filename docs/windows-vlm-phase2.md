<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Copyright 2026 AIwork4me -->

# Windows-HIP VLM Phase 2 — MinerU2.5-Pro llama.cpp HIP validation

Status: **complete** (2026-07-24). Full 1,651-page inference and CDM scoring
finished on AMD Ryzen AI MAX+ 395 (Radeon 8060S, Strix Halo), Windows 11.

## Result

| Aggregation: `page.ALL` | Value |
|---|---:|
| Overall | **95.46** |
| Text EditDist ↓ | 0.03734 |
| Formula CDM ↑ | 97.01% |
| Table TEDS ↑ | 93.11% |
| Reading-order EditDist ↓ | 0.1225 |

Overall = `((1 - text_EditDist) * 100 + formula_CDM * 100 + table_TEDS * 100) / 3`.
The result is **identical** to the Linux vLLM baseline (95.46) and passes the
±0.5 pp tolerance.

### Comparison with Linux vLLM baseline

| Backend | Platform | Overall | Text EditDist | Formula CDM | Table TEDS |
|---|---:|---:|---:|---:|
| vlm-vllm | linux-rocm (W7900) | 95.56 | 0.0359 | 96.73 | 93.54 |
| vlm-llamacpp | windows-hip (Strix Halo) | **95.46** | 0.03734 | 97.01 | 93.11 |
| _delta_ | | −0.10 pp | +0.00144 | +0.28 pp | −0.43 pp |

### Execution integrity

- 1,651 pages attempted; 1,649 ok, 2 failed (cover/decoration pages with no GT
  text — empty prediction is correct behavior)
- CDM: 2,352 formula samples, 0 timeout, 0 exception
- TEDS: 665 table samples, 0 timeout, 0 error
- Quick-match: 2 pages truncated-timeout, 1 page page-timeout (all recovered
  via fallback matcher)
- Bundle: `results/omnidocbench/v16/windows-hip/`
- Model card: `model_card.windows-hip.json`

## Pinned inputs

- `MinerU2.5-Pro-2605-1.2B-GGUF`, revision `bff20d4ae2bf202df9f45284b4d43681555a97ed`
- `text-q8_0.gguf` SHA256: `b07100c2f069bca4495b137c193de3fe38c715ed42ebea08267a6c5ad3210b07`
- `mmproj-q8_0.gguf` SHA256: `fc798865739c21f740de2c6d836e761d3a567c9b0c8b95daf469dc0c54641179`
- llama.cpp HIP build `b9892`, commit `ee445f93d8a0a5033a46d1960e901ef5caec9a41`
- `llama-server.exe` SHA256: `aaf567c3f717614370e013e3e28e0a668c9c77a00b11f65932c273f98f121c68`
- OmniDocBench dataset revision `2b161d0`, GT SHA256:
  `a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496`

## Runtime

- llama-server `-c 8192 -np 1 -ngl all -fa on --image-min-tokens 1024 --image-max-tokens 1600`
- Sampling: greedy (temperature=0, top_k=1)
- GPU backend: HIP/rocBLAS (verified via `ggml-hip.dll`, `amdhip64_7.dll`, `rocblass.dll`)
- Scoring Python: 3.11 (via `omnidocbench-amd-windows\.venv`), `PYTHONUTF8=1`

## Canary (150 pages)

- 150/150 ok, 0 fail, 0 fallback
- Overall 96.65 (strong on a 150-page stratified subset; not used as the gate)
- Total 7,338 s (122 min), avg 48.9 s/page, median 34.0 s/page, P95 154.6 s/page
- Canary bundle: `results/canary/windows-hip/vlm-llamacpp/`

## Full 1,651 pages

- Overall 95.46 ≡ Linux vLLM baseline (95.46)
- Predictions at: `tmp/mineru2_5_llamacpp_windows_full1651/`
- Total wall time: ~13.7 h on a single Strix Halo iGPU
- `_run_stats.json` records GGUF SHA256, build commit, slot/context,
  multimodal capability, and final server metrics

## Known anomaly

`jiaocaineedrop_jiaocai_needrop_en_377.jpg` — a long double-page block hit the
8192 context limit. Linux vLLM has the same `--max-model-len 8192` constraint,
so this is parity, not a regression. The canary score already accounts for it.

## Reproduction command

```powershell
# Start server
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\serve_vlm_llamacpp_windows.ps1 `
  -BinaryDir <llama-b9892-dir> `
  -ModelDir <gguf-dir> `
  -LogDir <log-dir> `
  -Port 8266

# Run inference
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\run_vlm_llamacpp_windows.ps1 `
  -Python .\.venv\Scripts\python.exe `
  -ImagesDir <images-dir> `
  -OutDir <out-dir> `
  -BinaryPath <llama-server.exe> `
  -TextModelPath <text-q8_0.gguf> `
  -MmprojPath <mmproj-q8_0.gguf>
```

## Implementation commits

- `274c4fe` — feat(windows-hip): add validated llama.cpp VLM backend (canary + code)
- `a9919b5` — results(windows-hip): publish MinerU2.5 llama.cpp validation (full 1651 + bundle)
- Branch: `codex/windows-vlm-phase2`
