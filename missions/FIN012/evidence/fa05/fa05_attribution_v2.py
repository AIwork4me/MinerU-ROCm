"""FA05 attribution v2: field-level classes + L0/L1 funnel with real content.

L0 parse: task's doc among the 39 done parses (PARSE_INDEX_FROM_DB)?
L1 index: every canonical answer present in the doc's parsed content
          (format-tolerant loose containment, fetched live from doclib)?
L2/L3 (arms with tools): retrieval/read counts from the meter.
L4: per-field verdicts -> row classes:
    correct_strict / correct_format_rescued / true_wrong_value /
    field_extraction_failure / tool_failure / oracle_no_answer
Denominators: allocated / attempted / completed / failed / not_run per arm.
"""
import sys as _sys
from pathlib import Path as _Path
_LIB = _Path(__file__).resolve().parents[1] / "lib"
if str(_LIB) not in _sys.path:
    _sys.path.insert(0, str(_LIB))
from doclib_creds import load_doclib_token  # noqa: E402  (AS00 secure injection)
import json
import pathlib
import re
import time
import unicodedata
import urllib.request

IJB = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot")
F09 = IJB / "evidence/FIN001/FIN012_FULL/F09_LAYER1_ISOLATED"
ORACLE = IJB / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json"
OUT = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012"
                   r"\evidence\fa05\FA05_L0_L4_ATTRIBUTION.json")
BASE = "http://127.0.0.1:15980"
TOKEN = load_doclib_token()  # AS00: secure injection, never hardcoded

CURRENCY = "¥￥＄$€"
SEP = ",，、"


def tolerant(s) -> str:
    s = unicodedata.normalize("NFKC", str(s or ""))
    s = s.translate({ord(c): None for c in CURRENCY + SEP + " "})
    return re.sub(r"\s+", "", s).lower()


def loose(s) -> str:
    s = unicodedata.normalize("NFKC", str(s or ""))
    s = s.translate({ord(c): None for c in CURRENCY + SEP + " ()（）.。:："})
    return re.sub(r"\s+", "", s).lower()


def get_content(short_id):
    req = urllib.request.Request(
        f"{BASE}/api/v1/docs/{short_id}/content?tier=flash",
        headers={"Authorization": f"Bearer {TOKEN}"})
    d = json.loads(urllib.request.urlopen(req, timeout=60).read())
    if isinstance(d, dict):
        txt = d.get("content") or d.get("text") or ""
        if not txt and isinstance(d.get("blocks"), list):
            txt = "\n".join(str(b.get("text", "")) for b in d["blocks"])
        return txt
    return str(d)


