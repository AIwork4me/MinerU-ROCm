"""F13 — compose FIN012_FINAL_GATE_MATRIX.json from live mission state + v1.8 artifacts.

Honest composition: G-gates carry execution/evidence/review axes; all
qualifications remain NOT_GRANTED pending independent review (NOT_ASSIGNED).
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]
MS = json.loads((REPO / "missions/FIN012/MISSION_STATE.json").read_text(encoding="utf-8"))
OUT = REPO / "missions/FIN012/FIN012_FINAL_GATE_MATRIX.json"
F02 = REPO / "missions/FIN012/evidence/f02"


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def jload(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def main() -> int:
    gates = dict(MS.get("gates", {}))
    # v1.8 execution-side updates (never upgrading review/qualification axes)
    exec_updates = {
        "G04": "PASS unchanged (A12 artifacts); M05 formal predictions remain BLOCKED-auth",
    }
    f02_dec = jload(F02 / "TUNING_POLICY_DECISION.json")
    f02_sc = jload(F02 / "FULL_VS_SKIP_MODEL_SCORECARD.json")
    parity = jload(F02 / "QUALIFIED_SHAPE_BUCKET_MATRIX.json")
    bp = jload(F02 / "MINERU_TUNING_BEST_PRACTICES.json")
    stab = jload(REPO.parent / "Inclusive-JobBot/evidence/FIN001/FIN012_FULL/W08_STABILITY/STABILITY_REPORT.json") \
        if (REPO.parent / "Inclusive-JobBot/evidence/FIN001/FIN012_FULL/W08_STABILITY/STABILITY_REPORT.json").exists() else {}

    v18 = {
        "F02_full_vs_skip": {
            "status": "EXECUTED" if f02_dec else "NOT_RUN",
            "decisions": len(f02_dec.get("decisions", [])),
            "models_scored": len(f02_sc.get("models", {})),
            "evidence": "missions/FIN012/evidence/f02/",
        },
        "F02.3_bucket_parity": {
            "status": "EXECUTED" if parity else "NOT_RUN",
            "qualified_matrix": parity.get("qualified_matrix"),
        },
        "F03_best_practices": {
            "status": "DELIVERED-CN-EN+JSON" if bp else "GUIDES-ONLY (JSON pending aggregation)",
        },
        "F05": {"status": "see R04R09_P_ARMS + F05 artifact (composition disclosed per arm)"},
        "F08": {"status": "6/6 negative controls PASS (IJB a395354f)"},
        "F12": {"status": stab.get("verdict") or "1h gate status: see W08_STABILITY; 8h/24h NOT_RUN this window"},
    }

    matrix = {
        "schema_version": 1,
        "artifact_id": "FIN012_FINAL_GATE_MATRIX",
        "generated_utc": utc(),
        "order_ref": "missions/FIN012/MISSION_ORDER_V1_8_FINAL_OVERNIGHT.md F13",
        "gates_G00_G17": gates,
        "v18_execution_sections": v18,
        "exec_notes": exec_updates,
        "profile_verdicts": {
            **MS.get("final_verdicts", {}),
            "TUNING_BEST_PRACTICES_ESTABLISHED":
                "EXECUTED (execution-side; PROPOSED until independent review)"
                if f02_dec else "NOT_RUN",
            "VLM_FUNCTIONAL_GO": "engine-lane PASS (M03); formal quality BLOCKED-auth",
        },
        "discipline": "PASS never means qualified; independent review NOT_ASSIGNED; "
                      "owner authorization covers execution only",
    }
    OUT.write_text(json.dumps(matrix, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
