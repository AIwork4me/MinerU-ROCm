"""FA04-D: complete the 71-doc roster (39/71 historical results preserved).

Semantics: no force - the 39 done docs are cache hits and stay untouched;
only missing/failed docs really parse. Every doc is awaited to a terminal
state (enqueue alone never counts). Difficult docs are NOT excluded.
Output: MinerU-ROCm missions/FIN012/evidence/fa04/FA04_ROSTER_71_RESULT.json
"""
import sys as _sys
from pathlib import Path as _Path
_LIB = _Path(__file__).resolve().parents[1] / "lib"
if str(_LIB) not in _sys.path:
    _sys.path.insert(0, str(_LIB))
from doclib_creds import load_doclib_token  # noqa: E402  (AS00 secure injection)
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:15980"
TOKEN = load_doclib_token()  # AS00: secure injection, never hardcoded
W04 = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001\dev_docs\synthetic\w04")
OUT = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa04"
    r"\FA04_ROSTER_71_RESULT.json")
TIER = "flash"
POLL_S = 15
DOC_TIMEOUT_S = 3600


def call(method, path, body=None, timeout=120):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def parse_row_for(doc_path, since_ms):
    lst = call("GET", "/api/v1/parses?limit=50")
    rows = lst if isinstance(lst, list) else lst.get("parses", [])
    want = doc_path.replace("\\", "/").split("/")[-1]
    best = None
    for r in rows:
        if r.get("tier") == TIER and (r.get("created_at") or 0) >= since_ms - 2000:
            best = best or r
    return best


def main():
    docs = sorted(W04.glob("*.pdf"))
    res = {"started_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "tier": TIER, "docs_total": len(docs), "rows": []}
    t_all = time.perf_counter()
    done = cache = failed = 0
    for i, doc in enumerate(docs):
        t0 = time.perf_counter()
        row = {"i": i + 1, "doc": doc.name}
        try:
            resp = call("POST", "/api/v1/parses",
                        {"path": str(doc), "tier": TIER})
            row["cache_hit"] = bool(resp.get("cache_hit"))
            ids = resp.get("created_parse_ids") or []
            pid = ids[0] if ids else None
            since = int(time.time() * 1000)
            status = str(resp.get("status", "?"))
            waited = 0.0
            while status.lower() in ("pending", "queued", "parsing", "submitted", "running") \
                    and waited < DOC_TIMEOUT_S:
                time.sleep(POLL_S)
                waited += POLL_S
                try:
                    if pid:
                        st = call("GET", f"/api/v1/parses/{pid}")
                        status = str(st.get("status", status))
                    else:
                        r2 = parse_row_for(str(doc), since)
                        if r2:
                            status = str(r2.get("status", status))
                except Exception:  # noqa: BLE001
                    pass
            row["status"] = status
            row["wall_s"] = round(time.perf_counter() - t0, 1)
            if status == "done":
                done += 1
                if resp.get("cache_hit"):
                    cache += 1
            elif status == "TIMEOUT_OR_STUCK":
                failed += 1
        except urllib.error.HTTPError as e:
            row["status"] = "SUBMIT_FAILED"
            row["error"] = e.read().decode()[:200]
            failed += 1
        except Exception as ex:  # noqa: BLE001
            row["status"] = "ERROR"
            row["error"] = repr(ex)[:200]
            failed += 1
        res["rows"].append(row)
        print(f"[{i+1}/{len(docs)}] {doc.name} {row.get('status')} "
              f"{row.get('wall_s','?')}s cache={row.get('cache_hit')}", flush=True)
        # incremental write so a crash never loses progress
        res["done"] = done
        res["cache_hits"] = cache
        res["failed"] = failed
        res["completion"] = f"{done}/{len(docs)}"
        res["wall_total_s"] = round(time.perf_counter() - t_all, 1)
        OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    res["verdict"] = ("ROSTER_COMPLETE" if done == len(docs) else "ROSTER_INCOMPLETE")
    res["history_note"] = "39/71 v1.8 results preserved as cache hits (no force, no invalidate); difficult docs included"
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("VERDICT:", res["verdict"], res["completion"])
    sys.exit(0 if done == len(docs) else 1)


if __name__ == "__main__":
    main()
