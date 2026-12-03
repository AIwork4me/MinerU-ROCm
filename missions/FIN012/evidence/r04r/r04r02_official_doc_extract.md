# r04r02 — Official AMD ROCm documentation extract (MIOpen find/immediate + env vars; MIGraphX performance tuning + dev env vars)

- Mission: FIN012 / round r04r02
- Date of fetch: 2026-12-04
- Context: investigating cold-start (first-run compile/tune) performance of the Windows AMDGPU EP stack: MIGraphX-based WinML EP framework ("Microsoft.WinML.AMD.GPU.EP.Framework.2" v2.2611.67.0, DLL file version 7.15.2611.126; migraphx.dll, migraphx_rocmlir.dll, migraphx_triton.dll, hiprtc0716.dll, amd_comgr0716.dll, hipblaslt.dll, tensilelite-host.dll). MIOpen is NOT part of this stack; MIOpen docs are fetched for mechanism cross-reference only.
- Method: all pages fetched live from rocm.docs.amd.com on the date above. All four requested URLs returned HTTP 200 (no redirects, no 404s). Where the four pages do not cover a mechanism (e.g. MIOpen FindDb/kernel-cache paths, MIGraphX .mxr/CLI flags), the pages they explicitly cross-link to were also fetched and are reported in the "Supplementary verified pages" section with their actual working URLs. Nothing below is fabricated; items absent from the docs are explicitly marked "not documented".
- Note on doc versions observed: the MIOpen "latest" pages served titled "MIOpen 3.6.0 Documentation" (conceptual pages fetched minutes later served "MIOpen 3.6.2 Documentation"); the MIGraphX pages served titled "MIGraphX 2.19.0" (latest) and "MIGraphX 2.17.0 documentation" (develop). ROCm nav banner: "ROCm Core SDK 10.0.0" (MIOpen) / "ROCm Core SDK Future Release" (MIGraphX develop).

---

## Page 1 — MIOpen: Using the find APIs and immediate mode

- Requested URL: https://rocm.docs.amd.com/projects/MIOpen/en/latest/how-to/find-and-immediate.html
- Working URL actually used: https://rocm.docs.amd.com/projects/MIOpen/en/latest/how-to/find-and-immediate.html (HTTP 200)
- Page title observed: "Using the find APIs and immediate mode — MIOpen 3.6.0 Documentation"

### Faithful summary of mechanisms documented on this page

Find stage (legacy `miopenFindConvolution*()`):

- MIOpen contains several convolution algorithms per training/inference stage. Before MIOpen 2.0, callers had to invoke find methods to generate the set of applicable algorithms.
- Documented verbatim caution inside the sample workflow: "The miopenFindConvolution*() call is expensive in terms of run time and required workspace. Therefore, we highly recommend reserving the required algorithm and workspace so that you can reuse them later (within the lifetime of the same MIOpen handle object). With this approach, there should be no need to invoke miopenFind*() more than once per application lifetime."
- Results are returned in an array of `miopenConvAlgoPerf_t` structures "in order of performance, with the fastest at index 0".
- "This call sequence is only run once per session, as it's inherently expensive. Within the sequence, `miopenFindConvolution*()` is the most expensive call. `miopenFindConvolution*()` caches its own results on disk so subsequent calls during the same MIOpen session run faster."
- "Internally, MIOpen's find calls compile and benchmark a set of `solvers` contained in `miopenConvAlgoPerf_t`. This is performed in parallel with `miopenConvAlgorithm_t`. You can control the level of parallelism using an environmental variable. See the debugging section on controlling parallel compilation for more information." (On the env-var page this is `MIOPEN_COMPILE_PARALLEL_LEVEL` — see Page 2.)

Immediate mode (MIOpen v2.0+):

- "Immediate mode ... removes the requirement for `miopenFindConvolution*()` calls, thereby reducing runtime costs."
- API sequence: `miopenConvolution*GetSolutionCount` -> allocate `miopenConvSolution_t` array -> `miopenConvolution*GetSolution` (returned list "is sorted in order of best performance, where the first element is the fastest") -> optional `miopenConvolution*GetSolutionWorkspaceSize` -> optional `miopenConvolution*CompileSolution` -> `miopenConvolution*Immediate`.
- Compile-time-relevant statement (verbatim): "However, the first call to `miopenConvolution*Immediate` might take more time because the kernel must be compiled if it isn't present in the kernel cache."
- "Optionally, you can compile the solution of choice by calling `miopenConvolution*CompileSolution`. This ensures that the kernel represented by the chosen solution is populated in the kernel cache, removing the need to compile it."

Immediate mode fallback (on FindDb miss):

- "Although immediate mode is underpinned by FindDb, it might not contain every configuration of interest. If FindDb encounters a database miss, there are two fallback paths it can take, depending on whether the CMake variable `MIOPEN_ENABLE_AI_IMMED_MODE_FALLBACK` is set to `ON` or `OFF`." (Note: a CMake/build-time variable, not a runtime env var; a runtime env var `MIOPEN_DEBUG_ENABLE_AI_IMMED_MODE_FALLBACK` appears on Page 2.)
- AI-based heuristic fallback (default, `ON`): "it feeds various parameters of the given configuration into a neural network that has been tuned to predict the optimal solution with 90% accuracy."
- Weighted throughput index-based fallback (`OFF`, or heuristic not applicable): "This mechanism estimates which solution would be optimal based on the convolution configuration parameters."

Limitations of immediate mode:

- "System FindDb has only been populated for these architectures: gfx906 with 64 CUs, gfx906 with 60 CUs, gfx900 with 64 CUs, gfx900 with 56 CUs. If your architecture isn't listed, you must run the find API on your system (once per application) to take advantage of immediate mode's more efficient behavior."

Find modes (`MIOPEN_FIND_MODE`) — exact semantics quoted from this page:

