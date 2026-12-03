# FIN012 HOST_ROLLBACK_PLAN — driver & toolchain recovery paths

Principle: the rollback source must exist and be verified BEFORE the change runs
(order v1.1 §0.1: "在安装失败时执行事先准备好的安全回滚流程").

## R0 — Baseline captured (pre-change)

- Full platform identity + DLL SHA256 map: `HOST_PRE_CHANGE_SNAPSHOT.json`
- Both mission branches committed + pushed:
  - MinerU-ROCm `mission/mineru-windows-gfx1100-rocm102-production-rc`
  - Inclusive-JobBot `mission/fin012-mineru-production-qualified-integration` @ 47c5c69e
- Resume entry for any interruption: `HOST_REMEDIATION_RESUME.md`

## R1 — Driver rollback (MB-010 failure)

Trigger: 26.11.2 install fails, GPU non-functional after reboot, black screen on
remote session, or ROCm/EP runtime broken with no app-level fix.

1. Boot-recovery access: RDP may be down if display driver is broken → local
   console / owner physical access. Windows will use the Microsoft Basic Display
   Adapter if the AMD driver fails to load (worst case).
2. Preferred rollback (least destructive, official):
   `pnputil /enum-drivers` → find the previous WU WHQL package
   (32.0.21030.2001, original name u0336108.sinf-class display INF — exact
   original name recorded in HOST_PRE_CHANGE_SNAPSHOT.json amd_driver_store) →
   Device Manager "Roll Back Driver" if offered, else
   `pnputil /add-driver <oem.inf> /install` for the retained previous package.
   The 39-package AMD driver-store inventory in the snapshot is the map.
3. If the previous package was replaced/removed by setup:
   re-acquire 32.0.21030.2001 from Windows Update history ("View update
   history → Driver updates → roll back") or AMD's official archive page for
   the RX 7900 XTX (whql branch). Never third-party driver mirrors.
4. Verify: driver version reads 32.0.21030.2001, Device Manager code-0, DXGI
   enumerates the XTX, HIP device probe OK, EP MSIX loads (it is driver-min
   24.12.1 satisfied).
5. Record: HOST_ROLLBACK_STATUS.json (what failed, what ran, current state).

Not used unless separately authorized: DDU, factory reset, driver-artifact
deletion. Default Adrenalin upgrade keeps previous packages in the store.

## R2 — Toolchain rollback (MB-005 failure)

1. VS Build Tools removal: Visual Studio Installer → More → Uninstall (keeps
   other VS products if any appear); or
   `winget uninstall Microsoft.VisualStudio.2022.BuildTools`.
2. Per-component removal via VS Installer UI if a partial install breaks it.
3. No system-critical dependency: toolchain is additive-only; removal restores
   the snapshot state ("cpp_toolchain: absent").
4. VS Build Tools install failing for disk/permission reasons is a recordable
   BLOCKED state, not a host risk — no rollback needed beyond cleanup.

## R3 — Reboot-lost-session recovery

1. New session enters at `HOST_REMEDIATION_RESUME.md` (state machine +
   next command), NOT at chat context.
2. Cross-check `HOST_REMEDIATION_STATE.json` phase vs actual host state
   (snapshot collector can be re-run read-only to compare).
3. If Git push of the pre-reboot state failed: the local commit is the truth;
   re-push before continuing.

## R4 — Windows Update interference

- After driver install, if WU replaces 26.11.2 with an older/newer package:
  Settings → Windows Update → pause driver updates ("Device installation
  settings" → No) and reinstall 26.11.2. Record in installation log.
- wushowhide diagnostic fallback for repeatedly-offered drivers.

## R5 — What rollback is NOT

- No OS reinstall (not authorized).
- No BIOS/firmware flash (not authorized).
- No deletion of other missions' environments or evidence.
- No history rewrite in either repo.
