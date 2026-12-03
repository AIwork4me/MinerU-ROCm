# setup-windows.ps1 — isolated RC environment (application-level only)
param(
    [string]$RepoRoot = (Split-Path $PSScriptRoot -Parent)
)
$ErrorActionPreference = "Stop"
$venv = Join-Path $RepoRoot ".runtime\rc-venv"
if (-not (Test-Path "$venv\Scripts\python.exe")) {
    python -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
}
& "$venv\Scripts\python.exe" -m pip install --upgrade pip 2>&1 | Out-Null
& "$venv\Scripts\python.exe" -m pip install -e $RepoRoot
if ($LASTEXITCODE -ne 0) { throw "package install failed" }
Write-Host "RC environment ready: $venv (no system changes performed)"
