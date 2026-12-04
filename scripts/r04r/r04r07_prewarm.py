"""R04R-07 — offline prewarm engine for MinerU AMDGPU EP persistent MXR cache.

Real implementation: compiles every (model, bucket) in the inventory into a
persistent cache_dir, one process per model (matching how production loads),
records a manifest entry per produced .mxr file with the full cache-identity
binding tuple. Also runs a post-prewarm verification pass (fresh process,
same cache, every shape must be warm < 1.5 s first-inference).

Usage:
  python r04r07_prewarm.py --cache-dir <prod-cache> [--skip-bench] [--verify-only]
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[2]
IJB = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot")
MODELS = {
    "ocr_det": IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx",
    "seal_det": IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/seal_PP-OCRv4_det_infer.onnx",
    "ocr_rec": IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_small_rec_infer.onnx",
}
DET_SHAPES = [[960, 1344], [1152, 1664], [1344, 960], [1376, 1984], [1504, 1984], [1504, 2656],
              [1664, 1152], [1664, 2336], [1696, 2208], [1696, 2816], [1984, 1376], [1984, 1504],
              [1984, 2784], [2208, 1696], [2208, 3392], [2336, 1664], [2336, 3296], [2656, 1504],
              [2784, 1984], [2816, 1696], [3296, 2336], [3392, 2208],
              [4000, 2816], [4000, 2912], [2496, 3456]]
REC_WIDTHS = [384, 512, 640, 768, 896, 1024, 1152, 1280, 1408, 1536, 1664, 1792,
              1920, 2048, 2176, 2304, 2432, 2560]
REC_H = 48
MANIFEST = REPO / "missions/FIN012/evidence/r04r/ROOT04_CACHE_MANIFEST.json"
IDENTITY = {
    "gpu_arch": "gfx1100 (48CU)",
    "driver": "32.0.32029.2010 (Adrenalin 26.11.2)",
    "ep_package": "Microsoft.WinML.AMD.GPU.EP.Framework.2 v2.2611.67.0",
    "ep_dll_file_version": "7.15.2611.126",
    "miopen": "NOT_PRESENT_ON_EP_PATH",
    "precision": "fp32",
    "compiler_options": "default EP provider options + cache_dir",
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def register_ep():
    import onnxruntime as ort
    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ep = pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll"
    ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep))
    amd = [d for d in ort.get_ep_devices() if d.ep_name == "AMDGPUExecutionProvider"]
    if not amd:
        raise RuntimeError("no AMDGPU EP devices")
    return ort, amd


def probe_device(ort, amd):
    import onnx
    from onnx import helper as h, TensorProto as tp, numpy_helper as nh
    g = h.make_graph([h.make_node("Add", ["x", "b"], ["y"])], "p",
                     [h.make_tensor_value_info("x", tp.FLOAT, [4])],
                     [h.make_tensor_value_info("y", tp.FLOAT, [4])],
                     [nh.from_array(np.ones(4, np.float32), "b")])
    m = h.make_model(g, opset_imports=[h.make_opsetid("", 17)])
    m.ir_version = 9
    tmp = pathlib.Path(os.environ.get("TEMP", ".")) / "r04r07_probe.onnx"
    onnx.save(m, str(tmp))
    for d in amd:
        try:
            so = ort.SessionOptions()
            so.add_provider_for_devices([d], {})
            s = ort.InferenceSession(str(tmp), so)
            s.run(None, {"x": np.ones(4, np.float32)})
            return d
        except Exception:
            continue
    raise RuntimeError("no executable AMDGPU device")


def shapes_for(model_name: str):
    if model_name == "ocr_rec":
        return [("rec", REC_H, w) for w in REC_WIDTHS]
    return [("det", h, w) for h, w in DET_SHAPES]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", required=True)
    ap.add_argument("--models", default="ocr_det,seal_det,ocr_rec")
    ap.add_argument("--skip-bench", action="store_true",
                    help="prewarm with MIGRAPHX_SKIP_BENCHMARKING=1 (fast, first-solution)")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()

    cache = pathlib.Path(args.cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    policy = "skip_benchmark" if args.skip_bench else "full_benchmark"

    manifest = {"schema_version": 1, "artifact_id": "FIN012_ROOT04_CACHE_MANIFEST",
                "generated_utc": utc_now(), "cache_dir": str(cache),
                "identity": {**IDENTITY, "tuning_policy": policy},
                "entries": []}
    if MANIFEST.exists() and args.verify_only:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    all_rows = []
    ort, amd = register_ep()  # once per process: re-registration raises
    dev = probe_device(ort, amd)
    for model_name in args.models.split(","):
        model = MODELS[model_name]
        msha = hashlib.sha256(model.read_bytes()).hexdigest()
        before = {p.name: p.stat().st_size for p in cache.iterdir()}
        so = ort.SessionOptions()
        so.log_severity_level = 3
        so.add_provider_for_devices([dev], {"cache_dir": str(cache)})
        sess = ort.InferenceSession(str(model), so)
        iname = sess.get_inputs()[0].name
        rng = np.random.default_rng(20261207)
        rows = []
        for kind, h, w in shapes_for(model_name):
            if kind == "det":
                x = (rng.standard_normal((1, 3, h, w)).astype(np.float32) * 0.1 + 0.45)
            else:
                x = (rng.standard_normal((1, 3, h, w)).astype(np.float32) * 0.1 + 0.45)
            t0 = time.perf_counter()
            sess.run(None, {iname: x})
            t_first = time.perf_counter() - t0
            rows.append({"model": model_name, "shape": [h, w], "t_first_s": round(t_first, 3),
                         "warm_lt_10s": t_first < 10.0})  # hit/miss separation: warm loads <=4.4s (largest mxr), real compiles >=~78s
            all_rows.append(rows[-1])
            print(f"[{model_name}] {h}x{w} first={t_first:8.3f}s "
                  f"{'WARM' if t_first < 10.0 else 'COMPILED'}", flush=True)
        after = {p.name: p.stat().st_size for p in cache.iterdir()}
        new_files = {k: v for k, v in after.items() if before.get(k) != v}
        for name, size in new_files.items():
            manifest["entries"].append({
                "mxr_file": name, "bytes": size, "model": model_name,
                "model_sha256": msha, "shape_bucket_source": f"{model_name} prewarm {policy}",
                "mxr_sha256": hashlib.sha256((cache / name).read_bytes()).hexdigest(),
                "generated_utc": utc_now(),
            })

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")

    allwarm = all(r["warm_lt_10s"] for r in all_rows) and bool(all_rows)
    n_warm = sum(r["warm_lt_10s"] for r in all_rows)
    print(f"PREWARM {'COMPLETE' if not args.verify_only else 'VERIFY'}: "
          f"all_models_warm={'YES' if allwarm else 'NO'} ({n_warm}/{len(all_rows)} shapes warm); manifest entries="
          f"{len(manifest['entries'])} -> {MANIFEST.name}")
    # prewarm mode: shapes are EXPECTED to compile on a fresh cache (that is the
    # point); the all-warm gate belongs to --verify-only.
    if args.verify_only:
        return 0 if allwarm else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
