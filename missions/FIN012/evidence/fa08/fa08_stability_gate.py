"""FA08/AS01: dedicated stability acceptance harness (rebuilt).

Replaces the request-level smoke counting of the historical fa08_1h_gate run
(1082 requests whose "docs_done" were enqueue/HTTP-200 counts - reclassified
as request-level load smoke evidence only). This harness counts REAL parses:

  1. every request saves its Parse IDs,
  2. waits for a terminal state (done/failed/superseded - never enqueue),
  3. validates document identity (parse.sha256 == local file sha256,
     content.sha256/short_id match),
  4. validates artifact digest + non-empty real text,
  5. validates tier/backend profile (requested tier == served tier, via,
     managed parse-server identity when enabled),
  6. records accept/queue/execute/complete timings (product-exposed fields;
     unexposed phases are recorded as null, never fabricated),
  7. keeps failures, timeouts, aborts and duplicates in a JSONL ledger.

Recovery A: kill the managed parse-server mid-load; verify PID change,
service recovery, a NEW document full parse, and that the interrupted task
still reaches a terminal state (no zombie).
Recovery B: consumer abort mid-parse (doclib 4.2.3 has NO client-facing
cancellation API - statuses are pending/parsing/done/failed/superseded; this
product gap is recorded, and the closest real scenario - client disconnect
while parsing - must leave no zombie and must not block the next task).

Usage:
  python fa08_stability_gate.py --run-id AS01-R1 [--duration-s 3600]
      [--roster <dir>] [--out-root <dir>] [--force-every 3]
      [--recovery-a-frac 0.33] [--recovery-b-frac 0.66]
      [--base http://127.0.0.1:15980] [--sample-s 60] [--no-gpu-sampling]

Outputs (never overwrite historical artifacts - run-id is a new directory):
  <out-root>/<run-id>/LEDGER.jsonl    one line per request (fsync'd)
  <out-root>/<run-id>/HEARTBEAT.json  atomically rewritten every sample
  <out-root>/<run-id>/RESULT.json     final + continuously updated verdict
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "lib"))
from doclib_creds import load_doclib_token  # noqa: E402  (AS00 secure injection)

TERMINAL = ("done", "failed", "superseded")
ABANDON_ZOMBIE_S = 900  # a parse must terminate within this after client abort

# injectable kill seam for recovery A (tests monkeypatch; production hits
# the real OS via taskkill)
def _taskkill(pid: int):
    return subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                          capture_output=True, timeout=30)


def now_ms() -> int:
    return int(time.time() * 1000)


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write_json(path: pathlib.Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


class DoclibClient:
    """Thin transport; base URL injectable so tests can point at a fake."""

    def __init__(self, base: str, timeout: int = 120):
        self.base = base.rstrip("/")
        self.timeout = timeout
        self._token = load_doclib_token()

    def call(self, method: str, path: str, body=None, timeout=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            self.base + path, data=data, method=method,
            headers={"Authorization": f"Bearer {self._token}",
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
            raw = r.read() or b"{}"
        return json.loads(raw)

    def submit(self, path: str, tier: str, force: bool):
        return self.call("POST", "/api/v1/parses",
                         {"path": path, "tier": tier, "force": force})

    def parse_info(self, parse_id: int):
        return self.call("GET", f"/api/v1/parses/{parse_id}", timeout=30)

    def doc_content(self, short_id: str, tier: str):
        return self.call(
            "GET", f"/api/v1/docs/{short_id}/content?tier={tier}", timeout=60)

    def server_status(self):
        return self.call("GET", "/api/v1/server/status", timeout=15)


def gpu_committed_mb():
    """GPU Process Memory committed sum (MB); None when unavailable."""
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Counter '\\GPU Process Memory(*)\\Total Committed' "
             "-SampleInterval 1 -MaxSamples 1).CounterSamples | "
             "Where-Object {$_.CookedValue -gt 100MB} | "
             "Measure-Object -Property CookedValue -Sum | "
             "Select-Object -ExpandProperty Sum"],
            capture_output=True, text=True, timeout=60).stdout.strip()
        return round(float(out) / 2**20, 1)
    except Exception:  # noqa: BLE001
        return None


def port_owner_pid(port: int):
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"Get-NetTCPConnection -LocalPort {port} -State Listen | "
             "Select-Object -First 1 -ExpandProperty OwningProcess"],
            capture_output=True, text=True, timeout=30).stdout.strip()
        return int(out) if out.isdigit() else None
    except Exception:  # noqa: BLE001
        return None


# injectable pid seam (tests monkeypatch; production queries the real OS)
_port_owner_pid = port_owner_pid


class Counters:
    KEYS = ("requests_accepted", "requests_rejected", "cache_hit_reads",
            "fresh_parses_completed", "failed_parses", "superseded",
            "cancelled", "pending_at_end", "content_validation_failures",
            "identity_validation_failures", "forced_reparse_completions",
            "timeout_awaits", "duplicate_submissions")

    def __init__(self):
        for k in self.KEYS:
            setattr(self, k, 0)

    def inc(self, key):
        setattr(self, key, getattr(self, key) + 1)

    def as_dict(self):
        return {k: getattr(self, k) for k in self.KEYS}


class StabilityGate:
    def __init__(self, args):
        self.a = args
        self.out = pathlib.Path(args.out_root) / args.run_id
        self.out.mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.out / "LEDGER.jsonl"
        self.hb_path = self.out / "HEARTBEAT.json"
        self.result_path = self.out / "RESULT.json"
        self.client = DoclibClient(args.base)
        self.counters = Counters()
        self.recovery = {}
        self.reasons = []
        self.tier_pattern = ([t.strip() for t in args.tier_pattern.split(",")]
                             if getattr(args, "tier_pattern", None) else None)
        self.roster = sorted(pathlib.Path(args.roster).glob("*.pdf"))
        if not self.roster:
            raise SystemExit(f"no PDFs in roster {args.roster}")
        # precompute identity anchors for document-identity validation
        self.identity = {p.name: sha256_file(p) for p in self.roster}
        self.service0 = None
        self.heartbeat_cache = {}
        self.start_ts = now_ms()

    # ── ledger ──────────────────────────────────────────────────────────
    def log(self, record: dict):
        record["ts_ms"] = now_ms()
        with open(self.ledger_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def heartbeat(self, elapsed):
        try:
            status = self.client.server_status()
            svc = {"pid": status.get("pid"),
                   "uptime_s": round(status.get("uptime_seconds", 0))}
        except Exception as exc:  # noqa: BLE001
            svc = {"error": repr(exc)[:120]}
        hb = {
            "run_id": self.a.run_id, "t_s": round(elapsed),
            "captured_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "service": svc,
            "service_same_pid": (self.service0 is None or
                                 svc.get("pid") == self.service0.get("pid")),
            "gpu_mb": gpu_committed_mb() if not self.a.no_gpu_sampling else None,
            "counters": self.counters.as_dict(),
        }
        self.heartbeat_cache = hb
        atomic_write_json(self.hb_path, hb)

    # ── per-request lifecycle ───────────────────────────────────────────
    def validate_done_parse(self, doc: pathlib.Path, tier: str, info: dict):
        """Identity + artifact + content validation. Returns (ok, detail)."""
        detail = {}
        want_sha = self.identity[doc.name]
        ok = info.get("sha256") == want_sha
        detail["identity_sha256_match"] = ok
        if not ok:
            self.counters.inc("identity_validation_failures")
            return False, detail
        try:
            content = self.client.doc_content(info["short_id"], tier)
        except urllib.error.HTTPError as e:
            # transient content-endpoint race (e.g. recovery window): retry
            # once, then record a fetch failure WITHOUT crashing the run
            time.sleep(5)
            try:
                content = self.client.doc_content(info["short_id"], tier)
            except Exception as exc:  # noqa: BLE001
                self.counters.inc("content_validation_failures")
                return False, {"content_fetch_error":
                               f"HTTP {e.code}; retry {type(exc).__name__}"}
        body = content.get("content") or ""
        digest = hashlib.sha256(body.encode("utf-8", "surrogatepass")).hexdigest()
        detail["content_sha256_16"] = digest[:16]
        detail["content_len"] = len(body)
        detail["content_identity_match"] = (
            content.get("sha256") == want_sha
            and content.get("short_id") == info.get("short_id"))
        # doc-relative floor: legitimately short one-page docs (duplicate
        # invoices) parse to ~179 chars; R2 run showed a 200 floor is a
        # harness miscalibration, not a content defect
        detail["nonempty_real_text"] = len(body.strip()) >= 100
        # a real parse of a real document must carry some structure
        detail["has_structural_marker"] = any(
            m in body for m in ("\n", "|", "#", "¥", "$", "￥", "：", ":"))
        passed = (detail["content_identity_match"]
                  and detail["nonempty_real_text"]
                  and detail["has_structural_marker"])
        if not passed:
            self.counters.inc("content_validation_failures")
        return passed, detail

    def await_terminal(self, parse_id: int, deadline_s: float,
                       poll_s: float = None, stop_at_parsing=False):
        """Poll until terminal (or, for recovery B, until status==parsing)."""
        poll_s = poll_s or self.a.poll_s
        first_parsing_ms = None
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < deadline_s:
            try:
                info = self.client.parse_info(parse_id)
            except Exception:  # noqa: BLE001
                info = {}
            st = info.get("status")
            if st == "parsing" and first_parsing_ms is None:
                first_parsing_ms = now_ms()
            if st in TERMINAL:
                return info, first_parsing_ms
            if stop_at_parsing and st == "parsing":
                return info, first_parsing_ms
            time.sleep(poll_s)
        return {"status": "AWAIT_TIMEOUT"}, first_parsing_ms

    def one_request(self, doc: pathlib.Path, tier: str, force: bool,
                    seq: int):
        rec = {"seq": seq, "doc": doc.name, "tier": tier, "force": force,
               "t_submit_ms": now_ms()}
        try:
            resp = self.client.submit(str(doc), tier, force)
        except urllib.error.HTTPError as e:
            self.counters.inc("requests_rejected")
            rec.update(outcome="REJECTED", http_code=e.code)
            self.log(rec)
            return rec
        except Exception as exc:  # noqa: BLE001
            self.counters.inc("requests_rejected")
            rec.update(outcome="SUBMIT_ERROR", err=repr(exc)[:160])
            self.log(rec)
            return rec
        self.counters.inc("requests_accepted")
        rec.update(t_accept_ms=now_ms(),
                   submit_status=resp.get("status"),
                   cache_hit=bool(resp.get("cache_hit")),
                   parse_ids=resp.get("created_parse_ids") or [],
                   wait_parse_ids=resp.get("wait_parse_ids") or [],
                   reused_parse_ids=resp.get("reused_parse_ids") or [])
        if resp.get("cache_hit"):
            # cache read: verify the cached artifact still validates
            sid = resp.get("short_id")
            if sid:
                fake_info = {"sha256": resp.get("sha256"), "short_id": sid}
                ok, detail = self.validate_done_parse(doc, tier, fake_info)
                rec.update(outcome="CACHE_HIT_VALIDATED" if ok
                           else "CACHE_HIT_INVALID", validation=detail)
                self.counters.inc("cache_hit_reads")
            else:
                rec.update(outcome="CACHE_HIT_NO_DOC_REF")
                self.counters.inc("cache_hit_reads")
                self.counters.inc("content_validation_failures")
            self.log(rec)
            return rec
        # fresh parse: created ids must exist and reach terminal state
        ids = rec["parse_ids"]
        if not ids and not rec["wait_parse_ids"]:
            self.counters.inc("timeout_awaits")
            rec.update(outcome="NO_PARSE_IDS")
            self.log(rec)
            return rec
        watch = ids or rec["wait_parse_ids"]
        all_ok = True
        for pid in watch:
            info, first_parsing = self.await_terminal(
                pid, deadline_s=self.a.await_timeout_s)
            st = info.get("status")
            timings = {
                "created_at": info.get("created_at"),
                "first_parsing_seen_ms": first_parsing,
                "done_at": info.get("done_at"),
                "updated_at": info.get("updated_at"),
                # phases the product does NOT expose per parse:
                "compile_ms": None, "inference_ms": None, "verify_ms": None,
                "phase_note": "doclib exposes created/parsing/done only; "
                              "compile/inference/verify are not per-parse "
                              "product fields (not fabricated)"}
            if st == "AWAIT_TIMEOUT":
                self.counters.inc("timeout_awaits")
                self.counters.inc("pending_at_end")
                rec.update(outcome="AWAIT_TIMEOUT", parse_id=pid,
                           timings=timings)
                all_ok = False
                continue
            if st == "failed":
                self.counters.inc("failed_parses")
                rec.update(outcome="FAILED", parse_id=pid, status=st,
                           error_code=info.get("error_code"),
                           error_msg=(info.get("error_msg") or "")[:200],
                           timings=timings)
                all_ok = False
                continue
            if st == "superseded":
                self.counters.inc("superseded")
                rec.update(outcome="SUPERSEDED", parse_id=pid, timings=timings)
                continue
            # done: full validation before counting completion
            ok, detail = self.validate_done_parse(doc, tier, info)
            tier_ok = info.get("tier") == tier
            if not tier_ok:
                self.counters.inc("content_validation_failures")
            if ok and tier_ok:
                self.counters.inc("fresh_parses_completed")
                if force:
                    self.counters.inc("forced_reparse_completions")
                rec.update(outcome="COMPLETED_VALIDATED", parse_id=pid,
                           status=st, tier_served=info.get("tier"),
                           via=info.get("via"), validation=detail,
                           timings=timings)
            else:
                rec.update(outcome="COMPLETED_INVALID", parse_id=pid,
                           status=st, tier_served=info.get("tier"),
                           validation=detail, timings=timings)
                all_ok = False
        self.log(rec)
        return rec

    # ── recovery scenarios ──────────────────────────────────────────────
    def recovery_a(self, docs, seq):
        """Kill managed parse-server; require PID change + new full parse +
        interrupted task still terminal."""
        port = self.a.parse_server_port
        victim_doc = docs[seq % len(docs)]
        rec = {"scenario": "A_parse_server_kill", "victim_doc": victim_doc.name}
        # submit a fresh parse that will be interrupted
        try:
            resp = self.client.submit(str(victim_doc), "flash", force=True)
            interrupted_ids = resp.get("created_parse_ids") or []
        except Exception as exc:  # noqa: BLE001
            self.recovery["A_parse_server_kill"] = {
                "verdict": "FAIL", "reason": f"submit failed: {exc!r}"[:160]}
            return
        old_pid = _port_owner_pid(port)
        rec["old_pid"] = old_pid
        if old_pid is None:
            self.recovery["A_parse_server_kill"] = {
                "verdict": "FAIL", "reason": "no parse-server listener"}
            return
        _taskkill(old_pid)
        rec["killed"] = True
        # wait for doclib to respawn a DIFFERENT pid
        new_pid, waited = None, 0.0
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < self.a.respawn_wait_s:
            new_pid = _port_owner_pid(port)
            if new_pid and new_pid != old_pid:
                break
            time.sleep(5)
        waited = round(time.perf_counter() - t0, 1)
        rec["new_pid"] = new_pid
        rec["respawn_waited_s"] = waited
        pid_changed = bool(new_pid and new_pid != old_pid)
        # new document full parse after respawn
        fresh_doc = docs[(seq + 1) % len(docs)]
        new_ok = False
        if pid_changed:
            r = self.one_request(fresh_doc, "flash", True, seq + 100000)
            new_ok = r.get("outcome") == "COMPLETED_VALIDATED"
        rec["new_doc_parse_ok"] = new_ok
        # interrupted task must reach a terminal state (no zombie)
        orig_terminal = True
        for pid in interrupted_ids:
            info, _ = self.await_terminal(pid, deadline_s=600)
            rec[f"interrupted_{pid}_status"] = info.get("status")
            if info.get("status") not in TERMINAL:
                orig_terminal = False
                self.counters.inc("pending_at_end")
        ok = pid_changed and new_ok and orig_terminal
        self.recovery["A_parse_server_kill"] = {
            "verdict": "PASS" if ok else "FAIL", **rec}
        if not ok:
            self.reasons.append("recovery_A_failed")
        self.log({"scenario": "A_parse_server_kill", **rec})

    def recovery_b(self, docs, seq):
        """Consumer abort mid-parse. doclib 4.2.3 exposes NO client
        cancellation API (statuses: pending/parsing/done/failed/superseded);
        the closest real scenario is a client that stops awaiting while the
        parse is genuinely in flight. Pass requires: no zombie (the abandoned
        parse still terminates), and the next task completes normally."""
        doc = docs[seq % len(docs)]
        rec = {"scenario": "B_consumer_abort",
               "product_gap": "doclib 4.2.3 has no client-facing cancel API; "
                              "cancelled counter is structurally 0"}
        try:
            resp = self.client.submit(str(doc), "flash", force=True)
            ids = resp.get("created_parse_ids") or []
        except Exception as exc:  # noqa: BLE001
            self.recovery["B_consumer_abort"] = {
                "verdict": "FAIL", "reason": f"submit failed: {exc!r}"[:160]}
            return
        if not ids:
            self.recovery["B_consumer_abort"] = {
                "verdict": "FAIL", "reason": "no parse id created"}
            return
        pid = ids[0]
        # wait until genuinely executing, then "disconnect"
        info, _ = self.await_terminal(
            pid, deadline_s=120, stop_at_parsing=True)
        rec["status_at_abort"] = info.get("status")
        aborted_at_parsing = info.get("status") == "parsing"
        # consumer stops polling (simulated disconnect); then verify no zombie
        final, _ = self.await_terminal(pid, deadline_s=self.a.abandon_zombie_s)
        rec["final_status"] = final.get("status")
        no_zombie = final.get("status") in TERMINAL
        if final.get("status") in TERMINAL and final.get("status") == "done":
            ok_v, _ = self.validate_done_parse(doc, "flash", final)
            rec["abandoned_parse_validated"] = ok_v
        # queue recovered: next task succeeds
        nxt = docs[(seq + 1) % len(docs)]
        r = self.one_request(nxt, "flash", True, seq + 200000)
        rec["next_task_outcome"] = r.get("outcome")
        ok = aborted_at_parsing and no_zombie and \
            r.get("outcome") == "COMPLETED_VALIDATED"
        self.recovery["B_consumer_abort"] = {
            "verdict": "PASS" if ok else "FAIL", **rec}
        if not ok:
            self.reasons.append("recovery_B_failed")
        self.log({"scenario": "B_consumer_abort", **rec})

    # ── main loop ───────────────────────────────────────────────────────
    def write_result(self, elapsed, final=False):
        c = self.counters
        fresh = c.fresh_parses_completed
        fail_ok = c.failed_parses <= max(2, int(0.02 * max(fresh, 1)))
        verdict_ok = (
            final
            and c.content_validation_failures == 0
            and c.identity_validation_failures == 0
            and c.pending_at_end == 0
            and c.timeout_awaits == 0
            and fail_ok
            and self.recovery.get("A_parse_server_kill", {}).get("verdict") == "PASS"
            and self.recovery.get("B_consumer_abort", {}).get("verdict") == "PASS")
        res = {
            "run_id": self.a.run_id,
            "harness": "fa08_stability_gate.py (AS01 rebuilt)",
            "started_local": time.strftime(
                "%Y-%m-%dT%H:%M:%S", time.localtime(self.start_ts / 1000)),
            "duration_s": self.a.duration_s, "elapsed_s": round(elapsed),
            "final": final,
            "counters": c.as_dict(),
            "recovery": self.recovery,
            "fail_reasons": self.reasons,
            "historical_fa08_1082_reclassification":
                "the 1082 requests of the historical 1h run are request-level "
                "load smoke evidence only (enqueue/HTTP-200 counted as done); "
                "they are NOT completion accounting and are superseded by this "
                "harness's terminal-state accounting",
            "verdict": ("STABILITY_GATE_PASS" if verdict_ok else
                        ("STABILITY_GATE_RUNNING" if not final
                         else "STABILITY_GATE_FAIL")),
        }
        atomic_write_json(self.result_path, res)
        return res

    def run(self):
        a = self.a
        try:
            self.service0 = self.client.server_status()
        except Exception as exc:  # noqa: BLE001
            raise SystemExit(f"service unreachable: {exc!r}")
        t0 = time.perf_counter()
        seq = 0
        a_done = b_done = False
        next_sample = 0.0
        while True:
            elapsed = time.perf_counter() - t0
            if elapsed >= a.duration_s:
                break
            doc = self.roster[seq % len(self.roster)]
            force = (seq % a.force_every) == (a.force_every - 1)
            tier = (self.tier_pattern[seq % len(self.tier_pattern)]
                    if self.tier_pattern else a.tier)
            self.one_request(doc, tier, force, seq)
            seq += 1
            if (not a_done and elapsed >= a.duration_s * a.recovery_a_frac):
                a_done = True
                self.recovery_a(self.roster, seq)
            if (not b_done and elapsed >= a.duration_s * a.recovery_b_frac):
                b_done = True
                self.recovery_b(self.roster, seq)
            if elapsed >= next_sample:
                self.heartbeat(elapsed)
                self.write_result(elapsed, final=False)
                next_sample = elapsed + a.sample_s
                # hourly in-run snapshots: the 8h intermediate verification
                # report is a snapshot of ONE uninterrupted run (no stitching)
                hour = int(elapsed // 3600)
                snap_dir = self.out / "SNAPSHOTS"
                if hour >= 1 and not (snap_dir / f"hour_{hour:02d}.json").exists():
                    snap_dir.mkdir(exist_ok=True)
                    atomic_write_json(snap_dir / f"hour_{hour:02d}.json", {
                        "run_id": a.run_id, "t_s": round(elapsed),
                        "counters": self.counters.as_dict(),
                        "recovery": self.recovery,
                        "service": self.heartbeat_cache})

        # drain: everything submitted must be terminal before final verdict
        self.heartbeat(time.perf_counter() - t0)
        res = self.write_result(time.perf_counter() - t0, final=True)
        print("VERDICT:", res["verdict"])
        print("counters:", json.dumps(res["counters"]))
        print("recovery:", json.dumps(
            {k: v.get("verdict") for k, v in self.recovery.items()}))
        return 0 if res["verdict"] == "STABILITY_GATE_PASS" else 1


def build_parser():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--run-id", required=True,
                   help="unique run id; artifacts under <out-root>/<run-id>/")
    p.add_argument("--duration-s", type=int, default=3600)
    p.add_argument("--roster", default=r"C:\Users\Rocm\Desktop\Job\Inclusive-"
                                       r"JobBot\.runtime\fin001\dev_docs"
                                       r"\synthetic\w04")
    p.add_argument("--out-root", default=str(pathlib.Path(__file__).parent
                                             / "runs"))
    p.add_argument("--tier", default="flash")
    p.add_argument("--tier-pattern", default=None,
                   help="CSV tier rotation, e.g. 'flash,flash,flash,standard,"
                        "flash,basic,flash,advanced' (AS07 four-tier route "
                        "coverage; default = --tier only)")
    p.add_argument("--force-every", type=int, default=3,
                   help="every Nth request forces a fresh reparse")
    p.add_argument("--recovery-a-frac", type=float, default=0.33)
    p.add_argument("--recovery-b-frac", type=float, default=0.66)
    p.add_argument("--sample-s", type=int, default=60)
    p.add_argument("--await-timeout-s", type=float, default=900)
    p.add_argument("--base", default="http://127.0.0.1:15980")
    p.add_argument("--parse-server-port", type=int, default=16580)
    p.add_argument("--no-gpu-sampling", action="store_true")
    p.add_argument("--poll-s", type=float, default=2.0)
    p.add_argument("--abandon-zombie-s", type=float, default=ABANDON_ZOMBIE_S)
    p.add_argument("--respawn-wait-s", type=float, default=180.0)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    out_dir = pathlib.Path(args.out_root) / args.run_id
    if out_dir.exists() and any(out_dir.iterdir()):
        raise SystemExit(
            f"refusing to overwrite historical artifacts: {out_dir} "
            "is non-empty; choose a fresh --run-id")
    gate = StabilityGate(args)
    sys.exit(gate.run())


if __name__ == "__main__":
    main()
