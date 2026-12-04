# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""PerformanceObserver — compile-event sidechannel + steady-state observation (F04.3).

The observer watches a cache namespace (file-level deltas = compile evidence)
and records latency samples with run-context attribution. It never infers a
cache hit from elapsed time alone (order F04.1 prohibition): hits require the
absence of new cache artifacts PLUS a warm-latency gate.
"""

from __future__ import annotations

import collections
import datetime as dt
import pathlib
import statistics
import time
from dataclasses import dataclass, field
from typing import Optional


def _utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class CompileEvent:
    utc: str
    namespace: str
    new_files: list
    bytes_delta: int
    note: str = ""


@dataclass
class LatencySample:
    utc: str
    model: str
    bucket: tuple
    kind: str            # session_create | first_inference | steady
    seconds: float
    policy: str = ""
    context: str = ""


class PerformanceObserver:
    """File-level compile detector + latency ledger with percentile stats."""

    def __init__(self, watch: dict[str, pathlib.Path], warm_gate_s: float = 1.5):
        self.watch = {k: pathlib.Path(v) for k, v in watch.items()}
        self.warm_gate_s = warm_gate_s
        self.compile_events: list[CompileEvent] = []
        self.samples: list[LatencySample] = []
        self._last: dict[str, dict] = {}

    # -- compile evidence ------------------------------------------------------
    def snapshot(self, key: str) -> dict:
        ns = self.watch[key]
        files = sorted(p for p in ns.rglob("*.mxr") if p.is_file()) if ns.exists() else []
        return {"names": [p.name for p in files],
                "bytes": sum(p.stat().st_size for p in files)}

    def observe(self, key: str, note: str = "") -> Optional[CompileEvent]:
        """Call before/after an inference window; a compile is evidenced ONLY
        by new cache artifacts (never by elapsed time)."""
        now = self.snapshot(key)
        before = self._last.get(key)
        self._last[key] = now
        if before is None:
            return None
        new = sorted(set(now["names"]) - set(before["names"]))
        if not new and now["bytes"] == before["bytes"]:
            return None
        ev = CompileEvent(utc=_utc(), namespace=key, new_files=new,
                          bytes_delta=now["bytes"] - before["bytes"], note=note)
        self.compile_events.append(ev)
        return ev

    # -- latency ledger ----------------------------------------------------------
    def record(self, model: str, bucket: tuple, kind: str, seconds: float,
               policy: str = "", context: str = "") -> None:
        self.samples.append(LatencySample(_utc(), model, tuple(bucket), kind,
                                          round(seconds, 4), policy, context))

    def percentile(self, model: str, bucket: tuple, kind: str, q: float) -> Optional[float]:
        vals = sorted(s.seconds for s in self.samples
                      if s.model == model and tuple(s.bucket) == tuple(bucket) and s.kind == kind)
        if not vals:
            return None
        return vals[min(len(vals) - 1, int(q * len(vals)))]

    def summary(self, model: str, bucket: tuple) -> dict:
        out = {}
        for kind in ("session_create", "first_inference", "steady"):
            vals = [s.seconds for s in self.samples
                    if s.model == model and tuple(s.bucket) == tuple(bucket) and s.kind == kind]
            if vals:
                out[kind] = {"n": len(vals),
                             "p50": round(statistics.median(vals), 4),
                             "p95": vals[min(len(vals) - 1, int(0.95 * len(vals)))],
                             "p99": vals[min(len(vals) - 1, int(0.99 * len(vals)))]}
        out["warm_gate_s"] = self.warm_gate_s
        return out

    def gate_first_inference(self, model: str, bucket: tuple,
                             key: str) -> dict:
        """T2-style gate: warm first-inference <= gate AND no new cache files
        during the observed window (hit requires both signals)."""
        s = [x.seconds for x in self.samples
             if x.model == model and tuple(x.bucket) == tuple(bucket)
             and x.kind == "first_inference"]
        recent_compiles = [e for e in self.compile_events if e.namespace == key]
        lat_ok = bool(s) and min(s) <= self.warm_gate_s
        no_compile = not recent_compiles
        return {"latency_ok": lat_ok, "no_compile_evidence": no_compile,
                "CACHE_LATENCY_PASS": lat_ok and no_compile,
                "note": "hit = warm latency AND zero new artifacts; never time-only"}
