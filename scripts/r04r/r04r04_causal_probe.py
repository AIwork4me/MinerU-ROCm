"""R04R-04 — MIOpen/MIGraphX causal A/B probe engine (FIN01.2 Amendment v1.6).

One process per arm (per order: independent, known-state cache dirs; frozen
model/driver/runtime identity). Measures with real timestamps:
  - ORT session create
  - first inference per shape (cold = compile+exec)
  - second inference (warm)
  - steady-state (3rd+)
Env overrides per arm are applied via --env KEY=VAL (repeatable) BEFORE EP
registration, so underlying libs see them via getenv().

Usage:
  python r04r04_causal_probe.py --tag A1 --cache-root <dir> --model ocr_det \
      --shapes 64x64 [--env K=V ...] [--keep-cache]

Cold arms start with an EMPTY per-run cache dir (fresh subdir each run).
Warm arms reuse --cache-dir directly.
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
}
OUT_DIR = REPO / "missions/FIN012/evidence/r04r/ab"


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
    tmp = pathlib.Path(os.environ.get("TEMP", ".")) / "r04r_probe.onnx"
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--model", choices=sorted(MODELS), default="ocr_det")
    ap.add_argument("--shapes", default="64x64")
    ap.add_argument("--cache-root", default=str(OUT_DIR / "caches"))
    ap.add_argument("--cache-dir", default="")
    ap.add_argument("--env", action="append", default=[])
    ap.add_argument("--keep-cache", action="store_true")
    args = ap.parse_args()

    for kv in args.env:
        k, _, v = kv.partition("=")
        os.environ[k] = v

    model = MODELS[args.model]
    if args.cache_dir:
        cache = pathlib.Path(args.cache_dir)
    else:
        cache = pathlib.Path(args.cache_root) / f"{args.tag}_{dt.datetime.now().strftime('%H%M%S')}"
        cache.mkdir(parents=True, exist_ok=True)

    ort, amd = register_ep()
    dev = probe_device(ort, amd)
    so = ort.SessionOptions()
    so.log_severity_level = 3
    so.add_provider_for_devices([dev], {"cache_dir": str(cache)})

    t0 = time.perf_counter()
    sess = ort.InferenceSession(str(model), so)
    t_sess = time.perf_counter() - t0
    iname = sess.get_inputs()[0].name

    rows = []
    rng = np.random.default_rng(20261204)
    for tok in args.shapes.split(","):
        h, w = (int(x) for x in tok.lower().split("x"))
        x = (rng.standard_normal((1, 3, h, w)).astype(np.float32) * 0.1 + 0.45)
        times = []
        for i in range(4):
            t0 = time.perf_counter()
            y = sess.run(None, {iname: x})
            times.append(round(time.perf_counter() - t0, 3))
        y0 = np.asarray(y[0])
        # numerical parity digest: last run's output bytes (float32 little-endian)
        ydig = hashlib.sha256(np.ascontiguousarray(y0).astype(np.float32).tobytes()).hexdigest()
        rows.append({"shape": [h, w], "t_run1_s": times[0], "t_run2_s": times[1],
                     "t_run3_s": times[2], "t_run4_s": times[3],
                     "out_finite": bool(np.isfinite(y0).all()),
                     "out_sha256_f32": ydig,
                     "out_sum": float(y0.sum()), "out_absmax": float(np.abs(y0).max())})

    rec = {
        "schema_version": 1,
        "artifact_id": "FIN012_ROOT04_CAUSAL_PROBE",
        "tag": args.tag,
        "generated_utc": utc_now(),
        "model": {"name": model.name,
                  "sha256": hashlib.sha256(model.read_bytes()).hexdigest()},
        "env_overrides": dict(kv.split("=", 1) for kv in args.env),
        "cache_dir": str(cache),
        "cache_files_before_listdir": sorted(p.name for p in cache.iterdir()) if cache.exists() else [],
        "session_create_s": round(t_sess, 3),
        "rows": rows,
        "sum_run1_s": round(sum(r["t_run1_s"] for r in rows), 3),
        "sum_steady_s": round(sum(r["t_run4_s"] for r in rows), 3),
        "ep_identity": "WinML AMD.GPU.EP.Framework.2 v2.2611.67.0 / DLLs 7.15.2611.126",
        "platform_revision": "FIN012_PLATFORM_REVISION_2 (driver 32.0.32029.2010)",
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"AB_{args.tag}.json"
    out.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(f"[{args.tag}] sess={t_sess:.3f}s run1={rec['sum_run1_s']}s steady={rec['sum_steady_s']}s "
          f"cache_files={len(rec['cache_files_before_listdir'])} -> {out.name}")
    if not args.keep_cache and not args.cache_dir:
        import shutil
        shutil.rmtree(cache, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
