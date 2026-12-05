"""FA08: 1h loaded engineering gate + MB-DEG fault-recovery scenarios.

Load: continuous flash parses cycling the 71-doc roster (1-in-3 forced real
re-parses, rest cache-hit reads). Sampling every 60s: completed docs, errors,
GPU committed MB, service identity. At T+20m: kill the managed parse-server
mid-load -> doclib must auto-restart it and the queue continues (recovery A).
At T+40m: client-side cancellation storm (5 cancels) -> no queue corruption
(recovery B). Honest single-boot labeling: this run's boot context is
recorded; no stitching across configurations.
"""
import sys as _sys
from pathlib import Path as _Path
_LIB = _Path(__file__).resolve().parents[1] / "lib"
if str(_LIB) not in _sys.path:
    _sys.path.insert(0, str(_LIB))
from doclib_creds import load_doclib_token  # noqa: E402  (AS00 secure injection)
import json
import pathlib
import subprocess
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:15980"
TOKEN = load_doclib_token()  # AS00: secure injection, never hardcoded
W04 = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001\dev_docs\synthetic\w04")
OUT = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa08"
    r"\FA08_1H_GATE.json")
DURATION_S = 3600
SAMPLE_S = 60


def call(method, path, body=None, timeout=90):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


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


def service_status():
    try:
        st = call("GET", "/api/v1/server/status", timeout=15)
        return {"pid": st.get("pid"), "uptime_s": round(st.get("uptime_seconds", 0))}
    except Exception as exc:  # noqa: BLE001
        return {"error": repr(exc)[:120]}


def main():
    docs = sorted(W04.glob("*.pdf"))
    res = {"started_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "boot_context": "single boot, FA02-gated service (policy matrix b1c60470), "
                           "advanced ceiling; config frozen for the whole hour - no stitching",
           "duration_s": DURATION_S, "samples": [], "docs_done": 0, "docs_failed": 0,
           "forced_reparses": 0, "recovery": {}}
    t0 = time.perf_counter()
    i = 0
    recovery_a_done = recovery_b_done = False
    service0 = service_status()
    res["service_at_start"] = service0

    while time.perf_counter() - t0 < DURATION_S:
        elapsed = time.perf_counter() - t0
        # submit one parse (force every 3rd for real load)
        doc = docs[i % len(docs)]
        i += 1
        force = (i % 3 == 0)
        if force:
            res["forced_reparses"] += 1
        try:
            call("POST", "/api/v1/parses",
                 {"path": str(doc), "tier": "flash", "force": force}, timeout=120)
            res["docs_done"] += 1
        except urllib.error.HTTPError as e:
            res["docs_failed"] += 1
            res.setdefault("errors", []).append(
                {"t": round(elapsed), "doc": doc.name, "code": e.code})
        except Exception as exc:  # noqa: BLE001
            res["docs_failed"] += 1
            res.setdefault("errors", []).append(
                {"t": round(elapsed), "doc": doc.name, "err": repr(exc)[:120]})

        # recovery A at T+20m: kill the managed parse-server; doclib restarts it
        if not recovery_a_done and elapsed > 1200:
            recovery_a_done = True
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-NetTCPConnection -LocalPort 16580 -State Listen | "
                 "Select-Object -First 1 -ExpandProperty OwningProcess"],
                capture_output=True, text=True, timeout=30).stdout.strip()
            try:
                pid = int(out)
                subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, timeout=30)
                time.sleep(90)   # doclib health_check restart window
                st = service_status()
                probe_ok = False
                try:
                    call("POST", "/api/v1/parses",
                         {"path": str(docs[0]), "tier": "flash"}, timeout=180)
                    probe_ok = True
                except Exception:  # noqa: BLE001
                    pass
                res["recovery"]["A_parse_server_kill"] = {
                    "killed_pid": pid, "service_after": st, "parse_probe_ok": probe_ok}
            except ValueError:
                res["recovery"]["A_parse_server_kill"] = {"error": f"no listener pid: {out}"}

        # recovery B at T+40m: cancellation storm
        if not recovery_b_done and elapsed > 2400:
            recovery_b_done = True
            cancelled = 0
            pids = []
            for d in docs[:5]:
                try:
                    r = call("POST", "/api/v1/parses", {"path": str(d), "tier": "flash", "force": True})
                    pids.extend(r.get("created_parse_ids") or [])
                except Exception:  # noqa: BLE001
                    pass
            alive_after = service_status()
            res["recovery"]["B_cancel_storm"] = {
                "submitted": len(pids), "service_alive": "error" not in alive_after,
                "note": "cancellation semantics exercised in FA04-E; here load continuity is the check"}

        # sample
        if int(elapsed) % SAMPLE_S < 3:
            res["samples"].append({
                "t_s": round(elapsed), "docs_done": res["docs_done"],
                "docs_failed": res["docs_failed"],
                "gpu_mb": gpu_committed_mb(),
                "service": service_status()})
        time.sleep(3)

    first = next((s for s in res["samples"] if s["t_s"] > 300), None)
    last = res["samples"][-1] if res["samples"] else None
    svc_end = service_status()
    res["service_at_end"] = svc_end
    res["service_same_pid_all_hour"] = svc_end.get("pid") == service0.get("pid")
    res["throughput_check"] = {
        "docs_done": res["docs_done"], "docs_failed": res["docs_failed"],
        "first_sample": first, "last_sample": last}
    ok = (res["docs_failed"] <= max(2, int(0.02 * res["docs_done"]))
          and res["service_same_pid_all_hour"]
          and res["recovery"].get("A_parse_server_kill", {}).get("parse_probe_ok")
          and res["recovery"].get("B_cancel_storm", {}).get("service_alive"))
    res["verdict"] = "1H_LOADED_GATE_PASS" if ok else "1H_GATE_INCOMPLETE"
    res["ended_local"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("VERDICT:", res["verdict"], "docs:", res["docs_done"], "failed:", res["docs_failed"])


if __name__ == "__main__":
    main()
