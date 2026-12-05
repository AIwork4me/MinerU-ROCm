# FIN01.2 Final Overnight Mission v1.8 — Morning Report (results first)

Generated 2026-12-05 morning (+0800), v1.8 overnight execution on the frozen
FIN012_PLATFORM_REVISION_2 platform. All qualifications remain NOT_GRANTED
(independent review NOT_ASSIGNED; this report is execution-side evidence).

## A. Official Quality (OmniDocBench v1.6 FULL)

| Metric | Official ref | Actual Windows Radeon | Verdict |
|---|---:|---:|---|
| Overall | 95.75 / 95.72 (verified historical refs) | not measured | **BLOCKED (authorization)** |
| Text Edit Distance | — | not measured | BLOCKED |
| Formula CDM | — | not measured | BLOCKED |
| Table TEDS | — | not measured | BLOCKED |
| Reading Order | — | not measured | BLOCKED |
| Pages evaluated | 1651 | 0 | BLOCKED |

Cause (real, fail-closed): `src/fin01/authorization.py::gate_use` re-run
twice tonight — DENIED both times (registry `DRAFT_READY`; dataset absent
from admission registry; effective record `EFFECTIVE_SCOPE_LIMITED`).
`FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION` stands. Dataset/evaluator/GT
identities frozen (d386947f / 2b161d0 / a45cd84b…); executor + resume
commands in `OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md`. SLM Layer-2 likewise
BLOCKED_ON_MODEL_ADMISSION (no independent passport; ranking
LFM3-1.7B > Qwen3.5-2B > MiniCPM5-2B, see `evidence/f01/`).

## B. Full vs Skip Best Practices (the night's core scientific result)

| Model | Full cold | Skip cold | Full warm | Skip warm | Break-even | Recommendation |
|---|---:|---:|---:|---:|---:|---|
| OCR Detection | 66.6–85.4 s | 15.5–30.5 s | ≈ full = skip | ≈ full = skip | no practical payback | **SKIP (OFFLINE default; ON_DEMAND for large)** |
| OCR Recognition | ~49 s | ~15 s | 2–5 ms | 2–5 ms | 108.6k | **SKIP (REVIEW_FLAGGED: cpu-ref 1.1–1.7e-5)** |
| Seal Detection | 62–117 s | 22–77 s | 2–8 ms | 2–8 ms | 7.4k–80.5k | **SKIP ON_DEMAND; sole exception 4000×2816 = FULL OFFLINE** |
| Table Classification | 23.5 s | 3.4 s | <2 ms | <2 ms | 201k | **SKIP (REVIEW_FLAGGED)** |
| Table UNet | 41.5 s | ~7 s | <2 ms | <2 ms | 135k | **SKIP ON_DEMAND** |
| Layout | — | — | — | — | — | NOT_ADMITTED_GPU (upstream) |
| FormulaNet | — | — | — | — | — | NOT_ADMITTED_GPU (upstream) |
| SLANet | — | — | — | — | — | NOT_ADMITTED_GPU (upstream) |

Shape-level detail: `FULL_VS_SKIP_SHAPE_SCORECARD.json` (17 cells;
same-shape comparable data, never cross-shape averages).

Key scientific findings:
1. **Skip wins 90/91 lifecycle scenarios** (one_off→version_churn grid);
   full's only win: seal@4000×2816@prod_high (be=7,440).
2. **Determinism taxonomy** (`DETERMINISM_ROOT_CAUSE_REPORT.md`): det models
   are execution-nondeterministic EVERY run under BOTH policies (7/7 distinct
   digests same-session; 1.0–3.9e-6 vs CPU, envelope 7.4e-4) — the old
   "1920×1088 nondeterminism" was det-graph-general; ocr_rec skip is
   cross-compile self-consistent (1 digest) while full varies per compile (3);
   full/skip digest sets are disjoint everywhere (different solutions, both
   within envelope).
