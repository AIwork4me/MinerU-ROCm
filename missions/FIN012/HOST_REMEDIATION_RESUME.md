# FIN012 HOST_REMEDIATION_RESUME — reboot/session-loss recovery entry

> If a new session starts after a reboot or connection loss, read this file
> first, then `HOST_REMEDIATION_STATE.json` for the fine-grained checklist.
> Do NOT rely on chat history. Do NOT re-ask the owner for MB-005/MB-010
> authorization (granted in order v1.1 §0.1, recorded verbatim at
> `MISSION_ORDER_V1_1_CONTINUATION.md`).

## Repos

`JOB_ROOT` below = the Desktop\Job folder containing both checkouts.

- Primary: `$JOB_ROOT\MinerU-ROCm`, branch
  `mission/mineru-windows-gfx1100-rocm102-production-rc` — all P0 artifacts
  live under `missions/FIN012/`.
- Consumer: `C:\Users\<user>\Desktop\Job\Inclusive-JobBot`, branch
  `mission/fin012-mineru-production-qualified-integration`.
- If local is ahead of origin: re-push before doing anything else.

## State machine (advance only with evidence)

1. `P0.00 done` — snapshot + lease + plans written (this state is committed).
2. `P0.01 toolchain` — install → developer-shell validation → TC01–TC04.
3. `P0.02 driver` — acquire 26.11.2 (official only) → provenance → install →
   reboot → post-verify (see HOST_REMEDIATION_PLAN.md Phase B).
4. `P0.03 freeze` — ENVIRONMENT_LOCK_V2 + PLATFORM_CHANGE_IMPACT_MATRIX.
5. `P0.04 requalification` — ROCm/EP/ONNX/VLM suites; then release
   FIN012_PLATFORM_REMEDIATION_COMPLETE and resume P1+ lanes.

## After a reboot — first commands (Git Bash)

```bash
cd "$JOB_ROOT/MinerU-ROCm"                # JOB_ROOT = the Desktop/Job folder
git log --oneline -3                      # confirm pre-reboot commit present
git status --porcelain                    # expect clean
python missions/FIN012/host_remediation/collect_pre_change_snapshot.py  # read-only re-collect for comparison
# driver state:
powershell -NoProfile -Command "Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,Status"
tasklist | grep -iE 'llama|python|mineru'   # foreign GPU work check
```

Then check `HOST_REMEDIATION_STATE.json.phase` and continue from
`next_command`. If the host state contradicts the recorded phase, trust the
HOST, record the discrepancy, and reconcile before proceeding.

## If the driver upgrade broke the remote session

Follow HOST_ROLLBACK_PLAN.md R1 (local console may be required). The previous
WU WHQL package is 32.0.21030.2001; AMD driver-store inventory is in the
snapshot's `amd_driver_store` section.

## Verification identities (pre-change ground truth)

| Artifact | SHA256 (prefix) |
|---|---|
| amdgpu-ep.dll (MSIX 2.2611.67.0) | 7045ac18… |
| amdhip64_7.dll (rocm102 wheels) | 1742ada7… |
| llama-server.exe (b9892 win-hip, VLM lane) | aaf567c3… |
| ggml-hip.dll (b9892) | 6c368518… |
| v1.1 order (verbatim record) | f58dfe39… |

Full map: `HOST_PRE_CHANGE_SNAPSHOT.json`.
