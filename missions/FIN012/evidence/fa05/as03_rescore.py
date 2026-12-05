"""AS03: typed-oracle rescore of the sealed F09 transcripts + the 44-row
computed-answer audit + L2/L3 per-retrieval source verification.

Inputs (frozen, read-only):
  - AGENT_FIRST_ORACLE_LOCK.json  (canonical answers, doc_index)
  - AGENT_FIRST_300_TASK_ROSTER.jsonl (oracle_rule, required_evidence with
    locators, abstention classes, dev/confirm split)
  - F09_LAYER1_ISOLATED/SCORED.jsonl (720 sealed arm transcripts)
  - F09_LAYER1_ISOLATED/PARSE_INDEX_FROM_DB.json (doc -> short_id)
  - live doclib content (read-only) for source verification

Outputs AS03_RESCORE.json (this directory):
  - per-arm allocated/attempted/completed/correct/abstention/not_run
  - field-level typed verdict distribution (cross-currency NEVER equal)
  - 44-row audit: computed-by-design vs extractor-defect vs index-gap
  - L2/L3: per-evidence value-presence-in-doc verification + meter summary
  - historical rates preserved verbatim (11.21 / 9.09 / 48.48 + denominators)
"""
import json
import pathlib
import re
import sys
import time
import unicodedata
import urllib.request
from collections import Counter, defaultdict

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))
from doclib_creds import load_doclib_token  # noqa: E402
from typed_oracle import typed_compare, CORRECT_VERDICTS  # noqa: E402

IJB = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot")
F09 = IJB / "evidence/FIN001/FIN012_FULL/F09_LAYER1_ISOLATED"
ORACLE = IJB / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json"
ROSTER = IJB / "datasets/FIN001/fin012/AGENT_FIRST_300_TASK_ROSTER.jsonl"
BASE = "http://127.0.0.1:15980"
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "AS03_RESCORE.json"
SCORED = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else F09 / "SCORED.jsonl"
ARMS = ["A", "B", "C", "D", "E"]


def get_content(short_id):
    req = urllib.request.Request(
        f"{BASE}/api/v1/docs/{short_id}/content?tier=flash",
        headers={"Authorization": f"Bearer {load_doclib_token()}"})
    d = json.loads(urllib.request.urlopen(req, timeout=60).read())
    return (d.get("content") or "") if isinstance(d, dict) else ""


def page_segments(content):
    segs, page = defaultdict(str), None
    for line in (content or "").splitlines():
        m = re.match(r"<!--\s*page\s+(\d+)(?:\s+of\s+\d+)?\s*-->", line.strip())
        if m:
            page = int(m.group(1))
        elif page is not None:
            segs[page] += line + "\n"
    return dict(segs)


def norm_ws(s):
    s = unicodedata.normalize("NFKC", str(s or ""))
    return re.sub(r"[\s,，]+", "", s)