3. **EP cache key is policy-blind** (T-X: skip env warm-loads the full cache,
   0 new compiles) → Full/Skip namespace isolation is mandatory.
4. ocr_rec per-node CPU fallback disclosed (length-1 pooling axis; outputs
   finite + deterministic).
5. Preregistration discipline event: launch-1 probe input-spec defect caught
   + purged (`INCIDENTS.md`).

End-to-end & cache (w04_crosstab_01, 7 pages, flash tier, single-doc scope):
P0 cold 2260.2 s / P1 skip cold 577.5 s / P2 restart-reuse 35.3 s (64x) /
PP production cache 40.3 s (re-measured tonight, 0 new compiles, 56x).
Total cache ~55 GiB (product 30.66 GiB/421 files; prewarm 16.3 GiB/68;
max single file 1.51 GB — old "262 MB" wording corrected).

Guides: `docs/performance/MINERU_WINDOWS_ROCM_TUNING_BEST_PRACTICES_EN.md`
(+ CN + machine-readable `MINERU_TUNING_BEST_PRACTICES.json`, 17 policies).

## C. Agent-first value

| Metric | Full-context | Evidence-first | Delta |
|---|---:|---:|---:|
| Correct task rate | 11.21% (A, n=107) | 11.21% (E, n=107) | 0 |
| Complete evidence rate | same measure | same measure | — |
| Actual input tokens (mean) | 1,444 | 1,786 | **+23.7% (no advantage)** |
| Total tokens | input-dominated | input-dominated | — |
| Tool calls (mean) | 0 | 8.63 | +8.63 |
| P95 latency | not separated (read-level) | not separated (read-level) | — |
| GPU-s/correct task | amortized parse cache | amortized parse cache | — |
| Cost/correct task | proportional to tokens | proportional to tokens | higher |

**GT-isolated Layer-1 verdict (144/320 tasks x A-E, 684 valid rows)**: the
deterministic extractor sets a conservative floor; under paired comparison
evidence-first shows **NO token advantage** on the covered short-doc subset
(consistent with the historical — leaky — refutation, now leak-free);
search-only arms (B/C) score 0% under this extractor. Commercial Agent-first
value claims must await the Layer-2 real-SLM experiment
(BLOCKED_ON_MODEL_ADMISSION). Tool-level vs real-SLM experiments explicitly
separated; the 36 read-error rows are preserved in the evidence.

Isolation repair (F08): the historical 320-task Layer-1 GT leak (expected
values in stop conditions and found-computation) is fixed — GT-stripped
loading, label-driven extraction, 6/6 negative controls PASS. Five arms
(A/B/C/D/E) re-executed on the isolated runner; E = structured evidence-first
+ adaptive routing with route attribution. Historical 320-task results stay
DIAGNOSTIC-GRADE. Real 2B SLM experiment BLOCKED_ON_MODEL_ADMISSION
(tool-level vs real-SLM experiments explicitly separated).

## D. Production RC

| Capability | Actual result | Verdict |
|---|---|---|
| RC version | 1.2.0-rc.2 (HYBRID_ENGINEERING_RC + Radeon EP Performance Manager) | packaged (bound at seal commit) |
| Four-tier runtime | 4/4 tier request+read lanes verified (flash/basic cache-hit done; standard/advanced enqueued, not awaited — degraded service, disclosed) | PARTIAL |
| Qualified tuning policy | 17-cell measured decision matrix (skip default; seal@4000x2816 the sole full cell) | frozen |
| Clean installation | standalone clean install NOT_RUN this window (scripts + runtime discovery ready) | NOT_RUN |
| Cache verification | all namespaces INTEGRITY_PASS (read-only digest verify) | PASS |
| Queue reliability | module-level 9-state machine + heartbeat + bounded queue (20 unit tests PASS); doclib wiring not included | PARTIAL |
| FIN-001 integration | immutable-commit pinning; full Demo re-run BLOCKED (auth chain) | PARTIAL |
| 1h stability | NOT_RUN (measuring a degraded service is meaningless; see degradation finding) | NOT_RUN |
| 8h / 24h stability | NOT_RUN (dedicated window required) | NOT_RUN |
| Independent assurance | F13 gate matrix generated; review NOT_ASSIGNED | REVIEW_PENDING |
| Final FIN01.2 verdict | **NOT GRANTED** (independent production qualification not performed) | NOT_GRANTED |

