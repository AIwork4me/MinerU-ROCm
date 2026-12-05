"""FA04-E scenario-7 rerun with the fixed cancel propagation (ticket flag
polled in the worker-kill loop). Updates the sealed scenario artifact."""
import json
import pathlib
import sys
import threading
import time

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import fa04_scheduler_integration as H  # noqa: E402
from mineru_rocm.radeon_ep_perf import CompileScheduler, CompileTicket  # noqa: E402

ART = HERE / "FA04_SCHEDULER_DOCLIB_INTEGRATION.json"


def main():
    sched = CompileScheduler(max_queue=2, heartbeat_s=5, compile_timeout_s=900)
    t4 = CompileTicket(ticket_id="T4R-2176x2880", model="ocr_det", bucket=(2176, 2880), policy="skip")
    t5 = CompileTicket(ticket_id="T5R-1664x2240", model="ocr_det", bucket=(1664, 2240), policy="skip")
    assert sched.submit(t4) and sched.submit(t5)
    assert sched.cancel(t5.ticket_id)
    runner = threading.Thread(target=sched.run_next, kwargs={"compile_fn": H.compile_fn})
    runner.start()
    time.sleep(6)
    assert sched.cancel(t4.ticket_id), "mid-compile cancel request must be accepted"
    runner.join()
    d = json.loads(ART.read_text(encoding="utf-8"))
    d["scenarios"]["cancellation"] = {
        "queued_cancel_state": t5.state.value,
        "mid_compile_cancel_state": t4.state.value,
        "worker_pid_killed": t4.result.get("worker_pid"),
        "worker_joined": not runner.is_alive(),
        "note": "rerun with fixed cancel propagation (ticket cancel_requested polled in kill loop)",
    }
    verdict = all([
        d["scenarios"]["compiling_status"]["COMPILING_seen"],
        d["scenarios"]["heartbeat"]["count_during_compile"] > 0,
        d["scenarios"]["worker_isolation"]["different_from_scheduler_pid"],
        d["scenarios"]["timeout"]["state"] == "TIMEOUT",
        d["scenarios"]["cache_recovery"]["retry_state"] == "COMPLETE",
        d["scenarios"]["cancellation"]["queued_cancel_state"] == "CANCELLED",
        d["scenarios"]["cancellation"]["mid_compile_cancel_state"] == "CANCELLED",
        d["scenarios"]["backpressure"]["third_submit_accepted"] is False,
    ])
    d["verdict"] = "ALL_SCENARIOS_REAL_PASS" if verdict else "PARTIAL"
    ART.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("S7 rerun:", t5.state.value, t4.state.value, "->", d["verdict"])


if __name__ == "__main__":
    main()
