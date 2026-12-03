# Deployment Guide — MinerU-ROCm RC 1.1.0-rc.1 (Windows gfx1100)

PROFILE-B (Explicit Hybrid Production Candidate). Application-level,
process-level, reversible. No system driver/toolchain changes are performed
by any script.

## Prerequisites (already frozen on the qualified host)

- Windows 11, RX 7900 XTX, Adrenalin 26.11.2 (32.0.32029.2010), ROCm 10.2
  user-mode runtime — identity in ENVIRONMENT_LOCK_V2.json.
- Models under MODEL_LOCK.json (VLM GGUF pair + 8 ONNX models), digest-checked
  at startup.

## Install (isolated, versioned)

```powershell
git clone https://github.com/AIwork4me/MinerU-ROCm
cd MinerU-ROCm
git checkout <RC_COMMIT>                        # immutable pin (RC_SEAL)
python -m venv .runtime\rc-venv
.runtime\rc-venv\Scripts\pip install -e .                                       `
```

Consumer (Inclusive-JobBot) pins the same RC commit — never copies
implementation (order W05.3).

## Scripts (deploy/)

| Script | Purpose |
|---|---|
| `check-environment.ps1` | GPU/driver/ROCm/model-digest checks against ENVIRONMENT_LOCK_V2; exit 1 on mismatch |
| `setup-windows.ps1` | venv + package install (no system changes) |
| `start-service.ps1` | starts doclib service + VLM llama-server (prebuilt pin) with heartbeat + run id |
| `smoke-test.ps1` | 1 synthetic doc parse end-to-end + evidence binding check |
| `run-mineru.ps1` | CLI/API parse wrapper with tier argument |
| `eval-omnidocbench-v16.ps1` | **REFUSES to run while authorization is DENIED** (fail-closed); executes the W01 arm when authorized |
| `run-agent-demo.ps1` | FIN-001 end-to-end demo (Find→Parse→Search→Read→Locator→Validation) |
| `collect-diagnostics.ps1` | logs/telemetry bundle (redacted) |
| `stop-service.ps1` | ordered shutdown, GPU release verified |

## First document → verification sequence

1. `check-environment.ps1` — all identities green.
2. `start-service.ps1` — readiness gate on /v1/tiers + models-loaded.
3. `smoke-test.ps1` — first parse + evidence bindings + backend truth
   (inspect) show GPU/CPU routing exactly as declared.
4. Normal exit + restart recovery: `stop-service.ps1` then step 2 again;
   queued parses resume; no orphan processes hold the GPU.

## Notes

- Do NOT hand-edit site-packages (scripts own the environment).
- Scripts never auto-upgrade drivers or system software.
- Clean-install validation status: see RC_SEAL (honestly recorded).
