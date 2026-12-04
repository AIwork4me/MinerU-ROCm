# F02 incident log

## 2026-12-04 launch-1 probe input-spec defect (caught + purged)

- Defect: generic input introspection mapped NCHW symbolic dims positionally;
  ocr_rec received [1,3,640,1] instead of [1,3,48,640]; table_unet and the
  killed ocr_det cells likewise. Evidence: run1 latencies of 0.001-0.17 s with
  cache_delta files=0 (no compile at the intended shape = hidden-CPU/degenerate
  execution, forbidden as tuning evidence).
- Valid and RETAINED: all table_cls cells (genuinely fixed input; +1 mxr on A1).
- Action: matrix stopped; probe fixed with explicit per-model input specs
  (symbolic layouts are never guessed; fixed models must be all-concrete);
  invalid raw rows + polluted cache namespaces purged; relaunch-2 for
  table_unet/ocr_rec/ocr_det/seal_det. SMOKE2 verified real compile at 48x640
  (49.3 s full-bench cold) before relaunch.

## 2026-12-04 launch-2 rec-cell EP node fallback (disclosed)

- Symptom: each ocr_rec cell logs `POOLING: padded input length (1) <
  dilated kernel length (2) ... spatial axis 0` + EP_FAIL node message;
  process exit rc!=0 (post-write), all rows/digests present, outputs finite,
  unique_digests==1.
- Attribution: compact rec graph's deepest pooling sees a length-1 spatial
  axis (48 -> ... -> 1 across strides) which MIGraphX rejects; ORT executes
  that node via its CPU fallback path. Per-node CPU fallback is DISCLOSED
  (order: no hidden fallback); it does not affect determinism measurements;
  latency rows for rec are therefore mixed-execution at the node level and
  are labelled as such in the scorecard caveat.
- T-X cross-policy diagnostic RESULT: skip-env process against the
  C_full namespace loaded warm at ALL four det shapes (0.52-0.81 s, zero new
  mxr) => the EP cache key does NOT encode the tuning policy. Full/Skip
  namespace isolation remains MANDATORY (first-compile-wins semantics would
  otherwise silently control which policy's kernels a namespace contains).
