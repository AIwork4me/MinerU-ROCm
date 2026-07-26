# Upstream-readiness completion report — MinerU-ROCm

Branch: `docs/upstream-readiness-hardening` (9 commits on top of `main` @ `6a64af5`).
Report date: 2026-07-26. Working from the audit in
[`upstream-readiness-audit.md`](upstream-readiness-audit.md).

## 1. Completed items (mapped to the brief)

| Brief phase | Done | Where |
|---|---|---|
| 1 — Audit report | ✅ | `docs/audit/upstream-readiness-audit.md` |
| 2 — MinerU version boundary | ✅ | `REPRO.yaml` `validated_software`; README/repro/hardware-matrix/cards; `check_version_boundary_present` gate |
| 3 — Hashes / claim strength | ✅ | `reproducibility.level: artifact-manifested` + `limitations`; "byte-exact" → "SHA-256-pinned where recorded"; `scripts/generate_evidence_manifest.py` + `evidence/evidence-manifest.json` (44 files) |
| 4 — Reproduction attestation | ✅ | `docs/reproducibility-attestation.md` + `REPRO.yaml` `reproduction` block; independence levels defined |
| 5 — Smoke test | ✅ | `scripts/smoke_test.py` (L0–L4 + `--check-only`) + `docs/smoke-test.md` |
| 6 — Doc/evidence CI | ✅ | `schemas/{repro,model-card}.schema.json` + `scripts/validate_schemas.py`; 6 new `check_repo` gates; ruff `select` pinned; `ci.yml` runs schemas + manifest --check + smoke --check-only |
| 7 — Unified wording | ✅ | status enum enforced; model-card field drift fixed; stale Windows-HIP status fixed; disclaimer added |
| 8 — Upstream-citable evidence | ✅ | `docs/upstream-documentation-source.md` (matrix linked to immutable `v1.1.0`) |

## 2. Files changed (42 files, 13 new) — why

**Blocker fixes (commits 1–2):**
- `scripts/check_repo.py` — read `REPRO.yaml` (was crashing on the renamed file); +6 consistency gates.
- `README.md`, `README.zh-CN.md`, `SUPPORT.md`, `CHANGELOG.md`, `docs/{reproducibility,benchmark-methodology,HANDOFF-*,upstream,upstream-pr}/*`, `model_card.pipeline.json` — dead `reproducibility.lock.yaml` → `REPRO.yaml`.
- `reproduce.md`, `reproduce.pipeline.md` — fabricated CLI (`python -m mineru_rocm runner`/`serve-vlm`) + `/root` hardcodes rewritten to the real `mineru-rocm predict/score` CLI with env-var paths.
- `examples/serve_vlm_vllm.sh`, `src/mineru_rocm/backends/vlm.py` — `/root/.cache` hardcodes → HF-cache-derived, portable.

**Consistency + wording (commits 3–4):** `REPRO.yaml` (`validated_software`, `reproducibility.level`/`limitations`, release→`v1.1.0`, `reproduction`); `docs/{hardware-matrix,architecture,known-gaps,how-it-works,reproducibility}.md`; all 4 model cards (unified fields, `community-tested`); README corrupted benchmark block repaired (stray `\x0b` byte, duplicated paragraph, orphaned rows).

**New machinery (commits 5–9):** `schemas/*.schema.json`; `scripts/{validate_schemas,generate_evidence_manifest,smoke_test}.py`; `docs/{smoke-test,reproducibility-attestation,upstream-documentation-source}.md`; `evidence/evidence-manifest.json` + `evidence/smoke-run-2026-07-26.log`; `tests/test_{validate_schemas,generate_evidence_manifest,smoke_test}.py` + extended `tests/test_check_repo.py`; `pyproject.toml` (ruff pin, jsonschema dep); `.github/workflows/ci.yml`.

## 3. Key decisions

