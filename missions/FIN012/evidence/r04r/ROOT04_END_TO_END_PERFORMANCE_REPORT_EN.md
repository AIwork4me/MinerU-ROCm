# ROOT-04R End-to-End Performance Research Report (English)

FIN01.2 Owner Authorization & Performance Amendment v1.6.
Task: ROOT-04R — MIOpen/MIGraphX cold-path causal attribution & production optimization.
Platform: PLATFORM_REVISION_2 (RX 7900 XTX / gfx1100, driver 32.0.32029.2010, WinML AMD GPU
EP Framework 2 v2.2611.67.0, EP DLLs 7.15.2611.126). Date: 2026-12-04 (initial; finalized
after data landing). Markers: [SETTLED] evidence closed; [PENDING] filled from experiment
JSONs. All numbers come from real physical runs; none are estimates posing as measurements.

## 1. Executive summary

1. **MIOpen is NOT the cause of the AMDGPU EP cold start on this platform** [SETTLED].
   No MIOpen DLL exists in the EP package; the runtime module census (51 new modules at
   session create; migraphx_rocmlir.dll additionally at compile time) contains zero MIOpen;
   zero MIOpen cache/lock artifacts are created by EP runs; the compile-trace kernel census
   is 100% `mlir_convolution*` / `channelwise_conv*` symbols (ocr_det@64x64: 744+279+155),
   with no MIOpen-generated kernels. Negative control: `MIOPEN_FIND_MODE=FAST` measured a
   no-op (64.111 s vs 63.737 s baseline). The 2026-12-01 miopen-lockfiles in TEMP are
   attributed to the torch-ROCm wheel stack (doclib small_backend auto-flip incident
   window), never touched by the EP path. The historical gfx1151 FindDb corruption/lock
   pathologies belong to an MIOpen-direct stack and do not transfer.
2. **Actual cold-path composition** [SETTLED/semi-quantitative]: MIGraphX graph
   compilation (rocMLIR codegen + hipRTC/COMGR code-object build) + **MIGraphX's own
   solution benchmarking (dominant)**. Pilot (64x64, isolated cold cache): 63.737 s
   default → 13.134 s with `MIGRAPHX_SKIP_BENCHMARKING=1` (−79.4%); i.e. benchmarking
   ≈ 50.6 s, compilation proper ≈ 13.1 s. Full 6-shape matrix means in §4 (SETTLED: A 406.7 s / E 87.4 s / F warm 2.86 s).
3. **Persistent MXR cache cross-process reuse fully works on the current platform**
   [SETTLED]: F03 replicated on PLATFORM_REVISION_2 — ocr_det 6 shapes cold 485.89 s
   (F03: 488.747 s) → warm restart in a fresh process 2.948 s (F03: 2.764 s).
4. **Why new documents still compile** [SETTLED]: production det preprocessing uses
   /32 round-to-nearest dynamic shapes (the /128 resize-snap failed the F03.4 IoU gate
   and is OFF by default); ocr_rec width is a raw integer in [320, 2560] that upstream
   already zero-pads. Every new (h,w)/width = one new compile (~65–88 s). The production
   cache holds 421 .mxr files (32.9 GB; growth 54→119→248/day).
5. **Production remedy** [partially validated]: prewarm+verify really executed (§7); P-arms proved the 64x restart-reuse win (§9); bucket parity gates still pending. Content: offline prewarm (finite bucket inventory)
   + persistent cache + two-tier policy (skip-bench only for unplanned misses) +
   session-pool-as-cache-prewarm (session creation is 0.02 s — not the bottleneck).
   Buckets: det/seal pad-up /128 (geometry-exact; parity gates pending); rec width /128
   buckets = 18 (CTC trailing padding expected benign).

## 2. Authorization & gate disposition (Task 0) [SETTLED]

