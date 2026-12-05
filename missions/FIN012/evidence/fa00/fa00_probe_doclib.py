"""FA00-B fault-state doclib parse probe: fixed doc, flash tier, force re-parse.

Fixed input: w04_crosstab_01 (7 pages, sha256 80527d13...) — same doc as the
23:04 pre-fault U2 baseline (40.3s / 0.17 page/s whole-doc, warm MXR cache).
Submits force=True so a real parse runs (no cached-read shortcut), then polls
until the parse reaches a terminal state. Identical script post-reboot (FA00-D).
"""
import sys as _sys
from pathlib import Path as _Path
_LIB = _Path(__file__).resolve().parents[1] / "lib"
if str(_LIB) not in _sys.path:
    _sys.path.insert(0, str(_LIB))
from doclib_creds import load_doclib_token  # noqa: E402  (AS00 secure injection)
import json
import sys
import time
import urllib.request

BASE = "http://127.0.0.1:15980"
TOKEN = load_doclib_token()  # AS00: secure injection, never hardcoded
OUT = r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\raw\probe_doclib.json"
DOC_PATH_QUERY = "/api/v1/docs/by-path?path=w04_crosstab_01.pdf"
PAGES = 7
TIMEOUT_S = 1800


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"{}")


def main():
    res = {"started_local": time.strftime("%Y-%m-%dT%H:%M:%S")}
    t0 = time.perf_counter()
    resp = call(
        "POST",
        "/api/v1/parses",
        {
            "path": r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001\dev_docs\synthetic\w04\w04_crosstab_01.pdf",
            "tier": "flash",
            "force": True,
        },
    )
    res["submit_response"] = resp
    # ParseResponse exposes created_parse_ids (list); wait on the newest one
    ids = resp.get("created_parse_ids") or resp.get("reused_parse_ids") or []
    parse_id = ids[0] if ids else None
    res["parse_id"] = parse_id
    last = None
    submit_ms = int(time.time() * 1000)
    while time.perf_counter() - t0 < TIMEOUT_S:
        time.sleep(10)
        try:
            last = call("GET", f"/api/v1/parses/{parse_id}") if parse_id else None
        except Exception as exc:  # noqa: BLE001
            res["poll_error"] = str(exc)
            last = None
        if not last:
            # fall back to the newest parse row for this doc created after submit
            try:
                lst = call("GET", "/api/v1/parses?limit=8")
                rows = lst if isinstance(lst, list) else lst.get("parses") or []
                cand = [
                    r for r in rows
                    if r.get("short_id") == "80527d1"
                    and (r.get("created_at") or 0) >= submit_ms - 1000
                ]
                if cand:
                    last = max(cand, key=lambda r: r.get("id") or 0)
            except Exception as exc:  # noqa: BLE001
                res["poll_error"] = str(exc)
            if not last:
                continue
        status = last.get("status")
        if status in ("done", "failed", "cancelled"):
            res["final_status"] = status
            res["final_row"] = {
                k: last.get(k)
                for k in ("id", "status", "tier", "error_code", "error_msg", "created_at", "updated_at", "done_at")
                if k in last
            }
            break
    elapsed = time.perf_counter() - t0
    res["wall_s"] = round(elapsed, 1)
    res["pages"] = PAGES
    res["pages_per_s"] = round(PAGES / elapsed, 4) if res.get("final_status") == "done" else None
    res["reference_pre_fault"] = "U2/PP v18: 40.3s whole-doc flash warm-cache (0.17 page/s)"
    res["captured_local"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    print(json.dumps({k: res[k] for k in ("final_status", "wall_s", "pages_per_s")}, indent=1))
    sys.exit(0 if res.get("final_status") == "done" else 1)


if __name__ == "__main__":
    main()
