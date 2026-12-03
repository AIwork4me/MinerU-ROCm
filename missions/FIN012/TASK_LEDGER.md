# FIN01.2 Task Ledger (MinerU-ROCm primary lane)

Primary repository ledger. Consumer-side (Inclusive-JobBot) ledger entry mirrors this.
Status values: `pending`, `in_progress`, `done`, `blocked`. Verdicts: `PASS`,
`PARTIAL`, `FAIL`, `BLOCKED`, `NOT_RUN`, `REVIEW_PENDING`.

## P0 — Platform Closure & Authorized Host Remediation (order v1.1 continuation)

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| P0.00 | Pre-change safety: GPU lease, environment snapshot, recovery prep, resume files | done | PASS | GPU_MAINTENANCE_LEASE.json, HOST_PRE_CHANGE_SNAPSHOT.json, HOST_REMEDIATION_PLAN.md, HOST_ROLLBACK_PLAN.md, HOST_REMEDIATION_STATE.json, HOST_REMEDIATION_RESUME.md |
| P0.01a | Toolchain discovery + winget package identity + provenance | done | PASS | snapshot cpp_toolchain section; winget log (17.14.45, installer sha 310c13b8…) |
| P0.01b | Install VS2022 BuildTools + VCTools workload | done | PASS (attempt 3, owner UAC consent; TC01-TC05 all PASS; MB-005 CLOSED) | CPP_TOOLCHAIN_INSTALLATION.json, CPP_TOOLCHAIN_LOCK.json, HIP_COMPILER_QUALIFICATION.json |
| P0.01c | TC01-TC05 qualification | done | PASS (5/5; TC05 HIP kernel gfx1100 bitwise vs CPU; final TC05 recheck rides P0.04) | toolchain_qual/results/CPP_TOOLCHAIN_QUALIFICATION.json |
| P0.02a | Driver 26.11.2 official requirements re-verified live + package acquired + provenance | done | PASS | AMD_DRIVER_OFFICIAL_REQUIREMENTS.json, AMD_DRIVER_PACKAGE_PROVENANCE.json (sha ffc3d36c…, Authenticode Valid AMD, 26.11.2.0) |
| P0.02b | Driver install + controlled reboot + post-verify | done | PASS (installed w/ documented switches; persisted across reboot; multi-source verify; MB-010 CLOSED) | AMD_DRIVER_INSTALLATION_LOG.json, AMD_DRIVER_POST_REBOOT_VERIFICATION.json |
| P0.03 | ENVIRONMENT_LOCK_V2 freeze + impact matrix | done | PASS (rev 2 frozen, redaction re-freeze per A05; 9 areas dispositioned) | ENVIRONMENT_LOCK_V2.json, PLATFORM_CHANGE_IMPACT_MATRIX.json |
| P0.04a | ROCm requalification | done | PASS (sanity all-PASS + 600s sustained 813.47 it/s bitwise, 0 err) | M01_PLATFORM_PREFLIGHT.json + M01_ROCM102_SANITY.json (V2 run) |
| P0.04b | EP 8-point requalification | done | PASS (8/8) | M01_AMDGPU_EP_VERIFICATION.json (V2 run) |
| P0.04c | ONNX admission re-run + A06 driver-delta | done | PARTIAL 5/8 (3 failures persist identically; driver exonerated; P2 disposition) | M02_COMPONENT_ADMISSION.json, A06_DRIVER_DELTA_CONTROLLED_COMPARISON.json |
| P0.04d | VLM re-admission (oracle + telemetry) | done | PARTIAL honest (engine lane PASS; roster 5 PASS / 4 NOT_ASSESSABLE / 2 FAIL_CONTENT; findings recorded; decode design to M05.2) | M03_VLM_VERIFICATION.json, C02_PHASE2_FINDINGS.json |
| P0.04e | TC05 recheck on new platform | done | PASS (bitwise 0.0) | toolchain_qual/results/CPP_TOOLCHAIN_QUALIFICATION.json |
| P0 close | FIN012_PLATFORM_REMEDIATION_COMPLETE | done | DECLARED | FIN012_PLATFORM_REMEDIATION_COMPLETE.json |