- Set via the `MIOPEN_FIND_MODE` environment variable. Values verbatim:
  - `NORMAL`/`1` (normal find): "This is the full find mode call, which benchmarks all the solvers and returns a list."
  - `FAST`/`2` (fast find): "Checks FindDb for an entry. If there's a FindDb hit, it uses that entry. If there's a miss, it uses the immediate mode fallback. This mode offers fast start-up times at the cost of GPU performance."
  - `HYBRID`/`3` or unset `MIOPEN_FIND_MODE` (hybrid find): "Checks FindDb for an entry. If there's a FindDb hit, it uses that entry. If there's a miss, it uses the existing find machinery. This mode offers slower start-up times than fast find without the GPU performance drop."
  - `4`: "This value is reserved and should not be used."
  - `DYNAMIC_HYBRID`/`5` (dynamic hybrid find): "Checks FindDb for an entry. If there's a FindDb hit, it uses that entry. If there's a miss, it uses the existing find machinery, skipping non-dynamic kernels. It offers faster start-up times than hybrid find, but GPU performance might decrease."
  - `TRUST_VERIFY`/`6` (trust verify find): "Checks FindDb for an entry. If there's a UserFindDb hit, it uses that entry. If there's a FindDb hit, the result is evaluated. If the ratio of evaluated to reported result time is below the tolerance threshold, the result is used and added to the UserFindDb. Otherwise tuning will be triggered. If there's a miss, tuning will be triggered, skipping non-dynamic kernels. Tuning time is constrained by a max compile time and tuning patience. This mode can have slow start-up times but typically selects the most performant solutions."
  - `TRUST_VERIFY_FULL`/`7` (trust verify full find): "Checks FindDb. Same as TRUST_VERIFY, with no limitations on tuning time."
- Default (verbatim): "The default find mode is `DYNAMIC_HYBRID`. To run the full `NORMAL` find mode, use `export MIOPEN_FIND_MODE=NORMAL` or `export MIOPEN_FIND_MODE=1`."

Not documented on this page: FindDb/PerfDb file paths, `MIOPEN_USER_CACHE_PATH`, `MIOPEN_SYSTEM_CACHE_PATH`, `MIOPEN_DB_PATH`, `MIOPEN_DISABLE_USERDB`, `.ufdb.txt`, kernel-cache location env vars.

---

## Page 2 — MIOpen: Environment variables reference

- Requested URL: https://rocm.docs.amd.com/projects/MIOpen/en/latest/reference/env_variables.html
- Working URL actually used: https://rocm.docs.amd.com/projects/MIOpen/en/latest/reference/env_variables.html (HTTP 200)
- Page title observed: "MIOpen environment variables — MIOpen 3.6.0 Documentation"

### Faithful summary (most compile/startup-relevant entries quoted verbatim; the page contains many more per-solution 0/1 debug toggles not reproduced in full)

Logging and debugging:

- `MIOPEN_ENABLE_LOGGING` — "Prints basic layer-by-layer MIOpen API call information with parameters and configurations." Values: `0`: Disable, `1`: Enable.
- `MIOPEN_ENABLE_LOGGING_CMD` — "Outputs associated MIOpenDriver command lines to console." `0`: Disable, `1`: Enable.
- `MIOPEN_LOG_LEVEL` — "Controls verbosity of internal operation logging messages." Values: `0`: Default (level 4 for release, level 5 for debug builds), `1`: Quiet (no logging), `2`: Fatal errors only (unused), `3`: Errors including fatal errors, `4`: All errors and warnings, `5`: Info level debugging, `6`: Detailed debugging information, `7`: Trace level with additional details.
- `MIOPEN_ENABLE_LOGGING_MPMT` — prefixes each log line with process/thread identification. `0`/`1`.
- `MIOPEN_ENABLE_LOGGING_ELAPSED_TIME` — "Adds timestamp showing elapsed time in milliseconds since previous log message." `0`/`1`.
- `MIOPEN_CHECK_NUMERICS` — scans inputs/outputs for inf/NaN/zeros. Values `0x01`, `0x02`, `0x04`, `0x08`, `0x10` (fully informative / warnings only / throw / abort / statistics).

