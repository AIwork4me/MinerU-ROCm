# FIN01.2 Experiment Preregistration

Frozen 2026-12-03, before any formal confirmation experiment. Sources: mission
order (MISSION_ORDER.md, verbatim), M00.1/M00.2 audit. Numeric acceptance
thresholds are **PROPOSED** until an independent reviewer approves them before
the corresponding confirmation run (ACCEPTANCE_CRITERIA.json).

## Audit summary (M00.1)

Repositories and their true state at freeze:

| Repo | Branch | HEAD | Remote sync | Notes |
| --- | --- | --- | --- | --- |
| AIwork4me/MinerU-ROCm | main | 5057cef | synced | engineering clone now at ../../ (Job root); open PRs #19 (upstream-readiness), #20 (rocmdoc v2, draft) — untouched |
| AIwork4me/Inclusive-JobBot | mission/fin01-2-mineru-four-tier-closure | efa05d4d | synced | predecessor FIN01.2-R lane; open PRs #34/#35 (FIN01.x) + 4 unrelated drafts — untouched |
| MinerU-ROCm mission branch | mission/mineru-windows-gfx1100-rocm102-production-rc | created from 5057cef | new | no name collision existed |
| IJB mission branch | mission/fin012-mineru-production-qualified-integration | created from efa05d4d | new | no name collision existed |

Reusable assets verified present: MinerU-ROCm eval configs + full historical
v1.6 results (pipeline 1651/1651 @e05eec32, vlm-vllm 1651/1651 @b75f7884, both
Linux), docs/hardware-matrix + benchmark-methodology + HANDOFF-windows-hip +
HANDOFF-windows-vlm-llamacpp, serve/run_vlm_llamacpp_windows.ps1, model_card
windows-hip variants; IJB .runtime/upstream/{MinerU-ROCm, radeon-ep,
llamacpp-b9892-win-hip}; radeon-ep strict harness dry-run HARNESS_READY
(gfx1100 DID 0x744C); b9892 official win-hip prebuilt admitted (R08b/R09/R10).
Not yet cloned: AIwork4me/OmniDocBench-ROCm (acquire at M05.1).
No GPU processes running at freeze; no conflicting active experiment.

## Historical classification (M00.2)

Successor classification of previously reported figures (evidence class per
order §M00.2; historical evidence unmodified):

| Reported item | Class | Basis |
| --- | --- | --- |
| Linux W7900 pipeline 86.48 / VLM 95.56 | HISTORICAL_REFERENCE | MinerU-ROCm results/omnidocbench/v1.6 run manifests, Linux, full 1651 |
| Windows gfx1151 pipeline 86.59 / VLM 95.46 | HISTORICAL_REFERENCE | gfx1151 community/first-party Windows-HIP runs; ineligible for gfx1100 claims (order §3) |
| Upstream anchor VLM 95.30 | HISTORICAL_REFERENCE | aligned to upstream README local-deployment table; community-verified, not official support |
| FIN01.1 ROCm sanity 11/11 | PHYSICAL_VERIFIED | re-executed fresh 2026-12-02 (F00_HW01) — must re-verify again at M01.2 under this mission |
| FIN01.1 AMDGPU EP components 5/8 GPU | PHYSICAL_VERIFIED (superseded scope) | B03 node-attributed; re-admission required under M02 contracts |
| FIN01.1 pipeline GPU models 3/8 | PHYSICAL_VERIFIED (superseded scope) | routing map; superseded by F03/F09 route |
| FIN01.1 agent-native 15/15 | SOFTWARE_VERIFIED | live flash-tier checks; re-run at M06 |
| FIN01.1 OCR admission 58/60 + XML 5/6 (63/66) | PHYSICAL_VERIFIED + governance exception | B07 ran without effective data-use authorization (F02); preserved as history, re-run gated at M11 |
| OCR Recognition 1.71x | PHYSICAL_VERIFIED (component-level) | fixed-shape batch; may never be cited as pipeline speedup (order §M07.2) |
| Cold parse P50 167.4s / P95 348.5s | HISTORICAL_REFERENCE | pre-F03-cache regime; root cause since removed; M07 re-measures |
| 2 scanned-contract timeouts | HISTORICAL_REFERENCE | slots 16/19; addressed by F03+queue repairs; regression-tested at M08 |
| doclib 137-item backlog | HISTORICAL_REFERENCE | root-caused (per-crop recompile + stale locks); M08.4 regression tests |
| A/B/C single-sample retrieval misses | HISTORICAL_REFERENCE | corrected by F09-abc normalized rerun (A=1.0, B/C=0.688 bounded-context loss); superseded by M06 arms |
| VLM HIP BLOCKED (FIN01.1 B04) | RESOLVED-BY-PREDECESSOR | official b9892 prebuilt admitted R08b/R09/R10 on gfx1100; formal qualification still required at M03 |
| Data authorization missing | UNVERIFIED/OPEN | registry 6× PENDING_REVIEW; reviewer NOT_ASSIGNED (MB-A01) |

## Frozen experiment design

1. **Objects**: MinerU 4.2.3 document engine (all actually-required learned
   components, discovered from source at M02.1 — denominator not pre-fixed at
   eight); VLM per M03.1 identity confirmation; engine binaries per MODEL_LOCK.
2. **Inputs**: OmniDocBench v1.6 full official roster frozen at M05.1
   (BENCHMARK_ROSTER); M06 synthetic+licensed evidence corpus; M11 FIN01.1
   roster re-run gated on authorization.
3. **Denominators**: frozen roster per arm; official missing-prediction policy;
   no subset-as-full, ever.
4. **Methods**: official v1.6 evaluator at pinned commit; all official metrics;
   arms Q0–Q4 with alias-proof for standard/advanced; A/B/C/D agent arms with
   fixed SLM tokenizer token counting.
5. **Thresholds**: ACCEPTANCE_CRITERIA.json (PROPOSED).
6. **Variables**: GPU_EXECUTION_PLAN.json frozen list.
7. **Stop conditions**: GPU_EXECUTION_PLAN.json; plus: any silent fallback ⇒
   arm halted; authorization gap ⇒ item BLOCKED, CPU/synthetic work continues.
8. **Invalidations**: identity changes (model/engine/evaluator/config) after a
   formal run invalidate affected arms and force re-execution; threshold
   loosening after a confirmation run begins is prohibited.

## Execution order (order §4)

M00 → M01 → M02/M03 → M04 → M05/M06/M07 → M08 → M09 → M10 → M11.
CPU-only work may parallel. Physical GPU work follows GPU_EXECUTION_PLAN
phase-wise under the standing order directive; owner decisions still required
for driver/toolchain system changes.
