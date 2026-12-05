# MinerU on Windows + ROCm (gfx1100 / RX 7900 XTX): MIGraphX Tuning Best Practices

FIN01.2 deliverable F03 (EN). Evidence-based: every number cites a run under
the frozen platform `FIN012_PLATFORM_REVISION_2` (RX 7900 XTX, driver
32.0.32029.2010 / Adrenalin 26.11.2, ROCm 10.2 user-mode wheels, AMDGPU EP
`Microsoft.WinML.AMD.GPU.EP.Framework.2` v2.2611.67.0, EP DLL 7.15.2611.126,
MinerU 4.2.3). Full/Skip A/B evidence: `missions/FIN012/evidence/f02/`.

> **Scope warning**: these measurements are for ONE GPU (RX 7900 XTX, RDNA3,
> gfx1100). Do NOT extrapolate to other Radeon GPUs without re-qualification
> (§15). Three of eight MinerU ONNX models (layout, FormulaNet, SLANet) do
> not yet run on this EP build at all (§2.4).

---

## 1. Why is the FIRST MIGraphX execution so slow?

Every **new (model, input-shape) pair** triggers a full MIGraphX compile
before the first inference returns. Measured on ocr_det (R04R-04/05):

| What | Time | Evidence |
|---|---:|---|
| Session create | 0.02–0.06 s | `ROOT04_COLD_PATH_CAUSAL_BREAKDOWN.json` |
| First inference @64×64 (full benchmarking) | 65.3 s | same |
| — of which compiler passes (`MIGraphX_TIME_PASSES`) | 23.1 s | 274,807-line capture |
| — of which benchmarking (causal A−E delta) | ~50.6 s | R04R-04 A/E arms |
| First inference @4000×2816 (production page) | ~100–300 s | F02 matrix (§6) |

Benchmarking = MIGraphX compiling *candidate solutions per operator* and
**timing each on-GPU to pick the fastest**. That is the dominant cold-path
cost, and it scales with shape size.

## 2. How this differs from MIOpen auto-tuning

- There is **no MIOpen on this EP path** (4-fold proof, R04R-01:
  `ROOT04_BACKEND_ATTRIBUTION.json`). `MIOPEN_FIND_MODE=FAST` is a no-op
  here (negative control B arm: identical timings, n=3).
- MIOpen caches kernel selections in its own solver DB; MIGraphX here
  persists compiled programs as **`.mxr` files** under the EP `cache_dir`
  provider option you pass via `SessionOptions.add_provider_for_devices`.
- Tuning therefore happens **per shape**, not per operator-config alone —
  a new page size is a new compile unless you bucket inputs (§6).

## 3. Full Benchmarking vs Skip-benchmarking — what actually differs

`MIGraphX` picks the *first* solution instead of the benchmarked-best when

```powershell
$env:MIGRAPHX_SKIP_BENCHMARKING = "1"   # set BEFORE EP registration
```

Measured consequences (ocr_det, 6-shape F03 set, n=3, R04R-04):

| Metric | Full | Skip | Delta |
|---|---:|---:|---|
| Cold compile sum (6 shapes) | 406.7 s | 87.4 s | **−78.5%** |
| Warm inference (t_run4) | no significant difference measured | | |
| Output parity | bit-identical digest sets on 5/6 shapes; 1920×1088 execution-nondeterministic under both | | |

Seal_det: −68.7% cold (368.4→115.1 s). At production page sizes (2784–4000 px)
skip-bench **still costs ~95–110 s per new shape** — skip reduces, never
eliminates, the unplanned-miss cost (`ROOT04_PRODUCTION_BUCKET_CONFIG.json`
reality-check).

**Full/Skip scorecard per model and shape: see
`missions/FIN012/evidence/f02/FULL_VS_SKIP_SHAPE_SCORECARD.json` (F02.10).**

## 4. Which model should use which strategy?

Model-level recommendation table (evidence refs inline; generated from the
measured decision matrix `TUNING_POLICY_DECISION.json`):

