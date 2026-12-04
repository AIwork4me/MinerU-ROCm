# profile-warm-start.ps1 - FIN01.2 R04R-07 warm-start profiler (REAL implementation)
# Runs the causal probe against an EXISTING populated cache dir (cross-process warm
# reuse = production restart semantics) and prints per-shape timings + JSON path.
#
# Usage: .\profile-warm-start.ps1 -CacheDir D:\mineru\migx_cache [-Model ocr_det] [-Shapes ...]
param(
    [Parameter(Mandatory = $true)][string]$CacheDir,
    [string]$Model = "ocr_det",
    [string]$Shapes = "960x960,736x1280,512x640,224x2240,1920x1088,64x64",
    [string]$Tag = "",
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
$engine = Join-Path $repo "scripts\r04r\r04r04_causal_probe.py"
if (-not (Test-Path $CacheDir)) { throw "cache dir not found: $CacheDir" }
if ($Tag -eq "") { $Tag = "WARM_{0}_{1}" -f $Model, (Get-Date -Format "HHmmss") }
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& $py $engine --tag $Tag --model $Model --shapes $Shapes --cache-dir $CacheDir --keep-cache
if ($LASTEXITCODE -ne 0) { throw "warm profile FAILED (exit $LASTEXITCODE)" }
$sw.Stop()
Write-Host ("WARM PROFILE DONE tag={0} cache={1} elapsed={2:n0}s" -f $Tag, $CacheDir, $sw.Elapsed.TotalSeconds)
