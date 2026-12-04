#!/usr/bin/env bash
# Post-matrix chain: waits for the R04R-04 matrix to finish, then runs
# R04R-05 timing attribution + R04R-07 prewarm (skip-bench, isolated cache
# OUTSIDE the repo) + cache verification. P-arms are NOT auto-run (manual).
set -u
cd "$(dirname "$0")/../.."
LOG=missions/FIN012/evidence/r04r/ab/matrix_run.log
PY=/c/Users/Rocm/Desktop/Job/Inclusive-JobBot/.runtime/mineru/venv/Scripts/python.exe
CACHE=/c/Users/Rocm/Desktop/Job/Inclusive-JobBot/.runtime/fin001/r04r_prewarm_cache
CHAIN_LOG=missions/FIN012/evidence/r04r/chain_after_matrix.log
echo "[chain] waiting for matrix end marker $(date -Is)" >> "$CHAIN_LOG"
while ! grep -q "matrix end" "$LOG" 2>/dev/null; do sleep 30; done
echo "[chain] matrix ended $(date -Is); starting r04r05" >> "$CHAIN_LOG"
"$PY" scripts/r04r/r04r05_timing_attribution.py >> "$CHAIN_LOG" 2>&1
echo "[chain] r04r05 rc=$? $(date -Is); starting prewarm skip-bench" >> "$CHAIN_LOG"
powershell -NoProfile -ExecutionPolicy Bypass -File deploy/prewarm-mineru.ps1 \
  -CacheDir "C:\\Users\\Rocm\\Desktop\\Job\\Inclusive-JobBot\\.runtime\\fin001\\r04r_prewarm_cache" \
  -SkipBench >> "$CHAIN_LOG" 2>&1
echo "[chain] prewarm rc=$? $(date -Is); starting verify" >> "$CHAIN_LOG"
powershell -NoProfile -ExecutionPolicy Bypass -File deploy/verify-performance-cache.ps1 \
  -CacheDir "C:\\Users\\Rocm\\Desktop\\Job\\Inclusive-JobBot\\.runtime\\fin001\\r04r_prewarm_cache" \
  >> "$CHAIN_LOG" 2>&1
echo "[chain] verify rc=$? $(date -Is); chain complete" >> "$CHAIN_LOG"
