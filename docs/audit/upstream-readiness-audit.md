# Upstream-readiness audit — MinerU-ROCm

Audit snapshot: `main` @ `6a64af5` (2026-07-25). Generated 2026-07-26.

This audit distinguishes **confirmed facts** (verified against the current
checkout / git / committed artifacts), **inferences**, and **cannot-confirm-now**
items. It is the basis for the hardening work in this branch. Every finding
below cites a file:line so it can be re-checked.

The goal of this round: make the repo a trustworthy, reproducible,
self-consistent evidence store that can back an upstream `MinerU`
`docs/zh/usage/acceleration_cards/AMD.md` contribution.

---

## A. Repository version state

| Source | Value | Evidence |
|---|---|---|
| Current branch / commit | `main` @ `6a64af5` | `git rev-parse HEAD` |
| Latest tag | `v1.1.0` → commit `339a5e5` (annotated-tag object `04be8fe`) | `git rev-parse v1.1.0^{commit}`; `git cat-file -t v1.1.0 = tag` |
| `pyproject.toml` version | `1.0.0` | `pyproject.toml:7` |
| `REPRO.yaml` recorded release | tag `v0.1.0`, commit `839776e`, tag_object_sha `dd591469` | `REPRO.yaml:3-6` |
| Tags present | `v0.1.0`, `v1.0.0`, `v1.1.0` | `git tag` |

**Confirmed — three-way version drift.** The lock records the *old* release
`v0.1.0`; `pyproject.toml` says `1.0.0`; the latest tag is `v1.1.0` (Windows-HIP
Phase 2 VLM complete). HEAD `6a64af5` is newer than `v1.1.0` and is untagged.

The provenance gate (`scripts/check_repo.py:check_release_and_run_provenance`)
verifies the lock's *stated* tag is internally consistent against git — it does
**not** check that the stated tag is the *latest* tag, so this drift passes the
gate silently.

**Benchmark code snapshot:** the per-run commits in `REPRO.yaml:7-9`
(`pipeline: e05eec3…`, `vlm_vllm: b75f788…`) **do** match the
`repo_commit` recorded in each committed `run_manifest.json`
(`results/omnidocbench/v1.6/{pipeline,vlm-vllm}/run_manifest.json`) — confirmed.
So the benchmark provenance is sound; only the *release* provenance is stale.

---

## B. MinerU support boundary

**Confirmed — validated version is MinerU 3.4.4.** Evidence:

- `REPRO.yaml:14` — `mineru.version: 3.4.4`, commit `0dfc9460…`.
- `pyproject.toml:40` — `windows-pipeline` extra pins `mineru[pipeline]==3.4.4`.
- `REPRO.yaml:102` — `mineru: 3.4.4` in the pipeline venv.
- CLI/backend names (`mineru2.5`, `mineru-pipeline`, `vlm-vllm`, `vlm-llamacpp`,
  `pipeline`) are consistent with `src/mineru_rocm/cli.py` + `driver.py`.

**Cannot-confirm-now — MinerU 4.x.** No file in the repo mentions MinerU 4.x or
4.0 alpha at all (`git grep` for `mineru 4 / 4.x / 4.0 alpha` returns nothing).
So 4.x is simply *absent* from the boundary rather than explicitly excluded.
This must become an explicit "not validated" statement so results are not
extrapolated.

---

## C. Support-status conflicts

Reality (from commits `339a5e5` Phase 2, `REPRO.yaml:138-172`,
`model_card.windows-hip.json`, `README.md:172`): **Windows-HIP VLM
(vlm-llamacpp) is `community`, Overall 95.46, Phase 2 complete**; Windows-HIP
pipeline is `community`, 86.59, Phase 1 complete.

| Surface | linux-rocm pipeline | linux-rocm VLM | windows-hip pipeline | windows-hip VLM | Note |
|---|---|---|---|---|---|
| `README.md` | community / 86.48 ✓ | community / 95.56 ✓ | community / 86.59 ✓ | community / 95.46 ✓ | current |
| `REPRO.yaml` | 86.48 ✓ | 95.56 ✓ | 86.59 ✓ | 95.46 ✓ | current |
| `model_card.json` / `.pipeline.json` / `.pipeline.windows-hip.json` | ✓ | ✓ | ✓ | n/a | current |
| `model_card.windows-hip.json` | n/a | n/a | n/a | 95.46 ✓ but **field drift** | uses `community_badge` + singular `platform` |
| `docs/hardware-matrix.md:11` | ✓ | ✓ | ✓ | **`community-wanted` / "Serving runtime undecided" / —** | **STALE** |
| `docs/architecture.md:26` | ✓ | ✓ | ✓ | **"Not released / Phase 2 exploratory"** | **STALE** |
| `docs/known-gaps.md:14` | — | — | — | **"now verified"** vs `:33` "community, upgrades to verified on repro" | **internal contradiction** |
| `README.zh-CN.md:112,125,159` | ✓ | ✓ | **`community-wanted`** | **`community-wanted` / "暂无结果"** | **STALE (CN doc lags EN)** |

