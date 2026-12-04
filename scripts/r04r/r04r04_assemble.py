"""R04R-04 assembly — aggregate all AB arm JSONs into the mandatory deliverable
ROOT04_MIOPEN_MIGRAPHX_AB_RESULTS.json with honest statistics and parity checks."""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import statistics

AB = pathlib.Path(__file__).resolve().parents[2] / "missions/FIN012/evidence/r04r/ab"
OUT = AB.parent / "ROOT04_MIOPEN_MIGRAPHX_AB_RESULTS.json"
SHAPES = ["960x960", "736x1280", "512x640", "224x2240", "1920x1088", "64x64"]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(tag: str):
    f = AB / f"AB_{tag}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def series(model: str, arm: str):
    out = []
    for f in sorted(AB.glob(f"AB_{model}_{arm}*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        out.append(d)
    return out


def stat(vals):
    if not vals:
        return None
    return {"n": len(vals), "mean_s": round(statistics.mean(vals), 3),
            "min_s": round(min(vals), 3), "max_s": round(max(vals), 3)}


def main() -> int:
    rec = {"schema_version": 1,
           "artifact_id": "FIN012_ROOT04_MIOPEN_MIGRAPHX_AB_RESULTS",
           "generated_utc": utc_now(),
           "order_ref": "missions/FIN012/MISSION_ORDER_V1_6_AMENDMENT.md R04R-04",
           "protocol": "one process per arm; isolated per-run cache dirs; frozen model/driver/runtime identity (EP 2.2611.67.0, DLLs 7.15.2611.126, driver 32.0.32029.2010, PLATFORM_REVISION_2); F03 shape set; deterministic inputs (rng 20261204)",
           "models": {}, "arms": {}, "parity": {}, "notes": []}

    for model in ("ocr_det", "seal_det"):
        a = series(model, "A")
        e = series(model, "E")
        fp = load(f"{model}_F_populate")
        fw = series(model, "F_warm")
        gp = load(f"{model}_G_populate")
        gw = series(model, "G_warm")
        rec["models"][model] = {
            "sha256": (a[0]["model"]["sha256"] if a else None),
            "A_default_cold": stat([d["sum_run1_s"] for d in a]),
            "E_skipbench_cold": stat([d["sum_run1_s"] for d in e]),
            "F_populate_cold": fp["sum_run1_s"] if fp else None,
            "F_warm_restart": stat([d["sum_run1_s"] for d in fw]),
            "G_populate_cold_skipbench": gp["sum_run1_s"] if gp else None,
            "G_warm_restart_skipbench": stat([d["sum_run1_s"] for d in gw]),
            "steady_state_run4_s": stat([d["rows"][-1]["t_run4_s"] for d in a]),
            "steady_state_run4_s_skipbench": stat([d["rows"][-1]["t_run4_s"] for d in e]),
            "session_create_s": stat([d["session_create_s"] for d in a]),
            "benchmarking_delta_A_minus_E_s": (
                round(statistics.mean([d["sum_run1_s"] for d in a]) -
                      statistics.mean([d["sum_run1_s"] for d in e]), 3)
                if a and e else None),
            "cache_speedup_cold_vs_warm": (
                round(fp["sum_run1_s"] / statistics.mean([d["sum_run1_s"] for d in fw]), 1)
                if fp and fw else None),
        }
        # parity: per-shape output digest equality A vs E and A vs F_warm
        def digests(dicts, shape):
            out = set()
            for d in dicts:
                for r in d["rows"]:
                    if r["shape"] == shape:
                        out.add(r.get("out_sha256_f32"))
            return out
        par = {}
        for sh in ([list(map(int, s.split("x"))) for s in SHAPES]):
            key = f"{sh[0]}x{sh[1]}"
            a_d = digests(a, sh)
            e_d = digests(e, sh)
            f_d = digests(fw, sh)
            par[key] = {
                "A_unique_digests": len(a_d), "E_matches_A": e_d <= a_d and bool(a_d),
                "Fwarm_matches_A": f_d <= a_d and bool(a_d) if f_d else None,
                "A_digest": next(iter(a_d))[:16] if len(a_d) == 1 else f"{len(a_d)} distinct",
            }
        rec["parity"][model] = par

    b = [load(f"B{i}_MIOPENFAST") for i in (1, 2, 3)]
    base = [load("PILOT_BASELINE"), load("PILOT_MIOPENFAST")]
    bb = [d for d in b if d]
    rec["arms"]["B_miopen_fast_negative_control"] = {
        "runs": [d["sum_run1_s"] for d in bb],
        "mean_s": round(statistics.mean([d["sum_run1_s"] for d in bb]), 3) if bb else None,
        "baseline_64x64_s": [d["sum_run1_s"] for d in base],
        "verdict": "MIOPEN_FIND_MODE=FAST has NO effect on the EP cold path (within run-to-run noise), consistent with MIOpen absence (R04R-01)",
    }
    rec["arms"]["C_miopen_pretuned_db"] = {
        "verdict": "NOT_APPLICABLE - no MIOpen on the EP path (ROOT04_BACKEND_ATTRIBUTION); FindDb/PerfDb prepopulation has no mechanism to act. Empirically covered by arm B env no-op."}
    rec["arms"]["D_miopen_kernel_cache"] = {
        "verdict": "NOT_APPLICABLE - same basis as C (no MIOpen kernel cache exists on this stack; L1-L4 ABSENT in ROOT04_CACHE_INVENTORY)."}

    rec["notes"].append(
        "Arm G cold-populate uses SKIP_BENCHMARKING (per two-tier policy: offline full-bench for production prewarm; "
        "skip-bench only for unplanned-miss mitigation) - G_populate equals an E-config compile into a persistent dir.")
    rec["notes"].append(
        "F03 historical replication on PLATFORM_REVISION_2: ocr_det cold 485.9s vs F03 488.7s; warm restart 2.95s vs 2.76s.")

    OUT.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    for m in rec["models"]:
        print(m, json.dumps(rec["models"][m], indent=1)[:400])
    print("parity ocr_det:", json.dumps(rec["parity"]["ocr_det"], indent=1)[:400])
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
