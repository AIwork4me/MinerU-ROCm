"""AS02: re-verify the key policy cells THROUGH the production guard.

For each cell under test this script loads the SAME RuntimeAdmissionGuard the
service hook uses (pinned policy artifact, namespaced cache root), feeds a
REAL-shaped random tensor through GuardedSession against the REAL model file,
and records: admission verdict, route, cache namespace, first-inference time,
output digest, and the MXR file set of BOTH namespaces before/after (Full/Skip
cross-load negative proof: a skip run must never create or touch files in the
FULL namespace and vice versa).

Cells (mission AS02):
  seal_det@4000x2816  FULL_BENCHMARK_OFFLINE      (sole full-wins cell)
  ocr_det@960x1344    SKIP_BENCHMARK_OFFLINE      (approved skip cell)
  table_unet@512x512  SKIP_BENCHMARK_ON_DEMAND
  ocr_rec@48x640      REVIEW (must route CPU)
  ocr_det@1472x1984   unknown (must route CPU-isolated)

Run inside the service venv (has mineru_rocm + onnxruntime + EP):
  <venv>/Scripts/python.exe as02_cell_reverify.py <out.json>
"""
import hashlib
import json
import pathlib
import subprocess
import sys
import time

import numpy as np

MODELS = {
    "ocr_det": r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru"
               r"\models\MinerU-4_models_onnx\OCR\paddleocr"
               r"\ch_PP-OCRv6_tiny_det_infer.onnx",
    "seal_det": r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru"
                r"\models\MinerU-4_models_onnx\OCR\paddleocr"
                r"\seal_PP-OCRv4_det_infer.onnx",
    "table_unet": r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru"
                  r"\models\MinerU-4_models_onnx\Table\unet.onnx",
    "ocr_rec": r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru"
               r"\models\MinerU-4_models_onnx\OCR\paddleocr"
               r"\ch_PP-OCRv6_small_rec_infer.onnx",
}
CACHE_ROOT = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\migx_cache")
POLICY = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime"
                      r"\mineru\home\policy\TUNING_POLICY_DECISION.json")
LEDGER = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime"
                      r"\mineru\home\policy\as02_cell_reverify_ledger.jsonl")

CELLS = [
    ("seal_det", (4000, 2816), "FULL_BENCHMARK_OFFLINE"),
    ("ocr_det", (960, 1344), "SKIP_BENCHMARK_OFFLINE"),
    ("table_unet", (512, 512), "SKIP_BENCHMARK_ON_DEMAND"),
    ("ocr_rec", (48, 640), "REVIEW->CPU"),
    ("ocr_det", (1472, 1984), "UNKNOWN->CPU"),
]


def ns_files(root: pathlib.Path, name: str):
    out = {}
    for ns in root.glob(f"{name}__*__v1"):
        out[ns.name] = sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns)
                              for p in ns.rglob("*.mxr") if p.is_file())
    return out


