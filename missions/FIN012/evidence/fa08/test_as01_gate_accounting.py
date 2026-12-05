"""AS01 red->green tests for fa08_stability_gate accounting semantics.

Each RED case wires the gate against a FakeDoclib that exhibits exactly one
historical defect pattern; the gate MUST fail (or count the defect) in every
RED case, and MUST pass the GREEN well-behaved case. Run:

  python -m unittest discover -s missions/FIN012/evidence/fa08 -p "test_as01*"
  (or: python missions/FIN012/evidence/fa08/test_as01_gate_accounting.py)
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "lib"))

import fa08_stability_gate as gate  # noqa: E402

FAKE_BODY = ("# INVOICE\n\n| item | amount |\n|---|---|\n| cpu | ¥5,875,665.93 |\n"
             "\n" + "payment terms net 30. " * 60)


class FakeDoclib:
    """Configurable in-process doclib stub speaking the real route shapes."""

    def __init__(self, mode: str):
        self.mode = mode  # pending_forever | empty | wrong_identity | zombie | good
        self.next_id = 100
        self.parses: dict[int, dict] = {}
        self.port = None
        self.srv = None

    # -- behavior ---------------------------------------------------------
    def _evolve(self, rec):
        m = self.mode
        if m == "pending_forever":
            return  # enqueue-as-completion trap: never leaves pending
        if m == "zombie":
            # cancel/abort not executed trap: reaches parsing, then stuck
            if rec.get("status") == "pending":
                rec["status"] = "parsing"
                rec["updated_at"] = int(time.time() * 1000)
            return
        if rec.get("status") == "pending":
            rec["status"] = "parsing"
            rec["updated_at"] = int(time.time() * 1000)
            rec["_parsing_since"] = time.monotonic()
        elif rec.get("status") == "parsing":
            # hold parsing for a realistic execution window so an aborting
            # client can genuinely observe the in-flight state
            if time.monotonic() - rec.get("_parsing_since", 0) >= 0.4:
                rec["status"] = "done"
                rec["done_at"] = int(time.time() * 1000)

    def submit(self, body):
        rec = {"id": self.next_id, "status": "pending",
               "created_at": int(time.time() * 1000),
               "updated_at": int(time.time() * 1000),
               "tier": body.get("tier", "flash"), "via": "local",
               "page_range": "1-2", "error_code": None, "error_msg": None}
        # wrong_identity trap: serve a DIFFERENT document's sha
        rec["sha256"] = ("deadbeef" * 8 if self.mode == "wrong_identity"
                         else body["_want_sha"])
        rec["short_id"] = "fa01" if self.mode != "wrong_identity" else "ff99"
        self.next_id += 1
        self.parses[rec["id"]] = rec
        force = body.get("force", False)
        if not force and self.mode == "good":
            # non-forced submit against already-parsed doc -> cache hit
            return {"status": "done", "cache_hit": True, "tier": rec["tier"],
                    "sha256": rec["sha256"], "short_id": rec["short_id"],
                    "created_parse_ids": [], "wait_parse_ids": [],
                    "reused_parse_ids": [rec["id"]], "page_range": "1-2"}
        self._evolve(rec)
        return {"status": "pending", "cache_hit": False, "tier": rec["tier"],
                "sha256": rec["sha256"], "short_id": rec["short_id"],
                "created_parse_ids": [rec["id"]], "wait_parse_ids": [],
                "reused_parse_ids": [], "page_range": "1-2"}

    def content(self, short_id, tier):
        if self.mode == "empty":
            body = ""
        else:
            body = FAKE_BODY
        want = "deadbeef" * 8 if self.mode == "wrong_identity" else None
        return {"sha256": want or self._last_sha, "short_id": short_id,
                "tier": tier, "format": "markdown", "content": body}

    _last_sha = None

    # -- http plumbing -----------------------------------------------------
    def start(self):
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, obj, code=200):
                b = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                if self.path.startswith("/api/v1/parses/"):
                    pid = int(self.path.rsplit("/", 1)[1])
                    rec = outer.parses.get(pid)
                    if rec is None:
                        self._send({"error": "not_found"}, 404)
                        return
                    outer._evolve(rec)
                    self._send(rec)
                elif self.path.startswith("/api/v1/docs/") and "/content" in self.path:
                    sid = self.path.split("/api/v1/docs/")[1].split("/")[0]
                    tier = "flash"
                    if "tier=" in self.path:
                        tier = self.path.split("tier=")[1].split("&")[0]
                    self._send(outer.content(sid, tier))
                elif self.path == "/api/v1/server/status":
                    self._send({"pid": 424242, "uptime_seconds": 100})
                else:
                    self._send({"error": "unroute"}, 404)

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n) or b"{}")
                # the gate cannot send the local sha; the fake learns it from
                # the roster map published by the test via _want_sha key
                body["_want_sha"] = outer.roster_sha.get(
                    pathlib.Path(body.get("path", "")).name)
                outer._last_sha = body["_want_sha"] or ("ab" * 32)
                if self.path == "/api/v1/parses":
                    self._send(outer.submit(body))
                else:
                    self._send({"error": "unroute"}, 404)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def stop(self):
        if self.srv:
            self.srv.shutdown()
            self.srv.server_close()

    roster_sha: dict = {}


def make_roster(tmp: pathlib.Path, n=3):
    tmp.mkdir(parents=True, exist_ok=True)
    shas = {}
    for i in range(n):
        f = tmp / f"w04_invoice_{i:02d}.pdf"
        f.write_bytes(b"%PDF-1.4 fake invoice " + str(i).encode() * 40)
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        shas[f.name] = h
    return shas


class GateHarness(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="as01_test_"))
        self.roster = self.tmp / "roster"
        self.shas = make_roster(self.roster)
        self.out = self.tmp / "runs"
        # never kill real processes in tests
        self._pid_calls = []

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def args(self, run_id, base, **kw):
        argv = ["--run-id", run_id, "--duration-s", "4",
                "--roster", str(self.roster), "--out-root", str(self.out),
                "--base", base, "--no-gpu-sampling", "--force-every", "1",
                "--await-timeout-s", "3", "--poll-s", "0.05",
                "--abandon-zombie-s", "2", "--sample-s", "1"]
        for k, v in kw.items():
            argv += [f"--{k.replace('_', '-')}", str(v)]
        return gate.build_parser().parse_args(argv)

    def run_gate(self, fake: FakeDoclib, run_id, **kw):
        """Run the gate with process-control seams NEUTRALIZED by default
        (recovery scenarios disabled beyond the duration) - tests that
        exercise recovery override the seams explicitly."""
        fake.roster_sha = self.shas
        fake.start()
        kw.setdefault("recovery_a_frac", 5.0)
        kw.setdefault("recovery_b_frac", 5.0)
        saved_pid, saved_kill = gate._port_owner_pid, gate._taskkill
        gate._port_owner_pid = lambda port: None
        gate._taskkill = lambda pid: None
        try:
            g = gate.StabilityGate(self.args(run_id, f"http://127.0.0.1:{fake.port}", **kw))
            code = g.run()
            result = json.loads((self.out / run_id / "RESULT.json").read_text(encoding="utf-8"))
            return code, result
        finally:
            gate._port_owner_pid = saved_pid
            gate._taskkill = saved_kill
            fake.stop()

    # ── RED cases: each defect must be CAUGHT (verdict FAIL) ────────────
    def test_red_enqueue_as_completion(self):
        """HTTP-200/enqueue must never count as completion."""
        code, res = self.run_gate(FakeDoclib("pending_forever"), "red1")
        self.assertEqual(res["counters"]["fresh_parses_completed"], 0)
        self.assertGreater(res["counters"]["timeout_awaits"], 0)
        self.assertEqual(res["verdict"], "STABILITY_GATE_FAIL")

    def test_red_empty_artifacts(self):
        """done + empty content must fail content validation."""
        code, res = self.run_gate(FakeDoclib("empty"), "red2")
        self.assertGreater(res["counters"]["content_validation_failures"], 0)
        self.assertEqual(res["verdict"], "STABILITY_GATE_FAIL")

    def test_red_wrong_artifacts(self):
        """content served for a different document must fail identity."""
        code, res = self.run_gate(FakeDoclib("wrong_identity"), "red3")
        self.assertGreater(res["counters"]["identity_validation_failures"], 0)
        self.assertEqual(res["verdict"], "STABILITY_GATE_FAIL")

    def test_red_zombie_after_abort(self):
        """abort not executed / parse stuck parsing forever -> recovery B
        must fail via no_zombie (client-abort scenario)."""
        fake = FakeDoclib("zombie")
        # drive recovery B early; zombie parses block each await for
        # await_timeout_s, so give the loop room to reach the threshold
        code, res = self.run_gate(fake, "red4", duration_s=8,
                                  recovery_b_frac=0.15, await_timeout_s=2)
        self.assertEqual(res["recovery"]["B_consumer_abort"]["verdict"], "FAIL")
        self.assertEqual(res["verdict"], "STABILITY_GATE_FAIL")

    def test_red_recovery_incomplete(self):
        """parse-server kill with NO respawn -> recovery A must fail."""
        fake = FakeDoclib("good")
        fake.roster_sha = self.shas
        fake.start()
        try:
            g = gate.StabilityGate(self.args(
                "red5", f"http://127.0.0.1:{fake.port}",
                duration_s=3, recovery_a_frac=0.2, recovery_b_frac=5.0,
                respawn_wait_s=1))
            # seam: pid exists, kill is a no-op, pid NEVER changes
            gate._port_owner_pid = lambda port: 55555
            gate._taskkill = lambda pid: None
            try:
                code = g.run()
            finally:
                gate._port_owner_pid = gate.port_owner_pid
                gate._taskkill = gate._taskkill
            res = json.loads((self.out / "red5" / "RESULT.json").read_text(encoding="utf-8"))
            self.assertEqual(res["recovery"]["A_parse_server_kill"]["verdict"], "FAIL")
            self.assertEqual(res["verdict"], "STABILITY_GATE_FAIL")
        finally:
            fake.stop()

    def test_green_well_behaved(self):
        """terminal states + valid identity/content + recovery A respawn
        + abort-no-zombie -> PASS."""
        fake = FakeDoclib("good")
        fake.roster_sha = self.shas
        fake.start()
        try:
            g = gate.StabilityGate(self.args(
                "green1", f"http://127.0.0.1:{fake.port}",
                duration_s=3, recovery_a_frac=0.15, recovery_b_frac=0.45))
            seq = {"n": 0}

            def fake_pid(port):
                seq["n"] += 1
                return 111 if seq["n"] <= 1 else 222  # respawn after kill
            gate._port_owner_pid = fake_pid
            gate._taskkill = lambda pid: None
            try:
                code = g.run()
            finally:
                gate._port_owner_pid = gate.port_owner_pid
                gate._taskkill = gate._taskkill
            res = json.loads((self.out / "green1" / "RESULT.json").read_text(encoding="utf-8"))
            self.assertEqual(res["recovery"]["A_parse_server_kill"]["verdict"], "PASS")
            self.assertEqual(res["recovery"]["B_consumer_abort"]["verdict"], "PASS")
            self.assertGreater(res["counters"]["fresh_parses_completed"], 0)
            self.assertEqual(res["counters"]["content_validation_failures"], 0)
            self.assertEqual(res["verdict"], "STABILITY_GATE_PASS")
            self.assertEqual(code, 0)
        finally:
            fake.stop()

    def test_runid_never_overwrites(self):
        fake = FakeDoclib("good")
        fake.roster_sha = self.shas
        fake.start()
        gate._port_owner_pid = lambda port: None
        gate._taskkill = lambda pid: None
        try:
            g = gate.StabilityGate(self.args("dup", f"http://127.0.0.1:{fake.port}",
                                             duration_s=1,
                                             recovery_a_frac=5.0,
                                             recovery_b_frac=5.0))
            g.run()
            with self.assertRaises(SystemExit):
                gate.main(["--run-id", "dup", "--roster", str(self.roster),
                           "--out-root", str(self.out),
                           "--base", f"http://127.0.0.1:{fake.port}",
                           "--duration-s", "1"])
        finally:
            gate._port_owner_pid = gate.port_owner_pid
            gate._taskkill = gate._taskkill
            fake.stop()


if __name__ == "__main__":
    unittest.main(verbosity=2)
