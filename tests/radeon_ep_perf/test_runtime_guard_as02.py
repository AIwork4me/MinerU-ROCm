# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""AS02 unit tests: RuntimeAdmissionGuard + GuardedSession semantics.

Runs against a COPY of the frozen production policy artifact (never the live
pin), plus synthetic tampered/negative variants. Red lines:

  R1 name-only admission impossible (no bucket -> refuse)
  R2 unknown shape -> CPU isolated + UNKNOWN_SHAPE recorded, never auto-approve
  R3 review-pending -> CPU strict
  R4 full vs skip disjoint cache namespaces
  R5 pinned artifact tamper -> fail closed
  R6 unknown verdict string -> whole artifact refused
  R7 per-inference dispatch uses the verdict's own namespace (no cross-load)
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile
import unittest

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from mineru_rocm.radeon_ep_perf.runtime_guard import (  # noqa: E402
    PolicyPinError, RuntimeAdmissionGuard, ROUTE_CPU, ROUTE_EP)
from mineru_rocm.radeon_ep_perf.guarded_session import (  # noqa: E402
    GuardedSession, bucket_and_precision)
from mineru_rocm.radeon_ep_perf.policy import TuningPolicyMatrix  # noqa: E402

LIVE_POLICY = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home\policy"
    r"\TUNING_POLICY_DECISION.json")


def make_policy(tmp: pathlib.Path, mutate=None) -> pathlib.Path:
    d = json.loads(LIVE_POLICY.read_text(encoding="utf-8"))
    if mutate:
        mutate(d)
    p = tmp / "TUNING_POLICY_DECISION.json"
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    import hashlib
    pin = tmp / "TUNING_POLICY_DECISION.sha256"
    pin.write_text(hashlib.sha256(p.read_bytes()).hexdigest(), encoding="utf-8")
    return p


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="as02_guard_"))
        if not LIVE_POLICY.exists():
            self.skipTest("live policy artifact not present")
        self.cache = self.tmp / "migx_cache"
        self.ledger = self.tmp / "runtime_admissions.jsonl"
        self.policy = make_policy(self.tmp)
        self.guard = RuntimeAdmissionGuard.load(
            self.policy, self.cache, ledger_path=self.ledger)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_r1_name_only_impossible(self):
        """admit() without a concrete bucket cannot even be expressed; the
        guard has no name-level admission entry point at all."""
        self.assertFalse(hasattr(self.guard, "admit_model"),
                        "no name-only admission API may exist")
        with self.assertRaises(TypeError):
            self.guard.admit("ocr_det", model_sha256_16="ab")  # type: ignore

    def test_r2_unknown_shape_cpu_isolated(self):
        adm = self.guard.admit("ocr_det", (1472, 1984), "fp32", "ab" * 8)
        self.assertEqual(adm.route, ROUTE_CPU)
        self.assertEqual(adm.verdict, "UNKNOWN_SHAPE")
        self.assertIsNone(adm.cache_namespace)
        # recorded in ledger
        lines = self.ledger.read_text(encoding="utf-8").splitlines()
        self.assertTrue(any("UNKNOWN_SHAPE" in l and "1472" in l
                            for l in lines))

    def test_r3_review_pending_strict_cpu(self):
        adm = self.guard.admit("ocr_rec", (48, 640), "fp32", "cd" * 8)
        self.assertEqual(adm.route, ROUTE_CPU)
        self.assertIn("REVIEW_FLAGGED", adm.verdict)
        adm2 = self.guard.admit("table_cls", (224, 224), "fp32", "ef" * 8)
        self.assertEqual(adm2.route, ROUTE_CPU)

    def test_r4_full_skip_namespaces_disjoint(self):
        full = self.guard.admit("seal_det", (4000, 2816), "fp32", "01" * 8)
        skip = self.guard.admit("ocr_det", (960, 1344), "fp32", "02" * 8)
        self.assertEqual(full.route, ROUTE_EP)
        self.assertEqual(skip.route, ROUTE_EP)
        self.assertNotEqual(full.cache_namespace, skip.cache_namespace)
        self.assertIn("FULL_BENCHMARK_OFFLINE", full.cache_namespace)
        self.assertIn("SKIP_BENCHMARK_OFFLINE", skip.cache_namespace)

    def test_r5_pin_tamper_fails_closed(self):
        p = make_policy(self.tmp)
        # tamper the artifact AFTER the pin was written
        d = json.loads(p.read_text(encoding="utf-8"))
        d["decisions"][0]["verdict"] = "FULL_BENCHMARK_OFFLINE"
        p.write_text(json.dumps(d), encoding="utf-8")
        with self.assertRaises(PolicyPinError):
            RuntimeAdmissionGuard.load(p, self.cache)

    def test_r6_unknown_verdict_refuses_artifact(self):
        def mutate(d):
            d["decisions"][0]["verdict"] = "MAGIC_FAST_YES"
        p = make_policy(self.tmp, mutate)
        # pin matches the tampered content, so pin passes but the strict
        # verdict contract must refuse the artifact
        with self.assertRaises(ValueError):
            TuningPolicyMatrix.load(p)

    def test_r7_dispatch_uses_own_namespace(self):
        """A guarded session must create the EP session with the verdict's
        OWN cache namespace and never the other verdict's directory."""
        made = {}

        def cpu_factory():
            made.setdefault("cpu", 0)
            made["cpu"] += 1
            return FakeSession("cpu")

        def ep_factory(ns):
            made.setdefault("ns", []).append(ns)
            return FakeSession("ep")

        gs = GuardedSession(self.guard, "seal_det", "01" * 8,
                            cpu_factory, ep_factory)
        out = gs.run(None, {"x": np.zeros((1, 3, 4000, 2816), np.float32)})
        self.assertEqual(out, "ep")
        self.assertEqual(len(made["ns"]), 1)
        self.assertIn("FULL_BENCHMARK_OFFLINE", made["ns"][0])
        # same shape again -> no new session
        gs.run(None, {"x": np.zeros((1, 3, 4000, 2816), np.float32)})
        self.assertEqual(len(made["ns"]), 1)
        # unknown shape -> cpu, no third EP session
        out = gs.run(None, {"x": np.zeros((1, 3, 1472, 1984), np.float32)})
        self.assertEqual(out, "cpu")
        self.assertEqual(len(made["ns"]), 1)

    def test_bucket_derivation(self):
        feed = {"img": np.zeros((1, 3, 48, 1280), np.float32)}
        self.assertEqual(bucket_and_precision(feed), ((48, 1280), "fp32"))
        feed2 = {"a": np.zeros((3, 224, 224), np.float32)}
        self.assertEqual(bucket_and_precision(feed2), ((224, 224), "fp32"))
        feed3 = {"v": np.zeros((7,), np.float32)}
        self.assertIsNone(bucket_and_precision(feed3))


class FakeSession:
    def __init__(self, tag):
        self.tag = tag

    def run(self, *a, **k):
        return self.tag


if __name__ == "__main__":
    unittest.main(verbosity=2)
