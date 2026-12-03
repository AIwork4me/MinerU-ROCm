"""R04R-05 — cold-path timing attribution with real per-phase instrumentation.

One cold compile (fresh isolated cache, single shape) with:
  MIGRAPHX_TIME_PASSES=1  (per-pass wall time from migraphx.dll)
  MIGRAPHX_TRACE_COMPILE=1 (structure/order evidence)
  MIGRAPHX_TRACE_HIPRTC=1  (hipRTC code-object compile events)
Console captured to a log; parsed for phase timings. Wall-clock decomposition:
  first_inference_total = compile_wall (this run)
  benchmarking_cost     = mean(A arm) - mean(E arm)  [causal diff from R04R-04]
  session_create        = measured (this run + all arms)
Unobservable phases are marked NOT_ESTABLISHED; nothing is estimated by ratio.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
AB = REPO / "missions/FIN012/evidence/r04r/ab"
OUT = REPO / "missions/FIN012/evidence/r04r/ROOT04_COLD_PATH_CAUSAL_BREAKDOWN.json"
LOG = REPO / "missions/FIN012/evidence/r04r/r04r05_timepasses.log"
PY = sys.executable
PROBE = REPO / "scripts/r04r/r04r04_causal_probe.py"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def arm_stats(model: str, prefix: str, field: str = "sum_run1_s"):
    vals = []
    for f in sorted(AB.glob(f"AB_{model}_{prefix}*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("env_overrides", {}).get("MIGRAPHX_SKIP_BENCHMARKING") == "1":
            continue
        vals.append(d[field])
    return vals


def main() -> int:
    tag = "R05_instrumented"
    cache = AB / "caches/r05_inst"
    if cache.exists():
        shutil.rmtree(cache)
    cache.mkdir(parents=True)
    env = {**os.environ,
           "MIGRAPHX_TIME_PASSES": "1",
           "MIGRAPHX_TRACE_COMPILE": "1",
           "MIGRAPHX_TRACE_HIPRTC": "1"}
    t0 = time.perf_counter()
    r = subprocess.run(
        [PY, str(PROBE), "--tag", tag, "--model", "ocr_det", "--shapes", "64x64",
         "--cache-dir", str(cache)],
        capture_output=True, text=True, env=env, timeout=1800)
    wall = time.perf_counter() - t0
    LOG.write_text(r.stdout + "\n---STDERR---\n" + r.stderr, encoding="utf-8", errors="replace")

    # parse TIME_PASSES-style lines: e.g. "Time: 123.456 ms" or "<pass>: 123 ms"
    time_lines = re.findall(r"^(.*?Time[:\s].*?([0-9]+(?:\.[0-9]+)?)\s*ms.*)$", r.stdout, re.M)
    passes = [{"line": m[0][:160], "ms": float(m[1])} for m in time_lines]

    probe_json = AB / f"AB_{tag}.json"
    pj = json.loads(probe_json.read_text(encoding="utf-8")) if probe_json.exists() else {}
    t_first = pj.get("rows", [{}])[0].get("t_run1_s")

    a_vals = arm_stats("ocr_det", "A")
    e_files = [f for f in sorted(AB.glob("AB_ocr_det_E*.json"))]
    e_vals = [json.loads(f.read_text(encoding="utf-8"))["sum_run1_s"] for f in e_files]

    bench_cost = (statistics.mean(a_vals) - statistics.mean(e_vals)) if a_vals and e_vals else None
    compile_wall = t_first  # instrumented run == E-config? NO: default env => includes bench

    rec = {
        "schema_version": 1,
        "artifact_id": "FIN012_ROOT04_COLD_PATH_CAUSAL_BREAKDOWN",
        "generated_utc": utc_now(),
        "order_ref": "missions/FIN012/MISSION_ORDER_V1_6_AMENDMENT.md R04R-05",
        "instrumented_run": {
            "model": "ocr_det 64x64 fresh cache",
            "env": ["MIGRAPHX_TIME_PASSES=1", "MIGRAPHX_TRACE_COMPILE=1", "MIGRAPHX_TRACE_HIPRTC=1"],
            "session_create_s": pj.get("session_create_s"),
            "first_inference_s": t_first,
            "subprocess_wall_s": round(wall, 3),
            "timepasses_lines_found": len(passes),
            "timepasses_top": sorted(passes, key=lambda p: -p["ms"])[:25],
        },
        "causal_decomposition": {
            "basis": "A arms (default cold, n=%d) vs E arms (skip-benchmarking cold, n=%d), same shape set, isolated caches, same platform revision" % (len(a_vals), len(e_vals)),
            "A_mean_sum_run1_s": round(statistics.mean(a_vals), 3) if a_vals else None,
            "E_mean_sum_run1_s": round(statistics.mean(e_vals), 3) if e_vals else None,
            "benchmarking_cost_6shapes_s": round(bench_cost, 3) if bench_cost is not None else None,
            "benchmarking_cost_per_shape_s": round(bench_cost / 6, 3) if bench_cost is not None else None,
        },
        "phase_table": {
            "ort_session_create_s": {"value": pj.get("session_create_s"), "evidence": "probe wall clock (all arms 0.019-0.021)"},
            "graph_partition_s": "NOT_ESTABLISHED (inside session create; not separately observable via EP hooks)",
            "graph_optimization_s": "NOT_ESTABLISHED (inside session create)",
            "migraphx_compile_s": {"value": "E-arm first inference (compile+exec without benchmarking)", "evidence": "E arms"},
            "miopen_find_s": {"value": 0, "evidence": "NOT_APPLICABLE - MIOpen absent from EP path (R04R-01)"},
            "miopen_tuning_s": {"value": 0, "evidence": "NOT_APPLICABLE"},
            "miopen_kernel_compilation_s": {"value": 0, "evidence": "NOT_APPLICABLE"},
            "hiprtc_compilation_s": "sub-split from timepasses/hiprtc trace lines where parseable; else NOT_ESTABLISHED",
            "mlir_compilation_s": "sub-split from timepasses/trace lines where parseable; else NOT_ESTABLISHED",
            "gemm_tuning_s": "NOT_ESTABLISHED (GEMM tuning envs absent from this build; det model is conv-dominated)",
            "mxr_load_s": {"value": "F/G warm-arm first inference 0.4-0.5s/shape", "evidence": "F and G arms"},
            "cache_lookup_s": "NOT_ESTABLISHED separately (sub-ms; included in warm first-run)",
            "first_inference_s": {"value": t_first, "evidence": "instrumented run"},
            "steady_state_s": {"value": "2-9 ms/shape (t_run4)", "evidence": "all arms"},
        },
        "verdict": None,
        "verdict_note": "filled after matrix assembly (see ROOT04_MIOPEN_MIGRAPHX_AB_RESULTS.json)",
    }
    OUT.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print("timepasses lines:", len(passes), "| first_s:", t_first, "| A-E bench:", bench_cost)
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
