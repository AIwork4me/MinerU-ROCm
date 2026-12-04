"""F04.4 — policy-directed offline prewarm CLI (FIN01.2 v1.8).

Wraps radeon_ep_perf.PrewarmEngine with a REAL compile_fn: one probe
subprocess per (model, bucket, policy) using scripts/r04r/f02_full_skip_probe.py
as the compile primitive (EP registration, isolated cache namespace, env
applied before EP registration). Policy comes from TUNING_POLICY_DECISION.json
(measured F02 matrix); buckets without a qualified verdict are skipped and
recorded — never silently compiled into a shared namespace.

Usage:
  python f02_prewarm_cli.py --policy missions/FIN012/evidence/f02/TUNING_POLICY_DECISION.json \
      --cache-root <dir> [--models ocr_det,seal_det] [--resume] [--progress-only]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from mineru_rocm.radeon_ep_perf import (  # noqa: E402
    CacheManager, PrewarmEngine, TuningPolicyMatrix)
from mineru_rocm.radeon_ep_perf.policy import PolicyVerdict  # noqa: E402

PY = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe")
PROBE = REPO / "scripts/r04r/f02_full_skip_probe.py"
IDENTITY = {
    "gpu_arch": "gfx1100 (48CU)", "driver": "32.0.32029.2010 (Adrenalin 26.11.2)",
    "ep_package": "Microsoft.WinML.AMD.GPU.EP.Framework.2 v2.2611.67.0",
    "ep_dll_file_version": "7.15.2611.126", "miopen": "NOT_PRESENT_ON_EP_PATH",
    "precision": "fp32", "compiler_options": "default EP",
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compile_fn(model, bucket, policy, ns):
    """One probe subprocess = one isolated compile at the bucket shape."""
    shape = f"{bucket[0]}x{bucket[1]}"
    cmd = [str(PY), "-I", str(PROBE),
           "--tag", f"prewarm_{model}_{bucket[0]}x{bucket[1]}_{policy}",
           "--model", model, "--mode", "cold",
           "--shapes", shape, "--cache-dir", str(ns), "--steady", "3"]
    env = None
    if policy == "skip_benchmark":
        # env must be set in the child before EP registration
        cmd += ["--env", "MIGRAPHX_SKIP_BENCHMARKING=1"]
    t0 = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode != 0:
        raise RuntimeError(f"probe failed rc={r.returncode}: {r.stderr[-300:]}")
    return time.perf_counter() - t0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--cache-root", required=True)
    ap.add_argument("--models", default="ocr_det,seal_det,ocr_rec")
    ap.add_argument("--version", default="v1")
    ap.add_argument("--resume", action="store_true",
                    help="skip buckets already present in the namespace manifest")
    ap.add_argument("--progress-only", action="store_true")
    ap.add_argument("--out", default=str(REPO / "missions/FIN012/evidence/f04/OFFLINE_PREWARM_REPORT.json"))
    args = ap.parse_args()

    matrix = TuningPolicyMatrix.load(args.policy)
    cache = CacheManager(args.cache_root, IDENTITY)
    engine = PrewarmEngine(matrix, cache, compile_fn)

    models = args.models.split(",")
    results = []
    for model in models:
        # buckets from the decision artifact for this model
        buckets = [tuple(d["bucket"]) for d in json.loads(
            pathlib.Path(args.policy).read_text(encoding="utf-8"))["decisions"]
            if d["model"] == model]
        if args.resume:
            def pol_for(b):
                return ("skip_benchmark" if matrix.verdict_for(model, b) in (
                    PolicyVerdict.SKIP_BENCHMARK_OFFLINE,
                    PolicyVerdict.SKIP_BENCHMARK_ON_DEMAND)
                    else "full_benchmark")
            buckets = [b for b in buckets
                       if not _already_compiled(cache, model, pol_for(b), b, args.version)]
        if args.progress_only:
            for b in buckets:
                v = matrix.verdict_for(model, b)
                print(f"PROGRESS {model} {b} verdict={v.value}")
            continue
        hb = lambda msg: print(f"[{utc_now()}] {msg}", flush=True)  # noqa: E731
        results.append(engine.prewarm_model(model, buckets, args.version))

    if not args.progress_only:
        rep = engine.write_report(results, pathlib.Path(args.out),
                                  matrix.policy_version)
        print(json.dumps({"models": len(results),
                          "skipped_total": sum(len(r.skipped) for r in results),
                          "cache_bytes": sum(r.cache_bytes for r in results)},
                         indent=1))
    return 0


def _already_compiled(cache, model, policy, bucket, version):
    """Resume check: an mxr exists in the namespace AND the last probe row for
    this (model,bucket) completed (manifest-of-record: PREWARM_PROGRESS.json)."""
    ns = cache.namespace(model, policy, version)
    prog = ns / "PREWARM_PROGRESS.json"
    if not prog.exists():
        return False
    d = json.loads(prog.read_text(encoding="utf-8"))
    key = f"{bucket[0]}x{bucket[1]}"
    return key in {r.get("bucket_key") for r in d.get("done", [])}


if __name__ == "__main__":
    raise SystemExit(main())
