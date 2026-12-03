#!/usr/bin/env python3
"""P0.00.B — pre-change platform snapshot for host remediation (v1.1 order).

Collects the full platform identity BEFORE any MB-005/MB-010 system change so
that (a) the post-change diff is provable, (b) rollback has a ground truth,
(c) historical evidence can be attributed to this exact platform state.

Read-only: nothing here installs, updates or restarts anything.

Privacy: local identities (user directory, hostname) are redacted before
writing. Hardware/runtime identity only.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
import pathlib
import platform
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
M012 = HERE.parent                       # missions/FIN012
REPO = M012.parent.parent                # MinerU-ROCm root
IJB = REPO.parent / "Inclusive-JobBot"
OUT = M012 / "HOST_PRE_CHANGE_SNAPSHOT.json"

USER_RE = re.compile(r"[Cc]:\\Users\\[^\\\"']+", re.S)


def redact(text: str) -> str:
    return USER_RE.sub("<USERDIR>", text)


def utc_now() -> str:
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: pathlib.Path) -> dict | None:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return {"path": redact(str(path)), "sha256": h.hexdigest(),
                "size_bytes": path.stat().st_size}
    except OSError:
        return None


def run(cmd: list[str] | str, timeout: int = 60, shell: bool = False,
        encoding: str = "utf-8") -> dict:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           shell=shell, errors="replace", encoding=encoding)
        return {"returncode": p.returncode,
                "stdout": redact(p.stdout.strip())[:20000],
                "stderr": redact(p.stderr.strip())[:2000]}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"returncode": -1, "error": redact(str(exc))[:500]}


def ps(script: str, timeout: int = 90) -> dict:
    return run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-Command", script], timeout=timeout)


def windows_identity() -> dict:
    out = {"python_platform": platform.platform(),
           "python_version": sys.version.split()[0]}
    r = run(["reg", "query",
             r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion",
             "/v", "CurrentBuild"], timeout=15)
    out["reg_CurrentBuild_raw"] = r["stdout"]
    cv = {}
    for value in ("ProductName", "EditionID", "CurrentBuild", "UBR",
                  "DisplayVersion", "BuildLabEx"):
        rr = run(["reg", "query",
                  r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion",
                  "/v", value], timeout=15)
        # reg prints: <path>\n    <value>    REG_SZ    <data>
        mm = re.search(value + r"\s+REG_\S+\s+(.*)", rr["stdout"])
        cv[value] = mm.group(1).strip() if mm else None
    out["current_version"] = cv
    out["cim_os"] = ps("(Get-CimInstance Win32_OperatingSystem) | "
                       "Select-Object Caption,Version,BuildNumber,OSArchitecture,"
                       "LastBootUpTime | ConvertTo-Json -Compress")
    return out


def dxgi_note() -> dict:
    """LUIDs are boot-scoped; the fresh F00 collection (same boot, see
    referenced_artifacts.f00_host_readiness) is the LUID authority for this
    snapshot. CIM video controllers are collected live below instead."""
    return {"luid_authority": "F00_HOST_READINESS.json (fresh collection, same boot)"}


def video_controllers() -> dict:
    return ps("Get-CimInstance Win32_VideoController | Select-Object Name,"
              "DriverVersion,DriverDate,PNPDeviceID,AdapterRAM,VideoProcessor,"
              "Status | ConvertTo-Json -Compress", timeout=60)


def amd_driver_store_inventory() -> dict:
    # pnputil prints localized labels in the OEM codepage (GBK here)
    r = run(["pnputil", "/enum-drivers"], timeout=120, encoding="oem")
    blocks = re.split(r"\r?\n\r?\n", r["stdout"])
    amd = [b for b in blocks if re.search(r"amd|ati|radeon", b, re.I)]
    return {"amd_display_driver_packages": amd, "returncode": r["returncode"]}


def winml_ep() -> dict:
    r = ps("$p = Get-AppxPackage *WinML*Amd*; if ($p) { $p | Select-Object "
           "Name,Version,InstallLocation,PackageFamilyName | ConvertTo-Json -Compress }",
           timeout=60)
    out = {"msix": r}
    m = re.search(r'"InstallLocation":\s*"([^"]+)"', r["stdout"] or "")
    if m:
        ep_dll = pathlib.Path(m.group(1)) / "ExecutionProvider" / "amdgpu-ep.dll"
        out["amdgpu_ep_dll"] = sha256_file(ep_dll)
    return out


def rocm_user_mode() -> dict:
    # amdhip64_7.dll as loaded by the user-mode lanes (rocm102 wheels + llama dir)
    candidates = [
        IJB / ".runtime" / "upstream" / "llamacpp-b9892-win-hip" / "extracted" /
        "amdhip64_7.dll",
        IJB / ".runtime" / "rocm102" / "venv" / "Lib" / "site-packages" /
        "_rocm_sdk_core" / "bin" / "amdhip64_7.dll",
    ]
    out = {}
    for c in candidates:
        s = sha256_file(c)
        if s:
            out[str(c.name) + "@" + ("llama_dir" if "llamacpp" in str(c)
                                     else "rocm102_wheels")] = s
    return out


def llama_vlm_lane() -> dict:
    base = IJB / ".runtime" / "upstream" / "llamacpp-b9892-win-hip" / "extracted"
    out = {}
    for name in ("llama-server.exe", "ggml-hip.dll", "ggml.dll", "ggml-base.dll",
                 "amdhip64_7.dll", "rocblas.dll"):
        s = sha256_file(base / name)
        if s:
            out[name] = s
    return out


def python_envs() -> dict:
    envs = {
        "ijb_rocm102": IJB / ".runtime" / "rocm102" / "venv" / "Scripts" / "python.exe",
        "ijb_mineru": IJB / ".runtime" / "mineru" / "venv" / "Scripts" / "python.exe",
    }
    out = {}
    for label, exe in envs.items():
        if exe.exists():
            r = run([str(exe), "-c",
                     "import sys;print(sys.version.split()[0])"], timeout=30)
            entry = {"python": r["stdout"].splitlines()[-1] if r["stdout"] else None}
            if label == "ijb_mineru":
                for mod in ("torch", "onnxruntime", "magic_pdf"):
                    rr = run([str(exe), "-c",
                              f"import {mod};print(getattr({mod},'__version__','?'))"],
                             timeout=60)
                    line = rr["stdout"].splitlines()[-1] if rr["stdout"] else None
                    entry[mod] = line
            out[label] = entry
    return out


def cpp_toolchain_presence() -> dict:
    probes = {}
    for tool in ("cl", "link", "msbuild", "cmake", "ninja", "clang", "clang-cl",
                 "hipcc", "vswhere"):
        r = run(["where", tool], timeout=15, shell=True)
        lines = [l for l in (r["stdout"] or "").splitlines() if l.strip()]
        probes[tool] = {"found": bool(lines), "paths": lines[:4]}
    vswhere_std = pathlib.Path(r"C:\Program Files (x86)\Microsoft Visual Studio"
                               r"\Installer\vswhere.exe")
    probes["vswhere_standard_path"] = vswhere_std.exists()
    if vswhere_std.exists():
        r = run([str(vswhere_std), "-all", "-products", "*", "-format", "json"],
                timeout=30)
        probes["vswhere_json"] = r["stdout"][:4000]
    return probes


def disk_and_recovery() -> dict:
    out = {}
    out["c_free"] = ps("(Get-PSDrive C).Free")
    r = ps("Get-CimInstance Win32_ShadowStorage | Select-Object "
           "AllocatedSpace,DiffVolume,UsedSpace | ConvertTo-Json -Compress; "
           "(Get-ComputerRestorePoint -ErrorAction SilentlyContinue | "
           "Measure-Object).Count", timeout=60)
    out["shadow_copy_state"] = r["stdout"][:1000]
    out["elevated"] = ps("([Security.Principal.WindowsPrincipal]"
                         "[Security.Principal.WindowsIdentity]::GetCurrent()"
                         ").IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)")
    return out


def git_state() -> dict:
    out = {}
    for label, repo in (("mineru_rocm", REPO), ("inclusive_jobbot", IJB)):
        branch = run(["git", "-C", str(repo), "branch", "--show-current"], timeout=20)
        head = run(["git", "-C", str(repo), "rev-parse", "HEAD"], timeout=20)
        dirty = run(["git", "-C", str(repo), "status", "--porcelain"], timeout=30)
        out[label] = {
            "branch": branch["stdout"].strip() or None,
            "head": head["stdout"].strip() or None,
            "dirty_file_count": len([l for l in dirty["stdout"].splitlines() if l.strip()]),
        }
    return out


def referenced_artifacts() -> dict:
    refs = {
        "environment_lock": M012 / "ENVIRONMENT_LOCK.json",
        "model_lock": M012 / "MODEL_LOCK.json",
        "m01_platform_preflight": M012 / "evidence" / "m01" / "M01_PLATFORM_PREFLIGHT.json",
        "m01_ep_verification": M012 / "evidence" / "m01" / "M01_AMDGPU_EP_VERIFICATION.json",
        "m03_vlm_verification": M012 / "evidence" / "m03" / "M03_VLM_VERIFICATION.json",
        "f00_host_readiness": IJB / "evidence" / "FIN001" / "FIN012" / "F00_HOST_READINESS.json",
        "mission_order_v1_1": M012 / "MISSION_ORDER_V1_1_CONTINUATION.md",
    }
    return {k: sha256_file(v) for k, v in refs.items() if v.exists()}


def env_var_subset() -> dict:
    keys = ["HIP_VISIBLE_DEVICES", "ROCM_PATH", "GGML_CUDA_NO_VENDOR_LIBS",
            "MINERU_MODEL_SOURCE", "MINERU_MODEL_SMALL_BACKEND",
            "HSA_OVERRIDE_GFX_VERSION", "AMD_LOG_LEVEL", "ORT_"]
    return {k: os.environ.get(k) for k in keys if os.environ.get(k) is not None} or \
           {"note": "no ROCm/MinerU/ORT-relevant env vars set at snapshot time"}


def main() -> int:
    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_HOST_PRE_CHANGE_SNAPSHOT",
        "generated_utc": utc_now(),
        "purpose": "P0.00.B pre-change platform identity before MB-005 toolchain "
                   "install + MB-010 driver upgrade (order v1.1 §0.1 authorized)",
        "privacy": {"collects_hostname": False, "collects_username": False,
                    "collects_serial_numbers": False,
                    "note": "user paths redacted to <USERDIR>"},
        "windows": windows_identity(),
        "video_controllers": video_controllers(),
        "amd_driver_store": amd_driver_store_inventory(),
        "winml_amdgpu_ep": winml_ep(),
        "rocm_user_mode_dlls": rocm_user_mode(),
        "llama_vlm_lane_dlls": llama_vlm_lane(),
        "python_environments": python_envs(),
        "cpp_toolchain": cpp_toolchain_presence(),
        "disk_and_recovery": disk_and_recovery(),
        "git_state": git_state(),
        "referenced_artifacts": referenced_artifacts(),
        "env_var_subset": env_var_subset(),
    }
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