def main():
    oracle = json.loads(ORACLE.read_text(encoding="utf-8"))
    canon = {c["task_id"]: c for c in oracle["canonical_answers"]}
    roster = {r["task_id"]: r for r in
              (json.loads(l) for l in ROSTER.read_text(encoding="utf-8").splitlines()
               if l.strip())}
    rows = [json.loads(l) for l in SCORED.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    pidx = json.loads((F09 / "PARSE_INDEX_FROM_DB.json").read_text(encoding="utf-8"))["index"]
    t2doc = {t: (r["source_docs"][0]["doc_id"] if r.get("source_docs") else None)
             for t, r in roster.items()}

    content, pages, fetch = {}, {}, {}
    needed = {t2doc.get(r["task_id"]) for r in rows} | {t2doc.get(t) for t in canon}
    for doc_id in sorted(x for x in needed if x):
        meta = pidx.get(doc_id)
        if not meta:
            fetch[doc_id] = "no_parse_index"
            continue
        try:
            c = get_content(meta["short_id"])
            content[doc_id] = c
            pages[doc_id] = page_segments(c)
            fetch[doc_id] = "ok" if c else "empty"
        except Exception as exc:  # noqa: BLE001
            fetch[doc_id] = "error:" + type(exc).__name__

    res = {"artifact": "AS03_TYPED_RESCORE",
           "started_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "historical_rates_preserved": {
               "v1.8_strict": 0.1121, "fa05_strict_ADE": 0.0909,
               "fa05_tolerant_ADE": 0.4848,
               "denominators": "v1.8: dev-split completed rows; FA05: 132 completed per arm"},
           "arm": {}, "audit_44": {},
           "source_verification": {"checked_fields": 0, "present_in_doc": 0,
                                   "present_on_claimed_page": 0, "page_unverified": 0,
                                   "not_found_in_doc": 0},
           "meter_totals": defaultdict(Counter)}
    field_verdicts = Counter()
    audit_rows = []
    by_task_arm = {(r["task_id"], r.get("arm")): r for r in rows}

    for arm in ARMS:
        st = {"allocated": 320, "attempted": 0, "completed": 0, "correct": 0,
              "wrong": 0, "abstention_valid": 0, "abstention_invalid": 0,
              "not_run": 0}
        for tid, can in canon.items():
            row = by_task_arm.get((tid, arm))
            rost = roster.get(tid, {})
            if row is None:
                st["not_run"] += 1
                continue
            st["attempted"] += 1
            if row.get("status") != "done":
                continue
            st["completed"] += 1
            ev = {e.get("field"): e for e in (row.get("evidence") or [])}
            act = row.get("action")
            if act == "ABSTAIN" or (ev and all(not e.get("found") for e in ev.values())):
                if rost.get("acceptable_abstention"):
                    st["abstention_valid"] += 1
                else:
                    st["abstention_invalid"] += 1
                continue
            all_ok = True
            for field, expected in can.get("answers", {}).items():
                e = ev.get(field)
                got = e.get("value") if e and e.get("found") else None
                if got is None:
                    verdict = "MISSING"
                else:
                    verdict = typed_compare(expected, got, field)["verdict"]
                field_verdicts[(arm, verdict)] += 1
                all_ok &= verdict in CORRECT_VERDICTS
                if got is not None:
                    doc = t2doc.get(tid)
                    seg_all = content.get(doc)
                    if seg_all is None:
                        res["source_verification"]["page_unverified"] += 1
                    else:
                        res["source_verification"]["checked_fields"] += 1
                        if norm_ws(got) and norm_ws(got) in norm_ws(seg_all):
                            res["source_verification"]["present_in_doc"] += 1
                            loc = None
                            for re_ in rost.get("required_evidence", []):
                                if re_.get("field") == field:
                                    loc = re_.get("locator") or {}
                                    break
                            pg = (loc or {}).get("page")
                            seg_pg = pages.get(doc, {}).get(pg)
                            if pg is not None and seg_pg is not None:
                                if norm_ws(got) in norm_ws(seg_pg):
                                    res["source_verification"]["present_on_claimed_page"] += 1
                            else:
                                res["source_verification"]["page_unverified"] += 1
                        else:
                            res["source_verification"]["not_found_in_doc"] += 1
            st["correct" if all_ok else "wrong"] += 1
            m = row.get("meter") or {}
            for k, v in m.items():
                if isinstance(v, (int, float)):
                    res["meter_totals"][arm][k] += v
        st["rate_correct_over_completed"] = (
            round(st["correct"] / st["completed"], 4) if st["completed"] else None)
        res["arm"][arm] = st

    for tid, can in canon.items():
        doc = t2doc.get(tid)
        seg = content.get(doc)
        if seg is None:
            continue
        rost = roster.get(tid, {})
        rule = rost.get("oracle_rule") or (
            "reconcile_decimal_eq2" if rost.get("family") == "F5_reconcile"
            else "exact_field_match")
        missing = [f for f, exp in can.get("answers", {}).items()
                   if norm_ws(exp) not in norm_ws(seg)]
        if missing:
            partial = []
            for f in missing:
                exp = str(can["answers"][f])
                toks = re.findall(r"\d[\d,.]*", exp)
                partial.append(any(norm_ws(t) and norm_ws(t) in norm_ws(seg)
                                   for t in toks))
            audit_rows.append({
                "task_id": tid, "family": rost.get("family"),
                "split": rost.get("split"), "oracle_rule": rule,
                "missing_fields": missing,
                "classification": (
                    "computed_by_design"
                    if rule.split(":")[0].strip() in
                    ("reconcile_decimal_eq2", "conflict_detect")
                    else ("partial_tokens_present" if any(partial)
                          else "value_absent_from_content"))})
    res["audit_44"] = {
        "row_count": len(audit_rows),
        "rows": audit_rows,
        "summary": dict(Counter(r["classification"] for r in audit_rows)),
        "by_rule": dict(Counter(r["oracle_rule"] for r in audit_rows))}
    res["field_verdicts"] = {f"{a}|{v}": n for (a, v), n in field_verdicts.items()}
    res["meter_totals"] = {a: dict(c) for a, c in res["meter_totals"].items()}
    res["content_fetch"] = fetch
    res["verdict"] = "AS03_RESCORED"
    res["captured_local"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("arms:", json.dumps({a: res["arm"][a] for a in ARMS}, ensure_ascii=False, indent=1))
    print("audit:", res["audit_44"]["summary"])
    print("source_verification:", res["source_verification"])


if __name__ == "__main__":
    main()
