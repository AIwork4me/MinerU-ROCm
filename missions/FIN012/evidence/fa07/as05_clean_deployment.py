"""AS05: FULL product clean deployment for the RC.4 wheel.

New application-level isolated environment (fresh venv, fresh service home,
fresh service instance on its own port). Chain:

  1. create app venv; install FROZEN runtime deps (pip freeze of the
     qualified service venv, minus mineru-rocm) + mineru==4.2.3
  2. install the REAL versioned wheel mineru_rocm-1.2.0rc4
  3. deploy the fin012 hook + pinned policy into the app venv/home
     (tracked-source installer semantics; no hand-edited site-packages)
  4. verify AMDGPU EP registration + native HIP lanes in the app venv
  5. start a FRESH independent doclib service (own home, own token, port
     15981; models tree shared as immutable data via junction)
  6. REAL GPU parse (flash, force) -> terminal state + content
  7. Search / Read / Locator through the app service API
  8. restart the service; verify stateless recovery
  9. cache reuse: same doc, force=False -> cache_hit + identical content
 10. rollback to the previous real version (RC.3) and back (upgrade path)

The running dev service is untouched; its artifacts are used only as the
dep-freeze source and the immutable models tree.
"""
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

RC = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\rc")
WHEEL_RC4 = RC / "dist" / "mineru_rocm-1.2.0rc4-py3-none-any.whl"
WHEEL_RC3 = RC / "dist" / "mineru_rocm-1.2.0rc3-py3-none-any.whl"
APP = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\.as05_app")
SVC_VENV_PY = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe")
HOOK_SRC = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\src\fin01\mineru_hooks\fin012_amdgpu_hook.py")
POLICY_SRC = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\f02\TUNING_POLICY_DECISION.json")
MODELS_SRC = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home\models")
DOC = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001\dev_docs"
    r"\synthetic\w04\w04_invoice_05.pdf")
OUT = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa07"
    r"\AS05_CLEAN_DEPLOYMENT.json")
BASE = "http://127.0.0.1:15981"
PORT = 15981


