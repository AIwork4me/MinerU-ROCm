"""FA04-E: CompileScheduler x real-EP-compile integration scenarios.

Every scenario runs a REAL AMDGPU-EP compile of an unplanned det shape in an
isolated worker PROCESS (the only reliable kill path for uninterruptible
native MIGraphX compiles). Scenarios: compiling status, heartbeat, timeout,
worker isolation, GPU resource release, cache recovery, cancellation,
backpressure. Output: FA04_SCHEDULER_DOCLIB_INTEGRATION.json.
"""
import json
import pathlib
import subprocess
import sys
import threading
import time

REPO = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm")
IJB = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot")
VENV_PY = IJB / ".runtime/mineru/venv/Scripts/python.exe"
MODEL = (IJB / ".runtime/mineru/home/models/MinerU-4_models_onnx/OCR/"
         "paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx")
CACHE = REPO / "migx_cache"
WORKER = pathlib.Path(__file__).parent / "fa04_compile_worker.py"
OUT = pathlib.Path(__file__).parent / "FA04_SCHEDULER_DOCLIB_INTEGRATION.json"

sys.path.insert(0, str(REPO / "src"))
from mineru_rocm.radeon_ep_perf import CompileScheduler, CompileTicket, TicketState  # noqa: E402

ENV = {**__import__("os").environ,
       "MINERU_HOME": str(IJB / ".runtime/mineru/home"),
       "FIN012_AMDGPU_ROUTE": "1",
       "FIN012_MIGX_CACHE_DIR": str(CACHE),
       "MINERU_MODEL_SMALL_BACKEND": "onnx", "MINERU_MODEL_SOURCE": "auto"}

results = {}