**New stability finding (MB-DEG candidate)**: after the 00:13 HIP
'unspecified launch failure' (MIGraphX compile_ops) killed the service, parse
throughput degraded from 0.17 page/s to 0.010 page/s (~17x, warm cache) and a
service restart does NOT recover it; a host-level reset was not performed
autonomously (owner decision). The 71-doc roster stands at 39/71.

## After the scorecards
G00–G17 gate matrix (`FIN012_FINAL_GATE_MATRIX.json`) · scientific findings ·
negative evidence · exact-head evidence index · GitHub commit links ·
remaining independent approvals · exact resume commands.

(Incomplete items carry their true status; no fabricated PASS in this report.)

---

## FA01 Corrections Addendum (2026-12-05, day window; historical body above kept verbatim)

Re-verified against frozen trusted sources (`evidence/fa01/FA01_EXACT_HEAD_RECONCILIATION.json`):

1. **"17 cells" attribution corrected**: `FULL_VS_SKIP_SHAPE_SCORECARD.json` has
   **13 rows**; 17 = `MINERU_TUNING_BEST_PRACTICES.json` policies = **13 measured
   shape cells + 4 model-level entries** (layout/mfr/slanet NOT_ADMITTED_GPU;
   VLM not applicable to MIGraphX benchmarking). The four "missing cells" are
   absent BY DESIGN, not missing measurements.
2. **90/91 lifecycle grid verified**: 91 rows, 90 skip / 1 full (seal_det@4000x2816,
   prod_high scenario only). Frequencies are explicit assumptions, not measured traffic.
3. **OCR det large-shape finite break-evens (point estimates, with uncertainty)**:
   ocr_det@4000x2816 ~ **12,511** invocations; ocr_det@2496x3456 ~ **31,238**
   (rests on a 1.7 ms steady-p50 delta — order-of-magnitude, not two-digit precision);
   seal_det@4000x2816 ~ **7,440**; seal_det@2496x3456 ~ **11,818**.
   seal@4000 being the sole full-wins cell must NOT be extrapolated to "other shapes
   never suit full".
4. **Table UNet measured**: Full 39.964 s / Skip 12.897 s (n=3), verified against raw rows.
5. **Pad-up contradiction fixed**: EN guide section 6 previously recommended pad-up
   /128 + an ocr_rec 18-bucket vocabulary (pre-F02.3 text), contradicting CN section 6's
   gate-failure verdict — EN sections 6/11 and CN section 11 now carry the unified
   F02.3 verdict (exact-shape inventory is the only qualified mitigation).
6. **RC.2 manifest**: the `<FILL_AT_SEAL>` placeholder is filled with the actual
   status (1h gate NOT_RUN and why); see `rc/RELEASE_CANDIDATE_MANIFEST_RC2.json`.
7. **G00-G17 current**: 18 gates; PASS = G00/G01/G02/G04; PARTIAL = G03;
   NOT_RUN = G05-G17.
8. **A12 multi-page capacity history (authoritative chain)**: A09 19.11 MiB input
   staging measurement -> A12 reclassified on the single-page-per-turn finding
   (`<|txt_contd_src|>`) -> VLM functional requalification: 2-image multipage
   PASSES under the official contract (N4 cross-page evidence PASS); >=4 dense
   pages is a REAL capacity boundary, not a generation defect.
9. All historical negative evidence retained (pad-up gate failures, determinism
   report, T-X cache key, rec CPU nodes, REVIEW_FLAGGED envelopes, 39/71 roster).
