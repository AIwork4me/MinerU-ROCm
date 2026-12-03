# run-mineru.ps1 — CLI parse wrapper with tier argument
param(
    [Parameter(Mandatory=$true)][string]$Input,
    [ValidateSet("flash","basic","standard","advanced")][string]$Tier = "basic",
    [string]$RepoRoot = (Split-Path $PSScriptRoot -Parent),
    [string]$OutDir = ".\mineru_out"
)
$ErrorActionPreference = "Stop"
$py = Join-Path $RepoRoot ".runtime\rc-venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
& $py -m mineru.cli.client --tier $Tier -o $OutDir $Input
exit $LASTEXITCODE
