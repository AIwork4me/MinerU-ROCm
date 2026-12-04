#!/usr/bin/env bash
# F02.5 — Full vs Skip four-arm matrix (FIN01.2 v1.8), preregistered in
# missions/FIN012/evidence/f02/FULL_VS_SKIP_EXPERIMENT_PLAN.json.
# Arms (one process per cell, interleaved small-first per arm):
#   T-A full cold x3 (rep1 namespace retained as C_full)
#   T-B skip cold x3 (rep1 namespace retained as C_skip)
#   T-C full warm x3 (reuse C_full; C1 carries 100-sample steady)
#   T-D skip warm x3 (reuse C_skip; D1 carries 100-sample steady)
#   T-X cross-policy diagnostic (ocr_det only; skip env vs C_full namespace)
#   cpu_ref once per model (warm C_full + CPU in-process)
set -u
cd "$(dirname "$0")/../.."
PY=/c/Users/Rocm/Desktop/Job/Inclusive-JobBot/.runtime/mineru/venv/Scripts/python.exe
LOG=missions/FIN012/evidence/f02/matrix_run.log
mkdir -p missions/FIN012/evidence/f02/raw
echo "=== F02 matrix start $(date -Is) ===" >> "$LOG"

run() { echo "[$(date -Is)] $*" >> "$LOG"; "$PY" -I scripts/r04r/f02_full_skip_probe.py "$@" >> "$LOG" 2>&1 \
        && echo "[$(date -Is)] OK $1" >> "$LOG" || echo "[$(date -Is)] FAIL $1 (bounded retry 1)" >> "$LOG"; }

DET_SHAPES="960x1344,1920x1088,2496x3456,4000x2816"   # small-first interleave
REC_SHAPES="48x640,48x1280,48x2560"
CR=C:/Users/Rocm/Desktop/Job/Inclusive-JobBot/.runtime/fin001/f02_caches

for MODEL in table_unet ocr_rec ocr_det seal_det; do  # table_cls completed in launch-1 (valid; fixed-shape introspection)
  if [ "$MODEL" = "ocr_rec" ]; then SH="$REC_SHAPES"; else SH="$DET_SHAPES"; fi
  if [ "$MODEL" = "table_cls" ] || [ "$MODEL" = "table_unet" ]; then SH=""; fi
  # cold reps interleaved full/skip; rep1 namespaces retained
  run --tag ${MODEL}_A1 --model $MODEL --mode cold --shapes "$SH" --cache-dir "$CR/C_full_${MODEL}"
  run --tag ${MODEL}_B1 --model $MODEL --mode cold --shapes "$SH" --cache-dir "$CR/C_skip_${MODEL}" --env MIGRAPHX_SKIP_BENCHMARKING=1
  run --tag ${MODEL}_A2 --model $MODEL --mode cold --shapes "$SH"
  run --tag ${MODEL}_B2 --model $MODEL --mode cold --shapes "$SH" --env MIGRAPHX_SKIP_BENCHMARKING=1
  run --tag ${MODEL}_A3 --model $MODEL --mode cold --shapes "$SH"
  run --tag ${MODEL}_B3 --model $MODEL --mode cold --shapes "$SH" --env MIGRAPHX_SKIP_BENCHMARKING=1
  # warm arms (C1/D1 carry the 100-sample steady state)
  run --tag ${MODEL}_C1 --model $MODEL --mode warm --shapes "$SH" --cache-dir "$CR/C_full_${MODEL}" --steady 100
  run --tag ${MODEL}_D1 --model $MODEL --mode warm --shapes "$SH" --cache-dir "$CR/C_skip_${MODEL}" --env MIGRAPHX_SKIP_BENCHMARKING=1 --steady 100
  run --tag ${MODEL}_C2 --model $MODEL --mode warm --shapes "$SH" --cache-dir "$CR/C_full_${MODEL}" --steady 10
  run --tag ${MODEL}_D2 --model $MODEL --mode warm --shapes "$SH" --cache-dir "$CR/C_skip_${MODEL}" --env MIGRAPHX_SKIP_BENCHMARKING=1 --steady 10
  run --tag ${MODEL}_C3 --model $MODEL --mode warm --shapes "$SH" --cache-dir "$CR/C_full_${MODEL}" --steady 10
  run --tag ${MODEL}_D3 --model $MODEL --mode warm --shapes "$SH" --cache-dir "$CR/C_skip_${MODEL}" --env MIGRAPHX_SKIP_BENCHMARKING=1 --steady 10
  # CPU reference (one pass, warm C_full)
  run --tag ${MODEL}_CPUREF --model $MODEL --mode cpu_ref --shapes "$SH" --cache-dir "$CR/C_full_${MODEL}" --steady 3
done

# cross-policy diagnostic: skip env against FULL-bench namespace (ocr_det only)
run --tag ocr_det_X1_skipenv_on_fullcache --model ocr_det --mode cross --shapes "$DET_SHAPES" --cache-dir "$CR/C_full_ocr_det" --env MIGRAPHX_SKIP_BENCHMARKING=1 --steady 10

echo "=== F02 matrix end $(date -Is) ===" >> "$LOG"