| Model | Shapes studied | Measured verdict | Cold full -> skip | Warm p50 (full/skip) | Break-even |
|---|---|---|---|---|---|
| ocr_det | 960x1344, 1920x1088 | SKIP_BENCHMARK_OFFLINE | 67.0 -> 15.5 s (-77%) / 68.1 -> 16.8 s (-75%) | ~0.004 / ~0.004 s | NO practical payback |
| ocr_det | 2496x3456, 4000x2816 | SKIP_BENCHMARK_ON_DEMAND | 79.5 -> 26.4 s (-67%) / 84.2 -> 30.4 s (-64%) | ~0.005 / ~0.005 s | NO practical payback |
| seal_det | 960x1344 .. 2496x3456 | SKIP_BENCHMARK_ON_DEMAND | 63 -> 22 (-65%) .. 102 -> 61 (-40%) | ~0.002-0.008 s | 11.8k-80.5k inv |
| seal_det | 4000x2816 | FULL_BENCHMARK_OFFLINE (only full-wins cell: be 7.4k) | 115.5 -> 74.0 s (-36%) | ~0.006 / ~0.006 s | 7,440 inv |
| ocr_rec | 48x{640,1280,2560} | SKIP (REVIEW_FLAGGED: cpu-ref 1.1-1.7e-5 vs 5.9e-6 battery envelope, cross-arm-consistent) | ~49 -> ~15 s (-70%) | 0.002-0.005 s | 108.6k inv |
| table_cls | 224x224 fixed | SKIP (REVIEW_FLAGGED as above) | 23.5 -> 3.4 s (-86%) | <0.002 s | 201k inv |
| table_unet | 512x512 | SKIP_BENCHMARK_ON_DEMAND | 41.5 -> ~7 s (est from cold-skip pattern) | <0.002 s | 135k inv |
| layout/mfr/slanet | - | NOT_ADMITTED_GPU (upstream) | - | - | - |
| VLM | n/a | MIGRAPHX_BENCHMARKING_NOT_APPLICABLE | - | - | - |

Lifecycle grid: skip wins 90/91 scenarios (one_off .. version_churn); full wins
only seal_det@4000x2816@prod_high. Determinism: det models execution-nondeterministic
per-run under BOTH policies (digest level; ~1e-6 vs CPU, envelope 7.4e-4);
ocr_rec skip is cross-compile self-consistent while full varies per compile.
Cache: EP key is policy-blind (T-X warm-loaded the full cache under skip env);
full/skip namespaces MUST stay disjoint. Scorecards:
`FULL_VS_SKIP_SHAPE_SCORECARD.json`, `FULL_VS_SKIP_MODEL_SCORECARD.json`,
decision matrix `TUNING_POLICY_DECISION.json` (policy_version f02-2026-12-04).

## 5. Why first-compile speed is the wrong sole metric

Warm-path latency, determinism, and cache footprint can differ. Decision
priority (frozen in the order): **content correctness > determinism >
user-visible wait > lifecycle cost > storage**. Break-even math (§7) decides
when paying a slower compile pays back at inference time.

## 6. Choosing finite shape buckets

- **Measured verdict (F02.3, 2026-12-05): pad-up bucketing FAILED the
  preregistered equivalence gates on this EP build** — ocr_det keeps box
  counts at /64 and /128 but matched box centers shift beyond the 4 px gate
  (zero-padding perturbs convolution boundary features); seal_det loses or
  adds boxes; ocr_rec width pad-up **corrupts CTC decoding** (e.g.
  `价税合计(大写) 5099.33 元…` -> `价社合计大)50993元车13%…`) — the expected
  benign trailing-blank behavior does not hold. The earlier **resize-snap**
  variant also failed the IoU≥0.90@90% gate (F03.4) — do not use either.
- Conclusion: on this platform **only an exact-shape inventory is a qualified
  mitigation** (the R04R-07 68-bucket exact prewarm remains valid);
  `ShapePlanner` routes exactly by default; pad-up requires an explicit
  evidence reference before it may be enabled.
- Gate details and data: `QUALIFIED_SHAPE_BUCKET_MATRIX.json` (per-seed det
  rows truncated by the console; gate booleans computed on the full data).
- A 4000 px side clamps at the pipeline cap (4000); buckets above it are not
  admitted.

## 7. Computing the tuning break-even

```
C_full  = full-benchmarking first compile (s)      C_skip = skip-bench first compile (s)
L_full  = steady p50 inference, full cache (s)     L_skip = steady p50 inference, skip cache (s)
Break-even invocations = (C_full − C_skip) / (L_skip − L_full)   [only when L_skip > L_full]
```
If full-bench has no stable warm advantage: report
`NO_POSITIVE_TIME_BREAK_EVEN` — do not fabricate a finite payback number.
Per-shape values: `TUNING_BREAK_EVEN_ANALYSIS.json` (scenario sensitivity
grid included; business frequencies are explicit assumptions, not measured
traffic).

## 8. Offline prewarm (the primary mitigation)

```powershell
cd <repo>
deploy\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache            # measured policy
deploy\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache -Resume    # skip done buckets
deploy\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache -ProgressOnly
```
The script reads `missions/FIN012/evidence/f02/TUNING_POLICY_DECISION.json`
(measured verdicts per (model, bucket)) — policy is never hardcoded. Each
bucket compiles in its own policy namespace; unadmitted buckets are skipped
and recorded. Evidence: measured 68-bucket prewarm (ocr 25 + seal 25 + rec
18), 17.5 GB cache, fresh-process 68/68 warm (R04R-07).

