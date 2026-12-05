# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""Unit tests for radeon_ep_perf (FIN01.2 v1.8 F04.3). No GPU required."""

import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from mineru_rocm.radeon_ep_perf import (  # noqa: E402
    BucketKind, CacheManager, CompileScheduler, CompileTicket,
    PerformanceObserver, PrewarmEngine, ShapePlanner, TicketState,
    TuningPolicyMatrix,
)


class TestShapePlanner(unittest.TestCase):
    def setUp(self):
        self.sp = ShapePlanner(admitted_fixed={"table_cls": (224, 224),
                                               "table_unet": (224, 224)})

    def test_det_default_is_exact_after_failed_gates(self):
        # F02.3 (2026-12-05): pad-up FAILED all parity gates -> exact routing
        p = self.sp.plan_det("ocr_det", 960, 1344)
        self.assertEqual(p.bucket_shape, (960, 1344))
        self.assertEqual((p.pad_h, p.pad_w), (0, 0))

    def test_det_padup_requires_explicit_evidence(self):
        with self.assertRaises(ValueError):
            ShapePlanner(enable_pad_up=True)          # no evidence ref -> refuse
        sp = ShapePlanner(enable_pad_up=True,
                          pad_up_evidence_ref="hypothetical future qualification")
        p = sp.plan_det("ocr_det", 960, 1344)
        self.assertEqual(p.bucket_shape, (1024, 1408))
        self.assertEqual((p.pad_h, p.pad_w), (64, 64))

    def test_det_cap_clamp(self):
        # 4000px sides clamp at the cap (no /128 alignment possible beyond it)
        p = self.sp.plan_det("ocr_det", 4000, 2816)
        self.assertEqual(p.bucket_shape, (4000, 2816))
        self.assertEqual((p.pad_h, p.pad_w), (0, 0))

    def test_det_refuses_over_cap_input(self):
        with self.assertRaises(ValueError):
            self.sp.plan_det("ocr_det", 4001, 2816)  # input exceeds pipeline contract

    def test_rec_width_exact_by_default(self):
        # FA02/F02.3: rec width pad-up corrupts CTC decode on this EP build;
        # default route is EXACT width (pad-up needs explicit evidence).
        p = self.sp.plan_rec(641)
        self.assertEqual(p.bucket_shape, (48, 641))
        self.assertEqual((p.pad_h, p.pad_w), (0, 0))

    def test_rec_width_padup_requires_evidence(self):
        sp = ShapePlanner(enable_pad_up=True,
                          pad_up_evidence_ref="hypothetical future qualification")
        p = sp.plan_rec(641)
        self.assertEqual(p.bucket_shape, (48, 768))

    def test_rec_refuses_over_max(self):
        with self.assertRaises(ValueError):
            self.sp.plan_rec(2600)

    def test_fixed_identity_and_refusal(self):
        self.assertEqual(self.sp.plan_fixed("table_cls", 224, 224).bucket_shape, (224, 224))
        with self.assertRaises(ValueError):
            self.sp.plan_fixed("table_cls", 256, 256)
        with self.assertRaises(ValueError):
            self.sp.plan_fixed("unknown_model", 224, 224)


class TestPolicyMatrix(unittest.TestCase):
    def test_load_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            art = pathlib.Path(td) / "TUNING_POLICY_DECISION.json"
            art.write_text(json.dumps({
                "policy_version": "test-1",
                "decisions": [
                    {"model": "ocr_det", "bucket": [4000, 2816],
                     "verdict": "SKIP_BENCHMARK_OFFLINE", "evidence_ref": "F02"},
                    {"model": "ocr_det", "bucket": [960, 1344],
                     "verdict": "FULL_BENCHMARK_OFFLINE", "evidence_ref": "F02"},
                ]}), encoding="utf-8")
            m = TuningPolicyMatrix.load(art)
            self.assertEqual(m.verdict_for("ocr_det", (4000, 2816)).value, "SKIP_BENCHMARK_OFFLINE")
            self.assertEqual(m.verdict_for("ocr_det", (960, 1344)).value, "FULL_BENCHMARK_OFFLINE")
            # missing cell fails closed
            self.assertTrue(m.requires_isolated_compile("ocr_det", (1920, 1088)))
            self.assertEqual(m.verdict_for("seal_det", (960, 1344)).value, "NOT_QUALIFIED")


