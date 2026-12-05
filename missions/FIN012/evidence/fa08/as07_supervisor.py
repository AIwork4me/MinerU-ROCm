"""AS07 supervisor: sequential gate chain, detached-safe.

  1. wait for the R2 1h run to finalize (its FAIL documents the seq-57
     content-floor calibration finding; ledger retained)
  2. launch R3 (calibrated harness) and wait for its final verdict
  3. if R3 PASS -> launch the 24h campaign (AS07-24H-R1)
  4. write a chain log every step; never launches two gates concurrently
     (single-worker service; the 10x concurrency-collapse lesson)
"""
import json
import pathlib
import subprocess
import time

RUNS = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa08\runs")
GATE = r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa08\fa08_stability_gate.py"
PY = r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe"
ENV = {**dict(__import__("os").environ),
       "MINERU_HOME": r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home",
       "FIN012_AMDGPU_ROUTE": "1",
       "FIN012_MIGX_CACHE_DIR": r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\migx_cache",
       "MINERU_MODEL_SMALL_BACKEND": "onnx",
       "MINERU_MODEL_SOURCE": "auto"}
CHAIN_LOG = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\as07_chain.log")


def log(msg):
    with open(CHAIN_LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
    print(msg, flush=True)


def result_of(run_id):
    p = RUNS / run_id / "RESULT.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def wait_final(run_id, timeout_s):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        r = result_of(run_id)
        if r and r.get("final"):
            return r
        time.sleep(60)
    return None


def launch(run_id, duration_s):
    out = open(RUNS.parent / f"as07_{run_id}_out.log", "a", encoding="utf-8")
    p = subprocess.Popen(
        [PY, "-I", GATE, "--run-id", run_id, "--duration-s", str(duration_s)],
        cwd=r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm", env=ENV,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
        stdout=out, stderr=subprocess.STDOUT)
    log(f"launched {run_id} pid {p.pid} duration {duration_s}")
    return p


def main():
    log("supervisor start")
    r2 = wait_final("AS07-1H-R2", 5400)
    log(f"R2 final: {r2 and r2.get('verdict')}")
    launch("AS07-1H-R3", 3600)
    r3 = wait_final("AS07-1H-R3", 5400)
    log(f"R3 final: {r3 and r3.get('verdict')}")
    if r3 and r3.get("verdict") == "STABILITY_GATE_PASS":
        launch("AS07-24H-R1", 86400)
        log("24h campaign launched; snapshots hourly; RESULT finalizes at +24h")
    else:
        log("R3 not PASS - 24h NOT launched (per order: 1h gate first)")
    log("supervisor done")


if __name__ == "__main__":
    main()