**Confirmed conflicts:** hardware-matrix, architecture, known-gaps, and the
Chinese README all still describe Windows-HIP VLM as not-done/wanted, contradicting
the committed Phase 2 evidence and the English README.

---

## D. Reproducibility gaps

**D1 — `reproducibility.lock.yaml` does not exist; the file is `REPRO.yaml`.**
Commit `6a64af5` renamed `reproducibility.lock.yaml` → `REPRO.yaml` (pure rename,
0 content change) but did **not** update consumers. Confirmed references to the
dead filename: `scripts/check_repo.py:43,420`; `README.md:13,138`;
`README.zh-CN.md:11,111,133`; `CHANGELOG.md:7,67,106,127`; `SUPPORT.md:5`;
`docs/reproducibility.md:3,92`; `docs/benchmark-methodology.md:7,52,88`;
`docs/HANDOFF-windows-hip.md:122`; `docs/HANDOFF-windows-vlm-llamacpp.md:730,753`;
`docs/upstream-pr/AMD.md.section.zh.md:35`; `docs/upstream-pr/issue-5288-comment.md:9`;
`docs/upstream/mineru-issue-5288.md:5,26,87`; `docs/upstream/mineru-issue-5288-review.md:16,80`;
`model_card.pipeline.json:22`.

**D2 — the CI consistency gate is currently broken (red).** `check_repo._load_lock`
reads `reproducibility.lock.yaml`, returns `None`, and `main()` then calls
`_current_vlm_overall(None)` → `AttributeError` (rc=1). Running
`python scripts/check_repo.py` crashes today. The pytest suite has the same
fault: `test_upstream_commits_pinned_in_lock`, `test_official_reference_verified`,
`test_modelcard_lock_agreement` (and the `clean_on_repo` integration) error on
`None.get()`. Every lock-driven check is therefore a silent no-op or a crash.

**D3 — unrecorded hashes / fields (honest gaps, but they collide with "byte-exact"
wording):** `REPRO.yaml` carries `pipeline_weights.table_sha256: not_recorded`
(`:33`), `gt_json_canary_sha256: not_recorded` (`:39`),
`canary_manifest_sha256: not_recorded` (`:41`),
`environment.inference.hip_visible_devices.pipeline: not_recorded` (`:91`), and
all `benchmark.canary_N.*` not_recorded (`:116-118`). Recorded (real) SHAs:
VLM `safetensors_sha256` + `config_sha256` (`:24-25`), GT-full
`gt_json_full_sha256` (`:38`), `eval_config_sha256` (`:40`), pipeline
`layout/formula/ocr_sha256` (`:30-32`).

**D4 — overclaim wording vs D3 evidence:**
- `README.md:139` — "byte-exact weight/GT SHA256 cross-checked".
- `docs/reproducibility.md:3,92` — "byte-exact weight/GT SHAs".
- `docs/reproducibility.md:87` — "byte-identical predictions" (pipeline; this
  one is a determinism claim, more defensible, but still needs scoping).
- `CHANGELOG.md:127,131,143` — "byte-exact"/"byte-identical".

The VLM weights + config + GT-full are SHA-pinned, but the table sub-model and
the canary GT are `not_recorded`, so the repo's level is
**environment-pinned + artifact-manifested (partial)**, not byte-exact.

**D5 — non-immutable official anchor:** `REPRO.yaml:175` and
`model_card.json:24` point the official anchor at
`github.com/opendatalab/MinerU/blob/master/README.md` (a moving branch). The
upstream commit at the time the 86.47/95.30 anchors were read was not pinned.
Cannot confirm a stable upstream commit now without re-fetching upstream.

