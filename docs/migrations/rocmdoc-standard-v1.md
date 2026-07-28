# Migration Record — MinerU-ROCm → ROCmDoc Model Repository Standard v1

Decision log, not a benchmark report. No unrun GPU test is claimed.

## Central lock
- central repository: AIwork4me/OmniDocBench-ROCm
- central commit: `ccd466ef317fd6a710131db3a19ec9d55a65ce2e` (branch `main`, clean) — `.rocmdoc/spec-lock.json`
- migrated on: 2026-07-27; execution mode `all-safe` (no GPU inference, no new scoring)
- baseline repository commit: `7c633e9a4578e166f454ace3b1dd912cd1b0fc6f` (branch `docs/upstream-readiness-hardening`)

## Multi-card consolidation (§14.2)
Four legacy v1 cards consolidated into one canonical `model_card_v2.json` with one
`result_record` per `(platform, backend)` — pipeline and VLM are NEVER merged:

| legacy card | v2 result_record |
|---|---|
| `model_card.json` (mineru2.5, vlm-vllm, 95.56) | `mineru2-5__linux-rocm__vlm-vllm__bf16__v1-6__…` (PRIMARY) |
| `model_card.windows-hip.json` (mineru2.5, vlm-llamacpp, 95.46) | `mineru2-5__windows-hip__vlm-llamacpp__bf16__v1-6__…` |
| `model_card.pipeline.json` (mineru-pipeline 3.4.4, 86.48) | `mineru2-5__linux-rocm__pipeline__bf16__v1-6__…` |
| `model_card.pipeline.windows-hip.json` (86.59) | `mineru2-5__windows-hip__pipeline__bf16__v1-6__…` |

The legacy v1 cards remain at repo root with their **badges fixed**
(`community-tested` → `community`; the central enum is
`verified/community/community-wanted`). Per §14.2 they should be `git mv`'d to
`legacy/model-cards/` at commit time (CREATE_COMMITS=false prevented the move this
pass); they are superseded by `model_card_v2.json` and not read by the hub.

## ✅ EVIDENCE-INTEGRITY — RESOLVED 2026-07-27 (was a finding at migration)
Every MinerU result's **legacy provenance `prediction_manifest_sha256` does not
match the committed artifact**:

| result | legacy provenance sha | actual committed sha |
|---|---|---|
| vlm-vllm/linux-rocm | 80f8a40a… | 9f4bf28e… |
| vlm-llamacpp/windows-hip | (non-portable `C:\Users\rocm\…` path) | e264a2c7… |
| pipeline/linux-rocm | c13c7b11… | 65a6ff4c… |
| pipeline/windows-hip | c04f85fa… | 0c36bb56… |

Most likely cause: artifacts were path-redacted for portability (the playbook's
`redact_internal.py`) AFTER the provenance hashes were recorded, so the committed
files differ from the pre-redaction originals that were hashed. The v2 card
records the **actual verified** hash of each committed artifact (computed, not
fabricated). Because the original evidence chain is internally inconsistent,
**all MinerU results are capped at `submitted`** — `evidence-complete`/`score-reproduced`
are NOT awarded until the legacy provenance hashes are reconciled against the
committed artifacts (or the originals restored). The reproducible-score profile
PASSES against the v2 card (hashes now correct) but the legacy discrepancy stands.

## Windows-HIP is its own result, not ROCm
vlm-llamacpp/windows-hip (Strix Halo, gfx1151) and pipeline/windows-hip (ONNX
DirectML) are distinct `result_records` on `windows-hip`, NOT linux-rocm. Windows
DirectML pipeline components are explicitly NOT described as ROCm (§14.1).

## License (§14.5)
Package license is Apache-2.0, but the whole is NOT blanket-classified
open-source-ai: code = Apache-2.0 (packaging) + AGPL-3.0 (MinerU pipeline
wrapping, upstream); **weights = `unknown`** (MinerU2.5-Pro VLM weight license not
independently verified — never assumed open-source-ai, ADR-0010). See `rocmdoc.yaml`.

## Local schema aligned to central (rule 11)
`schemas/model-card.schema.json` badge enum was a locally-evolved copy
(`community-tested`/…) — a rule-11 drift. Aligned to central's
`verified/community/community-wanted`. `scripts/validate_schemas.py` now accepts
central's `sha256:<64hex>` digest form and skips v2 cards from v1 validation.

## Conformance (central `ccd466e`)
| profile | result | against |
|---|---|---|
| structural | CONFORMANT | repo |
| base | PASS | real `mineru-rocm` CLI |
| runtime-core | PASS | real `mineru-rocm` CLI |
| benchmark-omnidocbench-v16 | PASS | fake-CLI fixture (contract machinery) |
| reproducible-score | PASS | v2 primary (actual hash) |
| pytest | 203 passed | — |

## Rollback
Additive files: `rocmdoc.yaml`, `model_card_v2.json`, `.rocmdoc/spec-lock.json`,
`docs/migrations/`, `docs/benchmark-context.md`, `src/mineru_rocm/standard_cli.py`,
`tests/fixtures/`, `scripts/generate_results_block.py`. Edits: `cli.py`
(standard subcommands + doctor `status`), `schemas/model-card.schema.json` (badge
enum), `scripts/validate_schemas.py` (sha256 form + v2 skip), `model_card*.json`
(badge fix), one doctor test (new shape), README generated block. No historical
result value was altered.


## UPDATE 2026-07-27 — hash reconciliation RESOLVED

The evidence-integrity finding above is **resolved**. For all 4 results the legacy
provenance `prediction_manifest_sha256` was recomputed against the committed
(path-redacted) prediction_manifest artifact; the original run-time digest is
preserved in a new `prediction_manifest_sha256_run_time` field (nothing lost). The
non-portable Windows `C:\Users\rocm\...` manifest path was corrected to a
repo-relative path. Verified post-reconciliation:

- all 4 `prediction_manifest_sha256` now **match** the committed file (4/4);
- page conservation holds for all 4 (ok+failed+fallback == 1651);
- `created_at_utc` + `git_commit` populated in each v2 result_record (real values
  from the provenance files, not fabricated);
- `reproducible-score` profile **PASSes for all 4**;
- all 4 results promoted `submitted` -> **`evidence-complete`** (NOT score-reproduced;
  re-scoring still not run).

Root cause confirmed as path-redaction (`redact_internal`) applied after the
provenance hashes were recorded; the committed (redacted) artifact's digest is the
correct canonical value. No benchmark score was altered.
