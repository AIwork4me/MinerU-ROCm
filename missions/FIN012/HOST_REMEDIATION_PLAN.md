# FIN012 HOST_REMEDIATION_PLAN — MB-005 + MB-010 closure

Order: `MISSION_ORDER_V1_1_CONTINUATION.md` §0.1 (owner authorization), P0.00–P0.04.
Lease: `GPU_MAINTENANCE_LEASE.json` (opened 2026-12-03T12:45Z).
Pre-change ground truth: `HOST_PRE_CHANGE_SNAPSHOT.json` (fresh collection 2026-12-03T12:40Z).

## Verified starting state (from live snapshot)

| Item | Value |
|---|---|
| OS | build 26300, UBR 0x26f6 → 26300.9974, DisplayVersion 26H2 (registry ProductName stale "Windows 10 Pro"; CIM Caption = Windows 11) |
| GPU | AMD Radeon RX 7900 XTX, PCI **0x1002:0x744c**, driver **32.0.21030.2001** (2025-09-25 WU WHQL) |
| Virtual adapters present | GameViewer Virtual Display Adapter, Microsoft Remote Display Adapter (RDP session active) |
| WinML AMDGPU EP | MSIX `Microsoft.WinML.AMD.GPU.EP.Framework.2` v2.2611.67.0, amdgpu-ep.dll sha256 `7045ac18…` |
| ROCm user-mode | amdhip64_7.dll (rocm102 wheels) sha256 `1742ada7…`; llama dir carries its own copy |
| VLM engine | llama-server b9892 win-hip sha256 `aaf567c3…` + ggml-hip.dll `6c368518…` (pinned, verified vs MODEL_LOCK) |
| C++ toolchain | **ABSENT**: no cl/msbuild/cmake/ninja/clang/clang-cl/hipcc; vswhere absent (no VS install) |
| Elevation | current shell **not elevated** (admin token filtered) |
| Restore points | **0 exist** |
| Disk | ~317.7 GB free on C: |
| Driver store | 39 AMD driver packages inventoried in snapshot (oemNN.inf ↔ amd*.inf map) |

## Official requirement (live-verified 2026-12-03)

ROCm 10.2.0 compatibility matrix (rocm.docs.amd.com):
- RX 7900 XTX / RX 7000 series / gfx1100: **Adrenalin 26.11.2** (amdgpu 31.70.0 / 31.60.0 columns)
- Windows: **Windows 11 25H2** only → host 26H2 build 26300.9974 remains outside the listed set ⇒ **MB-011 stays OPEN, informational** (no OS change authorized; do not bypass installer compat checks)

Target driver package must be re-verified at download time against AMD's official release
page for 26.11.2 (internal version, size, SHA256, Authenticode signer = AMD / WHQL).

## Phase plan

### Phase A — P0.01 toolchain (MB-005)
1. Discovery (done in snapshot; re-run `winget show Microsoft.VisualStudio.2022.BuildTools --exact` for package identity).
2. Install VS 2022 Build Tools with VCTools workload + recommended components via winget (official source) with full provenance logging (installer version, SHA256, Authenticode, args, exit code, logs).
   - Elevation: current shell is filtered. Attempt `winget install` (it can elevate via UAC); if UAC consent is required and no owner is present, record blocker in HOST_REMEDIATION_STATE.json with exact instructions — do NOT fake success.
3. Add if missing: MSVC v143 x64/x86, Windows SDK (latest 10/11), C++ CMake tools, Ninja, LLVM/Clang — prefer VS components; winget official fallback.
4. Developer-shell bring-up script (`host_remediation\vsdev.ps1`): VsDevCmd/vcvars64 → `cl /Bv`, `cmake --version`, `ninja --version`, `clang --version`, INCLUDE/LIB checks.
5. Real compilation qualification:
   - TC01 C++20 program compile+link+run
   - TC02 Windows SDK API program compile+link+run
   - TC03 CMake+Ninja configure/build/run
   - TC04 Clang/LLVM program compile+run
   - TC05 real HIP kernel on gfx1100 vs CPU reference (final re-check after driver phase)
6. llama.cpp b9892 source build as `HIP_SOURCE_BUILD_CANDIDATE` (never replaces the verified prebuilt `HIP_PREBUILT_REFERENCE` without full re-qualification).
7. Deliverables: CPP_TOOLCHAIN_INSTALLATION.json, CPP_TOOLCHAIN_LOCK.json, CPP_TOOLCHAIN_QUALIFICATION.json, HIP_COMPILER_QUALIFICATION.json, LLAMA_CPP_SOURCE_BUILD_REPORT.md, BUILD_REPRODUCTION.md, setup-build-toolchain.ps1, verify-build-toolchain.ps1.

### Phase B — P0.02 driver (MB-010)
1. Acquire Adrenalin 26.11.2 from AMD official page/CDN only; verify Authenticode + SHA256 + target GPU/OS support; record AMD_DRIVER_PACKAGE_PROVENANCE.json.
2. Preconditions: lease active, no foreign GPU processes, rollback source confirmed (existing 32.0.21030.2001 WU package), both repos committed+pushed.
3. Install via official installer (default = normal upgrade; NO factory reset, NO DDU, NO deleting other driver artifacts). Record silent/interactive mode actually used.
4. Controlled reboot only if required: resume state synced to Git first; HOST_REMEDIATION_RESUME.md is the re-entry point.
5. Post-reboot verification: PCI identity, Device Manager status, driver version + driver-store package, DXGI enumeration (watch: duplicate adapters, wrong adapter selection — iGPU + virtual displays present), HIP device identity, VRAM, ROCm runtime, EP registration, MIGraphX — via CIM/PnPUtil/DXGI/HIP APIs cross-checked, never a single query.
6. Windows Update driver replacement watch: confirm the installed version persists (no WU auto-rollback).
7. Deliverables: AMD_DRIVER_OFFICIAL_REQUIREMENTS.json, AMD_DRIVER_PACKAGE_PROVENANCE.json, AMD_DRIVER_INSTALLATION_LOG.json, AMD_DRIVER_POST_REBOOT_VERIFICATION.json, DRIVER_COMPATIBILITY_REPORT.md.
8. MB-010 closes only on: target driver active + survives reboot + GPU functional + ROCm physical re-verification + EP basic re-verification + new identity frozen. MB-011 reported separately.

### Phase C — P0.03/P0.04
Freeze `ENVIRONMENT_LOCK_V2.json` (new revision FIN012_PLATFORM_REVISION_2, history preserved), `PLATFORM_CHANGE_IMPACT_MATRIX.json` (old evidence → historical reference status), then physical requalification per P0.04 (ROCm 11/11 sanity + FP32/16/BF16 + Conv2D + SDPA + HIP kernel + bitwise repeatability + 10-min sustained; EP catalog/direct-registration/LUID/node attribution/parity/multi-session/5x restart/negative controls; ONNX admission re-runs with driver-delta causal checks for layout AV / FormulaNet layout / SLANet tile / dynamic-shape compile; VLM lane re-admission).

## Known constraints going in

- Not elevated → UAC-consent steps may need the owner physically; record precisely, never simulate.
- RDP session: reboot will drop the session; resume via HOST_REMEDIATION_RESUME.md.
- GitHub reachability intermittent → push retries.
- System restore points: 0 exist; creation requires elevation; restore points are NOT the primary recovery path (driver-store rollback + WU package re-acquisition are).
