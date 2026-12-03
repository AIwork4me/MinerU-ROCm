# prewarm-mineru.ps1 - FIN01.2 R04R-07 offline prewarm (REAL implementation)
# Compiles the finite bucket inventory (det/seal 25 shapes, rec 18 width buckets)
# into a persistent AMDGPU EP MXR cache, then records ROOT04_CACHE_MANIFEST.json.
#
# Usage:
#   .\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache            # full benchmarking (best kernels)
#   .\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache -SkipBench # first-solution (fast prewarm)
#   .\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache -Models ocr_det
param(
    [Parameter(Mandatory = $true)][string]$CacheDir,
    [string]$Models = "ocr_det,seal_det,ocr_rec",
    [switch]$SkipBench,
    [string]$VenvPython = "C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe"
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$repo = Split-Path -Parent $MyInvocation.MyCommand.Directory
$engine = Join-Path $repo "scripts\r04r\r04r07_prewarm.py"
if (-not (Test-Path $VenvPython)) { throw "venv python not found: $VenvPython" }
if (-not (Test-Path $engine)) { throw "prewarm engine not found: $engine" }
New-Item -ItemType Directory -Force -Path $CacheDir | Out-Null

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$envArgs = @()
if ($SkipBench) { $envArgs = @("--skip-bench") }
& $VenvPython $engine --cache-dir $CacheDir --models $Models @envArgs
if ($LASTEXITCODE -ne 0) { throw "prewarm FAILED (exit $LASTEXITCODE)" }
$sw.Stop()
Write-Host ("PREWARM OK cache={0} policy={1} elapsed={2:n0}s" -f $CacheDir, $(if ($SkipBench) {"skip_benchmark"} else {"full_benchmark"}), $sw.Elapsed.TotalSeconds)