class TestCacheManager(unittest.TestCase):
    def _cache(self, td):
        ns = pathlib.Path(td) / "ns"
        ns.mkdir()
        f = ns / "a.mxr"
        f.write_bytes(b"x" * 128)
        return ns, f

    def test_manifest_roundtrip_integrity(self):
        with tempfile.TemporaryDirectory() as td:
            ns, f = self._cache(td)
            cm = CacheManager(td, identity={"gpu": "gfx1100"})
            man = cm.write_manifest(ns, pathlib.Path(td) / "man.json")
            self.assertEqual(len(man["entries"]), 1)
            rep = cm.verify_integrity(ns, pathlib.Path(td) / "man.json")
            self.assertTrue(rep.integrity_pass)
            self.assertEqual(rep.intact, 1)
            # corruption -> mismatch, and verify never repairs
            f.write_bytes(b"y" * 128)
            rep2 = cm.verify_integrity(ns, pathlib.Path(td) / "man.json")
            self.assertFalse(rep2.integrity_pass)
            self.assertIn(f.name, rep2.mismatched)

    def test_namespace_policy_isolation(self):
        with tempfile.TemporaryDirectory() as td:
            cm = CacheManager(td, identity={})
            a = cm.namespace("ocr_det", "full_benchmark")
            b = cm.namespace("ocr_det", "skip_benchmark")
            self.assertNotEqual(a, b)
            self.assertTrue(a.exists() and b.exists())

    def test_verify_reuse_isolated_never_touches_original(self):
        with tempfile.TemporaryDirectory() as td:
            ns, f = self._cache(td)
            before_bytes = f.stat().st_size
            cm = CacheManager(td, identity={})

            def runner(cache_dir):
                (pathlib.Path(cache_dir) / "b.mxr").write_bytes(b"z" * 64)
                return {"ok": True}

            out = cm.verify_reuse_isolated(ns, runner, pathlib.Path(td) / "work")
            self.assertFalse(out["CACHE_REUSE_PASS"])       # runner "compiled"
            self.assertTrue(out["original_untouched"])
            self.assertEqual(f.stat().st_size, before_bytes)
            self.assertTrue((ns / "b.mxr").exists() is False)

    def test_budget_eviction_lru(self):
        with tempfile.TemporaryDirectory() as td:
            ns = pathlib.Path(td) / "ns"
            ns.mkdir()
            import os, time
            files = []
            for i in range(3):
                p = ns / f"f{i}.mxr"
                p.write_bytes(b"x" * (100 - i * 30))
                stamp = time.time() - (10 - i)   # f0 newest
                os.utime(p, (stamp, stamp))
                files.append(p)
            cm = CacheManager(td, identity={})
            out = cm.enforce_budget(ns, disk_budget_bytes=100, per_model_quota_bytes=1000)
            # f0 has the oldest stamp (time-10); LRU evicts it first, then f1
            self.assertEqual(out["evicted"], ["f0.mxr", "f1.mxr"])
            self.assertEqual(out["kept_bytes"], 40)