**D6 — `not_recorded`-style placeholders must not co-exist with
"complete/byte-exact" claims** (D3 + D4 together). Resolution: define a
documented `reproducibility.level` and align wording to it.

**D7 — scorer/GT source clarity:** scorer commit is pinned
(`REPRO.yaml:37` `2b161d0…` → opendatalab/OmniDocBench). GT-full SHA is pinned.
No gap here — this part is sound.

---

## E. CI coverage gaps

What the existing CI (`.github/workflows/ci.yml`) *can* check today:
- `pytest -q`, `ruff check .`, `reuse lint`, `python -m build`, `pip check`,
  `python scripts/check_repo.py` (core job); `omnidocbench-rocm conformance .`
  + `validate_platform_artifacts.py` (platform-contract job).

What it *cannot* catch (confirmed by this audit):
1. **The broken lock filename** — `check_repo` crashes instead of catching it.
2. **No JSON-schema validation** for `REPRO.yaml` or the model cards.
3. **No Markdown link check** — the dead `reproducibility.lock.yaml` links
   across ~10 docs go undetected.
4. **No "documented CLI command exists" check** — `reproduce.md`/`reproduce.pipeline.md`
   cite `python -m mineru_rocm runner`, `python -m mineru_rocm serve-vlm`,
   `mineru-rocm predict pipeline`, `--img-dir`, `--out-dir`, **none of which
   exist** in `cli.py`/`driver.py` (real: `predict --backend {pipeline|vlm-vllm|
   vlm-llamacpp} --gt-json --images-dir --pred-dir`; plus `doctor`/`validate`/
   `manifest verify`/`canary materialize`/`score`). There is no `__main__.py`,
   no `serve-vlm` subcommand.
5. **No smoke test** for ordinary users (only the full benchmark exists).
6. **ruff is unpinned** — `pyproject.toml` `[tool.ruff.lint]` sets no `select`,
   so `ruff check .` is green under the classic default (`E4,E7,E9,F`) but
   reports 67 errors under ruff 0.16's expanded default. CI is version-fragile.
7. **No "latest tag vs recorded release" check** — version drift (Section A)
   passes silently.

---

## F. Cannot-complete-now items (blocked on environment/authorization)

- **GPU runtime verification** — this environment has no AMD GPU, so
  Level-0..3 smoke *execution* cannot be run here; only static / schema / CLI /
  `--check-only` verification is possible. Logged as a human-verification
  blocker in the completion report.
- **Upstream MinerU commit pin for the official anchor** (D5) — would require
  re-fetching upstream at the date the anchor was read; left as a documented
  limitation, not fabricated.
- **`table_sha256` / canary GT SHAs** — the canary subset is not materialized
  (deferred per `docs/known-gaps.md:22`); the table sub-model file is not
  locally available in this checkout. Kept `not_recorded` with reasons, not
  guessed.
- **Push / tag / PR** — out of scope without explicit authorization; all work
  is local commits on a branch.

---

## G. Summary of confirmed defects to fix

1. **(blocker)** `reproducibility.lock.yaml` → `REPRO.yaml` everywhere; fix
   `check_repo._load_lock` + the score-command lock scan so the gate stops
   crashing and the tests stop erroring.
2. **(blocker)** `reproduce.md` / `reproduce.pipeline.md` fabricated CLI +
   `/root` hardcodes → rewrite against the real CLI with placeholder paths.
3. `examples/serve_vlm_vllm.sh` + `src/.../vlm.py` `/root` hardcodes →
   env-var/HF-cache derived, portable.
4. Stale Windows-HIP VLM status in `hardware-matrix.md`, `architecture.md`,
   `README.zh-CN.md`, and the `known-gaps.md` self-contradiction.
5. Model-card field drift: unify `model_card.windows-hip.json` to the
   `badge`/`platforms`/`schema_version` shape used by the other cards.
6. Add explicit MinerU version boundary (3.4.4 validated; 4.x not validated).
7. Reduce "byte-exact" wording to a documented `reproducibility.level`
   (`environment-pinned` + `artifact-manifested`); keep honest `not_recorded`.
8. Update stale release provenance (`v0.1.0` → `v1.1.0`, latest existing tag).
9. Add: JSON schemas (`schemas/`), evidence-manifest generator, portable smoke
   test, reproduction attestation, consistency-CI checks (dead-filename, CLI
   existence, `/root`-in-doc-commands, schema, markdown links), pin ruff
   `select`, upstream-documentation-source doc.
