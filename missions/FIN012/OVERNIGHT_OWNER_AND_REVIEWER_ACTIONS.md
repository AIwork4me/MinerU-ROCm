# OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS

Generated 2026-12-03 ~22:05 +0800 per Overnight Mission v1.0 §4 W00.2.
Status marker: **FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION** (real gate invocation,
fail-closed honored — no formal-data inference was executed tonight).

Evidence: Inclusive-JobBot `evidence/FIN001/FIN012_FULL/OVERNIGHT_AUTH_PREFLIGHT.json`
(loader `src/fin01/authorization.py::gate_use`, registry sha256 recorded in-file).

---

## 1. What is missing (exact, machine-verified)

The real authorization gate denies OmniDocBench-v1.6 for evaluation use on three
independent fail-closed axes:

| # | Axis | Current value | Required value |
|---|---|---|---|
| 1 | Registry `review_status` | `DRAFT_READY` | `INDEPENDENTLY_REVIEWED` |
| 2 | Admission-registry record for `OmniDocBench-v1.6` | absent | present, ADMITTED, privacy-assessed |
| 3 | Authorization decision `decision_status` | `EFFECTIVE_SCOPE_LIMITED` | `APPROVED` with reviewer identity ≠ author, `independent_of_author: true`, non-DRAFT license assessment |

Additionally, independent **reviewer identity is NOT_ASSIGNED** across the
campaign (A04 review package is prepared and waiting).

## 2. Artifacts awaiting approval (exact SHA256)

| Artifact | Identity | SHA256 |
|---|---|---|
| OmniDocBench v1.6 ground truth `OmniDocBench.json` | HF dataset rev `d386947f7fc3bafdcd756c8485845a2f43a19875` ("add v1.6"), 42,208,096 B, 1651/1651 pages | `a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496` |
| Dataset snapshot digest bound in registry decision #2 | same revision | `4f96301809f2afdc65aad3f16add56b602f3b120ad8d16a0148cea74b5b2ad50` |
| Official evaluator | GitHub `opendatalab/OmniDocBench@2b161d010d2e3aff77a0edef359ea3a6411d23cd` (commit; NOT a dataset revision — disambiguated in W00_STATE_RECONCILIATION.json) | commit id as stated; engine wheel 0.3.2 sha `a6e1d97d…` (EVALUATOR_IDENTITY.json) |
| Authorization registry | `contracts/FIN001/authorization/DATA_USE_AUTHORIZATION_REGISTRY.json` (IJB) | recorded inside preflight evidence |
| A04 reviewer package | IJB evidence/FIN001/FIN012_FULL + registry notes | see registry `notes` 2026-12-03 A04 entry |

## 3. Evaluation purpose to approve

`internal_research_evaluation` — FIN01.2 M05 formal quality arms (Q0–Q4),
OmniDocBench v1.6 FULL 1651 pages, evaluation-only, no redistribution,
pinned dataset revision + evaluator commit, per-product-profile separation
(PROFILE-A standalone VLM first per Overnight order W01.3).

## 4. Review process (what the reviewer must do)

1. Assign an independent reviewer identity (≠ authoring sessions; recorded in
   the registry `reviewer` block of each decision).
2. Verify the A04 package: dataset provenance (official HF repo, pinned
   revision), Apache-2.0 upstream license note + HF-card license-tag absence
   disclosure, per-page roster digests, evaluator commit + wheel digests.
3. Add the OmniDocBench-v1.6 admission record (license verified, privacy
   assessed, `internal_research_evaluation: ALLOWED`).
4. Move the OmniDocBench-v1.6 authorization decision to `APPROVED` and the
   registry `review_status` to `INDEPENDENTLY_REVIEWED`.
5. (Separate, non-blocking tonight) the 6 PENDING_REVIEW FIN011-roster
   decisions for M11.3 consumer re-run.

## 5. Ready-to-run commands (post-authorization)

```powershell
# 0) re-run the preflight (must print allowed=True on all axes)
cd <IJB repo>; python -I -c "import json,sys; sys.path.insert(0,'src'); from fin01.authorization import gate_use; reg=json.load(open('contracts/FIN001/authorization/DATA_USE_AUTHORIZATION_REGISTRY.json',encoding='utf-8')); print(gate_use(reg, json.load(open('contracts/FIN001/authorization/DATA_USE_ADMISSION_REGISTRY.json',encoding='utf-8')), 'OmniDocBench-v1.6', 'internal_research_evaluation', 'a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496'))"

# 1) W01.2 runner preflight on SYNTHETIC docs (no formal data), then
# 2) W01.3/Q3c launch: PROFILE-A, 1651/1651 pages, per-page ledger +
#    FULL_BENCHMARK_PROGRESS.json, then W01.5 official scoring at pinned
#    evaluator 2b161d0.
```

## 6. Resume entry

`missions/FIN012/OVERNIGHT_RESUME.md` (MinerU-ROCm) + this file. The overnight
DAG carries W01 as BLOCKED with the dependency string naming the three axes
above; once the gate returns allowed=True, W01 unblocks without any state
surgery.

## 7. What continued despite the block (no owner action needed)

Synthetic-lane engineering only: W02 segmentation, W04 Layer-1 deterministic
tool qualification, W03 execution map, W05 RC packaging, W06 bounded ROOT
research — all on synthetic/authorized inputs per order §14 Wave-1 DENIED
branch. No formal dataset page was read tonight; no GPU formal-benchmark
phase ran.
