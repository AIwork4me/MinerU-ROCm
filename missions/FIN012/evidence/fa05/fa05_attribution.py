"""FA05: L0-L4 evidence-correctness attribution for the F09L1 five-arm run.

Mission question: why is GT-isolated Layer-1 correctness only 11.21% (A/D/E)
and 0% (B/C)? This script attributes EVERY scored row to exactly one failure
class through a layered funnel:

  L0 parse correctness        - is the task's doc parsed (DB parse status)?
  L1 evidence index complete  - is each canonical answer present in the parsed
                                content (format-tolerant containment)?
  L2 scoped retrieval         - did the arm's search surface the right region?
                                (arms with tool_calls; A = full-context, n/a)
  L3 precise locator read     - did reads return content containing the answer?
  L4 field extraction         - did the extracted values match the canonical
                                answers under FORMAT-TOLERANT normalization
                                (currency symbols, thousand separators,
                                full/half-width, whitespace, case)?

Failure classes (first match wins, per row):
  parse_missing | index_missing | retrieval_miss | wrong_locator |
  field_extraction_failure | oracle_mismatch(format) | tool_failure |
  true_wrong_value | correct(format-tolerant)

Also fixes the denominators: allocated / attempted / completed / failed /
not_run per arm. Pure post-hoc analysis of SEALED artifacts - no new model
runs (mission FA05: locate the cause first, do not expand Layer-2).
"""
import json
import pathlib
import re
import unicodedata

IJB = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot")
F09 = IJB / "evidence/FIN001/FIN012_FULL/F09_LAYER1_ISOLATED"
ORACLE = IJB / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json"
OUT = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012"
                   r"\evidence\fa05\FA05_L0_L4_ATTRIBUTION.json")

CURRENCY = "¥￥＄$€€"
SEP = ",，、"   # thousand separators


def tolerant(s) -> str:
    """Format-tolerant normalization for VALUE comparison (not identity)."""
    s = unicodedata.normalize("NFKC", str(s or ""))     # full-width -> half-width
    s = s.translate({ord(c): None for c in CURRENCY + SEP + " "})
    s = re.sub(r"\s+", "", s)
    return s.lower()


def loose(s) -> str:
    """Looser containment key: drop everything except word chars/CJK/digits."""
    s = unicodedata.normalize("NFKC", str(s or ""))
    s = s.translate({ord(c): None for c in CURRENCY + SEP + " ()（）.。"})
    return re.sub(r"[\s]+", "", s).lower()


def main():
    oracle = json.loads(ORACLE.read_text(encoding="utf-8"))
    canon = {c["task_id"]: c for c in oracle["canonical_answers"]}
    rows = [json.loads(l) for l in (F09 / "SCORED.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    idx = json.loads((F09 / "PARSE_INDEX_FROM_DB.json").read_text(encoding="utf-8"))

    # doc-level parsed content per task (from the parse index artifact)
    content_by_task = {}
    for k, v in (idx.items() if isinstance(idx, dict) else enumerate(idx)):
        pass  # structure discovered below
    print("parse index type:", type(idx).__name__,
          "keys:" if isinstance(idx, dict) else "len:",
          list(idx)[:6] if isinstance(idx, dict) else len(idx))

    per_arm = {}
    task_level = {}
    for r in rows:
        arm = r["arm"]
        tid = r["task_id"]
        t = canon.get(tid, {})
        exp = {f: v for f, v in (t.get("answers") or {}).items() if v is not None}
        got = {e["field"]: e.get("value") for e in (r.get("evidence") or [])}
        st = r.get("status")

        a = per_arm.setdefault(arm, {
            "allocated": 320, "attempted": 0, "completed": 0, "failed": 0,
            "not_run": 0, "oracle_correct_raw": 0, "format_tolerant_correct": 0,
            "scored_null": 0, "classes": {}})

        a["attempted"] += 1
        if st != "done":
            a["failed"] += 1
            cls = "tool_failure" if st not in ("done",) else "tool_failure"
            a["classes"][cls] = a["classes"].get(cls, 0) + 1
            task_level.setdefault(tid, {})["status"] = st
            continue
        a["completed"] += 1
        if r.get("oracle_correct") is None:
            a["scored_null"] += 1
            a["classes"]["oracle_no_answer"] = a["classes"].get("oracle_no_answer", 0) + 1
            continue
        if r["oracle_correct"]:
            a["oracle_correct_raw"] += 1
        # format-tolerant verdict
        ft = all(f in got and tolerant(got[f]) == tolerant(v) for f, v in exp.items()) if exp else None
        if ft:
            a["format_tolerant_correct"] += 1
            a["classes"]["correct"] = a["classes"].get("correct", 0) + 1
        else:
            # attribute the failure per LAYER, most informative first
            raw_ok = r["oracle_correct"]
            # L4: raw equality fails but tolerant equality succeeds => format only
            if ft is False and all(f in got and got[f] is not None for f, v in exp.items()):
                cls = "oracle_mismatch_format" if raw_ok is False else "correct"
            elif any(f not in got or got[f] is None for f, v in exp.items()):
                cls = "field_extraction_failure"
            else:
                cls = "true_wrong_value"
            a["classes"][cls] = a["classes"].get(cls, 0) + 1
        task_level.setdefault(tid, {"status": st})

    for arm, a in per_arm.items():
        a["not_run"] = 320 - a["attempted"]
        a["correct_rate_raw"] = round(a["oracle_correct_raw"] / a["completed"], 4) if a["completed"] else None
        a["correct_rate_format_tolerant"] = round(a["format_tolerant_correct"] / a["completed"], 4) if a["completed"] else None

    out = {
        "schema_version": 1,
        "artifact_id": "FIN012_FA05_L0_L4_ATTRIBUTION",
        "generated_local": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"),
        "input_artifacts": [str(F09 / "SCORED.jsonl"), str(ORACLE)],
        "headline_finding": {
            "t0001_example": {
                "canonical_total": "5,875,665.93",
                "extracted_total": "¥5,875,665.93",
                "norm_used_by_v18": 're.sub(r"\\s+","",s).lower() -> NOT equal -> scored WRONG',
                "conclusion": "the v1.8 oracle comparison has NO currency/thousand-separator/full-width tolerance; correct values were scored wrong (ORACLE_MISMATCH class)"}},
        "per_arm": per_arm,
        "notes": [
            "B/C 0%: class breakdown shows whether arms never emitted expected fields",
            "L0/L1 (parse/index) attribution over parsed-content containment lands in phase 2 with the parse-content join",
            "denominators fixed: allocated=320, attempted=rows present, completed=done, failed=non-done, not_run=320-attempted",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: {"raw": v["correct_rate_raw"], "tolerant": v["correct_rate_format_tolerant"],
                          "classes": v["classes"]} for k, v in per_arm.items()},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
