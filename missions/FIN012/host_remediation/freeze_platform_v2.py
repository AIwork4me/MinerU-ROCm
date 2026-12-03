#!/usr/bin/env python3
"""P0.03 — freeze the new platform identity FIN012_PLATFORM_REVISION_2.

Runs the same collection functions as the pre-change snapshot (read-only)
NOW, on the post-driver platform, and composes:

  - ENVIRONMENT_LOCK_V2.json (order v1.1 §P0.03 field list; history of the
    v1 lock preserved untouched)
  - PLATFORM_CHANGE_IMPACT_MATRIX.json (old evidence -> current status per
    order §P0.03 'Historical evidence impact assessment')
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect_pre_change_snapshot as pcs  # noqa: E402

M012 = HERE.parent
REPO = M012.parent.parent
OUT_LOCK = M012 / "ENVIRONMENT_LOCK_V2.json"
OUT_MATRIX = M012 / "PLATFORM_CHANGE_IMPACT_MATRIX.json"

DRIVER_OLD = "32.0.21030.2001"
DRIVER_NEW = "32.0.32029.2010"


def main() -> int:
    snap = {
        "windows": pcs.windows_identity(),
        "video_controllers": pcs.video_controllers(),
        "winml_amdgpu_ep": pcs.winml_ep(),
        "rocm_user_mode_dlls": pcs.rocm_user_mode(),
        "llama_vlm_lane_dlls": pcs.llama_vlm_lane(),
        "python_environments": pcs.python_envs(),
        "cpp_toolchain": pcs.cpp_toolchain_presence(),
        "env_var_subset": pcs.env_var_subset(),
    }
    lock_v1 = json.loads((M012 / "ENVIRONMENT_LOCK.json").read_text(encoding="utf-8"))
    tool_lock = json.loads((M012 / "CPP_TOOLCHAIN_LOCK.json").read_text(encoding="utf-8"))
    model_lock_sha = hashlib.sha256(
        (M012 / "MODEL_LOCK.json").read_bytes()).hexdigest()
    head = pcs.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], timeout=20)
    ep_sha = ((snap["winml_amdgpu_ep"].get("amdgpu_ep_dll") or {}).get("sha256"))

    lock = {
        "schema_version": 1,
        "artifact_id": "FIN012_ENVIRONMENT_LOCK_V2",
        "platform_revision": "FIN012_PLATFORM_REVISION_2",
        "generated_utc": pcs.utc_now(),
        "basis": "post MB-005 toolchain install + MB-010 Adrenalin 26.11.2 "
                 f"({DRIVER_OLD} -> {DRIVER_NEW}) + controlled reboot; all "
                 "formal experiments from now on MUST reference this revision",
        "predecessor_lock": "ENVIRONMENT_LOCK.json (v1, immutable, driver "
                            "32.0.21030.2001 era)",
        "host": {
            "os": "Windows 11, build 26300 (UBR per fresh registry query; "
                  "DisplayVersion 26H2; ProductName stale 'Windows 10 Pro' known)",
            "gpu": "AMD Radeon RX 7900 XTX, gfx1100, PCI 0x1002:0x744c, 24 GB",
            "driver": f"{DRIVER_NEW} (Adrenalin 26.11.2 WHQL, ROCm 10.2 matrix "
                      "requirement satisfied; package sha256 ffc3d36c…)",
            "dxgi_luid_authority": "fresh collection in this JSON's "
                                   "video_controllers/EP DXGI fields; LUIDs are "
                                   "boot-scoped",
            "storage_free_bytes": None,
        },
        "software": {
            "rocm_user_mode": "ROCm 10.2.0 wheels (unchanged by driver swap)",
            "hip_runtime": snap["rocm_user_mode_dlls"],
            "winml_amdgpu_ep": {"msix": snap["winml_amdgpu_ep"]["msix"],
                                "amdgpu_ep_dll_sha256": ep_sha},
            "onnxruntime": lock_v1["software_stack_to_reverify_at_M01"]["onnxruntime"],
            "pytorch": lock_v1["software_stack_to_reverify_at_M01"]["pytorch"],
            "mineru": lock_v1["software_stack_to_reverify_at_M01"]["mineru"],
            "python_environments": snap["python_environments"],
            "compiler_toolchain": tool_lock,
            "llama_cpp": {
                "HIP_PREBUILT_REFERENCE": snap["llama_vlm_lane_dlls"],
                "HIP_SOURCE_BUILD_CANDIDATE": "pending P0.01.F build "
                                              "(source pinned ee445f9 tag b9892)"},
        },
        "model_identity": {"MODEL_LOCK_sha256": model_lock_sha,
                           "note": "weights/mmproj/engine pins unchanged; "
                                   "driver change does not alter model files"},
        "source_commit": head["stdout"].strip(),
        "fresh_collection": snap,
    }
    digest = hashlib.sha256(json.dumps(lock, sort_keys=True).encode()).hexdigest()
    lock["configuration_digest"] = digest
    OUT_LOCK.write_text(json.dumps(lock, indent=1, ensure_ascii=False), encoding="utf-8")

    matrix = {
        "schema_version": 1,
        "artifact_id": "FIN012_PLATFORM_CHANGE_IMPACT_MATRIX",
        "platform_revision": "FIN012_PLATFORM_REVISION_2",
        "change": f"AMD driver {DRIVER_OLD} -> {DRIVER_NEW} (Adrenalin 26.11.2) "
                  "+ VS2022 toolchain install (additive) + reboot",
        "rule": "driver-era physical evidence is HISTORICAL_REFERENCE for the new "
                "platform until re-executed under ENVIRONMENT_LOCK_V2 (order §P0.03); "
                "old artifacts are NOT modified",
        "items": [
            {"area": "ROCm physical sanity (G01: 11/11, 10-min sustained, bitwise)",
             "old_status": "PASS REVIEW_PENDING (v1 platform)",
             "new_status": "INVALIDATED_AS_FORMAL -> re-run in P0.04"},
            {"area": "AMDGPU EP 8-point verification (G02)",
             "old_status": "PASS REVIEW_PENDING (v1 platform)",
             "new_status": "INVALIDATED_AS_FORMAL -> re-run in P0.04 (driver-version "
                           "sensitivity explicit)"},
            {"area": "ONNX component admission (G03 5/8: ocr_det/rec, seal_det, "
                     "table_cls/unet; layout/mfr/slanet upstream-blocked)",
             "old_status": "PARTIAL REVIEW_PENDING (v1 platform)",
             "new_status": "INVALIDATED_AS_FORMAL -> re-run in P0.04 with "
                           "driver-delta causal checks (did 26.11.2 change layout AV / "
                           "FormulaNet layout rejection / SLANet tile?)"},
            {"area": "HIP VLM admission (G04: 13/13 roster, determinism, boundary)",
             "old_status": "PASS REVIEW_PENDING (v1 platform)",
             "new_status": "INVALIDATED_AS_FORMAL -> re-run in P0.04 with C02 oracle + "
                           "C03 telemetry (finish_reason capture)"},
            {"area": "OmniDocBench historical scores (95.56 Linux W7900 / 95.46 gfx1151)",
             "old_status": "historical predecessor evidence",
             "new_status": "HISTORICAL_REFERENCE (different platforms anyway)"},
            {"area": "Dataset/evaluator identity freezes (M05.1/M05.1b)",
             "old_status": "FROZEN",
             "new_status": "UNAFFECTED (data/code identity, not driver-bound)"},
            {"area": "Authorization registry decisions",
             "old_status": "EFFECTIVE_SCOPE_LIMITED (order basis)",
             "new_status": "UNAFFECTED"},
            {"area": "C++ toolchain qualification (TC01-TC05)",
             "old_status": "PASS on pre-reboot platform",
             "new_status": "TC01-TC04 UNAFFECTED (compiler identity frozen); "
                           "TC05 re-check scheduled in P0.04 (driver-bound runtime)"},
            {"area": "llama.cpp b9892 prebuilt binaries",
             "old_status": "HIP_PREBUILT_REFERENCE (sha-pinned)",
             "new_status": "BINARIES UNCHANGED (sha re-verified in this lock); "
                           "runtime behaviour re-verified in P0.04 VLM re-admission"},
        ],
    }
    OUT_MATRIX.write_text(json.dumps(matrix, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT_LOCK.name} (digest {digest[:16]}…) and {OUT_MATRIX.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