## 9. Verifying the cache is genuinely reused

```powershell
deploy\verify-performance-cache.ps1 -CacheDir D:\mineru\migx_cache
```
Three SEPARATE gates (never infer a hit from elapsed time alone):
`CACHE_INTEGRITY_PASS` (manifest sha256 match), `CACHE_REUSE_PASS`
(zero new `.mxr` files during an isolated-copy re-run),
`CACHE_LATENCY_PASS` (warm first inference ≤ 1.5 s — the T2 acceptance gate;
the <10 s figure seen in diagnostics is NOT acceptance).

## 10. Keeping the cache from growing without bound

- One `.mxr` per (model, shape, policy-namespace): at production page sizes
  single files reach **1.51 GB** (measured max; the old "262 MB" line
  described only the small A/B study caches — corrected in F00).
- Product cache measured 30.66 GiB / 421 files; prewarm inventory 16.3 GiB /
  68 files (`CACHE_FOOTPRINT_REPORT.json`).
- Use per-model quotas + LRU eviction + stale/quarantine isolation
  (`mineru_rocm.radeon_ep_perf.CacheManager.enforce_budget/quarantine`).
- Full-bench and skip-bench caches MUST live in disjoint directories: the EP
  cache key is not known to encode the tuning policy (F02 T-X diagnostic).

## 11. A brand-new shape shows up at 3 a.m.

Options (in order): (1) exact-shape hit in the prewarmed inventory — nothing
happens (pad-up buckets are NOT a qualified option on this platform, §6);
(2) unplanned miss — compile with `MIGRAPHX_SKIP_BENCHMARKING=1`
(~95–110 s at large shapes, disclosed to the caller; queue state COMPILING),
then optionally re-qualify into the full-bench namespace offline; (3) shapes
outside the pipeline contract (>4000 px side) are rejected, never resized
silently.

## 12. Rebuilding the cache safely after driver/EP/model updates

Cache identity = {gpu arch, driver, EP package, EP DLL version, model
  sha256, shape bucket, precision, compiler options, tuning policy}
(`ROOT04_PRODUCTION_BUCKET_CONFIG.json` binding). Any component change →
new namespace version (`v2`), old namespace kept until the new one passes
verification, then quarantined — never deleted in place. One-command
rebuild: prewarm with `-Resume` into the new versioned root.

## 13. Handling non-determinism

- Within-cell bitwise determinism: check `unique_digests == 1` per cell
  (F02 rows record digests at runs 1,2,3,5,10,25,50,100).
- 1920×1088 showed execution-level nondeterminism on det models under BOTH
  policies (warm included) — classify before shipping any bit-exactness
  claim: compile-solution selection vs execution nondeterminism vs float
  rounding vs semantic delta (order F02.7 taxonomy).
- If a financial field changes → that policy/bucket cannot enter production
  regardless of speed.

## 14. Diagnosing minute-scale stalls

1. New-shape compile? → watch `.mxr` file count in the cache dir (file-level
   compile evidence; never time-only inference).
2. `MIGraphX_TIME_PASSES=1 / TRACE_COMPILE=1` instrumented run for pass-level
   attribution (R04R-05 pattern).
3. Cold-vs-warm A/B with the causal probe (`deploy\profile-cold-start.ps1`
   / `profile-warm-start.ps1`) — isolated cache dirs, never your production
   cache.
4. Remember driver shader cache and FS cache warm-up: interleave arms,
   don't average across reboots.

## 15. Re-qualifying on another Radeon GPU

Repeat, per GPU: EP 8-point verification, component admission battery
(parity vs CPU per model), the F02 four-arm matrix on YOUR shape
distribution, bucket parity gates, then prewarm. Identities that invalidate
cross-portability: gfx arch, driver, EP package/DLL, MIGraphX build.

## 16. Known limitations (honest)

- Single GPU studied; no cross-Radeon claims.
- Shape distribution evidence is synthetic-corpus biased (563/570 and
  377/377 pages at 4000×2816) — real-corpus re-qualification standing.
- 3/8 ONNX models not GPU-admitted (upstream EP defects; ROOT-01/02/03).
- Host-reboot cache-persistence cell NOT_RUN this window (service-restart
  persistence proven: 64.0× single-doc, P2 arm).
- Full-bench offline prewarm tier (P4) not re-executed this window.