- **MinerU boundary:** validated = 3.4.4 (commit `0dfc9460`); MinerU 4.x explicitly `not_validated`. No 4.x log exists anywhere; absence became an explicit exclusion.
- **Reproducibility level:** `artifact-manifested` + `environment-pinned`, **not** byte-exact (`table_sha256`, canary GT are `not_recorded`). "Byte-exact" wording removed from user-facing surfaces; `not_recorded` retained with reasons.
- **Reproduction independence:** primary = `repeat run` (maintainer); Windows = `second-machine reproduction` (same team); **no** third-party. Therefore every result stays `community-tested`, not `independently-reproduced`.
- **Release provenance:** lock refreshed from stale `v0.1.0` to the latest existing tag `v1.1.0` (commit `339a5e5`, tag object `04be8fe…`). No new tag created.
- **Benchmark canonical source:** `REPRO.yaml` `benchmark.full_1651`; README/cards derive from it and are drift-gated.
- **Model-card unified field model:** `schema_version`/`model_id`/`platforms`/`badge`/`omnidocbench_version`/`overall`/`artifacts`/`mineru_software` for all four cards; status enum enforced.
- **ruff:** `select` pinned to `E4/E7/E9/F` (the classic default the tree was clean under) so CI is deterministic across ruff versions; 23 pre-existing files left un-`ruff format`-ed (CI doesn't enforce format; avoids unrelated churn). All new files are format-clean.
- **CHANGELOG historical entries** left intact (timestamped records + the literal `source: verified` field name).

## 4. Tests actually run (this environment: 4× gfx1100/W7900 host, ROCm torch present, upstream `mineru` NOT installed)

| Check | Command | Result |
|---|---|---|
| Unit + gate tests | `python -m pytest -q` | **203 passed** |
| Lint | `ruff check .` | **All checks passed!** (pinned select) |
| Schema gate | `python scripts/validate_schemas.py` | **clean** |
| Evidence drift | `python scripts/generate_evidence_manifest.py --check` | **44 files match** |
| Smoke (no-GPU dry-run) | `python scripts/smoke_test.py --check-only` | **rc=0** (L0 OK, L1 OK/SKIP, L2 OK, L3 SKIP dry-run) |
| Smoke (GPU host, L0–L3) | `python scripts/smoke_test.py --level 3` | **rc=0** — L0–L3 OK; log saved `evidence/smoke-run-2026-07-26.log` |
| Repo consistency gate | `python scripts/check_repo.py` | **clean** |
| REUSE lint | `reuse lint` | **NOT RUN** — `reuse` not installed in this env (CI installs it via `[dev]`); SPDX headers covered by `check_repo.check_spdx` |
| Clean-venv install | `python -m venv .venv-test && pip install -e ".[dev]"` | **BLOCKED** — wheel builds + all deps resolve ("Successfully built mineru-rocm"), but the install write step hits a container disk-space limit (`OSError [Errno 28]`). Environmental, not a repo defect; installability otherwise proven by `check_install_smoke` (in the green gate) |

Negative-test coverage for the 7 acceptance regressions is in the test suite
(rename lock → `check_lock_present`/`check_no_dead_lock_filename`; README drift →
`check_readme_lock_values`; undefined status → schema enum; nonexistent CLI →
`check_doc_cli_commands_exist`; `/root` hardcode → `check_no_root_in_doc_commands`;
schema invalid → `validate_schemas`; no-GPU dry-run → `smoke --check-only`).

## 5. Unfinished items (honest)

| Item | Why | Follow-up | Blocks upstream PR? |
|---|---|---|---|
| Real MinerU inference smoke (pipeline backend) | **DONE 2026-07-26 — SUCCESS on stable torch.** Env assembled into `/root/venvs/mineru-pipeline`: mineru 3.4.4 + `mineru[pipeline]` + `six`/`albumentations` + **stable** `torch 2.11.0+rocm7.2` + `torchvision 0.26.0+rocm7.2` + `transformers 4.57.6`. Pipeline ran end-to-end on `examples/sample.png` (gfx1100/W7900, 48 GB): all models loaded (`DocAnalysis init done`), layout + OCR + formula + table ran, produced `sample.md` (376 bytes of **correct OCR**) + the full bundle (layout/span/origin PDFs, content_list, middle/model JSON). Models downloaded via `MINERU_MODEL_SOURCE=huggingface` + `HF_ENDPOINT=https://hf-mirror.com`. **Key correction:** the earlier "blocked by torch build / needs nightly" was a **misdiagnosis** — the real blockers were (1) an incomplete weight download (layout `model.safetensors` missing) and (2) the FastAPI task runner swallowing the resulting `OSError`; stable torch works fine (a direct GPU sanity test — matmul, CNN forward — also passed). Recorded in `evidence/smoke-real-pipeline-2026-07-26.log`; REPRO.yaml `reproducibility.limitations` notes the benchmark nightly torch isn't publicly installable but the stable torch is verified. | None needed for the pipeline smoke (done). The validated benchmark nightly torch remains what produced the 1651-page scores; stable torch is the public-reproduction path. | No — was always a confidence booster; now it positively confirms the runtime on a publicly-installable stack. |
| `table_sha256`, canary GT SHAs | Table sub-model file not local; canary subset not materialized | `mineru-rocm canary materialize --full-gt … --manifest … --out …`; SHA the table sub-model under `PDF-Extract-Kit-1.0@ed6b654c`; re-run `generate_evidence_manifest.py` | No — recorded as `not_recorded` with reasons; level honestly set to `artifact-manifested` |
| Upstream MinerU commit pin for the official anchor | Anchors read from the moving `master` README | Re-read `opendatalab/MinerU` README at a pinned commit; set `official_reference.source_url` to `blob/<commit>/README.md` | No — already disclosed as a non-immutable citation |
| `reuse lint` | `reuse` absent from this env | Runs in CI after `pip install -e ".[dev]"`; SPDX headers already verified by `check_repo` | No |
| Third-party independent reproduction | No outside reproducer recorded | Append a `third_party_independent_reproduction` entry to the attestation + promote badges to `independently-reproduced` | Soft — the contribution is honest as `community-tested`; independent repro strengthens but is not required for a docs-only PR |
| Push / tag / PR | No authorization | On approval: merge branch, cut a release tag, then replace the repo-relative links in `docs/upstream-documentation-source.md` §5 with `blob/<tag>/…` | No (process, not readiness) |

## 6. Upstream-readiness verdict

**Ready with documented limitations.** The repo is now internally consistent,
reproducible within documented bounds, honestly attested, CI-gated (schemas,
evidence drift, doc consistency, smoke dry-run, ruff), and the frozen evidence
is citable via immutable `v1.1.0` links. Limitations are explicit and
non-misleading: `community-tested` only (no independent reproduction), MinerU
4.x not validated, `artifact-manifested` (not byte-exact), single-GPU, two
GPU SKUs only.

## 7. Recommended next steps (no auto-execution)

1. Review/merge this branch; cut a release tag; re-pin §5 links in
   `docs/upstream-documentation-source.md` to the tag.
2. Refresh the staged `docs/upstream-pr/AMD.md.section.zh.md` against
   `docs/upstream-documentation-source.md` (it still cites the standalone 95.46
   and pre-Phase-2 wording).
3. Optionally run the real-backend smoke (§5 row 1) to raise confidence before
   opening the upstream docs PR.
4. Open the upstream docs-only PR to `opendatalab/MinerU`
   `docs/zh/usage/acceleration_cards/AMD.md` (issue #5288), citing this repo's
   immutable evidence.