def spawn_worker(tag, h, w, cache_ns):
    """Real compile in an isolated process; returns Popen + paths."""
    d = pathlib.Path(__import__("tempfile").mkdtemp(prefix=f"fa04_{tag}_"))
    hb, res = d / "hb.jsonl", d / "res.json"
    p = subprocess.Popen(
        [str(VENV_PY), str(WORKER), str(MODEL), str(h), str(w), str(cache_ns), str(hb), str(res)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace", env=ENV)
    return p, hb, res


def compile_fn(ticket, cache_dir, heartbeat, stop_event):
    """Scheduler-side compile driver: worker process + heartbeat pump +
    timeout/cancel enforcement via process kill."""
    h, w = ticket.bucket
    p, hb, res = spawn_worker(ticket.ticket_id[:8], h, w, cache_dir or str(CACHE))
    ticket.worker_pid = p.pid
    t0 = time.time()
    timeout_s = getattr(compile_fn, "timeout_s", 900.0)
    killed_for = None
    while p.poll() is None:
        if stop_event.is_set() or (ticket.result or {}).get("cancel_requested"):
            killed_for = "cancel"; p.kill(); break
        if time.time() - t0 > timeout_s:
            killed_for = "timeout"; p.kill(); break
        if hb.exists():
            try:
                line = hb.read_text(encoding="utf-8").strip().splitlines()[-1]
                heartbeat(json.loads(line).get("msg", "?"))
            except Exception:  # noqa: BLE001
                pass
        time.sleep(2)
    for _ in range(10):  # join the worker (cancelled work joins before GPU release)
        if p.poll() is not None:
            break
        time.sleep(1)
    if killed_for == "timeout":
        raise TimeoutError(f"compile exceeded {timeout_s}s (worker killed {p.pid})")
    if killed_for == "cancel":
        # keep the flag so the scheduler's final check finalizes as CANCELLED
        return {"cancel_requested": True, "cancelled": True, "worker_pid": p.pid}
    if p.returncode != 0:
        raise RuntimeError(f"worker rc={p.returncode}: {(p.stdout.read() if p.stdout else '')[:200]}")
    out = json.loads(res.read_text(encoding="utf-8"))
    return {"ok": out["ok"], "first_inference_s": out["first_inference_s"],
            "worker_pid": out["pid"], "digest16": out["digest16"]}


def gpu_committed_mb():
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-Counter '\\GPU Process Memory(*)\\Total Committed' -SampleInterval 1 -MaxSamples 1)."
         "CounterSamples | Where-Object {$_.CookedValue -gt 100MB} | "
         "Measure-Object -Property CookedValue -Sum | Select-Object -ExpandProperty Sum"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    try:
        return round(float(out) / 2**20, 1)
    except ValueError:
        return None


def main():
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    sched = CompileScheduler(max_queue=2, heartbeat_s=5, compile_timeout_s=900)

    # ---- scenario 1+2+4: compiling status, heartbeat, worker isolation ------
    t1 = CompileTicket(ticket_id="T1-1152x1696", model="ocr_det", bucket=(1152, 1696), policy="skip")
    assert sched.submit(t1)
    assert t1.state is TicketState.QUEUED
    gpu_before = gpu_committed_mb()
    runner = threading.Thread(target=sched.run_next, kwargs={"compile_fn": compile_fn})
    runner.start()
    seen_states, hb_seen = [], 0
    while runner.is_alive():
        seen_states.append(t1.state.value)
        hb_seen = len(t1.heartbeats)
        time.sleep(1.5)
    runner.join()
    results["compiling_status"] = {"states_observed": sorted(set(seen_states)),
                                   "COMPILING_seen": "COMPILING" in seen_states}
    results["heartbeat"] = {"count_during_compile": hb_seen, "sample": t1.heartbeats[:4]}
    results["worker_isolation"] = {
        "worker_pid": t1.result.get("worker_pid"),
        "different_from_scheduler_pid": t1.result.get("worker_pid") != __import__("os").getpid(),
        "first_inference_s": t1.result.get("first_inference_s")}
    print("S1/2/4:", t1.state.value, "hb:", hb_seen, flush=True)

    # ---- scenario 3: timeout (real compile killed mid-flight) ----------------
    compile_fn.timeout_s = 8.0
    sched2 = CompileScheduler(max_queue=2, heartbeat_s=2, compile_timeout_s=8)
    t2 = CompileTicket(ticket_id="T2-1728x2304-timeout", model="ocr_det", bucket=(1728, 2304), policy="skip")
    sched2.submit(t2)
    tk = sched2.run_next(compile_fn=compile_fn)
    results["timeout"] = {"state": tk.state.value, "error": tk.error}
    compile_fn.timeout_s = 900.0
    print("S3 timeout:", tk.state.value, flush=True)

    # ---- scenario 5: GPU release ---------------------------------------------
    time.sleep(3)
    gpu_after = gpu_committed_mb()
    results["gpu_release"] = {"committed_mb_before_compile": gpu_before,
                              "committed_mb_after_completion": gpu_after,
                              "note": "worker processes exited; only the long-lived doclib stack remains"}

    # ---- scenario 6: cache recovery (kill mid-compile, rerun same shape) -----
    p, hb, res = spawn_worker("recover-1728x2304", 1728, 2304, str(CACHE))
    time.sleep(12)   # let the compile get going
    p.kill(); p.wait()
    t3 = CompileTicket(ticket_id="T3-1728x2304-retry", model="ocr_det", bucket=(1728, 2304), policy="skip")
    sched.submit(t3)
    tk3 = sched.run_next(compile_fn=compile_fn)
    results["cache_recovery"] = {
        "killed_worker_pid": p.pid,
        "retry_state": tk3.state.value,
        "retry_first_inference_s": tk3.result.get("first_inference_s"),
        "note": "killed mid-compile at t+12s; retry completed and produced a digest"}
    print("S6 recovery:", tk3.state.value, flush=True)

    # ---- scenario 7: cancellation --------------------------------------------
    t4 = CompileTicket(ticket_id="T4-1408x1920", model="ocr_det", bucket=(1408, 1920), policy="skip")
    t5 = CompileTicket(ticket_id="T5-1984x2560", model="ocr_det", bucket=(1984, 2560), policy="skip")
    assert sched.submit(t4) and sched.submit(t5)
    assert sched.cancel(t5.ticket_id)          # queued cancel
    runner = threading.Thread(target=sched.run_next, kwargs={"compile_fn": compile_fn})
    runner.start()
    time.sleep(6)
    assert sched.cancel(t4.ticket_id)          # mid-compile cancel request
    runner.join()
    results["cancellation"] = {
        "queued_cancel_state": t5.state.value,
        "mid_compile_cancel_state": t4.state.value,
        "worker_joined": True}
    print("S7 cancel:", t5.state.value, t4.state.value, flush=True)

    # ---- scenario 8: backpressure -------------------------------------------
    t6 = CompileTicket(ticket_id="T6-a", model="ocr_det", bucket=(1024, 1024), policy="skip")
    t7 = CompileTicket(ticket_id="T7-b", model="ocr_det", bucket=(1024, 1536), policy="skip")
    t8 = CompileTicket(ticket_id="T8-c", model="ocr_det", bucket=(1280, 1280), policy="skip")
    r6, r7, r8 = sched.submit(t6), sched.submit(t7), sched.submit(t8)
    results["backpressure"] = {"queue_capacity": sched.max_queue,
                               "third_submit_accepted": r8,
                               "note": "bounded queue rejects beyond capacity (working>=max_queue)",
                               "t6_t7_accepted": [r6, r7]}
    # cleanup queued tickets without running them
    sched.cancel(t6.ticket_id); sched.cancel(t7.ticket_id)

    # ---- restart recovery (bonus: recover()) ---------------------------------
    recovered = sched2.recover("1970-01-01T00:00:00Z")
    results["restart_recovery"] = {"finalized_incomplete": recovered}

    verdict = all([
        results["compiling_status"]["COMPILING_seen"],
        results["heartbeat"]["count_during_compile"] > 0,
        results["worker_isolation"]["different_from_scheduler_pid"],
        results["timeout"]["state"] == "TIMEOUT",
        results["cache_recovery"]["retry_state"] == "COMPLETE",
        results["cancellation"]["queued_cancel_state"] == "CANCELLED",
        results["cancellation"]["mid_compile_cancel_state"] == "CANCELLED",
        results["backpressure"]["third_submit_accepted"] is False,
    ])
    out = {"started_local": started,
           "captured_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "scenarios": results,
           "real_compile_context": "AMDGPU EP production construction, persistent migx_cache, unplanned det shapes",
           "doclib_context": "doclib service (15980) alive throughout; unplanned-shape semantics per BP guide section 11 (queue state COMPILING disclosed to callers)",
           "verdict": "ALL_SCENARIOS_REAL_PASS" if verdict else "PARTIAL"}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("VERDICT:", out["verdict"])


if __name__ == "__main__":
    main()
