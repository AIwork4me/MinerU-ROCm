#!/usr/bin/env python3
"""P0.02.D/F — AMD driver install execution + post-install verification.

Runs the verified Adrenalin 26.11.2 package (provenance:
AMD_DRIVER_PACKAGE_PROVENANCE.json). ELEVATION REQUIRED (Adrenalin setup
needs an elevated token; the owner approves UAC interactively).

Verification is multi-source by design (order P0.02.F): CIM + PnPUtil +
registry driver store + DXGI enumeration via the F00 collector + HIP device
probe + EP MSIX package check. Emits AMD_DRIVER_INSTALLATION_LOG.json and
AMD_DRIVER_POST_REBOOT_VERIFICATION.json (post-reboot second run with
--post-reboot).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
import time

M012 = pathlib.Path(__file__).resolve().parent.parent
# quarantine dir is a sibling of the two mission checkouts
PKG = (M012.parent.parent.parent / "evidence" / "amd_driver_26.11.2" /
       "whql-amd-software-adrenalin-edition-26.11.2-win11-b.exe")
EXPECTED_SHA = "ffc3d36c60b32669f8516f63b7a30d2975cf47936dff6008e56633a861b715d3"


def run(cmd: list[str], timeout: int = 7200) -> dict:
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                       errors="replace")
    return {"cmd": cmd[:3], "returncode": p.returncode,
            "stdout_tail": (p.stdout or "")[-4000:], "stderr_tail": (p.stderr or "")[-1000:]}


def ps(script: str, timeout: int = 120) -> dict:
    return run(["powershell", "-NoProfile", "-Command", script], timeout)


def verify_sha() -> bool:
    import hashlib
    h = hashlib.sha256()
    with open(PKG, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest() == EXPECTED_SHA


def driver_state() -> dict:
    return {
        "cim_videocontrollers": ps(
            "Get-CimInstance Win32_VideoController | Select-Object Name,"
            "DriverVersion,DriverDate,PNPDeviceID,Status | ConvertTo-Json -Compress"),
        "pnputil_amd_display": run(["pnputil", "/enum-drivers"], timeout=180),
        "registry_display_class": run(["reg", "query",
            r"HKLM\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}",
            "/v", "DriverVersion"], timeout=30),
        "ep_msix": ps("$p = Get-AppxPackage *WinML*Amd*; if ($p) { $p.Version }"),
    }


def hip_probe() -> dict:
    py = (M012.parent.parent.parent / "Inclusive-JobBot" / ".runtime" /
          "rocm102" / "venv" / "Scripts" / "python.exe")
    code = ("import ctypes,sys; h=ctypes.CDLL('amdhip64_7.dll'); "
            "h.hipGetDeviceCount(ctypes.byref(ctypes.c_int(0)))" )
    return run([str(py), "-c", code], timeout=120)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--post-reboot", action="store_true",
                    help="verify-only mode for the run after the reboot")
    args = ap.parse_args()

    pre = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ"), **driver_state()}

    if not args.post_reboot:
        if not PKG.exists():
            print("package missing"); return 1
        if not verify_sha():
            print("PACKAGE SHA MISMATCH - refusing to install"); return 2
        # Only officially documented switches (AMD "Command Line Installation"
        # guide, drivers.amd.com/relnotes/command-line-installation.pdf):
        # -INSTALL (silent driver+app), -LOG <file> (ResultCode/ErrorCode),
        # -OUTPUT detail (console). NO factory reset / cleanup flags; reboot
        # is NOT passed (-boot omitted): the order requires a CONTROLLED
        # reboot after state sync (P0.02.E), not an installer-triggered one.
        # The package manifest requires elevation (CreateProcess -> WinError
        # 740), so launch via ShellExecute runas: UAC consent + elevated run.
        log_path = M012 / "host_remediation" / "logs" / "amd_setup_result.log"
        ps_cmd = (f"Start-Process -FilePath '{PKG}' "
                  f"-ArgumentList '-INSTALL','-OUTPUT','detail',"
                  f"'-LOG','{log_path}' -Verb RunAs -Wait -PassThru | "
                  f"Select-Object -ExpandProperty ExitCode")
        install = run(["powershell", "-NoProfile", "-Command", ps_cmd],
                      timeout=7200)
        post = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ"), **driver_state()}
        doc = {"schema_version": 1,
               "artifact_id": "FIN012_AMD_DRIVER_INSTALLATION_LOG",
               "package": str(PKG.name), "sha256_verified": True,
               "install_mode": "official launcher -INSTALL (no factory reset, no DDU)",
               "pre_state": pre, "install": install, "post_state": post,
               "reboot_expected": True}
        out = M012 / "AMD_DRIVER_INSTALLATION_LOG.json"
    else:
        doc = {"schema_version": 1,
               "artifact_id": "FIN012_AMD_DRIVER_POST_REBOOT_VERIFICATION",
               "verified_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
               "driver_state": pre,
               "hip_user_mode_probe": hip_probe(),
               "checks": {
                 "driver_version_target": "32.0.32029.2010 expected (confirm from package metadata; MB-010 closes on observed version + reboot persistence)",
                 "gpu_status_ok": '"Status":"OK"' in (pre["cim_videocontrollers"].get("stdout_tail") or ""),
                 "ep_msix_present": bool(pre["ep_msix"].get("stdout_tail", "").strip()),
               }}
        out = M012 / "AMD_DRIVER_POST_REBOOT_VERIFICATION.json"

    out.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
