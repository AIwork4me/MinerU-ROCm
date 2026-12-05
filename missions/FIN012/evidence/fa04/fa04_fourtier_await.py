"""FA04-B: four-tier REAL end-to-end verification (flash/basic/standard/advanced).

Rules (mission FA04): every lane waits for the parse to reach a terminal
state; enqueue / cached read / HTTP 200 alone NEVER counts as PASS. Each
tier submits force=True on the fixed doc, polls to done/failed, fetches the
content and verifies it is non-empty real text.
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
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:15980"
TOKEN = load_doclib_token()  # AS00: secure injection, never hardcoded
DOC = r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001\dev_docs\synthetic\w04\w04_invoice_02.pdf"
OUT = r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa04\FA04_FOUR_TIER_AWAITED.json"
TIERS = ["flash", "basic", "standard", "advanced"]
TIMEOUT_S = 900


def call(method, path, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def content_of(short_id, tier):
    d = call("GET", f"/api/v1/docs/{short_id}/content?tier={tier}")
    txt = d.get("content") or d.get("text") or ""
    if not txt and isinstance(d.get("blocks"), list):
        txt = "\n".join(str(b.get("text", "")) for b in d["blocks"])
    return txt, d


def main():
    res = {"started_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "doc": DOC.split("\\")[-1], "rules": "force=True; terminal state awaited; content verified"}
    rows = []
    for tier in TIERS:
        t0 = time.perf_counter()
        row = {"tier": tier}
        try:
            resp = call("POST", "/api/v1/parses", {"path": DOC, "tier": tier, "force": True})
            row["submit"] = {k: resp.get(k) for k in ("status", "tier", "cache_hit", "created_parse_ids")}
            ids = resp.get("created_parse_ids") or []
            pid = ids[0] if ids else None
            submit_ms = int(time.time() * 1000)
            final = None
            while time.perf_counter() - t0 < TIMEOUT_S:
                time.sleep(5)
                try:
                    lst = call("GET", "/api/v1/parses?limit=8")
                    for r in (lst if isinstance(lst, list) else lst.get("parses", [])):
                        if r.get("tier") == tier and (r.get("created_at") or 0) >= submit_ms - 1000 \
                           and r.get("short_id") == "da240a6":
                            if r.get("status") in ("done", "failed", "cancelled"):
                                final = r
                                break
                except Exception as exc:  # noqa: BLE001
                    row["poll_error"] = str(exc)
                if final:
                    break
            if final is None:
                row["status"] = "TIMEOUT"
            else:
                row["status"] = final["status"]
                row["error"] = final.get("error_code")
                row["queue_to_done_s"] = round(((final.get("done_at") or final.get("updated_at", 0))
                                                - final.get("created_at", 0)) / 1000, 1)
                if final["status"] == "done":
                    sid = final.get("short_id")
                    txt, cd = content_of(sid, tier)
                    row["content_len"] = len(txt)
                    row["content_nonempty"] = len(txt.strip()) > 0
                    row["content_head"] = txt.strip()[:80]
        except urllib.error.HTTPError as e:
            row["status"] = "SUBMIT_FAILED"
            row["error"] = e.read().decode()[:300]
        row["wall_s"] = round(time.perf_counter() - t0, 1)
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False)[:220])
    res["rows"] = rows
    res["verdict"] = (
        "ALL_TIERS_DONE_WITH_CONTENT"
        if all(r.get("status") == "done" and r.get("content_nonempty") for r in rows)
        else "INCOMPLETE")
    res["contrast_v18"] = "v1.8 F06: flash/basic cache-hits, standard/advanced enqueued-not-awaited; advanced actually failed tier_mismatch at 03:37"
    res["captured_local"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("VERDICT:", res["verdict"])
    sys.exit(0 if res["verdict"] == "ALL_TIERS_DONE_WITH_CONTENT" else 1)


if __name__ == "__main__":
    main()