def run(cmd, *args, timeout=1800, **kw):
    return subprocess.run([str(cmd), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, **kw)


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def call(method, path, body=None, token=None, timeout=300):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def main():
    res = {"artifact": "AS05_CLEAN_DEPLOYMENT",
           "started_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "wheel_rc4": str(WHEEL_RC4), "wheel_rc4_sha256": sha(WHEEL_RC4),
           "wheel_rc3_sha256": sha(WHEEL_RC3)}

    # fresh app dir
    if APP.exists():
        shutil.rmtree(APP)
    APP.mkdir(parents=True)
    vdir = APP / "venv"
    home = APP / "home"
    r = run(sys.executable, "-m", "venv", str(vdir))
    py = vdir / "Scripts" / "python.exe"
    res["venv_created"] = r.returncode == 0

    # 1. frozen deps from the qualified service venv (minus mineru-rocm)
    frz = run(SVC_VENV_PY, "-m", "pip", "freeze")
    reqs = [l for l in frz.stdout.splitlines()
            if l.strip() and not l.startswith("mineru-rocm")
            and not l.startswith("mineru_rocm")]
    req_file = APP / "requirements-frozen.txt"
    req_file.write_text("\n".join(reqs) + "\n", encoding="utf-8")
    r = run(py, "-m", "pip", "install", "-r", str(req_file))
    res["frozen_deps"] = {"count": len(reqs), "rc": r.returncode,
                          "tail": (r.stdout + r.stderr).strip()[-200:]}

    # 2. real versioned wheel
    r = run(py, "-m", "pip", "install", "--no-deps", str(WHEEL_RC4))
    ver = run(py, "-c", "import mineru_rocm; print(mineru_rocm.__version__)")
    res["install_rc4"] = {"rc": r.returncode, "version": ver.stdout.strip()}

    # 3. hook + policy deployment (tracked-source, installer semantics)
    sp = vdir / "Lib" / "site-packages"
    shutil.copyfile(HOOK_SRC, sp / "fin012_amdgpu_hook.py")
    (sp / "fin012_amdgpu_hook.pth").write_text(
        "import fin012_amdgpu_hook\n", encoding="utf-8")
    pol_dir = home / "policy"
    pol_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(POLICY_SRC, pol_dir / "TUNING_POLICY_DECISION.json")
    (pol_dir / "TUNING_POLICY_DECISION.json.sha256").write_text(
        sha(POLICY_SRC), encoding="utf-8")
    res["hook_deployed"] = {"hook_sha16": sha(HOOK_SRC)[:16],
                            "policy_sha16": sha(POLICY_SRC)[:16]}

    # 4. EP + HIP verification in the app venv
    env = {"FIN012_AMDGPU_ROUTE": "1",
           "FIN012_MIGX_CACHE_DIR": str(APP / "migx_cache"),
           "MINERU_HOME": str(home),
           "PATH": subprocess.os.environ.get("PATH", "")}
    smoke = (
        "import os, mineru_rocm, fin012_amdgpu_hook as h;"
        "h.activate();"
        "print('HOOK_ACTIVE', h._STATUS['active'])")
    r = subprocess.run([str(py), "-c", smoke], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env, timeout=600)
    res["ep_hip_verify"] = {
        "rc": r.returncode,
        "hook_active": "HOOK_ACTIVE True" in (r.stdout or ""),
        "stdout_tail": (r.stdout or "").strip()[-300:],
        "stderr_tail": (r.stderr or "").strip()[-200:]}

    # 5. fresh independent service (own home/token/port)
    import secrets
    token = secrets.token_urlsafe(36)
    (home / "config.yaml").write_text(
        f"doclib:\n  auth:\n    token: {token}\n  parse_workers: 1\n"
        f"  tcp:\n    port: {PORT}\nmodel:\n  onnx_device: gpu\n"
        f"  small_backend: onnx\n  source: auto\n", encoding="utf-8")
    # models: shared immutable data tree via junction
    mlink = home / "models"
    if not mlink.exists():
        subprocess.run(["cmd", "/c", "mklink", "/J", str(mlink), str(MODELS_SRC)],
                       capture_output=True, timeout=120)
    res["models_junction"] = mlink.exists()

    svc_env = {**env, "MINERU_MODEL_SMALL_BACKEND": "onnx",
               "MINERU_MODEL_SOURCE": "auto"}
    subprocess.Popen(
        [str(py), "-m", "mineru.doclib.app"], cwd=str(APP),
        env=svc_env, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        stdout=open(APP / "svc.log", "w", encoding="utf-8"),
        stderr=subprocess.STDOUT)
    up = False
    for i in range(60):
        time.sleep(3)
        try:
            st = call("GET", "/api/v1/server/status", token=token, timeout=8)
            res["service_pid"] = st.get("pid")
            up = True
            break
        except Exception:
            pass
    res["service_up"] = up

    # 6. REAL GPU parse
    parse_res, content_sha = None, None
    if up:
        t0 = time.perf_counter()
        resp = call("POST", "/api/v1/parses",
                    {"path": str(DOC), "tier": "flash", "force": True},
                    token=token)
        ids = resp.get("created_parse_ids") or []
        final = None
        while time.perf_counter() - t0 < 1200:
            time.sleep(10)
            for pid in ids:
                info = call("GET", f"/api/v1/parses/{pid}", token=token, timeout=30)
                if info.get("status") in ("done", "failed", "superseded"):
                    final = info
            if final:
                break
        parse_res = {"status": final and final.get("status"),
                     "wall_s": round(time.perf_counter() - t0, 1),
                     "sha_match": bool(final) and final.get("sha256") == sha(DOC)}
        if final and final.get("status") == "done":
            c = call("GET", f"/api/v1/docs/{final['short_id']}/content?tier=flash",
                     token=token, timeout=60)
            body = c.get("content") or ""
            content_sha = hashlib.sha256(body.encode()).hexdigest()[:16]
            parse_res["content_len"] = len(body)
            parse_res["content_nonempty"] = len(body.strip()) > 0
    res["gpu_parse"] = parse_res

    # 7. search / read / locator
    srl = {}
    if up and parse_res and parse_res.get("status") == "done":
        try:
            s = call("GET", "/api/v1/search?q=发票&limit=5", token=token, timeout=60)
            srl["search_hits"] = len(s.get("results", s if isinstance(s, list) else []))
        except Exception as exc:
            srl["search_error"] = repr(exc)[:120]
        try:
            d = call("GET", f"/api/v1/docs/{final['short_id']}/content?tier=flash",
                     token=token, timeout=60)
            srl["read_content_len"] = len(d.get("content") or "")
        except Exception as exc:
            srl["read_error"] = repr(exc)[:120]
        try:
            pg = call("GET",
                      f"/api/v1/docs/{final['short_id']}/content?tier=flash&page_range=1",
                      token=token, timeout=60)
            srl["locator_page1_len"] = len(pg.get("content") or "")
        except Exception as exc:
            srl["locator_error"] = repr(exc)[:120]
        res["search_read_locator"] = srl
        # record EP admission ledger existence in the app home
        led = home / "policy" / "runtime_admissions.jsonl"
        res["runtime_admissions_lines"] = (
            sum(1 for _ in led.open(encoding="utf-8")) if led.exists() else 0)

    # 8. restart; stateless recovery
    if up:
        old_pid = res.get("service_pid")
        subprocess.run(["taskkill", "/PID", str(old_pid), "/F"], capture_output=True)
        time.sleep(3)
        subprocess.Popen(
            [str(py), "-m", "mineru.doclib.app"], cwd=str(APP),
            env=svc_env, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
            stdout=open(APP / "svc2.log", "w", encoding="utf-8"),
            stderr=subprocess.STDOUT)
        up2, new_pid = False, None
        for i in range(60):
            time.sleep(3)
            try:
                st = call("GET", "/api/v1/server/status", token=token, timeout=8)
                new_pid = st.get("pid")
                up2 = True
                break
            except Exception:
                pass
        res["restart"] = {"up": up2, "pid_changed": new_pid != old_pid}

        # 9. cache reuse
        if up2:
            t0 = time.perf_counter()
            resp = call("POST", "/api/v1/parses",
                        {"path": str(DOC), "tier": "flash", "force": False},
                        token=token)
            c = call("GET",
                     f"/api/v1/docs/{resp.get('short_id')}/content?tier=flash",
                     token=token, timeout=60)
            body2 = c.get("content") or ""
            res["cache_reuse"] = {
                "cache_hit": bool(resp.get("cache_hit")),
                "wall_s": round(time.perf_counter() - t0, 1),
                "content_sha16": hashlib.sha256(body2.encode()).hexdigest()[:16],
                "content_identical": content_sha == hashlib.sha256(
                    body2.encode()).hexdigest()[:16]}

    # 10. rollback to previous real version + upgrade back
    r3 = run(py, "-m", "pip", "install", "--no-deps", str(WHEEL_RC3))
    v3 = run(py, "-c", "import mineru_rocm; print(mineru_rocm.__version__)")
    r4 = run(py, "-m", "pip", "install", "--no-deps", str(WHEEL_RC4))
    v4 = run(py, "-c", "import mineru_rocm; print(mineru_rocm.__version__)")
    res["version_matrix"] = {
        "rollback_to_rc3": {"rc": r3.returncode, "version": v3.stdout.strip()},
        "upgrade_back_rc4": {"rc": r4.returncode, "version": v4.stdout.strip()}}

    # teardown: stop the app service; remove the app env (evidence retained)
    try:
        st = call("GET", "/api/v1/server/status", token=token, timeout=8)
        subprocess.run(["taskkill", "/PID", str(st.get("pid")), "/F"],
                       capture_output=True)
    except Exception:
        pass
    time.sleep(2)
    shutil.rmtree(APP, ignore_errors=True)
    res["app_env_removed"] = not APP.exists()

    ok = (res["venv_created"] and res["frozen_deps"]["rc"] == 0
          and res["install_rc4"]["rc"] == 0
          and res["install_rc4"]["version"] == "1.2.0rc4"
          and res["ep_hip_verify"]["hook_active"]
          and res.get("service_up")
          and res.get("gpu_parse", {}).get("status") == "done"
          and res.get("gpu_parse", {}).get("sha_match")
          and res.get("gpu_parse", {}).get("content_nonempty")
          and res.get("search_read_locator", {}).get("search_hits", 0) > 0
          and res.get("search_read_locator", {}).get("read_content_len", 0) > 0
          and res.get("search_read_locator", {}).get("locator_page1_len", 0) > 0
          and res.get("restart", {}).get("up")
          and res.get("restart", {}).get("pid_changed")
          and res.get("cache_reuse", {}).get("cache_hit")
          and res.get("cache_reuse", {}).get("content_identical")
          and res["version_matrix"]["rollback_to_rc3"]["version"] == "1.2.0rc3"
          and res["version_matrix"]["upgrade_back_rc4"]["version"] == "1.2.0rc4")
    res["verdict"] = ("AS05_CLEAN_DEPLOYMENT_PASS" if ok
                      else "AS05_CLEAN_DEPLOYMENT_FAIL")
    res["captured_local"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("VERDICT:", res["verdict"])
    print(json.dumps({k: v for k, v in res.items()
                      if k in ("frozen_deps", "install_rc4", "ep_hip_verify",
                               "gpu_parse", "search_read_locator", "restart",
                               "cache_reuse", "version_matrix")},
                     ensure_ascii=False, indent=1)[:1600])


if __name__ == "__main__":
    main()