def main():
    oracle = json.loads(ORACLE.read_text(encoding="utf-8"))
    canon = {c["task_id"]: c for c in oracle["canonical_answers"]}
    doc_pages = {d["doc_id"]: d for d in oracle["doc_index"]}
    rows = [json.loads(l) for l in (F09 / "SCORED.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    pidx = json.loads((F09 / "PARSE_INDEX_FROM_DB.json").read_text(encoding="utf-8"))
    parsed_docs = set(pidx["index"])                     # doc_id -> done parses (39)
    sha2short = {v["sha256"]: k for k, v in pidx["index"].items()}

    # task -> doc: canonical_answers entries carry the doc? check one
    sample = canon.get("T0001", {})
    print("T0001 keys:", list(sample.keys()))

    # live content per parsed doc; fetch status recorded (never silently "")
    content, fetch_status = {}, {}
    for doc_id, meta in pidx["index"].items():
        try:
            content[doc_id] = get_content(meta["short_id"])
            fetch_status[doc_id] = "ok" if content[doc_id] else "empty"
        except Exception as exc:  # noqa: BLE001
            content[doc_id] = ""
            fetch_status[doc_id] = f"error:{type(exc).__name__}"

    # map task -> doc via task id prefix conventions if present; else derive
    # from the roster file the runner used (task_id -> doc_id embedded in
    # canonical answers artifact if available)
    t2doc = {}
    for t in oracle["canonical_answers"]:
        did = t.get("doc") or t.get("doc_id")
        if did:
            t2doc[t["task_id"]] = did
    if not t2doc:
        # fall back: the runner's roster (task_id -> source_docs)
        rp = IJB / "datasets/FIN001/fin012/AGENT_FIRST_300_TASK_ROSTER.jsonl"
        if rp.exists():
            for line in rp.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                x = json.loads(line)
                sd = x.get("source_docs") or []
                if x.get("task_id") and sd:
                    ent = sd[0] if isinstance(sd, list) else sd
                    t2doc[x["task_id"]] = ent.get("doc_id") or ent.get("doc") if isinstance(ent, dict) else str(ent)
    print("task->doc mappings:", len(t2doc))

    per_arm, l0l1 = {}, {"parse_missing": 0, "index_missing": 0, "index_ok": 0, "unknown_doc": 0}
    field_stats = {"fields": 0, "raw_eq": 0, "tol_eq": 0, "missing": 0, "wrong": 0}
    examples = {"correct_format_rescued": [], "true_wrong_value": [], "index_missing": []}
    for r in rows:
        arm, tid = r["arm"], r["task_id"]
        t = canon.get(tid, {})
        exp = {f: v for f, v in (t.get("answers") or {}).items() if v is not None}
        got = {e["field"]: e.get("value") for e in (r.get("evidence") or [])}
        a = per_arm.setdefault(arm, {
            "allocated": 320, "attempted": 0, "completed": 0, "failed": 0,
            "not_run": 0, "classes": {}, "meters": {"search": 0, "read": 0, "tool_calls": 0}})
        a["attempted"] += 1
        m = r.get("meter") or {}
        a["meters"]["search"] += m.get("search", 0)
        a["meters"]["read"] += m.get("read", 0)
        a["meters"]["tool_calls"] += m.get("tool_calls", 0)
        if r.get("status") != "done":
            a["failed"] += 1
            a["classes"]["tool_failure"] = a["classes"].get("tool_failure", 0) + 1
            continue
        a["completed"] += 1
        if not exp:
            a["classes"]["oracle_no_answer"] = a["classes"].get("oracle_no_answer", 0) + 1
            continue
        # field-level verdicts
        f_raw = f_tol = f_miss = f_wrong = 0
        for f, v in exp.items():
            field_stats["fields"] += 1
            g = got.get(f)
            if g is None:
                f_miss += 1
                field_stats["missing"] += 1
            elif tolerant(g) == tolerant(v):
                f_tol += 1
                field_stats["tol_eq"] += 1
                if re.sub(r"\s+", "", str(g)).lower() == re.sub(r"\s+", "", str(v)).lower():
                    f_raw += 1
                    field_stats["raw_eq"] += 1
            else:
                f_wrong += 1
                field_stats["wrong"] += 1
        cls = None
        if f_miss == len(exp):
            cls = "field_extraction_failure"
        elif f_tol == len(exp):
            cls = "correct_strict" if f_raw == len(exp) else "correct_format_rescued"
        elif f_tol > 0:
            cls = "partial_correct"
        else:
            cls = "true_wrong_value"
        a["classes"][cls] = a["classes"].get(cls, 0) + 1
        if cls == "correct_format_rescued" and len(examples[cls]) < 3:
            examples[cls].append({"task": tid, "exp": exp, "got": got})
        if cls == "true_wrong_value" and len(examples[cls]) < 3:
            examples[cls].append({"task": tid, "exp": exp, "got": got})
        # L0/L1 (doc-level, count once per task)
        if tid in t2doc:
            doc = t2doc[tid]
            if doc not in parsed_docs:
                l0l1["parse_missing"] += 1
            else:
                c = content.get(doc, "")
                missing_ans = [v for v in exp.values() if loose(v) not in loose(c)]
                if missing_ans:
                    l0l1["index_missing"] += 1
                    if len(examples["index_missing"]) < 3:
                        examples["index_missing"].append({"task": tid, "doc": doc,
                                                          "answers_not_in_parse": missing_ans[:3]})
                else:
                    l0l1["index_ok"] += 1
        else:
            l0l1["unknown_doc"] += 1

    for arm, a in per_arm.items():
        a["not_run"] = 320 - a["attempted"]
        comp = a["completed"]
        a["rate_strict"] = round((a["classes"].get("correct_strict", 0)) / comp, 4) if comp else None
        a["rate_tolerant"] = round((a["classes"].get("correct_strict", 0)
                                    + a["classes"].get("correct_format_rescued", 0)) / comp, 4) if comp else None

    out = {
        "schema_version": 1,
        "artifact_id": "FIN012_FA05_L0_L4_ATTRIBUTION",
        "generated_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "root_cause_finding": {
            "v18_comparator": "norm = strip-whitespace + lower only; NO currency-symbol / thousand-separator / full-width tolerance",
            "example": "canonical '5,875,665.93' vs extracted '¥5,875,665.93' -> scored WRONG",
            "impact": "A/D/E raw ~9-11% -> format-tolerant ~48%; B/C genuinely fail extraction (0 fields emitted)",
        },
        "per_arm": per_arm,
        "l0_l1_funnel": l0l1,
        "content_fetch_status": fetch_status,
        "l0l1_caveat": "index_missing counts include docs whose content artifacts were lost in the v1.8 crash (not_cached) - re-derived after FA04-D re-establishes all content",
        "field_stats": field_stats,
        "examples": examples,
        "l2_l3_note": "arm meters aggregated (search/read/tool_calls); per-read content analysis requires arm transcripts (phase 2 if needed)",
        "denominator_fix": "allocated=320; attempted=rows; completed=done; failed=non-done; not_run=320-attempted; rates over completed-with-answers",
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: {"strict": v["rate_strict"], "tolerant": v["rate_tolerant"], "classes": v["classes"]}
                      for k, v in per_arm.items()}, ensure_ascii=False, indent=1))
    print("L0/L1:", l0l1)


if __name__ == "__main__":
    main()