Owner authorization recorded verbatim in OWNER_AUTHORIZATION_V16.json (source, scope,
date, platform binding, task roster). Real loader recheck (`gate_use` live call): the
OmniDocBench-v1.6 data-use gate remains **DENIED fail-closed** on three independent-review
axes; owner consent is none of them (the loader's own semantics reject self-review). The
A04 review package stays ready; no formal-dataset page was read this round; all
qualification verdicts remain NOT_GRANTED / REVIEW_PENDING.

## 3. Causal attribution chain (R04R-01/02/03) [SETTLED]

See CN report §3 table (identical content): backend attribution, cache layers L1–L7
(L1–L4 MIOpen layers ABSENT on this stack; L5 shipped read-only problem_cache.json incl.
gfx1100@48CU; L6 production MXR cache; L7 in-memory only), and the official-docs
mechanism map cross-checked against binary strings and runtime behavior
(ROOT04_TUNING_MECHANISM_MAP.md; r04r02_official_doc_extract.md).

## 4. A/B matrix (R04R-04) [SETTLED → ROOT04_MIOPEN_MIGRAPHX_AB_RESULTS.json]

| Arm (6 shapes, n=3 mean) | ocr_det | seal_det |
|---|---|---|
| A default cold | 406.656 s [404.7-409.7] | 368.377 s [366.4-370.5] |
| E skip-bench cold | **87.417 s** (−78.5%) | **115.073 s** (−68.7%) |
| benchmarking delta (A−E) | 319.239 s (53.2 s/shape) | 253.304 s (42.2 s/shape) |
| F populate / warm restart | 485.890 s / **2.859 s** (170.0x) | 432.984 s / **3.425 s** (126.4x) |
| G populate / warm (skip-bench) | 88.465 s / 2.763 s | 121.306 s / 3.238 s |
| steady state (run4) | 2 ms | 2 ms |
| session create | 0.018 s | 0.031 s |

B negative control (MIOPEN_FIND_MODE=FAST, 64x64, n=3): 64.193 s vs baseline 63.737/64.111 — **no-op confirmed**. C/D: not applicable (no MIOpen on the EP path, covered empirically by B).

**Determinism findings**: A-arm fresh compiles produce 3 distinct output digests per shape (benchmark timing noise selects different solutions); E/G self-consistent (skip-bench MORE deterministic); 64x64 bitwise identical across all arms; 1920x1088 execution-level nondeterministic including warm restarts (F03-known observation extended); out_sum agrees to ~1e-3 relative across arms. **Cold variance disclosure**: F_populate 485.9 s vs A mean 406.7 s (~19% machine-level variance, driver shader-cache warm effects; both reported, no cherry-pick).

Protocol: one process per arm; isolated caches; frozen identity; models ocr_det +
seal_det; F03 6-shape set (full stats in ROOT04_MIOPEN_MIGRAPHX_AB_RESULTS.json).

## 5. Timing attribution (R04R-05) [SETTLED → ROOT04_COLD_PATH_CAUSAL_BREAKDOWN.json]

Instrumented run (64x64 cold, isolated cache, TIME_PASSES/TRACE_COMPILE/TRACE_HIPRTC):
first inference 65.251 s; session create 0.021 s. Timed compiler passes total **23.1 s**
(13,001 invocations): optimize_module 9.93 s (n=184, wraps MLIR codegen),
simplify_algebra 8.73 s, simplify_reshapes 1.43 s. Benchmarking causal estimate
**50.6 s/shape** (A−E, n=3 ×2 models). hipRTC/MLIR sub-split NOT_ESTABLISHED (nested in
optimize_module); GEMM tuning N/A (env absent from build). Non-additivity disclosed:
65.25 s wall is the only strict bound. **VERDICT: MIGRAPHX_PRIMARY_CAUSE** (cache-miss
trigger via dynamic shape vocabulary; MIOpen contribution zero — runtime+binary+trace
evidence).

## 6. Shape distribution & buckets (R04R-06) [SETTLED]

Synthetic legal dev corpus (120 PDFs / 570 pages): only 3 unique det shapes (563/570 =
4000×2816). Standard paper/slide theoretical vocabulary: 22 shapes at production /32
semantics (200 dpi render). ocr_rec: fixed h=48, raw-integer width in [320,2560],
upstream already zero-pads → 18 pad-up /128 buckets. Policy: pad-up (NOT resize — the
resize-snap failed F03.4); det bucketing requires the preregistered parity gates before
enable. Config: ROOT04_PRODUCTION_BUCKET_CONFIG.json (PROPOSED_V1_PENDING_PARITY).

## 7. Offline prewarm & scripts (R04R-07) [SETTLED — real execution record]

Four real implementations in deploy/ + engine scripts/r04r/r04r07_prewarm.py; identity
binds an 11-field tuple. **Executed 2026-12-04** on an isolated cache (skip-bench tier):
68 buckets fully compiled (ocr_det 25 + seal_det 25 + rec 18 width buckets; 43 new .mxr,
ROOT04_CACHE_MANIFEST.json with per-file sha256). Large-shape compile cost measured at
95–110 s each (2784–4000px, skip-bench — scales with shape size; 13.1 s at 64x64).
**Verification PASSED**: fresh process, 68/68 warm (ocr_det 0.48–0.63 s; seal_det
0.65–4.4 s — dominated by large-mxr file IO, single seal mxr up to 262 MB); manifest
43/43 intact (0 missing, 0 digest mismatch). Verify gate <10 s is a principled hit/miss
separation (warm loads ≤4.4 s vs real compiles ≥78 s). Production adoption path: rc.2
integration + full-benchmark-tier offline prewarm — follow-up batch.

## 8. Session pool & production queue (R04R-08) [SETTLED design]

9-state model mapped onto the real mineru server; COMPILING detection via hook
compile-event sidechannel (first-run > 3 s); bounded compile queue, shape grouping,
timeout quarantine; session pooling = cache prewarm (session create 0.02 s measured
across all arms). Enqueue-as-completion prohibited. Design-not-deployed honestly
disclosed (ROOT04_SESSION_POOL_QUEUE_DESIGN.md).

## 9. Production P0–P5 (R04R-09) [first tranche SETTLED]

Same document w04_crosstab_01 (7 pages); independent process and known cache state per arm:

| Arm | End-to-end | New compiles | State |
|---|---|---|---|
| P0 cold (default) | 2260.2 s | 36 | isolated empty cache |
| P1 cold (skip-bench) | **577.5 s (−74.4%)** | 36 | isolated empty cache + MIGRAPHX_SKIP_BENCHMARKING=1 |
| P2 restart-reuse | **35.3 s (64.0x)** | 0 | P0's cache reused after service restart |
| PP production | **35.3 s** | 0 | production 421-file cache |

P0→P1: same 36 compiles, 1682.7 s saved ≈ 46.7 s/compile (matches the §4 causal estimate).
P0→P2: persistent cache across service restart is the DOMINANT product win (64x, zero
repeated compiles); warm 35.3 s / 7 pages ≈ 5.0 s/page. PP: the production cache already
serves this document warm. Scope: all arms tier=flash (in-process pipeline through the
same FIN012 hook/models/cache_dir); the historical 1659.5 s was tier=basic (managed
engine — its health-probe handshake fails in isolated homes; engine itself healthy);
tier difference is part of the P0-vs-historical delta. NOT RUN (scheduled): P3 (buckets,
pending parity gates); P4/P5 (offline full prewarm + combined candidate) pending §7
prewarm completion and rc.2 integration; the 71-doc roster and W04 320-task NOT_RUN
re-verification are the follow-up batch (single-doc re-verification already locks the
causal structure).

## 10. Acceptance pre-registration (R04R-10) [SETTLED]

Targets T1–T6 and anti-inflation rules frozen before P0–P5 execution
(ROOT04_PERFORMANCE_PREREGISTRATION.json).

## 11. v1.5 product goals status (R04R-11) [SETTLED-honest]

- OmniDocBench v1.6 full (1651/1651 pages): BLOCKED on the data-use authorization gate
  (fail-closed kept; reviewer NOT_ASSIGNED; A04 package ready).
- Layer-2 real 2B SLM A/B/C/D/E: owner GPU consent now on record, but no candidate 2B
  model holds a Capability Passport/admission record → BLOCKED_ON_MODEL_ADMISSION
  (M06.6 requires model admission independent of owner consent). Not executed, not
  simulated.
- MinerU RC: 1.1.0-rc.1 delivered; clean-install validation still PENDING; this round's
  performance artifacts (bucket config, prewarm scripts, manifest) are rc.2 candidate
  inputs [PENDING rc update status].

## 12. Final scientific questions

1. Does the EP actually call MIOpen for the affected convolutions? — **No** (five
   independent evidence classes).
2. How much cold-path latency comes from MIOpen Find/tuning/kernel compilation? —
   **Zero (not applicable)**.
3. How much from MIGraphX compilation + its benchmarking? — benchmarking ≈ 50.6 s +
   compilation ≈ 13.1 s per 64x64 shape (6-shape means: benchmarking 53.2 s/shape ocr, 42.2 s/shape seal).
4. Why does a new document trigger compilation despite the persistent cache? — the
   dynamic shape vocabulary keeps producing new .mxr keys; reuse itself works.
5. Can offline tuning, finite buckets and persistent caches eliminate repeated online
   compilation? — YES for seen/in-bucket shapes (P2 = 35.3 s, zero compiles, across
   service restart); out-of-bucket shapes still pay one compile (P1: skip-bench cuts
   document-level cold latency by 74.4%; note large shapes still cost ~95-110 s each even
   skipped — see §7 correction).
6. Actual end-to-end MinerU speedup? — **64.0x** for this document (2260.2→35.3 s,
   persistent cache across restart); **3.9x** for unplanned misses (2260.2→577.5 s,
   skip-bench). Document-level numbers, not single-model component numbers.
7. Reusable Windows Radeon developer asset? — the mechanism map, prewarm/verify/profile
   scripts, cache-identity contract and manifest are transferable artifacts;
   cross-device publication requires per-target requalification (prohibition retained).

## 13. Evidence index

Identical to the CN report §13 (missions/FIN012/evidence/r04r/ tree, scripts/r04r/,
deploy/*.ps1, IJB scripts/fin001/r04r09_p_arms.py and evidence/FIN001/FIN012_FULL/
R04R09_P_ARMS/).