Machine-readable policy: `missions/FIN012/evidence/f02/MINERU_TUNING_BEST_PRACTICES.json`.
中文版: `MINERU_WINDOWS_ROCM_TUNING_BEST_PRACTICES_CN.md`.

## 15. FA03 final verdict (2026-12-05; machine-readable: `missions/FIN012/evidence/fa03/FA03_FINAL_TUNING_POLICY.json`)

**Default**: skip-benchmarking is the platform default performance candidate;
full-benchmarking only in quality-verified configurations with real lifecycle
benefit.

**Large-shape finite break-evens (point estimates + uncertainty + frequency
conditions)**:

| Cell | break-even (invocations) | basis |
|---|---|---|
| seal_det@4000x2816 | ~7,440 | dC=41.7s / dp50=5.6ms |
| seal_det@2496x3456 | ~11,818 | dC=41.4s / dp50=3.5ms |
| ocr_det@4000x2816 | ~12,511 | dC=53.8s / dp50=4.3ms |
| ocr_det@2496x3456 | ~31,238 | dC=53.1s / dp50=1.7ms |

Uncertainty: 3-sample compile means and single-batch steady p50s; the two
ocr_det cells rest on 1.7-4.3 ms deltas - order-of-magnitude reliability
only. Always state the deployment's actual invocation frequency over the
cache lifetime alongside (91-row sensitivity grid = explicit assumptions).
**seal@4000x2816 is the sole full-wins cell (prod_high only) and must NOT be
extrapolated to "other shapes never suit full".**

**REVIEW_FLAGGED semantic quality (FA03 measured)**:
- The 3 ocr_rec cells + table_cls@224 exceeded numeric envelopes.
- **Real semantic quality**: ocr_rec 40/40 real text lines (crosstab+invoice
  pages 1-2, width buckets 640/1280) - exact decoded-string equality CPU vs
  AMDGPU-EP(skip); table_cls real table band argmax equality (~6e-7 diff).
  Evidence: `evidence/fa03/FA03_REVIEW_FLAGGED_SEMANTIC_CHECK.json`,
  `FA03_TABLE_CLS_SEMANTIC_CHECK.json`.
- **Independent acceptance PENDING** (not self-signable). Until acceptance the
  production route is strictly CPU (FA02 gate; hook logs the rejection
  reason): ocr_rec + table_cls -> CPU; ocr_det / seal_det / table_unet ->
  AMDGPU EP.

**GPU attribution disclosure (no full-GPU claim for rec)**:
ocr_det/seal_det/table_unet = EP GPU; ocr_rec = CPU (history: the EP route
had a disclosed per-node CPU fallback - length-1 pooling axis; full-node GPU
attribution was never established); table_cls = CPU; layout/mfr/slanet = CPU
(upstream EP admission failed); VLM = native HIP llama.cpp lane.

**Deployment commands (post-FA02)**:
```
python scripts/fin001/install_fin012_hook.py     # installs hook + policy artifact (sha pin)
# service env:
FIN012_AMDGPU_ROUTE=1
FIN012_MIGX_CACHE_DIR=<repo>/MinerU-ROCm/migx_cache
MINERU_HOME=<runtime home>
# FIN012_POLICY_ARTIFACT optional, default <MINERU_HOME>/policy/TUNING_POLICY_DECISION.json
MINERU_MODEL_SMALL_BACKEND=onnx  MINERU_MODEL_SOURCE=auto
```
Cache namespaces: disjoint per (model, policy, version) (T-X: the EP cache
key does not encode the tuning policy); policy artifact sha256 anchored to
RC_SEAL_v2 locks (b1c60470df44b65f...).

## 17. Parse concurrency: single worker is the only qualified production setting (AS00/AS01)

Measured in FA04-D (same boot, same policy, same 71-doc roster):

| Setting | Steady-state throughput |
|---|---|
| `parse_workers: 1` | 0.40-0.49 parse/s |
| `parse_workers: 2` (concurrent submission) | 0.03-0.05 parse/s |

A ~**10x** concurrency collapse; this fully explains the v1.8 MB-DEG 17x
degradation (concurrent F06/F09L1 load stacking at the time). Mechanism: two
parse processes contend for the same MIGraphX/EP compile cache and GPU memory
bandwidth, cold-compiling each other out (evict-recompile cycles).

**Production rules**:
1. Keep `parse_workers: 1` in the service config (fixed from this window on).
2. Clients must not fan out concurrent fresh parses either - queue backpressure
   is correct behavior; concurrent submission only amplifies compile thrash.
3. Any throughput comparison must state worker count and submission mode
   (the historical 1082-request load evidence is request-level smoke, not
   completion throughput - reclassified under AS01).
