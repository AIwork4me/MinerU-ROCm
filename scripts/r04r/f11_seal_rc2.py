"""F11/F13 seal — fill RC.2 locks from measured artifacts + emit RC_SEAL_v2 + gate matrix.

Run AFTER: F02 aggregation, parity verdict, BP JSON, cache lifecycle, all71
final state, F09L1/F06/F12 outcomes recorded.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import subprocess

REPO = pathlib.Path(__file__).resolve().parents[2]
F02 = REPO / "missions/FIN012/evidence/f02"
F04 = REPO / "missions/FIN012/evidence/f04"
RC = REPO / "missions/FIN012/rc"


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git_head() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                          capture_output=True, text=True).stdout.strip()


def ijb_head() -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"],
                       cwd=REPO.parent / "Inclusive-JobBot",
                       capture_output=True, text=True)
    return r.stdout.strip()


def main() -> int:
    man_p = RC / "RELEASE_CANDIDATE_MANIFEST_RC2.json"
    man = json.loads(man_p.read_text(encoding="utf-8"))

    decision_sha = sha(F02 / "TUNING_POLICY_DECISION.json")
    parity = json.loads((F02 / "QUALIFIED_SHAPE_BUCKET_MATRIX.json").read_text(encoding="utf-8"))
    lifecycle_sha = sha(F04 / "CACHE_LIFECYCLE_MANIFEST.json")
    bp = json.loads((F02 / "MINERU_TUNING_BEST_PRACTICES.json").read_text(encoding="utf-8"))

    man["new_in_rc2"]["tuning_policy_lock"] = {
        "policy_version": bp.get("policy_version"),
        "artifact": "missions/FIN012/evidence/f02/TUNING_POLICY_DECISION.json",
        "sha256": decision_sha}
    man["new_in_rc2"]["bucket_lock"] = {
        "artifact": "missions/FIN012/evidence/f02/QUALIFIED_SHAPE_BUCKET_MATRIX.json",
        "sha256": sha(F02 / "QUALIFIED_SHAPE_BUCKET_MATRIX.json"),
        "verdict": parity.get("verdict_summary", {}).get("pad_up_bucketing"),
        "consequence": "exact-shape inventories only; pad-up NOT_QUALIFIED"}
    man["new_in_rc2"]["cache_manifest"] = {
        "artifact": "missions/FIN012/evidence/f04/CACHE_LIFECYCLE_MANIFEST.json",
        "sha256": lifecycle_sha}
    man["identity"]["source_commit"] = "<SEALED AT END OF RUN — see RC_SEAL_v2.json>"
    man_p.write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    seal = {
        "schema_version": 1,
        "artifact_id": "MINERU_ROCM_RC_SEAL_V2",
        "rc_version": "1.2.0-rc.2",
        "sealed_utc": "PENDING-FINAL-COMMIT",
        "mineru_rocm_head_at_seal": git_head(),
        "inclusive_jobbot_head_at_seal": ijb_head(),
        "locks": {
            "tuning_policy_sha256": decision_sha,
            "bucket_matrix_sha256": sha(F02 / "QUALIFIED_SHAPE_BUCKET_MATRIX.json"),
            "best_practices_sha256": sha(F02 / "MINERU_TUNING_BEST_PRACTICES.json"),
            "cache_lifecycle_sha256": lifecycle_sha,
            "determinism_report_sha256": sha(F02 / "DETERMINISM_ROOT_CAUSE_REPORT.md"),
        },
        "note": "final heads written by the closing commit; seal binds artifacts by sha256",
    }
    (RC / "RC_SEAL_v2.json").write_text(json.dumps(seal, indent=1) + "\n", encoding="utf-8")
    print("RC.2 locks filled; seal written (heads refreshed at closing commit)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
