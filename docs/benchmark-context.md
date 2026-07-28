# Benchmark Context — External References (MinerU-ROCm)

External/non-project numbers live here, never in `model_card_v2.json` `results[]`.

## External references
| source | Overall | engine | note |
|---|---|---|---|
| upstream MinerU README "Local Deployment" (vlm-engine anchor) | 95.30 | upstream | [opendatalab/MinerU](https://github.com/opendatalab/MinerU). Δ +0.26 pp vs our 95.56 — NOT a controlled CUDA-vs-ROCm comparison. |

## Project results (canonical)
See `model_card_v2.json` + the generated README block. Primary:
**vlm-vllm/linux-rocm = 95.56** (`submitted`). Note: a prior standalone-path
score of 95.46 existed from the same prediction set (Δ +0.10 pp, Formula-CDM
96.46→96.73); the platform value 95.56 is canonical. All MinerU results are
`submitted` pending the evidence-integrity reconciliation documented in
`docs/migrations/rocmdoc-standard-v1.md`.
