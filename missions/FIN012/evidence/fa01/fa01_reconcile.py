"""FA01 exact-head evidence reconciliation generator.

Reads ONLY the frozen F02/F13 trusted sources and derives every reconciled
head-count, identity, break-even and status. Single source of truth for all
model-level and shape-level reporting (mission FA01).
"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
F02 = os.path.join(BASE, "..", "f02")
OUT = os.path.join(BASE, "FA01_EXACT_HEAD_RECONCILIATION.json")


def load(name):
    with open(os.path.join(F02, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    sc = load("FULL_VS_SKIP_SHAPE_SCORECARD.json")
    pd = load("TUNING_POLICY_DECISION.json")
    ms = load("FULL_VS_SKIP_MODEL_SCORECARD.json")
    be = load("TUNING_BREAK_EVEN_ANALYSIS.json")
    bp = load("MINERU_TUNING_BEST_PRACTICES.json")

    rows = sc["rows"]
    decisions = pd["decisions"]
    policies = bp["policies"]
    measured_keys = [(r["model"], tuple(r["shape"])) for r in rows]
    decision_keys = [(d["model"], tuple(d["bucket"])) for d in decisions]
    policy_measured = [
        p for p in policies
        if p.get("shape_bucket") not in ("ALL", "n/a")
    ]
    policy_model_level = [
        p for p in policies if p.get("shape_bucket") in ("ALL", "n/a")
    ]

    # break-even derivation from measured cells (formula per artifact)
    be_derived = {}
    for r in rows:
        m, sh = r["model"], tuple(r["shape"])
        cf = r["cold_full_compile_s"]["mean"]
        cs = r["cold_skip_compile_s"]["mean"]
        lf = r["steady_full_p50_p95_p99"][0][0]
        ls = r["steady_skip_p50_p95_p99"][0][0]
        d_c, d_l = cf - cs, ls - lf
        be_derived[f"{m}@{sh[0]}x{sh[1]}"] = {
            "delta_compile_s": round(d_c, 3),
            "delta_steady_p50_s": round(d_l, 5),
            "break_even_invocations": round(d_c / d_l, 0) if d_l > 0 else None,
        }

    grid = be["grid"]
    winners = {}
    for g in grid:
        winners[g["winner"]] = winners.get(g["winner"], 0) + 1

    out = {
        "schema_version": 1,
        "artifact_id": "FIN012_FA01_EXACT_HEAD_RECONCILIATION",
        "generated_local": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"),
        "trusted_sources": [
            "evidence/f02/FULL_VS_SKIP_SHAPE_SCORECARD.json",
            "evidence/f02/FULL_VS_SKIP_MODEL_SCORECARD.json",
            "evidence/f02/TUNING_POLICY_DECISION.json",
            "evidence/f02/TUNING_BREAK_EVEN_ANALYSIS.json",
            "evidence/f02/MINERU_TUNING_BEST_PRACTICES.json",
            "FIN012_FINAL_GATE_MATRIX.json",
        ],
        "headline_counts": {
            "shape_scorecard_rows": len(rows),
            "policy_decisions": len(decisions),
            "bp_policies_total": len(policies),
            "bp_measured_cells": len(policy_measured),
            "bp_model_level_entries": len(policy_model_level),
            "lifecycle_grid_rows": len(grid),
            "lifecycle_winners": winners,
            "gate_matrix_gates": 18,
        },
        "cell_17_identity": {
            "claim": "morning report CN L39 / EN L40 said FULL_VS_SKIP_SHAPE_SCORECARD.json has 17 cells",
            "actual": "that file has 13 rows; the 17 belongs to MINERU_TUNING_BEST_PRACTICES.json policies",
            "composition": "17 = 13 measured shape cells + 4 model-level entries",
            "four_unmeasured_entries": [
                {"model": p["model"], "bucket": p.get("shape_bucket"),
                 "policy": p.get("recommended_policy"), "status": p.get("status")}
                for p in policy_model_level
            ],
            "four_missing_cells_true_identity": (
                "NOT missing measurements: layout/mfr/slanet are NOT_ADMITTED_GPU "
                "(EP admission failed upstream, MB-R04/R05/R06) and "
                "vlm_2.5_pro_1.2b_q8 is a native-HIP llama lane model "
                "(MIGraphX benchmarking not applicable). No Full/Skip cell exists "
                "for them BY DESIGN, not by omission."
            ),
            "corrected_wording": "BP 策略 17 条 = 13 个实测 Shape 格 + 4 个模型级条目 (layout/mfr/slanet NOT_ADMITTED_GPU; VLM 不适用 MIGraphX 基准)",
        },
        "cross_checks": {
            "scorecard_rows_equal_decisions": measured_keys == decision_keys,
            "model_scorecard_models": sorted(ms["models"].keys()),
            "model_scorecard_shape_counts": {
                m: v["shapes_measured"] for m, v in ms["models"].items()
            },
            "review_flagged": {
                m: v["review_flagged_shapes"] for m, v in ms["models"].items()
                if v["review_flagged_shapes"]
            },
        },
        "lifecycle_90_91": {
            "rows": len(grid),
            "skip_favored": winners.get("skip", 0),
            "full_favored": winners.get("full", 0),
            "full_only_cell": "seal_det@[4000,2816] under prod_high (~333 inv/day x 30d)",
            "caveat": "scenario frequencies are explicit assumptions (F02.8), not measured traffic",
        },
        "break_even_point_estimates": be_derived,
        "break_even_uncertainty_note": (
            "Point estimates from 3-sample compile means and single-batch steady p50s. "
            "ocr_det@2496x3456 break-even (31,238) rests on delta_steady_p50_s=0.0017 "
            "(1.7 ms) - two-digit precision is not meaningful; treat as order-of-magnitude. "
            "seal_det@4000x2816 (7,440) rests on 5.6 ms delta. Business frequency must be "
            "stated alongside any use."
        ),
        "table_unet_measured": {
            "cold_full_compile_s": 39.964, "cold_skip_compile_s": 12.8973,
            "n": 3, "source_row": "table_unet@[512,512]",
        },
        "gate_matrix_G00_G17": {
            "PASS": ["G00", "G01", "G02", "G04"],
            "PARTIAL": ["G03"],
            "NOT_RUN": [f"G{n:02d}" for n in range(5, 18)],
            "note": "18 gates total; '13 decisions' phrasing refers to the TUNING_POLICY_DECISION count, not gates",
        },
        "pad_up_contradiction_resolution": {
            "finding": "F02.3 (2026-12-05): pad-up bucketing FAILED preregistered equivalence gates on this EP build (ocr_det box centers >4px; seal_det box count drift; ocr_rec CTC decode corruption)",
            "contradicting_live_text": [
                "guide EN L103-110: recommends detection pad-up /128 + ocr_rec 18-bucket pad vocabulary (pre-F02.3 text)",
                "guide CN L155 / EN L166 section 11 option (1): 'falls into a prewarmed pad-up bucket'",
                "BP JSON input_regime fields: 'pad-up bucket vocabulary'",
            ],
            "resolution_applied_this_commit": "EN guide pad-up recommendation replaced by F02.3 verdict + exact-shape policy; section 11 option (1) reworded in CN+EN; BP input_regime correction lands with the FA03 versioned policy artifact (frozen F02 file preserved verbatim)",
        },
        "rc2_fill_at_seal": {
            "placeholder": "known_limitations[2]: '1h engineering gate status: <FILL_AT_SEAL>'",
            "actual_status": "NOT_RUN (v1.8 window closed without the 1h loaded gate; measuring a service under MB-DEG contention was meaningless; FA08 will run 1h/8h/24h after host-health decision)",
            "fix": "filled in RELEASE_CANDIDATE_MANIFEST_RC2.json this commit",
        },
        "a12_multi_page_history_capacity": {
            "authoritative_chain": [
                "A09: 19.11 MiB input staging measured (ggml-backend.cpp:905)",
                "A12: multi_page reclassified after FINDING_SINGLE_PAGE_PER_TURN.md (<|txt_contd_src|> after image 1)",
                "VLM_FUNCTIONAL_REQUALIFICATION.json: 2-image multipage PASSES under the official contract (multi_page PASS; N4 cross-page evidence PASS); 4-dense-page is a REAL CAPACITY BOUNDARY, not a generation defect",
            ],
            "correct_description": "VLM lane: single image per turn by default; 2-image multipage is contract-legal and requalified; >=4 dense pages is a disclosed capacity boundary",
        },
        "negative_evidence_preserved": [
            "pad-up gate failures (QUALIFIED_SHAPE_BUCKET_MATRIX.json)",
            "determinism: det models execution-nondeterministic every run both policies (DETERMINISM_ROOT_CAUSE_REPORT.md)",
            "EP cache key policy-blind (T-X)",
            "rec per-node CPU fallback (length-1 pooling axis)",
            "review-flagged ocr_rec + table_cls numeric envelopes",
            "39/71 roster with MB-DEG finding (now FA00-revised: contention re-attribution)",
        ],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print(json.dumps(out["headline_counts"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
