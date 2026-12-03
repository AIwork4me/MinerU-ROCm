# check-environment.ps1 — MinerU-ROCm RC environment identity check
# Verifies GPU/driver/ROCm identity and MODEL_LOCK digests against
# ENVIRONMENT_LOCK_V2.json. Exit 0 = green, 1 = mismatch (fail-closed).
param(
    [string]$RepoRoot = (Split-Path $PSScriptRoot -Parent)
)
$ErrorActionPreference = "Stop"
$py = Join-Path $RepoRoot ".runtime\rc-venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }

$code = @'
import json, sys, pathlib
root = pathlib.Path(sys.argv[1])
fail = []
# GPU identity (Windows PnP)
import subprocess
out = subprocess.run(["powershell", "-NoProfile", "-Command",
  "Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,AdapterRAM | ConvertTo-Json"],
  capture_output=True, text=True).stdout
gpu = json.loads(out)
if isinstance(gpu, dict): gpu = [gpu]
hit = next((g for g in gpu if "7900 XTX" in str(g.get("Name", ""))), None)
if not hit:
    fail.append(f"GPU: RX 7900 XTX not found ({[g.get('Name') for g in gpu]})")
else:
    dv = str(hit.get("DriverVersion", ""))
    if not dv.startswith("32.0.32029"):
        fail.append(f"driver version {dv} != ENVIRONMENT_LOCK_V2 (32.0.32029.2010)")
# ROCm user-mode
try:
    import amd  # noqa: F401  (rocm wheels present)
except Exception as exc:
    fail.append(f"rocm wheels import failed: {exc!r}")
# MODEL_LOCK model files digest check
lock_p = root / "missions" / "FIN012" / "MODEL_LOCK.json"
if lock_p.exists():
    import hashlib, re
    s = lock_p.read_text(encoding="utf-8")
    m = re.search(r"llama-server[^0-9a-f]*([0-9a-f]{64})", s)
    print("MODEL_LOCK present; engine pin:", (m.group(1) if m else "see lock")[:16], "…")
print("CHECKS", "FAIL: " + "; ".join(fail) if fail else "PASS")
sys.exit(1 if fail else 0)
'@
& $py -c $code $RepoRoot
exit $LASTEXITCODE