## M00 — Historical Audit & Scientific Preregistration

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| M00.1 | Repository audit: git state, remote HEADs, open PRs (#19/#20 MinerU-ROCm; #34/#35 IJB + 4 drafts), branch-collision check (delivery branch names free), CI, AGENTS.md, reusable assets inventory | done | PASS | missions/FIN012/EXPERIMENT_PREREGISTRATION.md §audit |
| M00.2 | Historical FIN01.1/FIN01.2-R result re-verification & classification (PHYSICAL_VERIFIED / SOFTWARE_VERIFIED / HISTORICAL_REFERENCE / AUTHOR_REPORTED / UNVERIFIED / BLOCKED / NOT_RUN) | done | PASS | missions/FIN012/EXPERIMENT_PREREGISTRATION.md §classification |
| M00.3 | Freeze experiment design: 12 governance artifacts (order, state, ledger, blockers, prereg, acceptance PROPOSED, roster, model lock, environment lock, evidence contract, GPU plan, data authorization) | done | FROZEN (thresholds PROPOSED; independent approval NOT_ASSIGNED) | missions/FIN012/ |

## M01 — Windows ROCm 10.2 Physical Platform Closure

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| M01.1 | Official platform preflight (OS, PCI IDs, gfx1100, DXGI LUID, HIP identity, VRAM, driver, ROCm/HIP/WinML/EP/MIGraphX/ORT/torch/VS/cmake versions); B-005/B-010 re-verified against official ROCm 10.2 pages (live fetch) | done | PASS (author-executed REVIEW_PENDING; MB-010/MB-011 stand; EP-internal MIGraphX 7.15.2611.126 vs SDK 2.19.0 recorded) | evidence/m01/M01_PLATFORM_PREFLIGHT.json, M01_OFFICIAL_REQUIREMENTS.json |
| M01.2 | ROCm physical capability re-verification (FP32/FP16/BF16 GEMM, Conv2D, SDPA, alloc, kernels, CPU parity, repeats, 10-min sustained, DLL+SHA256 map) | done | PASS (11/11 fresh run + sustained 493184 iters @822/s, 0 errors, bitwise-repeatable) | evidence/m01/M01_ROCM102_SANITY.json |
| M01.3 | AMDGPU EP verification (8 points) | done | PASS (catalog separately-reported empty by design; direct registration; DXGI identity; node-attributed; CPU parity bitwise 0.0; 4-session; 5x restart identical digest cce076fe…; negative structured rejection) | evidence/m01/M01_AMDGPU_EP_VERIFICATION.json |

## M02 — Complete MinerU ONNX GPU Enablement

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| M02.1 | Source-level execution graph (per-model graph inspection: nodes/ops/dynamic-dims/Loop-Tile flags; call sites; tier routing; denominator scan) + MODEL_LOCK hard freeze | done | PASS (author-executed REVIEW_PENDING; no ninth learned model found by literal scan) | evidence/m02/M02_EXECUTION_MAP.json |
| M02.2 | Root-cause program: ROOT-01 layout AV, ROOT-02 FormulaNet layout, ROOT-03 SLANet Tile, ROOT-04 dynamic-shape recompile (cache/snap already proven in predecessor; formalize) | pending | NOT_RUN | |
| M02.3 | Component admission battery re-run under frozen contracts | done | PARTIAL 5/8 EP PASS (ocr_det 7.4e-4 / ocr_rec 5.9e-6 / seal_det 1.4e-7 / table_cls 1.5e-8 / table_unet bitwise; all AMDGPU-node-attributed); layout/mfr/slanet BLOCKED upstream EP-side, CPU-explicit disclosed | evidence/m02/M02_COMPONENT_ADMISSION.json |
| M02.3b | Red-to-green verification per fix (10-step chain) + upstream issue/PR candidates | pending | NOT_RUN (no in-mission fix yet; upstream disposition at M02.2) | |

## M03 — VLM Native ROCm 10.2 HIP Enablement

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| M03.1 | Confirm MinerU 4.2.3 VLM identity from official source | done | PASS (registry.py: llama-cpp engine = jinzhenj/MinerU2.5-Pro-2605-1.2B-GGUF, exact file match to on-disk set; hashes pinned in MODEL_LOCK) | missions/FIN012/MODEL_LOCK.json |
| M03.2 | Windows HIP lane on gfx1100 under frozen contracts | done | PASS (sha gates + ROCm0 device probe + DLL provenance; identity bound to MODEL_LOCK) | evidence/m03/M03_VLM_VERIFICATION.json |
| M03.3 | GPU residency verification | done | PASS (device+DLL+VRAM 2.25GB+image-token prompts; CPU differential cited from predecessor R09 decode 3.63x) | evidence/m03/M03_VLM_VERIFICATION.json |
| M03.4 | VLM functional verification (13 scenarios) | done | PASS 13/13 + boundary observation (engine long-context OK; model EOS-degenerates on distractor filler — recorded per order) | evidence/m03/M03_VLM_VERIFICATION.json |

## M04 — Complete Pipeline Integration (MINERU_EXECUTION_MAP.json: flash/basic/standard/advanced; CLI/API/service/doclib/agent gateway) | pending | NOT_RUN | |

## M05 — FULL OmniDocBench v1.6 Official Quality Alignment

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| M05.1a | Official dataset acquisition + identity freeze | done | PASS (official HF repo @ d386947f7fc3bafdcd756c8485845a2f43a19875 'add v1.6'; 1651/1651 pages, 0 missing, every image sha256-hashed; GT OmniDocBench.json sha a45cd84b04ad8b79… 42,208,096 B; languages en 755 / zh-Hans 765 / zh-Hant 13 / mixed 116 / other 2; 10 source categories; hard subsets equation 100 layout 99 table 97 + v1.5 carryover 1355; historical anchor 1651 matched exactly; historical revision 2b161d0 unmatched-recorded) | evidence/m05/DATASET_IDENTITY.json |
| M05.1b | Evaluator identity freeze | done | PASS (official evaluator = opendatalab/OmniDocBench@2b161d010d2e3aff77a0edef359ea3a6411d23cd GitHub, full sha API-verified; engine 0.3.2 wheel sha a6e1d97d… wraps it; metrics text/Edit + order/Edit + table/TEDS + formula/CDM frozen; missing-prediction policy = official pdf_validation.py, engine records failed_pages, never silently skipped; 2b161d0-vs-d386947f reconciliation recorded) | evidence/m05/EVALUATOR_IDENTITY.json |
| M05.2 | Formal experiment matrix Q0-Q4 (CPU ref, AMDGPU EP, HIP VLM, same-model independent ref if obtainable); standard/advanced alias-vs-distinct proof | pending | NOT_RUN | |
| M05.3 | Full prediction regeneration per arm (per-page IDs, hashes, identities, latency, failures, retries, VRAM, manifest) | pending | NOT_RUN | |
| M05.4 | Official metric computation (all v1.6 metrics + category/language/failure breakdowns) | pending | NOT_RUN | |
| M05.5 | Quality alignment gate (coverage 100%, delta >= -0.5 pp vs strictly comparable reference; PROPOSED) | pending | NOT_RUN | |
| M05.6 | Divergence root-cause analysis + final-config re-evaluation | pending | NOT_RUN | |

## M06 — Agent-first Capability & Evidence Qualification (atlas, typed gateway, >=300 frozen evidence tasks, A/B/C/D arms, coverage controller, 2B SLM consumer validation) | pending | NOT_RUN | |

## M07 — Performance Engineering (profile breakdown, before/after optimizations, SLA targets PROPOSED) | pending | NOT_RUN | |

## M08 — Production Stability (1h/8h/24h soak, concurrency 1/2/4/8, fault injection >=23 classes, recovery, stability gate PROPOSED) | pending | NOT_RUN | |

## M09 — Independent Assurance & Evidence Trust (FIN01.1 credibility-defect repair, independent evaluation, negative controls, FINAL_EVIDENCE_INDEX.json, REVIEW_PENDING discipline) | pending | NOT_RUN | |

## M10 — Developer Experience & Release Candidate (one-command scripts, clean install, README 15 sections, RC manifest/SBOM/locks) | pending | NOT_RUN | |

## M11 — Inclusive-JobBot FIN-001 Consumer Integration (versioned dependency, typed contract, 60+6 re-run preserved as new version, FIN012_MINERU_CONSUMER_HANDOFF.md) | pending | NOT_RUN | |

## Running verdicts

None issued. All gates NOT_RUN except G00 IN_PROGRESS. Predecessor evidence is
context, not credit.

## W — Overnight Mission v1.0 (order received in chat 2026-12-03 21:32 +0800)

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| W00.0 | Order recorded verbatim + OVERNIGHT_TASK_DAG.json | done | PASS | MISSION_ORDER_OVERNIGHT_V1_0.md (sha d5ad384b…), OVERNIGHT_TASK_DAG.json |
| W00.1 | State reconciliation (6 items: A12-matrix sync, dataset-vs-evaluator revision disambiguation, source-build equivalence scope, segmentation designed-not-implemented, profile separation, independent-review sync incl. stale-A03 removal) | done | PASS | W00_STATE_RECONCILIATION.json; MISSION_STATE.json/BLOCKERS.md updated |
| W00.2 | Authorization preflight via REAL loader | done | BLOCKED-VERIFIED (gate DENIED fail-closed on 3 axes; FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION; no formal-data inference) | IJB evidence/FIN001/FIN012_FULL/OVERNIGHT_AUTH_PREFLIGHT.json; OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md |
| W00.3 | PROFILE-A/B/C freeze | done | FROZEN | EXECUTION_PROFILES.json |
| W01 | Full OmniDocBench v1.6 (Q3c 1651 pages + matrix) | blocked | BLOCKED (authorization; resume entry in OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md) | — |
| W02 | Deterministic token-budget segmentation (v1.4 A17) | done | PASS (see note) — attempts 1-4 ledgered; final: C3 per-page protocol coverage 1.0 AND fields 1.0 on ALL 8 docs 1..64p incl. cross-page table, 64p supplemental contract, 32p bankflow; original max_context scenario red->green; single-page-per-turn material finding (A12 multi_page reclassified); controller unit-tested (determinism/span-aware/merge/bands/coverage) | IJB evidence/FIN001/FIN012_FULL/W02_SEGMENTATION/ (W02_REPORT.md, W02_SEGMENTATION_RESULT.json, 4 attempt ledgers, FINDING_SINGLE_PAGE_PER_TURN.md) |
| W03 | Four-tier execution map FINAL (A18/A19) | done | PARTIAL — python-api + gateway cells evidenced; CLI cells FAIL (GBK subprocess decode + CLI server-check vs jammed managed queue — rerun pending); standard tier VLM lane booted via R10-proven hook | IJB evidence/FIN001/FIN012_FULL/W03_EXECUTION_MAP/MINERU_EXECUTION_MAP_FINAL.json |
| W04L1 | Agent-first 300-task Layer-1 deterministic qualification | done | PARTIAL-EXECUTED (320 allocated x 4 arms; 132 executed/arm on cutoff-parsed docs, 188 NOT_RUN preserved; A 65.2% complete @572tok / B 37.9% @226tok w/673 foreign hits / C 24.2% (API head-read limitation) / D 46.2% zero-contamination + 25 valid abstentions; D-vs-A token saving -10.5% — honest refutation on short-doc subset; long-doc advantage untestable — most long docs unparsed at cutoff) | IJB evidence/FIN001/FIN012_FULL/W04_AGENT_FIRST/ (LAYER1_SCORE.json, AGENT_FIRST_ABCD_RESULTS.jsonl, PARSE_INDEX.json, PARSE_DRIVER_LOG.jsonl) |
| W04L2 | Real 2B SLM consumer experiment | blocked | BLOCKED (SLM GPU physical-experiment authorization + admission) | — |
| W05 | MinerU RC (PROFILE-B engineering candidate) | pending | NOT_RUN | — |
| W06 | ROOT-01/02/03/04 bounded | done | PARTIAL — ROOT-01 real-input probe: EP session compiles OK on full production graph, feeds incomplete (im_shape+scale_factor required) => INCOMPLETE_FEEDS_NO_AV_VERDICT (next-session entry point recorded); ROOT-02 phase-attribution probe delivered not run (window); ROOT-03 unchanged (patch uncompiled, no MIGraphX build env); ROOT-04 pathology RE-CONFIRMED live (cold per-shape compiles 1-27min dominated the night's parse queue) | IJB evidence/FIN001/FIN012_FULL/W06_ROOT/ + scripts/fin001/hw/ |
