# DETERMINISM_ROOT_CAUSE_REPORT — Full/Skip A/B (FIN01.2 v1.8 F02.7)

Platform: FIN012_PLATFORM_REVISION_2 (RX 7900 XTX gfx1100, driver
32.0.32029.2010, AMDGPU EP 2.2611.67.0 / DLL 7.15.2611.126, MinerU 4.2.3,
fp32). Evidence: `missions/FIN012/evidence/f02/raw/` (T-A/B/C/D/X cells,
digests sampled at runs 1,2,3,5,10,25,50,100 per cell).

## Classification per order F02.7 taxonomy

### 1. Compile-stage solution selection (cross-compile, expected)

- ocr_rec **full**: 3 independent cold compiles -> 3 distinct output digests
  (benchmark-selected solution varies per compile with machine state).
- ocr_rec **skip**: 3 independent cold compiles -> **1** digest (first
  solution is a deterministic function of the graph; self-consistent).
  Matches and extends R04R-04 (skip "self-consistent" is cross-compile, not
  merely within-session).
- Cross-policy digest sets are DISJOINT for every model x shape measured
  (full and skip never produce the same digest) — different kernel solutions
  for the same graph.

### 2. Execution-level nondeterminism (same solution, same session)

- **Detection models (ocr_det, seal_det): every sampled run differs** —
  7/7 distinct digests within a single cell (same process, same session,
  same frozen input) at ALL tested shapes, under BOTH policies, warm cache
  included. The historical "1920x1088 nondeterminism" was NOT
  shape-specific: it is the general fp32 execution behavior of the det
  graphs on this EP build.
- ocr_rec: bitwise-stable within cell (all policies).

### 3. Numeric magnitude (benign)

- ocr_det CPU-reference max_abs_err 1.0e-6 … 3.9e-6 by shape (envelope
  7.4e-4; 2-3 orders of magnitude of margin).
- ocr_rec CPU-ref 1.1e-5 … 1.7e-5 (M02 battery envelope 5.9e-6 measured
  under its own preprocessing; REVIEW-flagged, cross-arm-consistent).
- No NaN/Inf in any cell.

### 4. Semantic output impact

- None observed at the component level (parity vs CPU well within gates).
- Content-level gates (box count/IoU/OCR string equality/financial fields)
  are established separately by F02.3 bucket parity through real
  preprocessing/postprocessing.
- Bitwise-repeatability CLAIMS are therefore OFF THE TABLE for det models
  on this EP build under either tuning policy; products must rely on
  envelope-level parity + content gates, exactly as the M02 admission
  contract already does.

## Root-cause attribution

1. Run-to-run fp32 divergence with identical inputs+solution on the same
   session indicates non-deterministic execution INSIDE the compiled
   program (parallel reduction order / atomics in MIGraphX-generated HIP
   kernels; independent of benchmarking).
2. Full-vs-skip cross-compile digest differences are solution-selection
   differences (benchmarking depends on machine state at compile time).
3. These are two SUPERIMPOSED effects: det digests differ across policies
   AND across runs; rec digests differ across full-bench compiles but are
   otherwise stable.

## Consequences for the tuning policy

- Determinism cannot be the tiebreaker between Full and Skip for det
  models (both are execution-nondeterministic at digest granularity).
- For ocr_rec, skip is STRICTLY more reproducible (cross-compile stable)
  AND cheaper to compile: an unusual, clean win for skip-bench.
- Any future bit-exactness requirement needs an EP/MIGraphX upstream fix
  (deterministic reduction modes), not a tuning-policy change.

## NOT_ESTABLISHED

- Whether the execution-level variation changes box DECODES (post-processed
  geometry) at any measurable rate — F02.3 content gates bound this at the
  gate thresholds but a decode-delta histogram is future work.
- table_unet within-cell digest behavior at shapes other than 512x512.
