# OVERNIGHT_RESUME — FIN01.2 Overnight Mission v1.0

Live state doc for fresh-session resume. Updated at checkpoints; final
update at Wave-5 seal. Local time anchor: run started 2026-12-03 21:34
+0800, window ends 2026-12-04 ~07:34 (+0800), finalization from ~07:04.

## Repos

- MinerU-ROCm `mission/mineru-windows-gfx1100-rocm102-production-rc`
  — HEAD moves during the run; see git log `fin012-overnight-*`.
- Inclusive-JobBot `mission/fin012-mineru-production-qualified-integration`
  — same pattern.
- GitHub intermittently unreachable tonight; local commits are the
  checkpoint of record until pushes land (retry; never discard).

## Wave state

- W00 DONE (order verbatim sha d5ad384b…; DAG; reconciliation; REAL auth
  gate DENIED → FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION; PROFILE-A/B/C
  frozen).
- W01 BLOCKED (authorization; resume via
  OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md §5-6).
- W02 attempts 1-2 sealed+pushed; attempt 3 (per-page protocols) running
  at this update — remaining: contract_64p arms; then attempt 4 (crosstab
  rerun with per-turn budget fix, `--docs w02_crosstab_08p`); then
  `w02_report.py`.
- W04 Layer 1: roster(320)+oracle frozen+pushed; runner ready;
  NEXT: `overnight_gpu_chain.sh` (doclib ensure → parse → W03 → demo),
  then `w04_layer1_run.py --arms A B C D` + `--score`.
- W05 RC packaging DONE+pushed (RC 1.1.0-rc.1); RC_SEAL commit binding at
  closure.
- W06 probes written (ROOT-01 real-input, ROOT-02 phase attribution) —
  run after Layer-1 (GPU sequence).
- W08 1h gate runner ready — launch AFTER Layer-1 arms (clean load).

## Resume commands (fresh session, in order)

1. `cd Inclusive-JobBot && tail evidence/FIN001/FIN012_FULL/W02_SEGMENTATION/attempt3/stdout.log`
   (attempt 3 state) — if incomplete: rerun
   `.runtime/mineru/venv/Scripts/python.exe -I scripts/fin001/w02_attempt3_protocol.py`
   (ledger appends; report takes last row per doc/arm).
2. crosstab rerun:
   `…python.exe -I scripts/fin001/w02_attempt3_protocol.py --docs w02_crosstab_08p`
3. `…python.exe -I scripts/fin001/w02_report.py`
4. `bash scripts/fin001/overnight_gpu_chain.sh`
5. `…python.exe -I scripts/fin001/w04_layer1_run.py --arms A B C D && … --score`
6. `…python.exe -I scripts/fin001/w08_one_hour_gate.py --duration-min 60`
   (during it: ROOT probes
   `scripts/fin001/hw/root01_realinput_repro.py`,
   `scripts/fin001/hw/root02_phase_attribution.py` — NOTE these need GPU;
   run them BEFORE the gate instead if sequencing matters)
7. Morning reports (CN+EN) from MORNING_REPORT_DRAFT_CN.md; update
   ledgers/MISSION_STATE/BLOCKERS; RC_SEAL; sensitive scan; commit; push
   (retry while GitHub flaps); verify remote HEADs.

## Non-negotiables carried

No formal-dataset inference (gate DENIED); no SLM GPU inference; failures
preserved; attempts sealed per config-change protocol; denominators never
shrink.