Find mode configuration (page's own cross-references: "Find database", "Use the find APIs and immediate mode", "Performance database"):

- `MIOPEN_FIND_MODE` — "Sets find mode to accelerate find API calls." Values verbatim from the table: `"NORMAL"` or 1: Full find mode (benchmarks all solvers); `"FAST"` or 2: Fast find (use FindDb or immediate fallback); `"HYBRID"` or 3: Hybrid find (FindDb hit or full find); 4: Reserved (do not use); `"DYNAMIC_HYBRID"` or 5: Dynamic hybrid (default, skip non-dynamic kernels); `"TRUST_VERIFY"` or 6: Trust verify (use UserFindDb or FindDb fallback or skip non-dynamic kernels fallback with timebox); `"TRUST_VERIFY_FULL"` or 7: Trust verify full (same as trust verify without timebox).
- `MIOPEN_FIND_ENFORCE` — "Controls auto-tune behavior and database updates." Values: `"NONE"` or 1; `"DB_UPDATE"` or 2 (always perform auto-tune and update PerfDb); `"SEARCH"` or 3 (auto-tune even if not requested via API); `"SEARCH_DB_UPDATE"` or 4 (combination); `"DB_CLEAN"` or 5 (remove optimized values from User PerfDb).
- `MIOPEN_SEARCH_CUTOFF` — "Allows speculative early termination of suboptimal searches." `1`: Enable, `0` or unset: Disable.
- `MIOPEN_NAIVE_DISABLE_IF_ALT` — "Skips naive convolution solvers during find when at least one non-naive solver succeeds across any algorithm." `1` or unset: Enable (default), `0`: Disable.
- `MIOPEN_DEBUG_DISABLE_FIND_DB` — "Disables FindDb functionality." `1`: Disable FindDb, `0` or unset: Enable FindDb.

Algorithm control (all `0`: Disable / `1`: Enable): `MIOPEN_DEBUG_CONV_FFT`, `MIOPEN_DEBUG_CONV_DIRECT`, `MIOPEN_DEBUG_CONV_GEMM`, `MIOPEN_DEBUG_CONV_WINOGRAD`, `MIOPEN_DEBUG_CONV_IMPLICIT_GEMM`, `MIOPEN_DEBUG_CONV_IMMED_FALLBACK` ("Controls immediate fallback for convolution algorithms"), `MIOPEN_DEBUG_ENABLE_AI_IMMED_MODE_FALLBACK` ("Controls AI immediate mode fallback behavior" — the runtime counterpart of the Page-1 CMake variable), `MIOPEN_DEBUG_FORCE_IMMED_MODE_FALLBACK`.

Kernel build method control: `MIOPEN_DEBUG_GCN_ASM_KERNELS`, `MIOPEN_DEBUG_HIP_KERNELS` (both `0`/`1`).

Solution selection: `MIOPEN_DEBUG_FIND_ONLY_SOLVER` — "Forces use of only one specific solution. Affects `*Find()` calls only." Value: numeric or string solution identifier; "If valid but not applicable: `*Find()` fails. If invalid: `*Find()` call fails."

Compilation control (quoted verbatim, most cold-start-relevant section):

- `MIOPEN_COMPILE_PARALLEL_LEVEL` — "Controls parallel compilation thread count for `*Find()` calls." Value: "Integer value. Default: 1 when using `COMGR`, otherwise half the number of available hardware threads. 1: Disable multi-threaded compilation."
- `MIOPEN_DEBUG_COMPILE_ONLY` — "Controls compile-only mode for debugging." `0`/`1`.

Other groups present on the page (each a family of `0`/`1` toggles): Direct solution control (`MIOPEN_DEBUG_CONV_DIRECT_*`), Winograd (`MIOPEN_DEBUG_AMD_WINOGRAD_*`, incl. `MIOPEN_DEBUG_AMD_WINOGRAD_MPASS_WORKSPACE_MAX` default 2000000000 bytes for gfx900/gfx906/60), ASM implicit GEMM (`MIOPEN_DEBUG_CONV_IMPLICIT_GEMM_ASM_*`), HIP implicit GEMM (`MIOPEN_DEBUG_CONV_IMPLICIT_GEMM_HIP_*`), 3D implicit GEMM, GEMM backend control (`MIOPEN_GEMM_ENFORCE_BACKEND` — 1 rocBLAS, 3 no GEMM, 5 hipBLASLt; plus `ROCBLAS_LAYER`, `HIPBLASLT_LOG_LEVEL`), Convolution attributes (`MIOPEN_DEBUG_CONVOLUTION_DETERMINISTIC`, FP16-alt-impl, FP8 rounding), Experimental CO-version controls, RNN control, Composable Kernel control (`MIOPEN_DEBUG_CONV_CK_*`), MLIR solution control (`MIOPEN_DEBUG_CONV_MLIR_IGEMM_WRW_XDLOPS`, `MIOPEN_DEBUG_CONV_MLIR_IGEMM_BWD_XDLOPS`), Attention/softmax (`MIOPEN_DEBUG_ATTN_SOFTMAX`), Driver/testing (`MIOPEN_DRIVER_*`).

Explicitly NOT documented on this page (verified by full-text scan of the fetched page): `MIOPEN_USER_CACHE_PATH`, `MIOPEN_SYSTEM_CACHE_PATH`, `MIOPEN_DB_PATH`, `MIOPEN_DISABLE_USERDB`, `MIOPEN_CUSTOM_CACHE_DIR`, `MIOPEN_CACHE_DIR` (the latter two appear only on other MIOpen pages, see Supplementary), and any `.ufdb.txt` file format. The page documents no database-path or kernel-cache-path environment variables at all; its Find-mode section only cross-links to the "Find database" / "Performance database" / "Kernel cache" conceptual documents.

---

## Page 3 — MIGraphX: Tune model performance

- Requested URL: https://rocm.docs.amd.com/projects/AMDMIGraphX/en/latest/how-to/model-performance-tuning.html
- Working URL actually used: https://rocm.docs.amd.com/projects/AMDMIGraphX/en/latest/how-to/model-performance-tuning.html (HTTP 200)
- Page title observed: "Tune model performance — MIGraphX 2.19.0"; page carries the banner "Applies to Linux".

### Faithful summary of mechanisms documented on this page

- Scope (verbatim): "MIGraphX exposes environment variables that change compilation behavior and kernel selection at runtime. Set these variables before you compile or run a model to experiment with performance options without changing application code." It points to the full variable list in "MIGraphX environment variables" (Page 4).
- Variables are set "before running `migraphx-driver` or your application" (examples use `export ...` shell syntax).
- Note (verbatim): "Variables that take comma-separated lists must not include spaces between entries. Quote the value when your shell requires it."

"Common tuning variables" table (page content; the table was present in the HTML even though a plain-text reader can drop it). Entries verbatim:

| Environment variable | Documented values/behavior |
| --- | --- |
| `MIGRAPHX_GPU_OPTIONS` | "JSON object of backend options (for example, `{convolution_layout:channels_last}`). Quotes around keys and values are optional. Unrecognized options are ignored." |
| `MIGRAPHX_SET_GEMM_PROVIDER` | "`hipblaslt` or `rocblas`. Default: `rocblas` on gfx90a; `hipblaslt` on all other architectures." |
| `MIGRAPHX_ENABLE_GEMM_TUNING` | "`1` enables exhaustive GEMM tuning even when `--exhaustive-tune` is not set. `0` returns to default behavior." |
| `MIGRAPHX_ENABLE_HIP_GEMM_TUNING` | "`1` enables exhaustive hipBLASLt tuning. `0` returns to default behavior." |
| `MIGRAPHX_MLIR_TUNE_EXHAUSTIVE` | "`1` enables exhaustive MLIR tuning. `0` returns to default behavior." |
| `MIGRAPHX_MLIR_USE_SPECIFIC_OPS` | "Comma-separated list of operations (for example, `attention`, `convolution`, `dot`, `fused_dot`, `fused_convolution`, `fused`). Prefix an entry with `~` to negate it." |
| `MIGRAPHX_DISABLE_MLIR` | "`1` disables rocMLIR. `0` returns to default behavior." |
| `MIGRAPHX_ENABLE_CK` | "`1` enables Composable Kernel. Use with `MIGRAPHX_DISABLE_MLIR=1`." |
| `MIGRAPHX_USE_FAST_SOFTMAX` | "`1` enables fast softmax optimization. `0` returns to default behavior." |
| `MIGRAPHX_FLASH_DECODING_ENABLED` | "`1` enables flash decoding for attention fusion. Default: `0`." |
| `MIGRAPHX_SKIP_BENCHMARKING` | "`1` skips kernel benchmarking and compiles with the first available solution. `0` returns to default behavior." |

Tuning examples on the page (verbatim commands):

- Force operations through rocMLIR: `export MIGRAPHX_MLIR_USE_SPECIFIC_OPS="attention,convolution,dot,fused"` then `migraphx-driver perf model.onnx --onnx --gpu`.
- Select a GEMM provider: `export MIGRAPHX_SET_GEMM_PROVIDER=hipblaslt` then `migraphx-driver perf model.onnx --onnx --gpu`.
- Enable exhaustive GEMM tuning: `export MIGRAPHX_ENABLE_GEMM_TUNING=1` then `migraphx-driver perf model.onnx --onnx --gpu --exhaustive-tune`. Verbatim: "You can also pass `--exhaustive-tune` on the command line. The environment variable enables exhaustive GEMM tuning even when that flag is omitted."
- Measure the effect: `migraphx-driver perf model.onnx --onnx --gpu -n 50` ("adjust `-n` for the number of timing iterations").

Not documented on this page: `MIGRAPHX_CACHE_DIR`, `MIGRAPHX_PROBLEM_CACHE`, `MIGRAPHX_BENCHMARKING_NRUNS`, `MIGRAPHX_MLIR_TUNING_DB`, a `--fast` flag, and any compiled-model (.mxr) caching workflow (the page only cross-links to the driver and env-var reference for those).

---

## Page 4 — MIGraphX: Environment variables (developer reference)

- Requested URL: https://rocm.docs.amd.com/projects/AMDMIGraphX/en/develop/reference/MIGraphX-dev-env-vars.html
- Working URL actually used: https://rocm.docs.amd.com/projects/AMDMIGraphX/en/develop/reference/MIGraphX-dev-env-vars.html (HTTP 200)
- Page title observed: "MIGraphX environment variables — MIGraphX 2.17.0 documentation"; banner "Applies to Linux"; page header states: "The MIGraphX environment variables can be used by contributors to the MIGraphX code base to customize tuning, verification, and tracing."

### Faithful summary — compile-time-relevant variables quoted verbatim (grouped as on the page)

Model performance tunable variables (selected; each has a `0`/unset "returns to default behavior"):

- `MIGRAPHX_SKIP_BENCHMARKING` — verbatim: "When set, skips MIGraphX and rocMLIR kernel benchmarking and compiles with the first available solution. `1`: Skip benchmarking. `0`: Returns to default behavior. Default: Benchmarking is not skipped." (This is the single most cold-start-relevant knob on the page: it trades benchmark-driven kernel selection for minimal first-compile latency.)
- `MIGRAPHX_MLIR_TUNE_EXHAUSTIVE` — "When set, exhaustive tuning for MLIR is used to find the optimal configuration. `1`: Exhaustive tuning is used. Default: No MLIR tuning is used."
- `MIGRAPHX_ENABLE_GEMM_TUNING` — "When set, exhaustive tuning for GEMM operations is used to find the optimal configuration, even when `--exhaustive-tune` option isn't set. Default: Exhaustive GEMM tuning isn't used."
- `MIGRAPHX_ENABLE_HIP_GEMM_TUNING` — "When set, exhaustive tuning for hipBLASLt is used to find the optimal configuration. Default: Exhaustive hipBLASLt tuning isn't used."
- `MIGRAPHX_TUNE_CK` — "Turns on tuning for composable kernels. Default: No tuning is done for composable kernels."
- `MIGRAPHX_MLIR_USE_SPECIFIC_OPS` — "Specifies the MLIR operations to use regardless of GPU architecture. Takes a comma-separated list of operations. Operations can be any of the following: `attention` (used by default on MI300, must be specified on other architectures), `convolution` (MLIR kernels for all convolutions; MIOpen used by default otherwise), `convolution_backwards`, `dot` (MLIR kernels for all GEMMs; hipBLASlt used otherwise), `fused_convolution`, `fused_dot`, `fused` (equivalent to both fused entries). A tilde (`~`) can be used to negate an operation." (Page example spells it `MIGRAPHX_MLIR_USE_SPECIFIC_OP=` in one inline sample; the table header name is `MIGRAPHX_MLIR_USE_SPECIFIC_OPS`.)
- `MIGRAPHX_SET_GEMM_PROVIDER` — "`hipblaslt`: hipBLASLt is used as the GEMM provider. `rocblas`: rocBLAS is used. Default: `rocblas` on gfx90a; `hipblaslt` on all other architectures."
- `MIGRAPHX_DISABLE_MLIR` — "When set, the rocMLIR library won't be used."
- `MIGRAPHX_ENABLE_CK`, `MIGRAPHX_ENABLE_NHWC`, `MIGRAPHX_ENABLE_WINOGRAD` (gfx12 only), `MIGRAPHX_DISABLE_WINOGRAD`, `MIGRAPHX_DISABLE_MIOPEN_FUSION`, `MIGRAPHX_DISABLE_FP32_SOFTMAX`, `MIGRAPHX_COPY_LITERALS` ("literals won't be stored on the GPU but will only be copied over when needed"), flash-decoding family (`MIGRAPHX_FLASH_DECODING_ENABLED/_NUM_SPLITS/_MIN_CHUNK_SIZE/_MAX_SPLITS/_THRESHOLD`), and MLIR fusion toggles `MIGRAPHX_ENABLE_MLIR_INPUT_FUSION`, `MIGRAPHX_ENABLE_MLIR_REDUCE_FUSION`, `MIGRAPHX_ENABLE_MLIR_GEG_FUSION`, `MIGRAPHX_MLIR_ENABLE_SPLITK`.

Benchmarking mechanics (Advanced settings section):

- `MIGRAPHX_BENCHMARKING_BUNDLE` — "Sets the number of configurations to run in a bundle during benchmarking. Takes a positive integer."
- `MIGRAPHX_BENCHMARKING_NRUNS` — "Sets the number of timing runs for each configuration bundle being benchmarked. Takes a positive integer."
- `MIGRAPHX_TRACE_BENCHMARKING` — "Sets the verbosity of benchmarking traces. `1`: Basic trace. `2`: Detailed trace. `3`: Compiled traces."

Problem cache / compiled-model caching:

- `MIGRAPHX_PROBLEM_CACHE` — verbatim: "Sets the JSON file that the problem cache will be saved to and loaded from. Takes a fully qualified path to a valid JSON file. For example: `MIGRAPHX_PROBLEM_CACHE=\"path/to/cache_file.json\"`."
- `MIGRAPHX_GPU_DUMP_BENCHMARK_MXR` — verbatim: "Sets the location to dump benchmark MXR files for benchmarking. Takes the path to the directory where the files should be saved. The directory is created if it does not exist. After the files are dumped, compilation aborts with a message instructing the user to run the MXR files to generate a problem cache and then recompile with that cache. For example: `MIGRAPHX_GPU_DUMP_BENCHMARK_MXR=\"/path/to/benchmark_mxr_dir/\"`. Default: Unset. Benchmark MXR files aren't dumped and compilation proceeds normally." (This documents a distributed/pre-compile workflow: generate MXR dumps on one machine, run them on the target to build the problem cache, then recompile with it.)
- `MIGRAPHX_MLIR_DUMP_TO_MXR` — "Sets the location to where the MXR files that the MLIR modules are written to are saved. Takes the path to the directory."
- `MIGRAPHX_MLIR_DUMP` — directory to which the MLIR module files are written.

MLIR tuning database variables (MLIR section):

- `MIGRAPHX_MLIR_TUNING_DB` — verbatim: "The path of the tuning database. Takes the path to the tuning database."
- `MIGRAPHX_MLIR_TUNING_CFG` — "Sets the path to the tuning configuration file to use with rocMLIR tuning scripts. Takes the path to the configuration file. For example: `MIGRAPHX_MLIR_TUNING_CFG=\"path/to/config_file.cfg\"`."
- `MIGRAPHX_MLIR_TUNE_LIMIT` — "Sets the maximum number of solutions available for MLIR tuning. Takes an integer greater than 1."
- `MIGRAPHX_TRACE_MLIR` — "Sets the MLIR trace level. `1`: MLIR trace failures are printed. `2`: MLIR trace failures are printed and all MLIR operations are printed as well."

Compilation speed/tracing (Advanced settings / Compilation tracing / Pass controls):

- `MIGRAPHX_GPU_COMPILE_PARALLEL` — verbatim: "Sets the number of threads to use for parallel GPU code compilation. Takes a positive integer value. Default: Number of threads is equal to number of processing units (nproc)."
- `MIGRAPHX_TRACE_HIPRTC` — "When set, the HIPRTC options and C++ file used will be printed. `1`/`0`."
- `MIGRAPHX_DEBUG_SAVE_TEMP_DIR` — "When set, temporary directories won't be deleted."
- `MIGRAPHX_GPU_DUMP_SRC` / `MIGRAPHX_GPU_DUMP_ASM` — write out compiled HIPRTC source / hip-clang assembly.
- `MIGRAPHX_GPU_HIP_FLAGS` — extra flags appended for compilation (e.g. `-Wno-error`); `MIGRAPHX_GPU_OPTIMIZE` — "Takes a valid optimization mode such as `O3`. Default: No compiler optimization is used."
- `MIGRAPHX_TRACE_COMPILE` — graph compilation tracing; `MIGRAPHX_TRACE_FINALIZE`; `MIGRAPHX_TIME_PASSES` — "the compile passes are timed"; `MIGRAPHX_TRACE_PASSES`; `MIGRAPHX_TIME_MATCHERS`; `MIGRAPHX_DISABLE_PASSES` — "Specifies passes that are to be skipped. Takes a comma-separated list of passes. For example: `MIGRAPHX_DISABLE_PASSES=rewrite_pooling,rewrite_gelu`."; `MIGRAPHX_DISABLE_POINTWISE_FUSION`, `MIGRAPHX_DISABLE_REDUCE_FUSION`, `MIGRAPHX_DISABLE_MULTI_OUTPUT_FUSION`, `MIGRAPHX_DISABLE_SCHEDULE_PASS`.
- `MIGRAPHX_ENABLE_FULL_DYNAMIC` — "Enables full dynamic shape support and disables certain passes that are incompatible with dynamic shapes."

Explicitly NOT documented on this page (verified by full-text scan of the fetched page):

- `MIGRAPHX_CACHE_DIR` — not documented on this page (no compiled-model cache-directory environment variable appears anywhere on this page or Page 3).
- `MIGRAPHX_EXHAUSTIVE_TUNE` (as an environment variable name) — not documented on this page. The documented equivalents are the CLI flag `--exhaustive-tune` (see Supplementary: MIGraphX driver page) and the env vars `MIGRAPHX_MLIR_TUNE_EXHAUSTIVE` / `MIGRAPHX_ENABLE_GEMM_TUNING` / `MIGRAPHX_ENABLE_HIP_GEMM_TUNING`.
- A `--fast` CLI flag — not documented on this page (this page documents env vars only; the driver options table — see Supplementary — contains `--disable-fast-math` but no `--fast`).
- No Windows-specific behavior; see Linux-only notes below.

---

## Supplementary verified pages (explicitly cross-linked from the four pages above; fetched 2026-12-04)

### S1 — MIOpen: Using the find database

- Working URL: https://rocm.docs.amd.com/projects/MIOpen/en/latest/conceptual/finddb.html (note: the plausible-but-wrong `conceptual/find_db.html` returns 404; actual page is `finddb.html`, titled "Using the find database — MIOpen 3.6.2 Documentation")
- MIOpen 2.0 immediate mode "is based on a find database called FindDb. This database contains the results of calls to the legacy Find() stage."
- "FindDb consists of two parts: System FindDb: A system-wide storage that holds pre-run values for the most applicable configurations. User FindDb: A per-user storage that holds results for arbitrary user-run configurations. It also serves as a cache for the Find() stage."
- "The User FindDb always takes precedence over the System FindDb."
- "By default, System FindDb resides within the MIOpen install location, while User FindDb resides in your home directory." / "The System FindDb is not modified upon installation of MIOpen." / "There is a separate Find database for the HIP backend."
- Populated during `miopenFindConvolutionForwardAlgorithm()`, `miopenFindConvolutionBackwardDataAlgorithm()`, `miopenFindConvolutionBackwardWeightsAlgorithm()`; "find data entries are collected for one specific 'problem configuration', which is implicitly defined by the tensor descriptors and convolution descriptor passed to the API function."
- Updating MIOpen: "the new version ignores old User FindDb files."
- Disabling: `export MIOPEN_DEBUG_DISABLE_FIND_DB=1`.
- In-memory caching (verbatim): "System FindDb can be cached into memory, which might dramatically increase performance. To disable this option, set the DMIOPEN_DEBUG_FIND_DB_CACHING CMake configuration flag to off. `-DMIOPEN_DEBUG_FIND_DB_CACHING=Off`" (the page really writes "DMIOPEN_..." with a leading D — quoted verbatim).
- NOT documented on this page: any file name or path variable for the FindDb files, and the term `.ufdb.txt` does not appear.

### S2 — MIOpen: Kernel cache

- Working URL: https://rocm.docs.amd.com/projects/MIOpen/en/latest/conceptual/cache.html (titled "Kernel cache — MIOpen 3.6.2 Documentation"; the plausible `kernel_cache.html` is not the nav link used)
- "MIOpen caches binary kernels to disk so they don't need to be compiled the next time you run the application. This cache is stored in `$HOME/.cache/miopen` by default, but you can change this at build time by setting the MIOPEN_CACHE_DIR CMake variable."
- Disabling at runtime: "set the MIOPEN_DISABLE_CACHE environment variable to true."
- Versioning: "For MIOpen version 2.4 and later, MIOpen's kernel cache directory is versioned, so any existing cached kernels won't collide when upgrading." (<=2.3 required `rm -rf $HOME/.cache/miopen/<miopen-version-number>` — Linux command in the doc.)
- Precompiled kernels: "GPU architecture-specific, precompiled kernel packages are available in the ROCm package repositories. These packages reduce the startup latency of MIOpen kernels. They contain a kernel cache file, which they install in the ROCm installation directory... When MIOpen launches a kernel, it first checks for a kernel in the kernel cache within the MIOpen installation directory. If the file doesn't exist, or the required kernel isn't found, it compiles the kernel and places it in the kernel cache."
- Verbatim warning example: "MIOpen: Warning [SQLiteBase] Missing system database file:gfx906_60.kdb Performance may degrade" — and: "The performance degradation mentioned in the warning only affects the network start-up time (the 'initial iteration time') and can be safely ignored."
- NOT documented on this page: `MIOPEN_USER_CACHE_PATH` / `MIOPEN_SYSTEM_CACHE_PATH` (no runtime env var for the cache location is given; only the CMake variable and the disable flag).

### S3 — MIOpen: Using the performance database

- Working URL: https://rocm.docs.amd.com/projects/MIOpen/en/latest/conceptual/perfdb.html (titled "Using the performance database — MIOpen 3.6.2 Documentation")
- "MIOpen's performance database (PerfDb) contains these pre-tuned parameter values in addition to any user-optimized parameters." Two parts: System PerfDb (system-wide, pre-run values) and User PerfDb (per-user optimized values); "The User PerfDb always takes precedence over System PerfDb."
- Auto-tuning: "The auto-tune process might take a long time, but after the optimized values are found, they're stored in the User PerfDb." Auto-tune runs during the same three `miopenFindConvolution*Algorithm()` calls; conditions to start: applicable kernels have tuning parameters; `exhaustiveSearch` parameter is true; neither PerfDb contains values for the problem configuration.
- Paths (verbatim): "By default, System PerfDb resides within the MIOpen install location, while User PerfDb resides in your home directory." System PerfDb not modified at install.
- `MIOPEN_FIND_ENFORCE` detailed semantics (verbatim): "supports case-insensitive symbolic and numeric values": `NONE`/(1) no change; `DB_UPDATE`/(2) "Do not skip auto-tune (even if PerfDb already contains optimized values)... this mode slows down the processes"; `SEARCH`/(3) "Perform auto-tune even if not requested via API... your application's first run might take substantially longer than expected"; `SEARCH_DB_UPDATE`/(4) "auto-tune and updates User PerfDb on each miopenFindConvolution*() call. This mode is only recommended for debugging purposes"; `DB_CLEAN`/(5) "Removes optimized values related to the 'problem configuration' from User PerfDb. Auto-tune is blocked, even if explicitly requested. System PerfDb is left intact." API alternative: `miopenSetTuningPolicy()` (API takes precedence if both used).
- User PerfDb file name (verbatim): "The User PerfDb is named miopen.udb and can be found at the User PerfDb path location."
- NOT documented on this page: exact path env var names (it links to "setting up locations", covered by S5).

### S4 — MIOpen: Tuning performance databases (manual tuning)

- Working URL: https://rocm.docs.amd.com/projects/MIOpen/en/latest/conceptual/tuningdb.html (titled "Tuning performance databases — MIOpen 3.6.2 Documentation")
- Solver decision order: User DB -> System DB -> Heuristics ("a model trained on the shapes and solvers... within 90% of what can be achieved by specific tuning").
- Runtime env vars documented here (these ARE runtime env vars in current docs):
  - Incremental tuning: `export MIOPEN_FIND_ENFORCE=3` and `export MIOPEN_USER_DB_PATH="/user/specified/directory"`.
  - Exhaustive tuning method 1: additionally `export MIOPEN_SYSTEM_DB_PATH="$MIOPEN_USER_DB_PATH"` ("Redirecting the system DB path causes MIOpen to miss system entries and heuristic models, forcing a user DB entry to be generated. Each unique configuration is tuned exactly once, with results aggregated in the user DB files.").
  - Exhaustive tuning method 2: `export MIOPEN_FIND_ENFORCE=4` + `export MIOPEN_USER_DB_PATH=...`, using `MIOPEN_ENABLE_LOGGING_CMD=1` "to pull out all MIOpenDriver commands".
  - "The default location for the MIOpen user database is \"$HOME/.config/miopen\"".
  - Kernel cache (verbatim): "MIOPEN_CUSTOM_CACHE_DIR can be used to set the location of the user kernel cache, which is where compiled versions of kernels needed on your specific GPU will be saved. The presence of entries in this cache reduces first time run delay by reducing the compile time. The cache directory defaults to \"$HOME/.cache/miopen\"."
  - Post tuning: "Unset MIOPEN_FIND_MODE and MIOPEN_FIND_ENFORCE to return to the default behavior... The user DB at MIOPEN_USER_DB_PATH now contains all of the shapes that have been tuned. This path must continue to point to the newly created/updated user database files."
- NOT documented anywhere in these official pages: the string `.ufdb.txt` (user-format find database) — no `.ufdb` / `.fdb` / `.txt` database file naming is given on any fetched MIOpen doc page. The only DB file names documented are `miopen.udb` (User PerfDb, S3) and `gfx906_60.kdb`-style system kernel-db files (S2). For the local binary cross-check: any `.ufdb.txt` naming observed in the shipped DLLs is not described in the current official docs.

### S5 — MIOpen: Build from source, "Setting up locations"

- Working URL: https://rocm.docs.amd.com/projects/MIOpen/en/latest/install/build-source.html (section anchors `#setting-up-locations`, `#persistent-program-cache`)
- Verbatim: "The default path to the system performance database (System PerfDb) is `miopen/share/miopen/db/` within the install location. The default path to the user performance database (User PerfDb) is `~/.config/miopen/`."
- Verbatim: "To customize the database paths, use the MIOPEN_SYSTEM_DB_PATH (for the System PerfDb) and MIOPEN_USER_DB_PATH (for the User PerfDb) CMake variables." (CMake build-time variables on this page; S4 documents the same names as runtime env vars.)
- Verbatim: "By default, MIOpen caches device programs in the `~/.cache/miopen/` directory. Within the cache directory, there is a directory for each version of MIOpen. To change the location of the cache directory during configuration, use the `-DMIOPEN_CACHE_DIR=<cache-directory-path>` flag. To disable the cache during runtime, set the MIOPEN_DISABLE_CACHE=1 environmental variable."

### S6 — MIGraphX driver (CLI reference)

- Working URL: https://rocm.docs.amd.com/projects/AMDMIGraphX/en/develop/migraphx-driver.html (titled "MIGraphX driver — MIGraphX 2.20.0"; banner "Applies to Linux"). The develop env-vars page links to it as its "next" page.
- Commands table verbatim: `op`, `params`, `run` ("Compiles, allocates parameters, evaluates, and prints input graph"), `read` ("Loads and prints input graph"), `compile` ("Compiles and prints input graph"), `recompile` ("Recompiles the GPU kernels of a compiled program for the same or another GPU"), `verify`, `perf` ("Compiles and runs input graph followed by printing the performance report"), `time`.
- Compile-time-relevant options verbatim: `--exhaustive-tune` ("Enables exhaustive search to find the fastest kernel"); `--recompilable` ("Keeps each kernel's compile recipe, so the recompile command can recompile the program for another GPU"); `--disable-fast-math`; `--gpu-arch` ("Cross-compiles the gpu target for the given architecture (e.g. gfx942) without requiring a physical device"); `--gpu-num-cus` (Default: 120); `--iterations | -n`; `--json-config` (options file; example includes `"exhaustive-tune": true`).
- No `--fast` flag exists in the driver options table (fast-math appears only as `--disable-fast-math`).

### S7 — MIGraphX: Recompile an MXR file for another GPU

- Working URL: https://rocm.docs.amd.com/projects/AMDMIGraphX/en/develop/how-to/recompile-mxr.html (titled "Recompile an MXR file for another GPU — MIGraphX 2.20.0"; banner "Applies to Linux")
- Verbatim: "An .mxr file is a compiled MIGraphX program. Its GPU kernels are built for one GPU architecture... Recompile rebuilds the kernels of an .mxr file for the same GPU or for another one, starting from the .mxr file itself. No ONNX model is needed. Only the kernels change. The graph, the weights (literals), the memory plan, and the stream schedule stay as they were compiled."
- Use cases verbatim: "Retune on the same GPU, for example with exhaustive tuning, without compiling the model again. Move an MXR file to another GPU... Cross-compile for a GPU that is not in the machine, with --gpu-arch."
- `--recompilable` "keeps a small recipe for each kernel inside the .mxr file and records which GPU the file was compiled for"; dot/convolution/fused ops "are compiled with rocMLIR instead of rocBLAS, hipBLASLt, or MIOpen, because rocMLIR kernels have recipes."
- Recompile options verbatim: `--exhaustive-tune` ("Tries every kernel candidate instead of the quick set."); `--backend-options` — "Target-specific options as a JSON object. For example, `{problem_cache_files:[cache.json]}` uses or fills a problem cache of tuned solutions."; `--gpu-arch <arch>` ("Kernels are not benchmarked."); "MIGRAPHX_TRACE_BENCHMARKING=1 (environment variable) — Shows the candidates and timings of each kernel."
- `--external-weights` writes `model.mxr` plus a weights file "named like model.mxr.<id>.data".

### S8 — MIGraphX: Parse, load, and save a model (tutorial)

- Working URL: https://rocm.docs.amd.com/projects/AMDMIGraphX/en/latest/tutorials/parse-load-save-tutorial.html (titled "Parse, load, and save a model — MIGraphX 2.19.0")
- "Save a program to MessagePack (.mxr) format." / "Load a previously saved program from MessagePack or JSON format." / "Save the parsed program to MessagePack format... (the .mxr extension is added automatically)" / example: `./parse_load_save output_name.mxr --load msgpack`.
- This documents the manual compiled-model persistence mechanism (`.mxr`); no automatic cache directory is documented on this page.

---

## Explicit "not documented" summary (absence verified by full-text scan of all fetched pages)

The following items from the investigation checklist are NOT documented on the four target pages (nor on the fetched supplementary official pages). Treat any local observation of these names as coming from binaries/source, not from official docs:

- `MIOPEN_USER_CACHE_PATH` — not documented anywhere in the fetched official MIOpen docs.
- `MIOPEN_SYSTEM_CACHE_PATH` — not documented.
- `MIOPEN_DB_PATH` (any plural/singular form) — not documented. The documented DB-path variables are `MIOPEN_USER_DB_PATH` / `MIOPEN_SYSTEM_DB_PATH` (runtime env vars on S4; CMake variables on S5).
- `MIOPEN_DISABLE_USERDB` — not documented. The documented FindDb disable knob is `MIOPEN_DEBUG_DISABLE_FIND_DB` (Pages 1/2, S1).
- `.ufdb.txt` (user-format find databases) — the term appears nowhere in the fetched official docs. Documented DB artifacts are: User PerfDb file `miopen.udb` (S3), system kernel-cache/database files like `gfx906_60.kdb` (S2), and the user kernel cache directory `$HOME/.cache/miopen` (S2/S4/S5).
- `MIGRAPHX_CACHE_DIR` — not documented on either MIGraphX page. The documented caching knobs are `MIGRAPHX_PROBLEM_CACHE` (JSON problem cache file, Page 4), `MIGRAPHX_GPU_DUMP_BENCHMARK_MXR` (Page 4), `MIGRAPHX_MLIR_TUNING_DB` / `MIGRAPHX_MLIR_TUNING_CFG` (Page 4), and the manual `.mxr` save/load workflow (S7/S8).
- `MIGRAPHX_EXHAUSTIVE_TUNE` as an env var name — not documented; documented equivalents: env `MIGRAPHX_MLIR_TUNE_EXHAUSTIVE`, `MIGRAPHX_ENABLE_GEMM_TUNING`, `MIGRAPHX_ENABLE_HIP_GEMM_TUNING` (Pages 3/4) and CLI flag `--exhaustive-tune` (S6/S7, referenced from Page 3).
- `--fast` CLI flag — not documented in the MIGraphX driver options table (only `--disable-fast-math` exists).

## Linux-only / platform notes explicitly present in the official docs

- Both MIGraphX target pages carry the banner "Applies to Linux" (Page 3: "Tune model performance — MIGraphX 2.19.0, Applies to Linux"; Page 4: "MIGraphX environment variables — 2.17.0, Applies to Linux"). The supplementary MIGraphX driver and recompile pages also carry "Applies to Linux". Nothing on these pages describes Windows-specific behavior; all examples use `export`, `/opt/rocm/bin/migraphx-driver`, and forward-slash paths.
- MIOpen docs use Unix paths and shell conventions throughout: `$HOME/.cache/miopen`, `~/.config/miopen/`, `miopen/share/miopen/db/` within the install location, default install location `/opt/rocm`, `export VAR=...`, and `rm -rf $HOME/.cache/miopen/<version>` for old-version cache cleanup.
- MIOpen build page explicitly notes a Linux-only tool: "The ccmake program can be downloaded using the Linux package cmake-curses-gui, but is not available on Windows."
- rocprof / rocprofv2 / rocprofiler are not mentioned on any of the fetched pages (no profiling-tool guidance in this doc set).
- For the local Windows stack this means: the documented MIGraphX env vars (Page 3/4) are the applicable control surface for the WinML AMD GPU EP's MIGraphX/rocMLIR/hipBLASLt compile-time behavior, while the documented MIOpen on-disk caches/DBs (FindDb, PerfDb, `$HOME/.cache/miopen`) and their Unix default paths pertain to MIOpen, which is not in the local stack; Windows default paths for any of these caches are not documented in these pages.
