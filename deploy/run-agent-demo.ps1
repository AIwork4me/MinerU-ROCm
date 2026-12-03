# run-agent-demo.ps1 — FIN-001 end-to-end agent-first demo
# Find -> Parse -> Search -> Read -> Locator -> Evidence Validation on
# authorized synthetic documents (order W05.4). No real financial data.
param(
    [string]$RepoRoot = (Split-Path $PSScriptRoot -Parent),
    [string]$ConsumerRepo = ""
)
$ErrorActionPreference = "Stop"
if (-not $ConsumerRepo) { Write-Error "ConsumerRepo (Inclusive-JobBot) required for the demo harness"; exit 64 }
$py = Join-Path $RepoRoot ".runtime\rc-venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
# The demo driver lives consumer-side (typed gateway + deterministic tools)
& $py (Join-Path $ConsumerRepo "scripts\fin001\fin001_agent_demo.py") --repo $RepoRoot
exit $LASTEXITCODE
