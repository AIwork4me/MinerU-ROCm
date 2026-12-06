"""AS02b: MEASURED qualification of the REAL production det shapes.

Root cause (owner escalation 2026-12-06): the F02 matrix was measured on
whole-page shapes; production feeds per-crop shapes (63 unique, heights
96-192px) which matched NO cell, so AS02 exact-shape admission routed ALL
production det inference CPU-isolated while the GPU idled (4-probe evidence:
EP wins on real shapes, 1.17x-9.8x).

This script measures every real production shape with the F02 methodology:
  - CPU reference latency + outputs
  - EP (AMDGPU) compile INTO THE PRODUCTION NAMESPACE cache + warm latency
  - numeric envelope: max |cpu - ep| over the output tensor
Verdict per shape:
  EP faster AND max_diff <= 1e-4  -> SKIP_BENCHMARK_OFFLINE (VALID)
  otherwise                        -> CPU (NOT_QUALIFIED, reason recorded)
Emits TUNING_POLICY_DECISION_V2.json (13 original cells + measured cells)
plus a .sha256 pin. No self-signed quality acceptance: ocr_det verdicts come
from measured performance + numeric equality, exactly like the original F02
det cells; review-pending semantics for rec/cls are untouched.
"""
import json
import pathlib
import subprocess
import sys
import time

import numpy as np
import onnxruntime as ort

MODEL = (r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\models"
         r"\MinerU-4_models_onnx\OCR\paddleocr\ch_PP-OCRv6_tiny_det_infer.onnx")
LEDGER = (r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home"
          r"\policy\runtime_admissions.jsonl")
NS = (r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\migx_cache"
      r"\ocr_det__SKIP_BENCHMARK_OFFLINE__v1")
OLD_POLICY = (r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence"
              r"\f02\TUNING_POLICY_DECISION.json")
OUT = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012"
                   r"\evidence\fa02\AS02B_PRODUCTION_SHAPE_QUALIFICATION.json")
OUT_V2 = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012"
                      r"\evidence\fa02\TUNING_POLICY_DECISION_V2.json")
DIFF_GATE = 1e-4
WARM_N = 30


def main():
    # 1. shape histogram from the runtime ledger
    from collections import Counter
    shapes = Counter()
    for l in pathlib.Path(LEDGER).read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(l)
        except Exception:
            continue
        if r.get("model") == "ocr_det":
            shapes[tuple(r["bucket"])] += 1
    todo = sorted(shapes.items(), key=lambda kv: (-kv[1], kv[0]))
    print(f"{len(todo)} unique production shapes", flush=True)

    # 2. EP setup
    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ort.register_execution_provider_library(
        "AMDGPUExecutionProvider",
        str(pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll"))
    dev = [d for d in ort.get_ep_devices()
           if d.ep_name == "AMDGPUExecutionProvider"][0]

    so_ep = ort.SessionOptions()
    so_ep.add_provider_for_devices([dev], {"cache_dir": NS})
    s_ep = ort.InferenceSession(MODEL, so_ep)
    s_cpu = ort.InferenceSession(MODEL, ort.SessionOptions(),
                                 providers=["CPUExecutionProvider"])
    name = s_ep.get_inputs()[0].name

    rows = []
    for i, ((h, w), freq) in enumerate(todo):
        x = np.random.RandomState(7).randn(1, 3, h, w).astype(np.float32)
        # CPU reference
        t0 = time.perf_counter()
        for _ in range(WARM_N):
            out_cpu = s_cpu.run(None, {name: x})[0]
        cpu_ms = (time.perf_counter() - t0) / WARM_N * 1000
        # EP: first run may compile (lands in production namespace), then warm
        t0 = time.perf_counter()
        out_ep = s_ep.run(None, {name: x})[0]
        compile_s = time.perf_counter() - t0
        t0 = time.perf_counter()
        for _ in range(WARM_N):
            out_ep = s_ep.run(None, {name: x})[0]
        ep_ms = (time.perf_counter() - t0) / WARM_N * 1000
        diff = float(np.max(np.abs(np.asarray(out_cpu, np.float32)
                                   - np.asarray(out_ep, np.float32))))
        ep_wins = ep_ms < cpu_ms
        passed = ep_wins and diff <= DIFF_GATE
        rows.append({
            "model": "ocr_det", "bucket": [h, w], "ledger_freq": freq,
            "cpu_ms": round(cpu_ms, 2), "ep_ms": round(ep_ms, 2),
            "compile_s": round(compile_s, 1) if compile_s > 0.5 else None,
            "max_abs_diff": diff,
            "verdict": ("SKIP_BENCHMARK_OFFLINE" if passed else "NOT_QUALIFIED"),
            "reason": ("EP faster + numeric equal" if passed else
                       ("EP slower" if not ep_wins else f"diff {diff:.2e} > gate")),
        })
        print(json.dumps(rows[-1]), flush=True)

    # 3. artifacts: qualification report + policy v2
    passed = [r for r in rows if r["verdict"] == "SKIP_BENCHMARK_OFFLINE"]
    res = {
        "artifact": "AS02B_PRODUCTION_SHAPE_QUALIFICATION",
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": "ch_PP-OCRv6_tiny_det_infer.onnx",
        "diff_gate": DIFF_GATE, "warm_n": WARM_N,
        "shapes_total": len(rows), "shapes_qualified": len(passed),
        "rows": rows,
        "note": "EP compiles landed in the production namespace cache "
                "(ocr_det__SKIP_BENCHMARK_OFFLINE__v1) - qualification "
                "compiles ARE the production warm cache",
    }
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1),
                   encoding="utf-8")

    old = json.loads(pathlib.Path(OLD_POLICY).read_text(encoding="utf-8"))
    cells = list(old["decisions"])
    models = {d["model"] for d in cells}
    for r in passed:
        cells.append({
            "model": "ocr_det", "bucket": r["bucket"],
            "verdict": "SKIP_BENCHMARK_OFFLINE",
            "evidence_ref": "missions/FIN012/evidence/fa02/AS02B_PRODUCTION_SHAPE_QUALIFICATION.json",
            "quality_gate": f"max_abs_diff {r['max_abs_diff']:.2e} <= {DIFF_GATE}; "
                            f"ep {r['ep_ms']}ms < cpu {r['cpu_ms']}ms",
            "measured_utc": res["started_utc"],
        })
    v2 = dict(old)
    v2["decisions"] = cells
    v2["policy_version"] = "f02-2026-12-06-as02b"
    v2["generated_utc"] = res["started_utc"]
    v2["amendment_note"] = (
        "AS02b: adds MEASURED production-crop cells (the original matrix "
        "measured whole-page shapes; production feeds per-crop shapes). "
        "Original 13 cells unchanged; review-pending semantics unchanged.")
    OUT_V2.write_text(json.dumps(v2, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    import hashlib
    sha = hashlib.sha256(OUT_V2.read_bytes()).hexdigest()
    OUT_V2.with_suffix(".sha256").write_text(sha, encoding="utf-8")
    print(f"QUALIFIED {len(passed)}/{len(rows)}; policy v2 sha {sha[:16]}..")


if __name__ == "__main__":
    main()
