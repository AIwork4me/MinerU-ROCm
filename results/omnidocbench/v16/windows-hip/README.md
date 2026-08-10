# OmniDocBench v1.6 -- Windows-HIP (Phase 1 pipeline + Phase 2 VLM)

This directory is the self-contained community evidence bundle for MinerU on
AMD Ryzen AI MAX+ 395 (Radeon 8060S, Strix Halo), Windows 11. It contains both
**Phase 1** (MinerU 3.4 pipeline via DirectML) and **Phase 2** (MinerU2.5-Pro
VLM via llama.cpp HIP).

## Result -- MinerU2.5-Pro VLM (Phase 2, vlm-llamacpp)

| Aggregation: `page.ALL` | Value |
|---|---:|
| Overall | **95.46** |
| Text EditDist | 0.03734 |
| Formula CDM | 97.01% |
| Table TEDS | 93.11% |
| Reading-order EditDist | 0.1225 |

Overall = `((1 - text_EditDist) * 100 + formula_CDM * 100 + table_TEDS * 100) / 3`.
The VLM result matches the prior Linux standalone score (95.46). The canonical
Linux platform-CDM score is 95.56 under a different scoring configuration.

- Backend: llama.cpp HIP Q8_0 (build `b9892`, commit `ee445f93`), context 8192,
  greedy sampling, flash attention enabled
- 1,651 pages attempted, 1,649 ok, 2 failed (cover/decoration pages with no GT
  text -- empty prediction is correct)
- CDM: 2,352 samples, 0 timeout; TEDS: 665 samples, 0 timeout
- Model card: `model_card.windows-hip.json`
- Source commit: `274c4fe`

## Result -- MinerU 3.4 Pipeline (Phase 1, pipeline)

| Aggregation: `page.ALL` | Value |
|---|---:|
| Overall | **86.59** |
| Text EditDist | 0.0565 |
| Formula CDM | 83.39 |
| Table TEDS | 82.04 |
| Reading-order EditDist | 0.1531 |

Overall = `((1 - text_EditDist) * 100 + formula_CDM * 100 + table_TEDS * 100) / 3`.
The score is +0.11 pp from the linux-rocm pipeline result (86.48) and passes
the Phase 1 tolerance of +/-1.0 pp around the 86.47 upstream reference.

## Integrity and execution evidence

- Dataset revision: `2b161d0`; GT SHA-256:
  `a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496`.
- Phase 1 predictions: 1651 expected, 1651 non-empty Markdown files, 0 failed, 0
  runtime fallback. The prediction manifest records every file SHA-256.
- Phase 2 predictions: 1651 expected, 1649 non-empty Markdown files, 2 empty
  (cover/decoration pages with no GT text), 0 runtime fallback.
- PyTorch: `2.9.1+rocm7.2.1`, HIP `7.2.53211`, GPU available on Radeon 8060S.
- Compatible ONNX models used DirectML. `slanet-plus.onnx` used the explicit,
  audited CPU override because its control-flow graph is incompatible with
  DirectML; it was not a silent runtime fallback.
- Native Windows CDM processed 2,352 formula samples with no CDM
  timeout/error/exception; TEDS processed 665 tables with no timeout/error.
- One page whose only recognized text was a discarded header was recovered
  from MinerU's content list only after its complete Markdown output was empty.

The canonical published values come from `metric_result.json` at
`text_block.page.Edit_dist.ALL`, `display_formula.page.CDM.ALL`, and
`table.page.TEDS.ALL`. The sample-level `*.all` values are a different
aggregation and must not be used for the headline Overall.

Validate this bundle with:

```powershell
omnidocbench-rocm validate-bundle results\omnidocbench\v16\windows-hip `
  --model-card model_card.pipeline.windows-hip.json
```
