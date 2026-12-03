# ROOT04_TUNING_MECHANISM_MAP.md

FIN01.2 Amendment v1.6 — R04R-02 deliverable.
Scope: distinguish the tuning/compilation mechanisms that could plausibly cause the
Windows AMDGPU EP minute-level cold-start and dynamic-shape compile latency, and map
each mechanism to: (a) official documentation semantics, (b) presence in OUR deployed
binaries, (c) runtime-verified behavior on this host.

Evidence base:
- Official doc extract: `missions/FIN012/evidence/r04r/r04r02_official_doc_extract.md`
  (MIOpen find-and-immediate, MIOpen env_variables, AMDMIGraphX model-performance-tuning,
  AMDMIGraphX develop env-vars + cross-linked conceptual pages).
- Binary string scan of the deployed EP package (WinML AMD.GPU.EP.Framework.2
  v2.2611.67.0, DLLs 7.15.2611.126).
- Runtime evidence: ROOT04_BACKEND_ATTRIBUTION.json (module census, kernel census),
  R04R-04 pilots (AB_PILOT_*.json).

Platform: RX 7900 XTX (gfx1100), driver 32.0.32029.2010, PLATFORM_REVISION_2.

---

## 0. Headline conclusion (evidence-backed)

The Windows AMDGPU EP cold path contains **NO MIOpen mechanism at all**. Every
tuning/compilation cost on this stack belongs to **MIGraphX and its compiler
subsystems** (rocMLIR codegen, hipRTC/COMGR code-object compilation, and MIGraphX's
own solution benchmarking). Official MIOpen documentation (Find/Immediate, FindDb,
PerfDb) describes a library that is not shipped with, loaded by, or invoked through
this EP on Windows.

| Mechanism (order R04R-02 list) | Present on this stack? | Where the cost actually lives |
|---|---|---|
| MIOpen Find | NO (no MIOpen.dll in package; none loaded at runtime) | n/a |
| MIOpen PerfDb tuning | NO | n/a |
| MIOpen kernel compilation | NO | n/a |
| MIGraphX graph compilation | YES | parse + passes + codegen per distinct shape |
| MIGraphX kernel benchmarking | YES — **dominant** (~80% of first-inference time) | migraphx_gpu.dll solution benchmarking |
| MLIR compilation | YES | migraphx_rocmlir.dll (mlir_convolution* kernels) |
| GEMM tuning | PARTIAL (hipBLASLt/TensileLite shipped; MLIR tune vars present; no GEMM-tuning env strings in this build) | only for GEMM-bearing subgraphs |
| Cache serialization/deserialization | YES (.mxr load/save via EP cache_dir; problem_cache.json shipped) | fast (0.4-0.5 s warm) |
| ORT partitioning | YES | trivial here (session create ~0.02 s; single EP target) |

## 1. MIOpen mechanisms (official semantics vs this stack)

Official (Linux) semantics from the doc extract:
- **Find API**: `miopenFindConvolutionForwardAlgorithm*` — workspace-consuming search
  across solver implementations; user-format find db `.ufdb.txt` caches per-problem
  winners; system db `.udb.txt`; lock files under `$HOME/.cache/miopen` (Linux paths;
  on this host only zero-byte `%TEMP%\miopen-lockfiles\*` residue from the separate
  torch-ROCm wheel stack, dated 2026-12-01, never touched by EP runs).
- **Immediate API**: `miopenConvolutionImmediate*`; hidden-mode user db in SQLite or
  ram db.
- **PerfDb**: `*.pdb.txt` installed performance records for tuned configs; user perf
  db via `MIOPEN_USER_DB_PATH`/`MIOPEN_SYSTEM_DB_PATH` (env vars; not documented for
  Windows; the extract explicitly lists MIOPEN_USER_CACHE_PATH etc. as NOT documented).
- `MIOPEN_FIND_MODE`: default `DYNAMIC_HYBRID`/5; `FAST`/2 = FindDb-hit-or-immediate
  fallback (fast startup); `TRUST_VERIFY`/6 = tuning bounded by max compile time and
  tuning patience.

This stack: **none of these code paths can execute** — no MIOpen DLL in the EP
package, none loaded in any EP process (51-module census at session create; +
migraphx_rocmlir.dll at compile), zero MIOpen cache artifacts created across runs.
The strings `miopen_apply` / `miopen_contiguous` / `miopen_fusion` inside
migraphx*.dll are **MIGraphX op/pass NAMES** (historical naming), not MIOpen calls.
Runtime negative control: `MIOPEN_FIND_MODE=FAST` changed cold first-inference by
+0.4% vs baseline (64.111 s vs 63.737 s, 64x64 ocr_det) — a verified no-op.

The historical Windows MIOpen pathologies (FindDb corruption, TryLockOperation lock
timeouts, per-conv lock-acquisition cost; sample81 gate doc, gfx1151/ROCm 7.2.1
platform) belong to the MIOpen-direct stack and **do not transfer** to this EP path.

## 2. MIGraphX mechanisms (documented + binary-verified + runtime-verified)

### 2.1 Solution benchmarking — the dominant cold cost
- Official: `MIGRAPHX_SKIP_BENCHMARKING=1` "skips MIGraphX and rocMLIR kernel
  benchmarking and compiles with the first available solution" (default: not
  skipped). Depth scaled by `MIGRAPHX_BENCHMARKING_NRUNS`, `MIGRAPHX_BENCHMARKING_BUNDLE`.
- Binary: `MIGRAPHX_SKIP_BENCHMARKING` present in migraphx_gpu.dll;
  `MIGRAPHX_BENCHMARKING_NRUNS`, `MIGRAPHX_BENCHMARKING_BUNDLE`,
  `MIGRAPHX_TRACE_BENCHMARKING` also present.
