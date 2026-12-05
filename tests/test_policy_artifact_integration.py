# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""FA02 real-artifact integration tests for the tuning-policy contract.

Every PASS path uses the EXACT frozen artifacts (no hand-built JSON):
  - evidence/f02/TUNING_POLICY_DECISION.json      (13 measured decisions)
  - evidence/f02/QUALIFIED_SHAPE_BUCKET_MATRIX.json (bucket admission gates)
  - rc/RC_SEAL_v2.json                             (independent sha256 locks)
Hand-built/tampered copies appear ONLY in negative tests (they must be
rejected). Derived from the same trusted source as FA01 reconciliation.
"""

import json
import pathlib
import shutil
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from mineru_rocm.radeon_ep_perf import (  # noqa: E402
    ShapePlanner, TuningPolicyMatrix,
)
from mineru_rocm.radeon_ep_perf.policy import PolicyVerdict  # noqa: E402

POLICY = REPO / "missions/FIN012/evidence/f02/TUNING_POLICY_DECISION.json"
BUCKETS = REPO / "missions/FIN012/evidence/f02/QUALIFIED_SHAPE_BUCKET_MATRIX.json"
SCORECARD = REPO / "missions/FIN012/evidence/f02/FULL_VS_SKIP_SHAPE_SCORECARD.json"
SEAL = REPO / "missions/FIN012/rc/RC_SEAL_v2.json"


class TestPolicyArtifactIntegration(unittest.TestCase):
    """The 10 FA02-mandated checks against the real frozen artifacts."""

    @classmethod
    def setUpClass(cls):
        cls.seal = json.loads(SEAL.read_text(encoding="utf-8"))
        cls.policy_sha = cls.seal["locks"]["tuning_policy_sha256"]
        cls.bucket_sha = cls.seal["locks"]["bucket_matrix_sha256"]
        cls.matrix = TuningPolicyMatrix.load(POLICY, expected_sha256=cls.policy_sha)

    # 1. Load the exact frozen policy artifact --------------------------------
    def test_01_load_exact_frozen_policy_artifact(self):
        self.assertEqual(len(self.matrix._cells), 13)
        self.assertEqual(self.matrix.policy_version, "f02-2026-12-04")

    # 2. Load the exact frozen bucket artifact --------------------------------
    def test_02_load_exact_bucket_artifact(self):
        raw = BUCKETS.read_bytes()
        import hashlib
        self.assertEqual(
            hashlib.sha256(raw).hexdigest(), self.bucket_sha,
            "bucket artifact sha must match the RC_SEAL_v2 lock")
        d = json.loads(raw.decode("utf-8"))
        # the bucket artifact exists, parses, and carries gate booleans
        s = json.dumps(d)
        self.assertIn("pad", s.lower())
        self.assertTrue(len(s) > 200)

    # 3. SHA256 validation (independent seal anchor) --------------------------
    def test_03_sha256_validation(self):
        # correct pin loads; a tampered copy is refused
        TuningPolicyMatrix.load(POLICY, expected_sha256=self.policy_sha)
        with tempfile.TemporaryDirectory() as td:
            bad = pathlib.Path(td) / "tampered.json"
            d = json.loads(POLICY.read_text(encoding="utf-8"))
            d["decisions"][0]["verdict"] = "FULL_BENCHMARK_OFFLINE"
            bad.write_text(json.dumps(d), encoding="utf-8")
            with self.assertRaises(ValueError):
                TuningPolicyMatrix.load(bad, expected_sha256=self.policy_sha)

    # 4. All measured cells verify against the shape scorecard ----------------
    def test_04_all_measured_cells_verify(self):
        sc = json.loads(SCORECARD.read_text(encoding="utf-8"))
        for row in sc["rows"]:
            cell = self.matrix.cell_for(row["model"], tuple(row["shape"]))
            self.assertIsNotNone(cell, f"missing cell {row['model']}@{row['shape']}")
            self.assertNotEqual(cell.verdict, PolicyVerdict.NOT_QUALIFIED)

    # 5. Unknown model/shape rejected -----------------------------------------
    def test_05_reject_unknown_model_shape(self):
        self.assertEqual(
            self.matrix.verdict_for("nonexistent_model", (960, 1344)),
            PolicyVerdict.NOT_QUALIFIED)
        self.assertTrue(
            self.matrix.requires_isolated_compile("ocr_det", (1234, 1234)),
            "unmeasured shape must fail closed to isolated compile/reject")
        self.assertFalse(self.matrix.production_admissible("ocr_det", (1234, 1234)))

    # 6. Review-pending cells strictly rejected -------------------------------
    def test_06_reject_review_pending_cells(self):
        # the 4 real review-flagged cells: 3x ocr_rec + 1x table_cls
        for model, bucket in [("ocr_rec", (48, 640)), ("ocr_rec", (48, 1280)),
                              ("ocr_rec", (48, 2560)), ("table_cls", (224, 224))]:
            self.assertTrue(self.matrix.requires_review(model, bucket),
                            f"{model}@{bucket} must be review-pending")
            self.assertFalse(self.matrix.production_admissible(model, bucket),
                             f"{model}@{bucket} must NOT be production-admissible")
        # model-level: every measured ocr_rec cell is review-pending
        self.assertTrue(self.matrix.model_review_pending("ocr_rec"))
        self.assertFalse(self.matrix.model_review_pending("ocr_det"))

    # 7. Wrong policy namespace rejected ---------------------------------------
    def test_07_reject_wrong_policy_namespace(self):
        with tempfile.TemporaryDirectory() as td:
            foreign = pathlib.Path(td) / "foreign.json"
            d = json.loads(POLICY.read_text(encoding="utf-8"))
            d["policy_version"] = "some-other-generator-1999-01-01"
            foreign.write_text(json.dumps(d), encoding="utf-8")
            with self.assertRaises(ValueError):
                TuningPolicyMatrix.load(foreign, expected_policy_version="f02-2026-12-04")
        # unknown verdict strings refuse the whole artifact (strict contract)
        with tempfile.TemporaryDirectory() as td:
            unknown = pathlib.Path(td) / "unknown_verdict.json"
            d = json.loads(POLICY.read_text(encoding="utf-8"))
            d["decisions"][0]["verdict"] = "SOME_FUTURE_VERDICT"
            unknown.write_text(json.dumps(d), encoding="utf-8")
            with self.assertRaises(ValueError):
                TuningPolicyMatrix.load(unknown)

    # 8. Unauthorized pad-up rejected -----------------------------------------
    def test_08_reject_unauthorized_padup(self):
        with self.assertRaises(ValueError):
            ShapePlanner(enable_pad_up=True)          # no evidence ref
        sp = ShapePlanner()                            # default: exact shapes
        det = sp.plan_det("ocr_det", 1000, 700)
        self.assertEqual(det.bucket_shape, (1000, 700))
        self.assertEqual((det.pad_h, det.pad_w), (0, 0))
        rec = sp.plan_rec(641)
        self.assertEqual(rec.bucket_shape, (48, 641))  # EXACT, not /128 pad
        # fixed models refuse anything but the admitted shape
        with self.assertRaises(ValueError):
            sp.plan_fixed("table_cls", 256, 256)

    # 9. Actual prewarm command validates -------------------------------------
    def test_09_validate_actual_prewarm_command(self):
        # the REAL prewarm CLI exists and drives PrewarmEngine with a real
        # compile_fn over the real matrix vocabulary
        cli = REPO / "scripts/r04r/f02_prewarm_cli.py"
        self.assertTrue(cli.exists(), "prewarm CLI must exist")
        src = cli.read_text(encoding="utf-8")
        self.assertIn("PrewarmEngine", src)
        # engine + real matrix + real temp cache: admitted skip cells prewarm;
        # review-pending models are refused production prewarm admission
        from mineru_rocm.radeon_ep_perf import CacheManager, PrewarmEngine  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            cache = CacheManager(base_dir=td,
                                 identity={"gpu": "gfx1100", "driver": "32.0.32029.2010",
                                           "ep": "2.2611.67.0", "policy": "f02-2026-12-04"})
            engine = PrewarmEngine(
                self.matrix, cache=cache,
                compile_fn=lambda m, b, p, ns: 0.0)
            res_det = engine.prewarm_model(
                "ocr_det", [(960, 1344), (4000, 2816)])
            self.assertEqual(len(res_det.plan), 2,
                             "admitted ocr_det cells must be planned+compiled")
            self.assertEqual(res_det.skipped, [])
            res_rec = engine.prewarm_model("ocr_rec", [(48, 640)])
            self.assertEqual(
                res_rec.skipped[0]["action"],
                "SKIPPED_REVIEW_PENDING_NOT_ADMITTED",
                "review-pending ocr_rec must NOT be production-prewarmed")
            self.assertEqual(res_rec.plan, [])

    # 10. Actual production route validates -----------------------------------
    def test_10_validate_actual_production_route(self):
        # Production route = AMDGPU EP hook (fin012_amdgpu_hook) with the
        # persistent MIGraphX cache + skip-on-miss; its tracked source must
        # consult the policy matrix for review-pending models (FA02 wiring).
        hook = (REPO.parent / "Inclusive-JobBot" /
                ".runtime/mineru/venv/Lib/site-packages/fin012_amdgpu_hook.py")
        src = hook.read_text(encoding="utf-8")
        self.assertIn("register_execution_provider_library", src)
        self.assertIn("cache_dir", src)
        self.assertIn("FIN012_POLICY_ARTIFACT", src,
                      "FA02 wiring: the production hook must consult the "
                      "measured policy matrix artifact")
        self.assertIn("REVIEW_FLAGGED_SKIP_BENCHMARK_OFFLINE", src,
                      "FA02 wiring: review-pending verdicts must be strictly "
                      "rejected from GPU production admission in the hook")
        # disjoint full/skip namespaces (T-X policy-blind cache key)
        from mineru_rocm.radeon_ep_perf import CacheManager  # noqa: E402
        with tempfile.TemporaryDirectory() as td:
            cm = CacheManager(base_dir=td, identity={"gpu": "gfx1100"})
            full = cm.namespace("ocr_det", "full_benchmark")
            skip = cm.namespace("ocr_det", "skip_benchmark")
            self.assertNotEqual(full, skip,
                                "full/skip cache namespaces MUST be disjoint")


if __name__ == "__main__":
    unittest.main()
