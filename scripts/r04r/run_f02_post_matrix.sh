#!/usr/bin/env bash
# F02 post-matrix chain — runs after run_f02_matrix.sh completes:
#   1. table_unet supplement cells (launch-2 unet cells failed pre-spec-fix)
#   2. F02.3 bucket parity (GPU, real pre/post processing)
#   3. F02.7-2.10 aggregation (scorecards, break-even, decision)
#   4. MINERU_TUNING_BEST_PRACTICES.json
#   5. cache lifecycle manifests + independent integrity verification
set -u
cd "$(dirname "$0")/../.."
PY=/c/Users/Rocm/Desktop/Job/Inclusive-JobBot/.runtime/mineru/venv/Scripts/python.exe
LOG=missions/FIN012/evidence/f02/post_matrix.log
CR=C:/Users/Rocm/Desktop/Job/Inclusive-JobBot/.runtime/fin001/f02_caches
echo "=== post-matrix chain start $(date -Is) ===" | tee -a "$LOG"

run() { echo "[$(date -Is)] $*" | tee -a "$LOG"; "$PY" -I "$@" >> "$LOG" 2>&1 && echo "[$(date -Is)] OK" | tee -a "$LOG" || echo "[$(date -Is)] FAIL (continue)" | tee -a "$LOG"; }

# 1. table_unet supplement (512x512, admission shape)
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_A1 --model table_unet --mode cold --shapes 512x512 --cache-dir "$CR/C_full_table_unet"
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_B1 --model table_unet --mode cold --shapes 512x512 --cache-dir "$CR/C_skip_table_unet" --env MIGRAPHX_SKIP_BENCHMARKING=1
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_A2 --model table_unet --mode cold --shapes 512x512
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_B2 --model table_unet --mode cold --shapes 512x512 --env MIGRAPHX_SKIP_BENCHMARKING=1
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_A3 --model table_unet --mode cold --shapes 512x512
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_B3 --model table_unet --mode cold --shapes 512x512 --env MIGRAPHX_SKIP_BENCHMARKING=1
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_C1 --model table_unet --mode warm --shapes 512x512 --cache-dir "$CR/C_full_table_unet" --steady 100
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_D1 --model table_unet --mode warm --shapes 512x512 --cache-dir "$CR/C_skip_table_unet" --env MIGRAPHX_SKIP_BENCHMARKING=1 --steady 100
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_C2 --model table_unet --mode warm --shapes 512x512 --cache-dir "$CR/C_full_table_unet" --steady 10
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_D2 --model table_unet --mode warm --shapes 512x512 --cache-dir "$CR/C_skip_table_unet" --env MIGRAPHX_SKIP_BENCHMARKING=1 --steady 10
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_C3 --model table_unet --mode warm --shapes 512x512 --cache-dir "$CR/C_full_table_unet" --steady 10
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_D3 --model table_unet --mode warm --shapes 512x512 --cache-dir "$CR/C_skip_table_unet" --env MIGRAPHX_SKIP_BENCHMARKING=1 --steady 10
run scripts/r04r/f02_full_skip_probe.py --tag table_unet_CPUREF --model table_unet --mode cpu_ref --shapes 512x512 --cache-dir "$CR/C_full_table_unet" --steady 3

# 2. bucket parity (F02.3)
run scripts/r04r/f02_bucket_parity.py

# 3. aggregation (F02.7-2.10)
run scripts/r04r/f02_aggregate.py

# 4. machine-readable best practices (F03)
run scripts/r04r/f02_best_practices_json.py

# 5. cache lifecycle manifests + integrity verification (F04.1/F04.2)
run scripts/r04r/f02_cache_lifecycle.py

echo "=== post-matrix chain end $(date -Is) ===" | tee -a "$LOG"
