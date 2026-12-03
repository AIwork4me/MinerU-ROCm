# FIN012 MinerU Consumer Handoff — Inclusive-JobBot (DRAFT, RC 1.1.0-rc.1)

Status: HYBRID_ENGINEERING_RC. This handoff becomes a GO only after the
independent quality acceptance that is deliberately outside tonight's
authority (order W05.6/W09).

## What Finance JobBot consumes

- **Pin**: immutable git commit on
  `mission/mineru-windows-gfx1100-rocm102-production-rc` (bound in RC_SEAL).
  No source copying (order W05.3 prohibition).
- **Surface**: Typed Document Gateway (API_CONTRACT.md):
  documents.find/parse/search/read/inspect/status.
- **Runtime**: PROFILE-B (SUPPORTED_PROFILE_MATRIX.md): AMDGPU EP for
  ocr_det/ocr_rec/seal_det/table_cls/table_unet (GPU), CPU-explicit
  layout/mfr/slanet (disclosed on every artifact), Native HIP VLM
  (prebuilt b9892) for standard/advanced recognition under the frozen
  generation contract.
- **Long documents**: W02 token-budget segmentation controller
  (per-page protocol; reliable operation to 64+ pages demonstrated on
  synthetic workload; see W02 report).

## Integration steps (consumer side)

1. `deploy/setup-windows.ps1` (isolated venv, no system changes).
2. `deploy/check-environment.ps1` — identity green.
3. `deploy/start-service.ps1 [-WithVLM]`.
4. `deploy/smoke-test.ps1 -Tier basic` — first parse + evidence bindings.
5. Contract tests against API_CONTRACT.md schemas (IJB side harness).
6. `deploy/run-agent-demo.ps1 -ConsumerRepo <IJB>` — FIN-001 demo.
7. `deploy/stop-service.ps1`; restart recovery verified.

## Evidence guarantees carried into FIN-001

Every evidence item binds source sha256 + parse artifact sha256 +
parser_version + tier + page/block/bbox + raw/normalized values +
validation/coverage status (API_CONTRACT.md). Deterministic business
computations (Decimal, versioned rules) stay on the JobBot side.

## Open items blocking GO

- Formal OmniDocBench v1.6 quality (authorization DENIED at preflight —
  reviewer actions documented).
- 24h stability + full performance qualification (W07/W08).
- Layer-2 SLM consumer experiment (physical authorization).
- Independent review of tonight's Layer-1 results.
