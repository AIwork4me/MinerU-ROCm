# prewarm-mineru.ps1 - FIN01.2 R04R-07 offline prewarm (REAL implementation)
# Compiles the finite bucket inventory (det/seal 25 shapes, rec 18 width buckets)
# into a persistent AMDGPU EP MXR cache, then records ROOT04_CACHE_MANIFEST.json.
#
# Usage:
#   .\prewarm-mineru.ps1 -CacheDir D:\mineru\migx_cache                 # measured policy (TUNING_POLICY_DECISION.json)
#   .\prewarm-mineru.ps1 -CacheDir ... -Resume                          # skip already-done buckets
#   .\prewarm-mineru.ps1 -CacheDir ... -ProgressOnly                    # plan only, no GPU
#   .\prewarm-mineru.ps1 -CacheDir ... -Models ocr_det
#   .\prewarm-mineru.ps1 -CacheDir ... -SkipBench                       # legacy uniform skip (recorded as such)
param(
    [Parameter(Mandatory = $true)][string]$CacheDir,
    [string]$Models = "ocr_det,seal_det,ocr_rec",
    [switch]$SkipBench,
    [string]$Policy = "",
    [switch]$Resume,
    [switch]$ProgressOnly,
    [string]$VenvPython = ""   # auto-discovered when empty (F04.4)
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$repo = Split-Path -Parent $PSScriptRoot

# ---- runtime discovery (F04.4: no absolute-path dependency) ----
function Find-MineruPython {
    param([string]$Explicit)
    if ($Explicit -and (Test-Path $Explicit)) { return $Explicit }
    $candidates = @(
        (Join-Path $repo ".venv\Scripts\python.exe"),
        "C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe",
        "$env:USERPROFILE\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe"
    )
    foreach ($c in $candidates) { if (Test-Path $c) { return $c } }
    $g = Get-Command python -ErrorAction SilentlyContinue
    if ($g) { return $g.Source }
    throw "no python runtime found; pass -VenvPython explicitly"
}
$py = Find-MineruPython $VenvPython
$engine = Join-Path $repo "scripts\r04r\r04r07_prewarm.py"
if (-not (Test-Path $engine)) { throw "prewarm engine not found: $engine" }
New-Item -ItemType Directory -Force -Path $CacheDir | Out-Null

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$envArgs = @()
if ($Resume) { $envArgs += "--resume" }
if ($ProgressOnly) { $envArgs += "--progress-only" }
if ($SkipBench) { Write-Warning "SkipBench: legacy uniform-skip prewarm (measured-policy preferred; recorded as legacy in report)" }
$policyArg = $Policy; if (-not $policyArg -and (Test-Path $policyDefault)) { $policyArg = $policyDefault }
elseif (-not $policyArg) { throw "no measured policy matrix at $policyDefault; pass -Policy explicitly" }
& $py -I $engine --policy $policyArg --cache-root $CacheDir --models $Models @envArgs
if ($LASTEXITCODE -ne 0) { throw "prewarm FAILED (exit $LASTEXITCODE)" }
$sw.Stop()
Write-Host ("PREWARM OK policy={0} elapsed={2:n0}s" -f $CacheDir, $(if ($SkipBench) {"skip_benchmark"} else {"full_benchmark"}), $sw.Elapsed.TotalSeconds)
