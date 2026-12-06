"""AS02b deployment: policy v2 live + 24h campaign restart on the GPU route.

Sequence (runs AFTER the qualification artifact exists):
  1. copy TUNING_POLICY_DECISION_V2.json + sha pin into the service home
     policy dir (the hook reads MINERU_HOME/policy/TUNING_POLICY_DECISION.json)
  2. stop the running 24h gate (AS07-24H-R1) and write an OPERATOR_ABORT
     record into its run dir (additive; history untouched)
  3. restart the doclib service (policy reloads; managed parse-server
     respawns on demand with the new artifact)
  4. verification parse -> runtime_admissions.jsonl must show ocr_det crop
     shapes routed AMDGPUExecutionProvider
  5. launch AS07-24H-R2 with four-tier mixing (tier pattern) - fresh run-id,
     no stitching
"""
import json
import pathlib
import shutil
import subprocess
import sys
import time
import urllib.request

HOME = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home")
V2 = pathlib.Path(__file__).resolve().parent / "TUNING_POLICY_DECISION_V2.json"
RUNS = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa08\runs")
GATE = r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa08\fa08_stability_gate.py"
PY = r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe"
ENV = {**dict(__import__("os").environ),
       "MINERU_HOME": str(HOME),
       "FIN012_AMDGPU_ROUTE": "1",
       "FIN012_MIGX_CACHE_DIR": r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\migx_cache",
       "MINERU_MODEL_SMALL_BACKEND": "onnx",
       "MINERU_MODEL_SOURCE": "auto"}
TIER_PATTERN = "flash,flash,flash,standard,flash,flash,basic,flash,flash,flash,flash,advanced"


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def netstat_pids(*ports):
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True
                         ).stdout.decode("utf-8", errors="ignore")
    pids = set()
    for l in out.splitlines():
        if "LISTENING" not in l:
            continue
        for p in ports:
            if f":{p} " in l or f":{p}]" in l:
                pids.add(l.split()[-1])
    return pids