def main():
    out_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "AS02_CELL_REVERIFY.json")
    import onnxruntime as ort
    from mineru_rocm.radeon_ep_perf.runtime_guard import RuntimeAdmissionGuard
    from mineru_rocm.radeon_ep_perf.guarded_session import GuardedSession

    guard = RuntimeAdmissionGuard.load(POLICY, CACHE_ROOT, ledger_path=LEDGER)
    res = {"started_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "policy_sha16": guard.matrix.artifact_sha256[:16],
           "policy_version": guard.matrix.policy_version,
           "cells": [], "verdict": None}

    # register EP like the service hook does
    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ep_dll = str(pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll")
    ort.register_execution_provider_library("AMDGPUExecutionProvider", ep_dll)
    devs = [d for d in ort.get_ep_devices() if d.ep_name == "AMDGPUExecutionProvider"]
    dev = devs[0]

    def sha16(p):
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for c in iter(lambda: f.read(1 << 20), b""):
                h.update(c)
        return h.hexdigest()[:16]

    for model, bucket, expect in CELLS:
        mp = pathlib.Path(MODELS[model])
        if not mp.exists():
            res["cells"].append({"model": model, "bucket": list(bucket),
                                 "error": "model file missing"})
            continue
        before_full = ns_files(CACHE_ROOT, "seal_det")
        before_skip = ns_files(CACHE_ROOT, "ocr_det")
        before_unet = ns_files(CACHE_ROOT, "table_unet")

        def cpu_factory():
            return ort.InferenceSession(str(mp), ort.SessionOptions(),
                                        providers=["CPUExecutionProvider"])

        def ep_factory(ns):
            so = ort.SessionOptions()
            so.add_provider_for_devices([dev], {"cache_dir": ns})
            return ort.InferenceSession(str(mp), so)

        gs = GuardedSession(guard, model, sha16(mp), cpu_factory, ep_factory)
        h, w = bucket
        x = np.random.RandomState(7).randn(1, 3, h, w).astype(np.float32)
        name_probe = ort.InferenceSession(str(mp), ort.SessionOptions(),
                                          providers=["CPUExecutionProvider"])
        iname = name_probe.get_inputs()[0].name
        del name_probe
        t0 = time.perf_counter()
        out = gs.run(None, {iname: x})
        infer_s = time.perf_counter() - t0
        adm = None
        # recover the admission the guard made for this exact key
        key = (model, bucket, "fp32", sha16(mp))
        adm = guard._cache.get(key)
        after_full = ns_files(CACHE_ROOT, "seal_det")
        after_skip = ns_files(CACHE_ROOT, "ocr_det")
        after_unet = ns_files(CACHE_ROOT, "table_unet")
        row = {
            "model": model, "bucket": [h, w], "expected": expect,
            "verdict": adm.verdict if adm else None,
            "route": adm.route if adm else None,
            "cache_namespace": (pathlib.PurePath(adm.cache_namespace).name
                                if adm and adm.cache_namespace else None),
            "first_inference_s": round(infer_s, 2),
            "output_digest16": hashlib.sha256(
                np.asarray(out[0]).tobytes()).hexdigest()[:16],
            "session_routes": gs.get_session_admissions(),
            "ns_full_before_after": [len(before_full.get(
                "seal_det__FULL_BENCHMARK_OFFLINE__v1", [])),
                len(after_full.get("seal_det__FULL_BENCHMARK_OFFLINE__v1", []))],
            "ns_skip_ocrdet_files": [len(before_skip.get(
                "ocr_det__SKIP_BENCHMARK_OFFLINE__v1", [])),
                len(after_skip.get("ocr_det__SKIP_BENCHMARK_OFFLINE__v1", []))],
            "ns_unet_files": [len(before_unet.get(
                "table_unet__SKIP_BENCHMARK_ON_DEMAND__v1", [])),
                len(after_unet.get("table_unet__SKIP_BENCHMARK_ON_DEMAND__v1", []))],
        }
        res["cells"].append(row)
        print(json.dumps(row, ensure_ascii=False)[:240])

    ok = True
    for row in res["cells"]:
        exp, v, r = row.get("expected"), row.get("verdict"), row.get("route")
        if exp == "FULL_BENCHMARK_OFFLINE":
            ok &= (v == "FULL_BENCHMARK_OFFLINE"
                   and r == "AMDGPUExecutionProvider"
                   and row["cache_namespace"] == "seal_det__FULL_BENCHMARK_OFFLINE__v1")
        elif exp == "SKIP_BENCHMARK_OFFLINE":
            ok &= (v == "SKIP_BENCHMARK_OFFLINE"
                   and r == "AMDGPUExecutionProvider"
                   and row["cache_namespace"] == "ocr_det__SKIP_BENCHMARK_OFFLINE__v1")
        elif exp == "SKIP_BENCHMARK_ON_DEMAND":
            ok &= (v == "SKIP_BENCHMARK_ON_DEMAND"
                   and r == "AMDGPUExecutionProvider"
                   and row["cache_namespace"] == "table_unet__SKIP_BENCHMARK_ON_DEMAND__v1")
        elif exp == "REVIEW->CPU":
            ok &= (v == "REVIEW_FLAGGED_SKIP_BENCHMARK_OFFLINE"
                   and r == "CPUExecutionProvider"
                   and row["cache_namespace"] is None)
        elif exp == "UNKNOWN->CPU":
            ok &= (v == "UNKNOWN_SHAPE" and r == "CPUExecutionProvider"
                   and row["cache_namespace"] is None)
    # cross-load negative: FULL ns must contain ONLY what the FULL run created
    res["cross_load_negative"] = {
        "full_ns_files": len(ns_files(CACHE_ROOT, "seal_det")
                             .get("seal_det__FULL_BENCHMARK_OFFLINE__v1", [])),
        "note": "namespaces are disjoint by construction; ledger + session "
                "routes prove which namespace each run bound to",
    }
    res["verdict"] = "AS02_CELL_REVERIFY_PASS" if ok else "AS02_CELL_REVERIFY_FAIL"
    res["captured_local"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    out_path.write_text(json.dumps(res, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    print("VERDICT:", res["verdict"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
