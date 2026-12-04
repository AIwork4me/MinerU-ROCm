"""F03 — generate MINERU_TUNING_BEST_PRACTICES.json from the measured matrix.

Machine-readable policy: Model, Shape/bucket, applicability conditions,
recommended policy, quality gate, evidence refs, version identity. Reads
TUNING_POLICY_DECISION.json + scorecards produced by f02_aggregate.py.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib

BASE = pathlib.Path(__file__).resolve().parents[2] / "missions/FIN012/evidence/f02"
OUT = BASE / "MINERU_TUNING_BEST_PRACTICES.json"

STATUS_BY_VERDICT = {
    "REVIEW_FLAGGED_SKIP_BENCHMARK_OFFLINE": "ESTABLISHED_REVIEW_FLAGGED",
    "REVIEW_FLAGGED_FULL_BENCHMARK_OFFLINE": "ESTABLISHED_REVIEW_FLAGGED",
    "FULL_BENCHMARK_OFFLINE": "ESTABLISHED",
    "SKIP_BENCHMARK_OFFLINE": "ESTABLISHED",
    "SKIP_BENCHMARK_ON_DEMAND": "ESTABLISHED",
    "REUSE_EXISTING_QUALIFIED_CACHE": "ESTABLISHED",
    "EXPLICIT_COMPATIBILITY_ROUTE": "CONDITIONAL",
    "NOT_QUALIFIED": "NOT_QUALIFIED",
    "INCONCLUSIVE": "NOT_ESTABLISHED",
}


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    dec = json.loads((BASE / "TUNING_POLICY_DECISION.json").read_text(encoding="utf-8"))
    shape_card = json.loads((BASE / "FULL_VS_SKIP_SHAPE_SCORECARD.json").read_text(encoding="utf-8"))
    by_key = {(r["model"], tuple(r["shape"])): r for r in shape_card["rows"]}

    policies = []
    for d in dec["decisions"]:
        key = (d["model"], tuple(d["bucket"]))
        r = by_key.get(key, {})
        policies.append({
            "model": d["model"],
            "shape_bucket": d["bucket"],
            "applicability": {
                "platform": "gfx1100 / driver 32.0.32029.2010 / EP 2.2611.67.0 / DLL 7.15.2611.126",
                "precision": "fp32",
                "input_regime": "pad-up bucket vocabulary; unplanned shapes route per best-practices guide §11",
            },
            "recommended_policy": d["verdict"],
            "status": STATUS_BY_VERDICT[d["verdict"]],
            "quality_gate": d.get("quality_gate"),
            "measured": {
                "cold_full_compile_s": (r.get("cold_full_compile_s") or {}).get("mean"),
                "cold_skip_compile_s": (r.get("cold_skip_compile_s") or {}).get("mean"),
                "steady_full_p50_s": (r.get("steady_full_p50_p95_p99") or [[None]])[0][0] if r.get("steady_full_p50_p95_p99") else None,
                "steady_skip_p50_s": (r.get("steady_skip_p50_p95_p99") or [[None]])[0][0] if r.get("steady_skip_p50_p95_p99") else None,
                "break_even_invocations": r.get("break_even_invocations"),
                "determinism_within_full": r.get("determinism_within_full"),
                "determinism_within_skip": r.get("determinism_within_skip"),
            },
            "evidence_ref": d.get("evidence_ref"),
        })

    unmeasured = [
        {"model": m, "shape_bucket": "ALL", "recommended_policy": "NOT_ADMITTED_GPU",
         "status": "NOT_QUALIFIED",
         "quality_gate": "EP admission failed (upstream): MB-R04/R05/R06",
         "evidence_ref": "missions/FIN012/BLOCKERS.md"}
        for m in ("layout", "mfr", "slanet")
    ] + [
        {"model": "vlm_2.5_pro_1.2b_q8", "shape_bucket": "n/a",
         "recommended_policy": "MIGRAPHX_BENCHMARKING_NOT_APPLICABLE",
         "status": "ESTABLISHED", "quality_gate": "native HIP lane; not an ORT/EP model",
         "evidence_ref": "MODEL_LOCK.json"},
    ]

    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_MINERU_TUNING_BEST_PRACTICES",
        "policy_version": dec.get("policy_version"),
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "decision_priority": dec.get("priority"),
        "source_artifacts": {
            "TUNING_POLICY_DECISION.json": sha(BASE / "TUNING_POLICY_DECISION.json"),
            "FULL_VS_SKIP_SHAPE_SCORECARD.json": sha(BASE / "FULL_VS_SKIP_SHAPE_SCORECARD.json"),
        },
        "cache_namespace_rule": "full_benchmark and skip_benchmark caches MUST be disjoint directories (EP cache key not proven to encode tuning policy)",
        "warm_acceptance_gate_s": 1.5,
        "policies": policies + unmeasured,
    }
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", OUT.name, "policies:", len(doc["policies"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
