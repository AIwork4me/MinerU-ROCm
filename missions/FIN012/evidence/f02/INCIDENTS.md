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
