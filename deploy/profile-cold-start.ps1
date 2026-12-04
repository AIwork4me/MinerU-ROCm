# profile-cold-start.ps1 - FIN01.2 R04R-07 cold-start profiler (REAL implementation)
# Runs the causal probe on an ISOLATED fresh cache (never touches production caches)
# and prints the per-shape first/warm timings + the evidence JSON path.
#
# Usage: .\profile-cold-start.ps1 [-Model ocr_det] [-Shapes "960x960,64x64"] [-SkipBench]
param(
    [string]$Model = "ocr_det",
    [string]$Shapes = "960x960,736x1280,512x640,224x2240,1920x1088,64x64",
    [switch]$SkipBench,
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
if ($Tag -eq "") { $Tag = "COLD_{0}_{1}" -f $Model, (Get-Date -Format "HHmmss") }
$envArgs = @()
if ($SkipBench) { $envArgs = @("--env", "MIGRAPHX_SKIP_BENCHMARKING=1") }
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& $py $engine --tag $Tag --model $Model --shapes $Shapes @envArgs
if ($LASTEXITCODE -ne 0) { throw "cold profile FAILED (exit $LASTEXITCODE)" }
$sw.Stop()
Write-Host ("COLD PROFILE DONE tag={0} elapsed={1:n0}s (evidence JSON under missions\FIN012\evidence\r04r\ab\)" -f $Tag, $sw.Elapsed.TotalSeconds)
