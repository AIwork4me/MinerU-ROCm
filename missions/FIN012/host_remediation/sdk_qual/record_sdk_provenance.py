"""FIN012 A07 — ROCm 10.2 Development SDK provenance recorder.

Emits ROCM102_DEVELOPMENT_SDK_PROVENANCE.json from:
  * the wheel inventory + SHA256SUMS.txt downloaded from the official
    AMD whl-next index (wheel filenames, versions, sha256, source URLs),
  * the installed SDK tree inside the isolated venv (SDK root, compiler
    identity, include/library/cmake paths),
  * the shipped .info manifests inside each _rocm_sdk_* package.

Facts vs caveats are separated: local SHA256 proves artifact identity;
no publisher-side checksum/signature is published for these wheels
(checked 2026-12-03: no SHA256SUMS at the index, no PEP503 hash
fragments), so publisher authenticity rests on TLS transport from
stable.repo.amd.com only.
"""
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

WHEELS_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\rocm102-devel\wheels")
VENV = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\rocm102-devel\venv")
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(
    r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\host_remediation"
    r"\sdk_qual\results\ROCM102_DEVELOPMENT_SDK_PROVENANCE.json")

INDEX_URL = "https://stable.repo.amd.com/rocm/whl-next/"
CANONICAL_URL = "https://stable.repo.amd.com/rocm/core/whl-next/"

WHEELS = [
    "rocm_sdk_core-10.2.0-py3-none-win_amd64.whl",
    "rocm_sdk_libraries-10.2.0-py3-none-win_amd64.whl",
    "rocm_sdk_devel-10.2.0-py3-none-win_amd64.whl",
    "rocm_sdk_device_gfx1100-10.2.0-py3-none-win_amd64.whl",
]
SDIST = "rocm-10.2.0.tar.gz"

# extras -> packages mapping verified from the sdist PKG-INFO (2026-12-03):
# rocm[libraries,devel,device-gfx1100] => core + libraries + devel + gfx1100


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pkg_name_of_wheel(wheel: str) -> str:
    return wheel.split("-")[0].replace("_", "-")


def main() -> int:
    sp = VENV / "Lib" / "site-packages"
    record = {
        "schema_version": 1,
        "artifact_id": "FIN012_ROCM102_DEVELOPMENT_SDK_PROVENANCE",
        "generated_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "route": "A (official ROCm development wheels, whl-next index)",
        "install_spec": 'rocm[libraries,devel,device-gfx1100]==10.2.0',
        "index_url": INDEX_URL,
        "canonical_redirect_target": CANONICAL_URL,
        "python": {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "venv": str(VENV),
            "isolation": "dedicated new venv; qualified MinerU/PyTorch "
                         "environments untouched",
        },
        "publisher_authenticity": {
            "official_checksum_published": False,
            "detail": "No SHA256SUMS at index root (404 2026-12-03); no "
                      "PEP503 #sha256= fragments on hrefs. Local SHA256 "
                      "establishes artifact identity only; publisher "
                      "authenticity rests on HTTPS TLS to "
                      "stable.repo.amd.com.",
        },
        "artifacts": [],
        "sdk_layout": {},
    }

    for wheel in WHEELS + [SDIST]:
        p = WHEELS_DIR / wheel
        if not p.exists():
            print(f"MISSING {wheel}", file=sys.stderr)
            return 2
        pkg = pkg_name_of_wheel(wheel)
        entry = {
            "kind": "sdist-meta" if wheel.endswith(".tar.gz") else "wheel",
            "package": pkg,
            "filename": wheel,
            "version": "10.2.0",
            "size_bytes": p.stat().st_size,
            "sha256": sha256_of(p),
            "source_url": (INDEX_URL + pkg + "/" + wheel) if wheel.endswith(
                ".whl") else (INDEX_URL + "rocm/" + wheel),
        }
        record["artifacts"].append(entry)

    # SDK tree inside the venv
    for comp, dirname in [
        ("core", "_rocm_sdk_core"),
        ("libraries", "_rocm_sdk_libraries"),
        ("devel", "_rocm_sdk_devel"),
        ("device_gfx1100", "_rocm_sdk_device_gfx1100"),
    ]:
        d = sp / dirname
        info = {"dir": str(d), "exists": d.exists()}
        manifest = d / ".info"
        if manifest.is_dir():
            files = {}
            for f in sorted(manifest.iterdir()):
                try:
                    files[f.name] = f.read_text(encoding="utf-8",
                                                 errors="replace").strip()
                except OSError:
                    files[f.name] = "<unreadable>"
            info["manifest"] = files
        record["sdk_layout"][comp] = info

    devel = sp / "_rocm_sdk_devel"
    paths = {
        "hip_include": devel / "include" / "hip" / "hip_runtime.h",
        "hipblas_header": devel / "include" / "hipblas" / "hipblas.h",
        "rocblas_header": devel / "include" / "rocblas" / "rocblas.h",
        "amdhip64_import_lib": devel / "lib" / "amdhip64.lib",
        "hipblas_import_lib": devel / "lib" / "hipblas.lib",
        "rocblas_import_lib": devel / "lib" / "rocblas.lib",
        "cmake_hip_config": devel / "lib" / "cmake" / "hip" /
        "hip-config.cmake",
        "cmake_hipblas_config": devel / "lib" / "cmake" / "hipblas" /
        "hipblas-config.cmake",
        "cmake_rocblas_config": devel / "lib" / "cmake" / "rocblas" /
        "rocblas-config.cmake",
        "hipcc_bat": devel / "bin" / "hipcc.bat",
        "hipcc_exe": devel / "bin" / "hipcc.exe",
        "clang_exe": devel / "lib" / "llvm" / "bin" / "clang.exe",
        "clang_pp_exe": devel / "lib" / "llvm" / "bin" / "clang++.exe",
        "device_bitcode_dir": devel / "lib" / "llvm" / "amdgcn" / "bitcode",
    }
    record["key_artifacts"] = {
        str(k): {"path": str(v), "exists": v.exists()}
        for k, v in paths.items()
    }

    # compiler identity (hipcc.exe directly - the .bat shim echoes cmd noise)
    hipcc = devel / "bin" / "hipcc.exe"
    if not hipcc.exists():
        hipcc = devel / "bin" / "hipcc.bat"
    if hipcc.exists():
        try:
            out = subprocess.run([str(hipcc), "--version"], capture_output=True,
                                 text=True, timeout=120,
                                 encoding="utf-8", errors="replace")
            record["compiler_identity"] = {
                "hipcc_version_output": (out.stdout + out.stderr).strip(),
                "returncode": out.returncode,
            }
        except Exception as e:  # noqa: BLE001 - record and continue
            record["compiler_identity"] = {"error": repr(e)}
    clang = devel / "lib" / "llvm" / "bin" / "clang.exe"
    if clang.exists():
        try:
            out = subprocess.run([str(clang), "--version"], capture_output=True,
                                 text=True, timeout=120,
                                 encoding="utf-8", errors="replace")
            record["compiler_identity"]["clang_version_output"] = (
                out.stdout + out.stderr).strip()
        except Exception as e:  # noqa: BLE001
            record["compiler_identity"]["clang_error"] = repr(e)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=1, ensure_ascii=False)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
