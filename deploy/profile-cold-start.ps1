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
    [string]$VenvPython = "C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe"
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$repo = Split-Path -Parent $MyInvocation.MyCommand.Directory
$engine = Join-Path $repo "scripts\r04r\r04r04_causal_probe.py"
if ($Tag -eq "") { $Tag = "COLD_{0}_{1}" -f $Model, (Get-Date -Format "HHmmss") }
$envArgs = @()
if ($SkipBench) { $envArgs = @("--env", "MIGRAPHX_SKIP_BENCHMARKING=1") }
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& $VenvPython $engine --tag $Tag --model $Model --shapes $Shapes @envArgs
if ($LASTEXITCODE -ne 0) { throw "cold profile FAILED (exit $LASTEXITCODE)" }
$sw.Stop()
Write-Host ("COLD PROFILE DONE tag={0} elapsed={1:n0}s (evidence JSON under missions\FIN012\evidence\r04r\ab\)" -f $Tag, $sw.Elapsed.TotalSeconds)
