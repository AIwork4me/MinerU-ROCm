# FIN01.2 Blockers (primary lane)

Inherited from FIN01.1 / FIN01.2-R unless noted. Status values: `OPEN`,
`MITIGATED`, `CLOSED`. Owner = who can remove the cause. These are mirrored in
MISSION_STATE.json `open_blockers`.

## MB-005 (inherits B-005) — No C++ toolchain on host

- Status: **CLOSED 2026-12-03** (order v1.1 §0.1 authorization; owner UAC consent)
- Evidence: VS2022 BuildTools 17.14.45 + MSVC 19.44.35230 v143 + WinSDK + CMake 3.31.6
  + Ninja 1.12.1 + AMD clang 24.0/hipcc 7.17.26434 (rocm102 wheels); TC01–TC05 ALL PASS
  incl. real HIP kernel on gfx1100 bitwise vs CPU; identity frozen in CPP_TOOLCHAIN_LOCK.json

No VS 2022 Build Tools / cmake / ninja / clang. The VLM lane is unblocked via
the official llama.cpp b9892 win-hip prebuilt (predecessor R08: bit-identical to
pinned binary). Still blocks: from-source llama.cpp builds, debug builds,
minimal reproducers for upstream EP issues (M02.3 candidates), any
source-modified engine verification.

**2026-12-03 update (order v1.1 continuation)**: owner authorized the install;
winget package identity verified (BuildTools 17.14.45, installer sha 310c13b8…);
two install attempts failed with exit 1602 — UAC secure-desktop consent not
granted (agent session token is filtered; UAC is fully enforced on this host
and must not be bypassed). Driver 26.11.2 package is downloaded + provenance-
verified and waits on the same elevation. Owner instructions:
`missions/FIN012/HOST_REMEDIATION_STATE.json` → `owner_interaction`.

## MB-010 (inherits B-010) — Driver outside official ROCm 10.2 matrix

- Status: **CLOSED 2026-12-03** (order v1.1 §0.1 authorization; owner UAC consent)
- Evidence: Adrenalin 26.11.2 WHQL installed from official CDN (package sha ffc3d36c…,
  Authenticode Valid/AMD), driver 32.0.32029.2010 ACTIVE and PERSISTED across controlled
  reboot; GPU Status OK; ROCm 10.2 physical re-verification PASS (sanity + 600s sustained);
  EP 8-point re-verification PASS; identity frozen in ENVIRONMENT_LOCK_V2 (rev 2).
  Rollback path not needed; rollback plan retained.

Host driver 32.0.21030.2001 (2025-09-25 WU WHQL). ROCm 10.2 matrix names
Adrenalin 26.11.2 (32.0.32029.2010). EP min driver (24.12.1) is satisfied; the
user-mode wheel lane works (sanity PASS, CPU parity 8.7e-07). Results depending
on official driver conformance stay CAVEATED/BLOCKED until updated. Must be
re-verified against the official ROCm 10.2 release pages at M01.1 (do not trust
historical version numbers).

## MB-011 (inherits B-011) — OS build newer than listed

- Status: OPEN (informational)

OS build 26300.9974 (26H2); ROCm 10.2 release notes list Windows 11 25H2.
Recorded gap; user-mode lane unaffected so far.

## MB-R04 — Layout model native access violation on AMDGPU EP

- Status: OPEN (upstream EP-side)

PP-DocLayoutV2: 0xC0000005 under EP partition/MIGraphX. Predecessor F04 froze a
causal map (differential + minimization + disable-all attribution). M02.2
ROOT-01 re-attacks under this mission; may need upstream EP fix. CPU-explicit
routing remains the disclosed interim.

## MB-R05 — FormulaNet rejected: "Shapes are not in standard layout"

- Status: OPEN (upstream EP-side)

PP-FormulaNet_plus-M: MIGraphX layout propagation rejects Loop/subgraph/
non-contiguous patterns. M02.2 ROOT-02.

## MB-R06 — SLANet rejected: "PARSE_TILE: dynamic shape is not supported"

- Status: OPEN (upstream EP-side)

slanet-plus dynamic Tile repeats. M02.2 ROOT-03.

## MB-A01 — Data-use authorization incomplete

- Status: OPEN
- Owner: independent data reviewer (NOT_ASSIGNED)

IJB contracts/FIN001/authorization registry: 6 decisions PENDING_REVIEW; F02
governance exception recorded for FIN01.1 B07. OmniDocBench v1.6 license and
per-artifact use terms must be re-verified at M05.1 before formal evaluation
predictions are generated. No real-dataset effective use without an effective
authorization decision.

## Constraint notes (not blockers)

- Inherited hygiene: `results/omnidocbench/v16/windows-hip/*` committed files on
  main carry local-identity (user_path) scan findings predating this branch
  (12 findings, verified pre-existing at 5057cef). Not modified here (historical
  evidence immutability); disposition decided at M09/M10 with owner visibility.
- Single physical GPU (RX 7900 XTX) shared across all arms; GPU_EXECUTION_PLAN
  governs scheduling. GPU time is authorized phase-wise by the mission order;
  owner decisions still required for system-level changes (driver, toolchain).
- GitHub reachability from this host is intermittent; pushes retried; `gh api`
  is the fallback route for reads.
