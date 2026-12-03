# ROOT04_SESSION_POOL_QUEUE_DESIGN.md — R04R-08

FIN01.2 Amendment v1.6, R04R-08. Ground truth: the REAL doclib server is MinerU
4.2.3 `mineru server` (site-packages/mineru/doclib/server.py), launched by
IJB `scripts/fin001/f09_server_ctl.py` with FIN012_AMDGPU_ROUTE=1 +
FIN012_MIGX_CACHE_DIR (production cache). Status: DESIGN + integration points
identified; implementation lands in the RC lane after R04R-09 P-arms freeze the
numbers (per order sequencing). Nothing here is claimed as deployed.

## 1. What the current server actually has (read from installed source)

- Parse states today: `PENDING / PARSING / DONE / FAILED / SUPERSEDED`
  (mineru/doclib/types.py, used across server.py).
- `ensure_parse` → `parse_queue_svc.request_parse(...)` → async row; clients
  poll `/parses`. Parse workers: a worker pool with `num_workers` (serial in
  our managed profile).
- Known failure mode (campaign evidence): stale `PARSING` rows from dead
  generations freeze worker slots; f09 `ensure` recovers them (R14).
- No visibility into GPU compile: a first-seen shape makes the worker sit
  ~65-88 s (default) inside one ONNX call while the row just says PARSING.

## 2. Required 9-state model (order) mapped onto the server

| Order state | Derivation in the wrapper/RC layer | Signal |
|---|---|---|
| ACCEPTED | request validated, doc known, row created (today's PENDING t0) | existing |
| QUEUED | row PENDING and worker-slot occupied by another parse | queue depth > 0 |
| COMPILING | parse worker's active ONNX first-run exceeds 3 s (R04R-04: warm first-run ≤ ~0.5 s; compile ≥ ~13 s even skip-bench) | hook compile-event sidechannel (see §4) |
| PARSING | normal pipeline execution (non-compile) | existing |
| VALIDATING | post-parse evidence/quality checks in the RC wrapper | RC API contract step |
| COMPLETE | DONE + validation passed (enqueued≠complete: completion ONLY after validation) | derived |
| FAILED | FAILED (+error_code) | existing |
| TIMEOUT | row stuck > per-tier deadline (default 300 s single-doc CPU/parse; 900 s if any COMPILING event active) | wrapper watchdog |
| CANCELLED | explicit cancel op (RC wrapper) | new op |

ENQUEUE-AS-COMPLETION PROHIBITION: ACCEPTED/QUEUED never report COMPLETE;
COMPLETE requires the validation artifact reference in the row (RC wrapper
enforces; raw DONE remains visible as an internal sub-state).

## 3. Session pool — what the evidence says it should be

Measured across ALL R04R-04 arms: ORT session creation = 0.019–0.021 s
(models 1.7–21 MB). Sessions are NOT the cost; per-shape MIGraphX compilation
is. Therefore the correct "session pool" for this stack is:

1. a persistent MXR cache pool (production cache_dir, prewarmed per
   ROOT04_PRODUCTION_BUCKET_CONFIG inventory) — sessions created on demand hit
   warm .mxr files (0.4–0.5 s first run);
2. an optional small LRU of live InferenceSessions keyed by (model, bucket)
   to skip even the 0.02 s create — measure first in R04R-09 P5; only adopt if
   it shows on P95 (it likely will not; do not add machinery without a
   measured win);
3. pool initialization at service start = run one warmup inference per
   admitted model on its most-frequent bucket (bounded by prewarm inventory).

## 4. Compile-event sidechannel (COMPILING detection, unknown-shape policy)

The FIN012 hook already intercepts session creation (`fin012_amdgpu_hook.py`).
Extension (tracked source, venv-installed by install_fin012_hook.py):
- wrap each EP-routed session's first `run()` per input shape; if
  t_first > 3 s → append a line to `$FIN012_COMPILE_EVENTS` (jsonl):
  `{ts, model, shape, t_first_s, pid, gen}`; if < 1.5 s → `{hit: true}`.
- queue wrapper reads the jsonl (tail) to set COMPILING and to maintain
  per-generation compile counters (compile count per 100 pages metric,
  R04R-09).

Unknown shape policy (order): prefer a legal bucket (pad-up /128 per
ROOT04_PRODUCTION_BUCKET_CONFIG — pending parity gates); if the shape is
outside buckets (miss) → COMPILING state, bounded queue, no infinite block:
- BOUNDED COMPILE QUEUE: compiles are serialized on the single GPU; the
  wrapper admits at most 1 active compile, and parks other parses in QUEUED
  with a compile-wait reason (backpressure surfaces as queue_depth +
  est_wait, not as silent latency).
- COMPILATION TIMEOUT: default 300 s per compile event; on timeout →
  mark row FAILED(compilation_timeout) with the shape recorded; worker
  proceeds to next parse (the poisoned shape goes to a quarantine list so it
  does not starve the queue on retry storms).
- SHAPE GROUPING: pending parses are reordered so that pages sharing the
  same bucket run consecutively (compile once per bucket per generation);
  implemented in the wrapper's scheduler, not upstream.

## 5. Worker recovery / backpressure / safe shutdown

- Worker recovery: f09 `ensure` already recovers stale locks and
  parsing-rows of dead generations (R14) — extended with the compile-events
  file (same generation scoping).
- Backpressure: when compile-wait queue exceeds N (default 8) the wrapper
  answers ACCEPTED with `queue_full: true` + retry-after instead of
  admitting (clients see honest state, never fabricated completion).
- CPU compatibility route: remains explicit-disclosure only (RC
  SUPPORTED_PROFILE_MATRIX contract); no silent fallback added by this
  design.
- Safe shutdown: existing RC stop-service (graceful stop + GPU release
  check); with COMPILING active, stop waits for the compile event to close
  (writes are atomic appends; .mxr files are written atomically by the EP —
  no torn-cache window observed; cache corruption risk on kill -9 remains
  disclosed as the recovery path = re-compile of the affected key).

## 6. Honest scope statement

This document is the R04R-08 design deliverable. Implementation = RC-lane
change (wrapper + hook extension + scheduler) scheduled after the R04R-09
P0–P5 measurements freeze targets; each clause above cites its evidence
source; none of §2/§4/§5 is claimed operational tonight.
