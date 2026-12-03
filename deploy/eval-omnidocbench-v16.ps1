# eval-omnidocbench-v16.ps1 — FULL OmniDocBench v1.6 arm launcher
# FAIL-CLOSED on data-use authorization (order W01/W00.2). This script
# refuses to touch formal dataset pages while the IJB authorization gate
# returns DENIED. When authorized, it launches the W01 Q3c arm.
param(
    [string]$ConsumerRepo = "",
    [string]$Arm = "Q3c"
)
$ErrorActionPreference = "Stop"
if (-not $ConsumerRepo) { Write-Error "ConsumerRepo (Inclusive-JobBot checkout) required"; exit 64 }
$py = "python"
$gate = @'
import json, sys
sys.path.insert(0, "src")
from fin01.authorization import gate_use
reg = json.load(open("contracts/FIN001/authorization/DATA_USE_AUTHORIZATION_REGISTRY.json", encoding="utf-8"))
adm = None
import os
for c in ["contracts/FIN001/authorization/DATA_USE_ADMISSION_REGISTRY.json"]:
    if os.path.exists(c):
        adm = json.load(open(c, encoding="utf-8"))
d = gate_use(reg, adm, "OmniDocBench-v1.6", "internal_research_evaluation",
             "a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496")
print("ALLOWED" if d.allowed else "DENIED: " + "; ".join(d.reasons))
sys.exit(0 if d.allowed else 1)
'@
Push-Location $ConsumerRepo
& $py -c $gate
$verdict = $LASTEXITCODE
Pop-Location
if ($verdict -ne 0) {
    Write-Host "FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION — see missions/FIN012/OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md (MinerU-ROCm)."
    exit 2
}
Write-Host "authorization EFFECTIVE — launching arm $Arm (W01 runner)"
# W01.3 launcher: python scripts/fin001/w01_full_benchmark.py --arm $Arm
Write-Error "W01 runner entry not yet present (blocked all night by authorization); see OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md resume commands"
exit 3