class TestScheduler(unittest.TestCase):
    def test_full_state_path(self):
        s = CompileScheduler(max_queue=4)
        t = CompileTicket("T1", "ocr_det", (960, 1344), "skip_benchmark")
        self.assertTrue(s.submit(t))
        self.assertEqual(t.state, TicketState.QUEUED)
        done = s.run_next(lambda tk, cd, hb, stop: {"cost": 1.0},
                          validate_fn=lambda r: (True, "ok"))
        self.assertEqual(done.state, TicketState.COMPLETE)

    def test_backpressure(self):
        s = CompileScheduler(max_queue=1)
        s.submit(CompileTicket("T1", "m", (1, 1), "p"))
        self.assertFalse(s.submit(CompileTicket("T2", "m", (1, 1), "p")))

    def test_cancel_queued(self):
        s = CompileScheduler()
        t = CompileTicket("T1", "m", (1, 1), "p")
        s.submit(t)
        self.assertTrue(s.cancel("T1"))
        self.assertEqual(t.state, TicketState.CANCELLED)

    def test_timeout_and_validation_failure(self):
        s = CompileScheduler(compile_timeout_s=1)
        t = CompileTicket("T1", "m", (1, 1), "p")
        s.submit(t)

        def boom(tk, cd, hb, stop):
            raise TimeoutError()

        s.run_next(boom)
        self.assertEqual(t.state, TicketState.TIMEOUT)

        t2 = CompileTicket("T2", "m", (1, 1), "p")
        s.submit(t2)
        s.run_next(lambda tk, cd, hb, stop: {"x": 1},
                   validate_fn=lambda r: (False, "parity break"))
        self.assertEqual(t2.state, TicketState.FAILED)

    def test_recover_marks_incomplete(self):
        s = CompileScheduler()
        t = CompileTicket("T1", "m", (1, 1), "p")
        s.submit(t)
        t.state = TicketState.COMPILING
        t.heartbeats.append({"utc": "2026-12-04T00:00:00Z", "msg": "x"})
        rec = s.recover("2026-12-04T01:00:00Z")
        self.assertIn("T1", rec)
        self.assertEqual(t.state, TicketState.INCOMPLETE)


class TestObserver(unittest.TestCase):
    def test_compile_detection_requires_new_files(self):
        with tempfile.TemporaryDirectory() as td:
            ns = pathlib.Path(td) / "ns"
            ns.mkdir()
            ob = PerformanceObserver({"ocr_det": ns}, warm_gate_s=1.5)
            self.assertIsNone(ob.observe("ocr_det"))          # baseline
            self.assertIsNone(ob.observe("ocr_det"))          # no change -> no event
            (ns / "new.mxr").write_bytes(b"x" * 16)
            ev = ob.observe("ocr_det")
            self.assertIsNotNone(ev)
            self.assertEqual(ev.new_files, ["new.mxr"])

    def test_gate_never_passes_on_time_alone(self):
        with tempfile.TemporaryDirectory() as td:
            ns = pathlib.Path(td) / "ns"
            ns.mkdir()
            ob = PerformanceObserver({"ocr_det": ns})
            ob.observe("ocr_det")
            ob.record("ocr_det", (960, 1344), "first_inference", 0.8)
            (ns / "late.mxr").write_bytes(b"x" * 16)
            ob.observe("ocr_det")                              # compile happened
            g = ob.gate_first_inference("ocr_det", (960, 1344), "ocr_det")
            self.assertFalse(g["CACHE_LATENCY_PASS"])          # despite 0.8s latency
            self.assertTrue(g["latency_ok"])
            self.assertFalse(g["no_compile_evidence"])


class TestPrewarmEngine(unittest.TestCase):
    def test_policy_directed_and_skip_recorded(self):
        with tempfile.TemporaryDirectory() as td:
            art = pathlib.Path(td) / "pol.json"
            art.write_text(json.dumps({"policy_version": "t",
                                       "decisions": [
                                           {"model": "ocr_det", "bucket": [960, 1344],
                                            "verdict": "FULL_BENCHMARK_OFFLINE"},
                                       ]}), encoding="utf-8")
            m = TuningPolicyMatrix.load(art)
            cm = CacheManager(td, identity={})
            calls = []

            def compile_fn(model, bucket, policy, ns):
                calls.append((model, bucket, policy))
                return 1.0

            pe = PrewarmEngine(m, cm, compile_fn)
            res = pe.prewarm_model("ocr_det", [(960, 1344), (1920, 1088)])
            self.assertEqual(calls, [("ocr_det", (960, 1344), "full_benchmark")])
            self.assertEqual(len(res.skipped), 1)               # unadmitted bucket skipped
            self.assertEqual(res.skipped[0]["action"], "SKIPPED_NO_QUALIFIED_VERDICT")


if __name__ == "__main__":
    unittest.main()
