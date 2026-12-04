"""F02.5 — Full-benchmarking vs Skip-benchmarking four-arm probe (FIN01.2 v1.8).

One process per cell (order F02.5). Extends R04R-04 causal probe with:
  - all five GPU-admitted ONNX models
  - input spec introspection (fixed + dynamic dims)
  - steady-state sampling with p50/p95/p99 (default 100 samples)
  - per-run determinism digests at runs {1,2,3,5,10,25,50,100}
  - per-shape cache delta (file count/bytes before/after = compile evidence)
  - CPU-reference mode (EP warm output vs CPU output, max_abs_err in-process)
  - psutil RSS before/after; input sha256; strict JSON row output

Env overrides via --env KEY=VAL applied BEFORE EP registration.
Cache namespaces are disjoint per tuning policy (order F02.5 isolation rule).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import subprocess
import statistics
import time

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[2]
IJB = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot")
MODELS = {
    "ocr_det": IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx",
    "ocr_rec": IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_small_rec_infer.onnx",
    "seal_det": IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/seal_PP-OCRv4_det_infer.onnx",
    "table_cls": IJB / ".runtime/mineru/models/MinerU-4_models_onnx/Table/PP-LCNet_x1_0_table_cls.onnx",
    "table_unet": IJB / ".runtime/mineru/models/MinerU-4_models_onnx/Table/unet.onnx",
}
OUT_DIR = REPO / "missions/FIN012/evidence/f02/raw"
CACHE_ROOT = IJB / ".runtime/fin001/f02_caches"
DET_STEADY_DIGEST_RUNS = {1, 2, 3, 5, 10, 25, 50, 100}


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
    tmp = pathlib.Path(os.environ.get("TEMP", ".")) / "f02_probe.onnx"
    onnx.save(m, str(tmp))
    for d in amd:
        try:
            so = ort.SessionOptions()
            so.log_severity_level = 3
            so.add_provider_for_devices([d], {})
            s = ort.InferenceSession(str(tmp), so)
            s.run(None, {"x": np.ones(4, np.float32)})
            return d
        except Exception:
            continue
    raise RuntimeError("no executable AMDGPU device")


def cache_state(c: pathlib.Path):
    if not c.exists():
        return {"files": 0, "bytes": 0}
    files = [p for p in c.rglob("*") if p.is_file()]
    return {"files": len(files), "bytes": sum(p.stat().st_size for p in files)}


def build_input(model_slot: str, meta, shape_hint, rng):
    """Deterministic input honoring the model's KNOWN input layout.

    Explicit per-model specs (lesson from the 2026-12-04 first launch: generic
    introspection mangles NCHW symbolic dims and fed rec [1,3,640,1] instead
    of [1,3,48,640]; symbolic layouts are never guessed again):
      det models:  [1, 3, H, W]          (hint = (H, W))
      ocr_rec:     [1, 3, 48, W]         (hint = (48, W))
      fixed models: session metadata must be all-concrete; copied verbatim.
    """
    sym = [i for i, d in enumerate(meta.shape) if not (isinstance(d, int) and d > 0)]
    if model_slot in ("ocr_det", "seal_det", "table_unet"):
        # table_unet input is ['batch',3,'height','width'] (MODEL_LOCK "fixed"
        # note corrected by introspection 2026-12-04); B03 admission fed 512x512
        h, w = shape_hint
        dims = [1, 3, int(h), int(w)]
    elif model_slot == "ocr_rec":
        h, w = shape_hint
        if h != 48:
            raise ValueError(f"ocr_rec height must be 48, got {h}")
        dims = [1, 3, 48, int(w)]
    else:
        if sym:
            raise ValueError(
                f"{model_slot}: symbolic input dims {meta.shape} but no explicit "
                "spec on record; refusing to guess (order: no mixed input configs)")
        dims = [int(d) for d in meta.shape]
    t = (rng.standard_normal(dims) * 0.1 + 0.45)
    return np.ascontiguousarray(t.astype(np.float32)), dims, sym


def digest(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a, dtype=np.float32).tobytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--model", choices=sorted(MODELS), required=True)
    ap.add_argument("--mode", choices=["cold", "warm", "cross", "cpu_ref"], default="cold")
    ap.add_argument("--shapes", default="")  # h x w,...; empty = introspect fixed
    ap.add_argument("--cache-dir", default="")
    ap.add_argument("--env", action="append", default=[])
    ap.add_argument("--steady", type=int, default=100)
    ap.add_argument("--budget-per-shape-s", type=float, default=900.0)
    ap.add_argument("--keep-cache", action="store_true")
    args = ap.parse_args()

    for kv in args.env:
        k, _, v = kv.partition("=")
        os.environ[k] = v

    model = MODELS[args.model]
    if args.cache_dir:
        cache = pathlib.Path(args.cache_dir)
    elif args.mode in ("warm", "cpu_ref"):
        cache = CACHE_ROOT / f"C_full_{args.model}"
    elif args.mode == "cross":
        cache = CACHE_ROOT / f"C_full_{args.model}"
    else:
        cache = CACHE_ROOT / f"tmp_{args.tag}_{dt.datetime.now().strftime('%H%M%S')}"
    cache.mkdir(parents=True, exist_ok=True)

    try:
        import psutil
        proc = psutil.Process(os.getpid())
        rss_before = proc.memory_info().rss
    except Exception:
        rss_before = None

    ort, amd = register_ep()
    dev = probe_device(ort, amd)
    so = ort.SessionOptions()
    so.log_severity_level = 3
    so.add_provider_for_devices([dev], {"cache_dir": str(cache)})

    t0 = time.perf_counter()
    sess = ort.InferenceSession(str(model), so)
    t_sess = time.perf_counter() - t0
    metas = sess.get_inputs()

    # resolve shape list
    if args.shapes:
        shapes = [tuple(int(x) for x in tok.lower().split("x")) for tok in args.shapes.split(",")]
    else:
        shapes = [tuple(int(d) for d in m.shape[1:3]) if all(isinstance(d, int) and d > 0 for d in m.shape) else None
                  for m in metas]
        shapes = [s for s in shapes if s] or [(224, 224)]

    rows = []
    censored = []
    rng = np.random.default_rng(20261204)
    for shp in shapes:
        cache_before = cache_state(cache)
        feeds = {}
        dims_used = []
        input_meta = [{"name": m.name, "declared_shape": [str(d) for d in m.shape]}
                      for m in metas]
        for m in metas:
            arr, dims, sym = build_input(args.model, m, shp, rng)
            feeds[m.name] = arr
            dims_used.append(dims)
        in_sha = hashlib.sha256(b"".join(np.ascontiguousarray(v).tobytes() for v in feeds.values())).hexdigest()

        t_start = time.perf_counter()
        y1 = sess.run(None, feeds)
        t_run1 = time.perf_counter() - t_start
        if t_run1 > args.budget_per_shape_s:
            censored.append({"shape": list(shp), "t_run1_s": round(t_run1, 3),
                             "note": "BUDGET_CENSORED: run1 exceeded per-shape budget; steady sampling skipped"})
            rows.append({"shape": list(shp), "dims": dims_used, "input_meta": input_meta, "input_sha256": in_sha,
                         "t_run1_s": round(t_run1, 3), "censored": True,
                         "cache_delta": {k: cache_state(cache)[k] - cache_before[k] for k in ("files", "bytes")}})
            continue

        y1_0 = np.asarray(y1[0])
        digests = {1: digest(y1_0)}
        t2 = time.perf_counter(); sess.run(None, feeds); t_run2 = time.perf_counter() - t2
        steady = []
        out_absmax = float(np.abs(y1_0).max())
        out_sum = float(y1_0.sum())
        n_runs = max(args.steady, 3)
        for i in range(3, n_runs + 1):
            ta = time.perf_counter()
            yi = sess.run(None, feeds)
            if i <= 2:
                continue
            steady.append(time.perf_counter() - ta)
            if i in DET_STEADY_DIGEST_RUNS:
                digests[i] = digest(np.asarray(yi[0]))

        steady_sorted = sorted(steady)
        p = lambda q: round(steady_sorted[min(len(steady_sorted) - 1, int(q * len(steady_sorted)))], 4)
        cache_after = cache_state(cache)
        rows.append({
            "shape": list(shp), "dims": dims_used, "input_sha256": in_sha,
            "t_run1_s": round(t_run1, 3), "t_run2_s": round(t_run2, 3),
            "steady_n": len(steady), "steady_p50_s": p(0.50), "steady_p95_s": p(0.95), "steady_p99_s": p(0.99),
            "digests_by_run": {str(k): v for k, v in sorted(digests.items())},
            "unique_digests": len(set(digests.values())),
            "out_finite": bool(np.isfinite(y1_0).all()),
            "out_absmax": out_absmax, "out_sum": out_sum,
            "cache_before": cache_before, "cache_after": cache_after,
            "cache_delta": {k: cache_after[k] - cache_before[k] for k in ("files", "bytes")},
            "censored": False,
        })

    # CPU reference comparison (mode cpu_ref): same inputs, CPUExecutionProvider
    cpu_max_err = None
    if args.mode == "cpu_ref":
        cso = ort.SessionOptions()
        cso.log_severity_level = 3
        csess = ort.InferenceSession(str(model), cso, providers=["CPUExecutionProvider"])
        rng2 = np.random.default_rng(20261204)
        for shp in shapes:
            feeds = {}
            for m in metas:
                arr, _, _ = build_input(args.model, m, shp, rng2)
                feeds[m.name] = arr
            yc = np.asarray(csess.run(None, feeds)[0])
            yg = np.asarray(sess.run(None, feeds)[0])
            err = float(np.abs(yc.astype(np.float64) - yg.astype(np.float64)).max())
            r = next((x for x in rows if x["shape"] == list(shp)), None)
            if r is not None:
                r["cpu_ref_max_abs_err"] = err
                r["cpu_ref_digest"] = digest(yc)
            cpu_max_err = max(cpu_max_err or 0.0, err)

    try:
        rss_after = psutil.Process(os.getpid()).memory_info().rss
    except Exception:
        rss_after = None

    rec = {
        "schema_version": 1,
        "artifact_id": "FIN012_F02_FULL_VS_SKIP_RAW_ROW",
        "tag": args.tag,
        "generated_utc": utc_now(),
        "order_ref": "missions/FIN012/MISSION_ORDER_V1_8_FINAL_OVERNIGHT.md F02.5",
        "mode": args.mode,
        "model": {"name": model.name, "slot": args.model,
                  "sha256": hashlib.sha256(model.read_bytes()).hexdigest()},
        "env_overrides": dict(kv.split("=", 1) for kv in args.env),
        "tuning_policy": "skip_benchmark" if any("SKIP_BENCHMARKING=1" in kv for kv in args.env) else "full_benchmark",
        "cache_dir": str(cache), "cache_ns_state": cache_state(cache),
        "session_create_s": round(t_sess, 3),
        "rows": rows, "censored": censored,
        "cpu_ref_mode_max_abs_err": cpu_max_err,
        "rss_before": rss_before, "rss_after": rss_after,
        "ep_identity": "WinML AMD.GPU.EP.Framework.2 v2.2611.67.0 / DLLs 7.15.2611.126",
        "gpu_driver": "32.0.32029.2010 (PLATFORM_REVISION_2)",
        "gpu_mem_telemetry": "NOT_MEASURED (perf-counter query unreliable from probe; disclosed per plan)",
        "determinism_note": "digests_by_run keys are run indices; unique_digests==1 => bitwise-stable within cell",
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{args.tag}.json"
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    tmp.replace(out)
    with (OUT_DIR / "FULL_VS_SKIP_RAW_RESULTS.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"tag": args.tag, "mode": args.mode, "model": args.model,
                            "policy": rec["tuning_policy"],
                            "session_create_s": rec["session_create_s"],
                            "rows": [{"shape": r["shape"], "t_run1_s": r.get("t_run1_s"),
                                      "t_run2_s": r.get("t_run2_s"),
                                      "p50": r.get("steady_p50_s"), "p95": r.get("steady_p95_s"),
                                      "p99": r.get("steady_p99_s"),
                                      "unique_digests": r.get("unique_digests"),
                                      "cpu_ref_max_abs_err": r.get("cpu_ref_max_abs_err"),
                                      "cache_delta_files": r.get("cache_delta", {}).get("files"),
                                      "censored": r.get("censored", False)} for r in rows]}) + "\n")
    print(json.dumps({"tag": args.tag, "t_sess": round(t_sess, 3),
                      "run1": [(r["shape"], r.get("t_run1_s")) for r in rows],
                      "censored": len(censored)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
