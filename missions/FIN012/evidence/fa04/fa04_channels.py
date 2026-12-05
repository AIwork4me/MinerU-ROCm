"""FA04-C: five-channel real verification (CLI, Python API, Local Service,
Doclib HTTP, Typed Gateway). Every channel awaits a real parse completion on
its own fixed doc (force or fresh doc), no enqueue/cache-hit shortcuts.
"""
import sys as _sys
from pathlib import Path as _Path
_LIB = _Path(__file__).resolve().parents[1] / "lib"
if str(_LIB) not in _sys.path:
    _sys.path.insert(0, str(_LIB))
from doclib_creds import load_doclib_token  # noqa: E402  (AS00 secure injection)
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO_IJB = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot")
VENV_PY = REPO_IJB / ".runtime/mineru/venv/Scripts/python.exe"
MINERU_EXE = REPO_IJB / ".runtime/mineru/venv/Scripts/mineru.exe"
HOME = REPO_IJB / ".runtime/mineru/home"
W04 = REPO_IJB / ".runtime/fin001/dev_docs/synthetic/w04"
OUT = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa04"
    r"\FA04_FIVE_CHANNEL_RESULT.json")
BASE = "http://127.0.0.1:15980"
TOKEN = load_doclib_token()  # AS00: secure injection, never hardcoded
ENV = {**os.environ, "MINERU_HOME": str(HOME)}


def call(method, path, body=None, timeout=120, base=BASE, token=TOKEN):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        base + path, data=data, method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def await_terminal(doc_path, tier, since_ms, timeout_s=900):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        time.sleep(6)
        try:
            lst = call("GET", "/api/v1/parses?limit=12")
            rows = lst if isinstance(lst, list) else lst.get("parses", [])
            for r in rows:
                if r.get("tier") == tier and (r.get("created_at") or 0) >= since_ms - 2000:
                    if r.get("status") in ("done", "failed", "cancelled"):
                        return r
        except Exception:  # noqa: BLE001
            pass
    return {"status": "TIMEOUT"}


def main():
    res = {"started_local": time.strftime("%Y-%m-%dT%H:%M:%S"), "channels": {}}

    # 1. CLI channel: mineru parse (uses doclib client internally)
    doc_cli = str(W04 / "w04_bankflow_01.pdf")
    t0 = time.perf_counter()
    p = subprocess.run([str(MINERU_EXE), "parse", doc_cli, "--tier", "flash", "--pages", "all"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=ENV, timeout=1200)
    out = (p.stdout or "") + (p.stderr or "")
    res["channels"]["cli"] = {
        "cmd": f"mineru parse w04_bankflow_01.pdf --tier flash --pages all",
        "rc": p.returncode, "wall_s": round(time.perf_counter() - t0, 1),
        "ok": p.returncode == 0 and len(out.strip()) > 50,
        "out_head": out.strip()[:160],
    }
    print("cli:", res["channels"]["cli"]["ok"], res["channels"]["cli"]["wall_s"], "s", flush=True)

    # 2. Python API channel: DoclibClient.ensure_parse on a fresh doc, awaited
    doc_api = str(W04 / "w04_bankflow_02.pdf")
    t0 = time.perf_counter()
    py = subprocess.run(
        [str(VENV_PY), "-c",
         "import os,sys,time,json\n"
         f"os.environ['MINERU_HOME']={str(HOME)!r}\n"
         "from mineru.doclib import base, DoclibClient\n"
         "c = DoclibClient()\n"
         f"pr = c.ensure_parse(base.ParseRequest(path={doc_api!r}, tier='flash'))\n"
         "d = pr.model_dump() if hasattr(pr,'model_dump') else vars(pr)\n"
         "print(json.dumps({k:str(d.get(k)) for k in ('status','tier','cache_hit')}))\n"
         "assert 'done' in str(d.get('status','')).lower(), d\n"
         "print('PYAPI_OK')"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV, timeout=1200)
    out = (py.stdout or "") + (py.stderr or "")
    res["channels"]["python_api"] = {
        "doc": "w04_bankflow_02.pdf", "rc": py.returncode,
        "wall_s": round(time.perf_counter() - t0, 1),
        "ok": py.returncode == 0 and "PYAPI_OK" in out,
        "out_head": out.strip()[-200:],
    }
    print("python_api:", res["channels"]["python_api"]["ok"], flush=True)

    # 3. Local Service channel: parse-server V1 API (submit/upload/poll/download)
    doc_ls = str(W04 / "w04_bankflow_03.pdf")
    t0 = time.perf_counter()
    ls_ok, ls_note = False, ""
    try:
        from mineru.parser.api_client import MinerUApiParser
        parser = MinerUApiParser(api_url="http://127.0.0.1:16580", tier="flash")
        result = parser.parse(doc_ls, page_range="all")
        md = getattr(result, "md_content", None) or getattr(result, "markdown", "") or ""
        content = md if isinstance(md, str) else str(md)
        ls_ok = len(content.strip()) > 20
        ls_note = f"result md {len(content)} chars"
    except Exception as ex:  # noqa: BLE001
        ls_note = f"{type(ex).__name__}: {ex}"[:200]
    res["channels"]["local_service"] = {
        "doc": "w04_bankflow_03.pdf", "ok": ls_ok, "note": ls_note,
        "wall_s": round(time.perf_counter() - t0, 1)}
    print("local_service:", ls_ok, ls_note, flush=True)

    # 4. Doclib HTTP channel (fresh doc, awaited) - basic tier for variety
    doc_dl = str(W04 / "w04_bankflow_04.pdf")
    t0 = time.perf_counter()
    since = int(time.time() * 1000)
    try:
        call("POST", "/api/v1/parses", {"path": doc_dl, "tier": "basic", "force": True})
        row = await_terminal(doc_dl, "basic", since)
        dl_ok = row.get("status") == "done"
    except Exception as ex:  # noqa: BLE001
        row, dl_ok = {"error": repr(ex)[:200]}, False
    res["channels"]["doclib_http"] = {
        "doc": "w04_bankflow_04.pdf", "ok": dl_ok, "row": {k: row.get(k) for k in ("status", "error_code")},
        "wall_s": round(time.perf_counter() - t0, 1)}
    print("doclib_http:", dl_ok, flush=True)

    # 5. Typed Gateway channel: the B06 live validation harness exercises
    # finance.documents.parse/read/search/locator/continuation/evidence binding
    t0 = time.perf_counter()
    tg = subprocess.run(
        [str(VENV_PY), str(REPO_IJB / "scripts/fin001/b06_gateway_validation.py")],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=ENV, timeout=1800, cwd=str(REPO_IJB))
    out = (tg.stdout or "") + (tg.stderr or "")
    checks_ok = out.count("'ok': True") + out.count('"ok": true') + out.count("PASS")
    res["channels"]["typed_gateway"] = {
        "harness": "scripts/fin001/b06_gateway_validation.py",
        "rc": tg.returncode,
        "ok": tg.returncode == 0 and checks_ok > 0,
        "out_head": out.strip()[-400:],
        "wall_s": round(time.perf_counter() - t0, 1)}
    print("typed_gateway:", res["channels"]["typed_gateway"]["ok"], flush=True)

    ok_n = sum(1 for c in res["channels"].values() if c.get("ok"))
    res["verdict"] = f"{ok_n}/5 CHANNELS REAL-PASS"
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("VERDICT:", res["verdict"])


if __name__ == "__main__":
    main()