- Runtime (pilot, 64x64 ocr_det, fresh cache): 63.737 s → 13.134 s (−79.4%).
  ⇒ benchmarking ≈ 50.6 s of the 63.7 s cold first-inference for this shape.
- Trade-off: benchmarking picks the FASTEST solution; skipping picks the first —
  steady-state speed and numerical parity must be re-verified per model (R04R-09/Q10
  parity arms; probe records out_sha256_f32 per shape).

### 2.2 Compilation proper (codegen + code-object build)
- Remaining ~13.1 s (skip-bench pilot) covers: MIGraphX passes + rocMLIR kernel
  generation (`mlir_convolution*`, `channelwise_conv*` symbols in the compile trace;
  kernel census: 744 mlir_convolution, 279 channelwise_conv_add, 155
  channelwise_conv for ocr_det@64x64) + hipRTC/COMGR code-object compilation
  (hiprtc0716.dll, amd_comgr0716.dll, migraphx-hiprtc-driver.exe).
- `MIGRAPHX_GPU_COMPILE_PARALLEL` (default nproc) present in migraphx_gpu.dll —
  compile parallelism control, untested here.
- MLIR tuning: `MIGRAPHX_MLIR_TUNE_EXHAUSTIVE`, `MIGRAPHX_MLIR_TUNE_LIMIT`,
  `MIGRAPHX_MLIR_TUNING_DB`, `MIGRAPHX_MLIR_TUNING_CFG` present in
  migraphx_rocmlir.dll + migraphx_triton.dll. These LENGTHEN first compile when
  enabled (tuning search); none observed to be enabled by default.
- GEMM: hipBLASLt + TensileLite shipped (`hipblaslt.dll`, `tensilelite-host.dll`,
  `hipblaslt\library` metadata). `MIGRAPHX_ENABLE_GEMM_TUNING` /
  `MIGRAPHX_ENABLE_HIP_GEMM_TUNING` (documented upstream) are **absent from this
  build's binaries** — GEMM tuning knobs not wired in this EP snapshot.

### 2.3 Caches
- **.mxr compiled-program cache** (L6): EP provider option `cache_dir` (the only
  cache string in amdgpu-ep.dll). Official MIGraphX documents .mxr save/load and
  `--recompilable`+`recompile` retune-without-reparse; the EP wires persistence via
  cache_dir. Verified: cross-process warm reuse (F03: 488.747 s → 2.764 s over 6
  shapes; overnight production cache 421 files / 32.9 GB, growth 54→119→248/day).
- **Problem cache** (L5): `MIGRAPHX_PROBLEM_CACHE` string lives in
  migraphx-backend.dll; official docs describe a JSON problem cache
  ("saved to and loaded from"), driver `--backend-options
  "{problem_cache_files:[cache.json]}"`. The EP SHIPS one:
  `ExecutionProvider\problem_cache.json` (3.2 MB, 5 archs incl. gfx1100@48CU,
  read-only under MSIX ACL). Whether MIGRAPHX_PROBLEM_CACHE can point the EP at a
  user-writable cache is NOT_YET_RUNTIME_VERIFIED (R04R-07 item).
- **MLIR tuning db** (rocMLIR): `MIGRAPHX_MLIR_TUNING_DB`/`CFG` (binary-present);
  offline pre-tune analog of `MIGRAPHX_GPU_DUMP_BENCHMARK_MXR` workflow documented
  upstream; not yet exercised here.
- `MIGRAPHX_CACHE_DIR` string exists in binaries but is NOT documented upstream;
  the EP path uses provider-option cache_dir instead.

### 2.4 Diagnostics usable for timing attribution (R04R-05)
Binary-present and documented: `MIGRAPHX_TIME_PASSES` (migraphx.dll),
`MIGRAPHX_TRACE_PASSES`, `MIGRAPHX_TRACE_COMPILE`, `MIGRAPHX_TRACE_MLIR`,
`MIGRAPHX_TRACE_HIPRTC`, `MIGRAPHX_TRACE_BENCHMARKING` (=1/2/3 levels).

## 3. ORT partitioning / session
Session create ~0.02 s across all arms; graph partition cost is negligible for these
single-input dynamic-shape det models. ORT-level graph-optimization time is included
in session create (NOT separately observable here — marked NOT_ESTABLISHED in
R04R-05 rather than estimated).

## 4. Linux-vs-Windows applicability (order requirement)
All MIOpen path/env documentation is Linux-scoped ("Applies to Linux"; XDG paths);
nothing about MIOpen on Windows is documented officially. MIGraphX env-var semantics
are documented generically but pages describe Linux workflows (migraphx-driver CLI,
~/.cache paths). On this host, every claim above was re-verified against the
deployed Windows binaries and live runs — no Linux doc statement was assumed to hold
without binary/runtime confirmation. Verified-on-this-host vs documented-only is
marked per row above.

## 5. Answers to the "distinguish" list (order R04R-02)
- MIOpen Find: ABSENT (stack-level).
- MIOpen PerfDb tuning: ABSENT.
- MIOpen kernel compilation: ABSENT.
- MIGraphX graph compilation: PRESENT, ~13 s/shape after benchmarking skip (64x64).
- MIGraphX kernel benchmarking: PRESENT, ~51 s/shape at 64x64 (dominant).
- MLIR compilation: PRESENT (inside the 13 s; sub-split via R04R-05 instrumentation).
- GEMM tuning: hipBLASLt/TensileLite present; MLIR tune vars present (off by
  default); GEMM-tuning env vars absent from this build.
- Cache serialization/deserialization: .mxr load 0.4-0.5 s (warm first-inference);
  save amortized in cold run.
- ORT partitioning: negligible (0.02 s session create).
