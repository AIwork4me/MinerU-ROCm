#!/usr/bin/env bash
# R04R-04 — full causal A/B matrix on PLATFORM_REVISION_2 (FIN01.2 v1.6).
# Arms per order R04R-04; every arm = independent process, isolated cache state.
#   A  default cold (6 F03 shapes)          x3 reps  (both models)
#   B  MIOPEN_FIND_MODE=FAST (neg. control) x3 reps  (ocr_det, 64x64)
#   C  MIOpen pre-tuned DB                  NOT_APPLICABLE (no MIOpen on EP path; R04R-01)
#   D  MIOpen kernel cache                  NOT_APPLICABLE (same)
#   E  MIGRAPHX_SKIP_BENCHMARKING=1 cold    x3 reps  (both models)
#   F  persistent MXR warm (cross-process)  x3 reps  (both models; cache populated once)
#   G  combined: skip-bench + warm MXR      x3 reps  (both models; cache populated once)
set -u
cd "$(dirname "$0")/../.."
PY=/c/Users/Rocm/Desktop/Job/Inclusive-JobBot/.runtime/mineru/venv/Scripts/python.exe
SHAPES="960x960,736x1280,512x640,224x2240,1920x1088,64x64"
LOG=missions/FIN012/evidence/r04r/ab/matrix_run.log
mkdir -p missions/FIN012/evidence/r04r/ab/caches
echo "=== matrix start $(date -Is) ===" >> "$LOG"

run() { echo "[$(date -Is)] $*" >> "$LOG"; "$PY" scripts/r04r/r04r04_causal_probe.py "$@" >> "$LOG" 2>&1; }

for MODEL in ocr_det seal_det; do
  # --- F: populate persistent cache once (cold), then 3 warm restarts ---
  FCACHE=$(pwd)/missions/FIN012/evidence/r04r/ab/caches/${MODEL}_F
  rm -rf "$FCACHE"; mkdir -p "$FCACHE"
  run --tag ${MODEL}_F_populate --model $MODEL --shapes "$SHAPES" --cache-dir "$FCACHE"
  for i in 1 2 3; do
    run --tag ${MODEL}_F_warm$i --model $MODEL --shapes "$SHAPES" --cache-dir "$FCACHE"
  done

  # --- G: populate with skip-bench (fast cold), then 3 warm restarts w/ skip-bench ---
  GCACHE=$(pwd)/missions/FIN012/evidence/r04r/ab/caches/${MODEL}_G
  rm -rf "$GCACHE"; mkdir -p "$GCACHE"
  run --tag ${MODEL}_G_populate --model $MODEL --shapes "$SHAPES" --cache-dir "$GCACHE" --env MIGRAPHX_SKIP_BENCHMARKING=1
  for i in 1 2 3; do
    run --tag ${MODEL}_G_warm$i --model $MODEL --shapes "$SHAPES" --cache-dir "$GCACHE" --env MIGRAPHX_SKIP_BENCHMARKING=1
  done

  # --- A: default cold x3 (fresh cache each) ---
  for i in 1 2 3; do
    run --tag ${MODEL}_A$i --model $MODEL --shapes "$SHAPES"
  done

  # --- E: skip-benchmarking cold x3 (fresh cache each) ---
  for i in 1 2 3; do
    run --tag ${MODEL}_E$i --model $MODEL --shapes "$SHAPES" --env MIGRAPHX_SKIP_BENCHMARKING=1
  done
done

# --- B: MIOPEN_FIND_MODE=FAST negative control x3 (64x64) ---
for i in 1 2 3; do
  run --tag B${i}_MIOPENFAST --model ocr_det --shapes 64x64 --env MIOPEN_FIND_MODE=FAST
done

echo "=== matrix end $(date -Is) ===" >> "$LOG"