def main():
    assert V2.exists(), "qualification artifact missing"
    # 1. deploy policy v2 (keep a .pre-as02b copy of the current artifact)
    pol_dir = HOME / "policy"
    cur = pol_dir / "TUNING_POLICY_DECISION.json"
    if cur.exists():
        shutil.copyfile(cur, pol_dir / "TUNING_POLICY_DECISION.json.pre-as02b")
    shutil.copyfile(V2, cur)
    shutil.copyfile(V2.with_suffix(".sha256"), cur.with_suffix(".sha256"))
    log("policy v2 deployed + pinned")

    # 2. stop 24h R1 gate + record abort
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "@(Get-CimInstance Win32_Process | Where-Object "
                          "{$_.CommandLine -like '*run-id AS07-24H-R1*'})"
                          ".Count"], capture_output=True, text=True).stdout.strip()
    if out not in ("0", ""):
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process | Where-Object "
                        "{$_.CommandLine -like '*run-id AS07-24H-R1*'} | "
                        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"],
                       capture_output=True)
        r1 = RUNS / "AS07-24H-R1"
        try:
            h = json.loads((r1 / "HEARTBEAT.json").read_text(encoding="utf-8"))
            counters = h.get("counters")
            t_s = h.get("t_s")
        except Exception:
            counters, t_s = None, None
        (r1 / "OPERATOR_ABORT.json").write_text(json.dumps({
            "aborted_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "reason": "configuration correction: production GPU route "
                      "restoration (AS02b policy v2 - measured crop-shape "
                      "cells). The R1 run exercised the CPU-routed config; "
                      "superseded by AS07-24H-R2 on the GPU-routed config. "
                      "NOT a stitch - R2 is a fresh uninterrupted run.",
            "at_abort": {"t_s": t_s, "counters": counters},
        }, ensure_ascii=False, indent=1), encoding="utf-8")
        log("24h R1 stopped + OPERATOR_ABORT recorded")
    else:
        log("no running R1 gate found")

    # 3. restart doclib (and any managed parse-server)
    for pid in netstat_pids(15980, 16580):
        subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True)
        log(f"killed listener pid {pid}")
    time.sleep(3)
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "$env:MINERU_HOME='" + str(HOME) + "'; "
                    "$env:FIN012_AMDGPU_ROUTE='1'; "
                    "$env:FIN012_MIGX_CACHE_DIR='C:\\Users\\Rocm\\Desktop\\Job\\MinerU-ROCm\\migx_cache'; "
                    "$env:MINERU_MODEL_SMALL_BACKEND='onnx'; "
                    "$env:MINERU_MODEL_SOURCE='auto'; "
                    "Start-Process -FilePath '" + PY + "' "
                    "-ArgumentList '-m','mineru.doclib.app' -WindowStyle Hidden "
                    "-WorkingDirectory 'C:\\Users\\Rocm\\Desktop\\Job\\Inclusive-JobBot'"],
                   capture_output=True)
    # 4. wait for service, run a verification parse, check the ledger tail
    sys.path.insert(0, r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\lib")
    from doclib_creds import load_doclib_token
    tok = load_doclib_token()
    up = False
    for _ in range(100):
        time.sleep(3)
        try:
            req = urllib.request.Request(
                "http://127.0.0.1:15980/api/v1/server/status",
                headers={"Authorization": f"Bearer {tok}"})
            with urllib.request.urlopen(req, timeout=8):
                up = True
                break
        except Exception:
            pass
    log("service up: %s" % up)
    if not up:
        sys.exit(1)
    led = HOME / "policy" / "runtime_admissions.jsonl"
    n0 = sum(1 for _ in led.open(encoding="utf-8")) if led.exists() else 0
    DOC = (r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001"
           r"\dev_docs\synthetic\w04\w04_invoice_02.pdf")

    def call(method, path, body=None, timeout=600):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            "http://127.0.0.1:15980" + path, data=data, method=method,
            headers={"Authorization": f"Bearer {tok}",
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")

    resp = call("POST", "/api/v1/parses",
                {"path": DOC, "tier": "flash", "force": True})
    ids = resp.get("created_parse_ids") or []
    t0 = time.perf_counter()
    final = None
    while time.perf_counter() - t0 < 900:
        time.sleep(5)
        for pid in ids:
            info = call("GET", f"/api/v1/parses/{pid}", timeout=30)
            if info.get("status") in ("done", "failed", "superseded"):
                final = info
        if final:
            break
    log("verification parse: %s" % (final and final.get("status")))
    lines = led.read_text(encoding="utf-8").splitlines()[n0:]
    ep = [json.loads(l) for l in lines if "AMDGPU" in l]
    cpu = [json.loads(l) for l in lines if "CPUExecution" in l]
    log("post-restart admissions: EP=%d CPU=%d" % (len(ep), len(cpu)))
    for r in ep[:6]:
        log("  EP %s %s -> %s" % (r["model"], r["bucket"],
                                   pathlib.PurePath(r["cache_namespace"]).name
                                   if r.get("cache_namespace") else "-"))
    if not any(r["model"] == "ocr_det" for r in ep):
        log("NO ocr_det EP admissions - fix failed")
        sys.exit(2)

    # 5. launch 24h R2 with four-tier mixing
    out_log = open(r"C:\Users\Rocm\Desktop\Job\as07_24h_r2.log", "a", encoding="utf-8")
    p = subprocess.Popen(
        [PY, "-I", GATE, "--run-id", "AS07-24H-R2", "--duration-s", "86400",
         "--tier-pattern", TIER_PATTERN, "--force-every", "3"],
        cwd=r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm", env=ENV,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
        stdout=out_log, stderr=subprocess.STDOUT)
    log("AS07-24H-R2 launched pid %d (tier-mix: %s)" % (p.pid, TIER_PATTERN))


if __name__ == "__main__":
    main()
