# ROOT-01 / ROOT-02 causal report — 2026-12-03 (Amendment v1.3 §A11)

## ROOT-02 — PP-FormulaNet_plus-M loop layout (ADVANCED: mechanism isolated,
## Route B transform validated to next blocker)

### Rejection site vs causal root

- Rejection site: MIGraphX `loop` op `compute_shape`
  (`src/include/migraphx/op/loop.hpp:58`:
  `check_shapes{inputs, *this}.standard().has_at_least(2)`) — requires
  every Loop INPUT to be row-major-contiguous; prefix "loop" in the throw
  (`check_shapes.hpp:254` in the EP-embedded tree, :278 on current main).
- Causal producer (isolated by minimal-reproducer matrix, see
  `root02_minrepro_layout.py` + `ROOT02_MINREPRO_RESULTS.json`):
  a **Transpose view flowing into a Loop carried input** —
  m1 (Transpose→Loop input) CPU PASS / EP RED with the EXACT production
  error; m4 (Concat of two Transposes) also RED (Concat does NOT
  materialize the layout away); m2 (Expand), m3 (Reshape), m5 (clean Add)
  all PASS/PASS. So: non-standard layout enters via transpose views and
  SURVIVES Concat; standard-forcing ops (Reshape/Expand outputs) don't
  trigger.
- In the full mfr model (520 nodes, 1 Loop, 1064-node body, 48 body
  Transposes): ONNX-level Loop inputs come from ConstantOfShape/Concat
  chains (dynamic 'batch'); the offending layout therefore materializes
  inside MIGraphX lowering/optimization of the producer chain, not
  directly visible at ONNX level.
- Failure MODE: not a session-creation exception — the EP logs
  `standard: loop: ...` and ORT **silently falls back to CPU**
  (920,340/920,340 node events on CPU; replicated today, both models,
  `ROOT02_ROUTEB_RESULTS.json`).

### Route B equivalent transform (application level)

`root02_routeB_standardize_transform.py`: wraps all 15 carried inputs of
the mfr Loop with **0-copy Reshape** (`shape=[0]*rank`, ONNX
copy-dims semantics; rank from the Loop body input declarations).

Equivalence evidence:
- value/order/shape preserving by construction (identity reshape);
- CPU parity original vs transformed on fixed random feeds: **PASS**
  (all outputs, atol 1e-4 / rtol 1e-3);
- no bucketing/specialization; loop semantics untouched.

Effect on the EP:
- ORIGINAL: production `standard: loop` error → CPU fallback.
- TRANSFORMED: **loop-layout gate cleared** (no more standard: loop);
  a NEW, different failure appears (`invalid vector subscript` inside the
  EP) and the graph still falls back to CPU.
- Disposition: transform validated as equivalent and effective at its
  target; the remaining `invalid vector subscript` is a SEPARATE defect
  to attribute next (candidates: MIGraphX parse of 0-copy Reshape dims
  inside submodules, or the next op after the loop gate). NOT claimed as
  ROOT-02 closure; full-model GPU execution not yet achieved.

### Next steps
1. Attribute `invalid vector subscript` (bisect wrapper style: explicit
   dims vs 0-copy; single-input wrappers to find the offending carried
   param).
2. If 0-copy Reshape is the trigger, switch wrapper to Squeeze+Unsqueeze
   chain or explicit-dims Reshape (shape inferred per batch bucket).
3. ROOT-02 upstream candidate (Route A analog): normalize loop inputs to
   standard in parse_loop (`as_standard()` on args before constructing
   the loop op) — same patch family as the ROOT-03 candidate.

## ROOT-01 — PP-DocLayoutV2 0xC0000005 (UNCHANGED / QUEUED)

- F04_LAYOUT_MINIMIZATION.json contains a single full-graph probe (rc=0,
  no crash) — the minimizer never bisected; the AV did not reproduce with
  the probe's random-input feed. Re-attempt with the battery's REAL image
  feeds (input-value dependence hypothesis) is the entry point.
- This session's compute budget went to A07/A08/A10/A11-ROOT-02;
  ROOT-01 minimizer re-run remains the next P2 task.

## Cross-reference

- ROOT-03 (SLANet PARSE_TILE): candidate patch + regression suite under
  `root03_upstream_candidate/`; research summary in
  `ROOT03_UPSTREAM_RESEARCH_2026-12-03.md`. Status: CAUSAL closed,
  upstream candidate prepared (not compiled), application-level Route B
  (static-bucket transform) not yet attempted for SLANet.
