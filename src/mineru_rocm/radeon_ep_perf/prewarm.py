# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""PrewarmEngine — offline prewarm honoring the measured policy (F04.4).

The engine compiles the production bucket vocabulary into per-policy cache
namespaces. Per order F04.4, prewarm is NOT a mechanical full-bench sweep:
each bucket follows its TuningPolicyMatrix verdict; cells without a qualified
verdict are skipped and recorded (never silently compiled into a shared
namespace, never silently skipped without a record).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import datetime as dt
import json
import pathlib
import time
from typing import Callable, Optional

from .policy import TuningPolicyMatrix, PolicyVerdict
from .cache_manager import CacheManager
from .shape_planner import ShapePlanner


def _utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class PrewarmResult:
    namespace: str
    plan: list = field(default_factory=list)   # per-bucket rows
    skipped: list = field(default_factory=list)
    total_cost_s: float = 0.0
    cache_files: int = 0
    cache_bytes: int = 0

    def as_dict(self) -> dict:
        return {"namespace": self.namespace, "plan": self.plan,
                "skipped": self.skipped, "total_cost_s": round(self.total_cost_s, 3),
                "cache_files": self.cache_files, "cache_bytes": self.cache_bytes}


class PrewarmEngine:
    """Drives one model's bucket vocabulary through the policy matrix.

    `compile_fn(model, bucket, policy, cache_dir) -> float` returns the wall
    cost in seconds of the single cold compile (the caller owns process
    isolation and env: MIGRAPHX_SKIP_BENCHMARKING=1 for skip policies)."""

    def __init__(self, matrix: TuningPolicyMatrix, cache: CacheManager,
                 compile_fn: Callable[[str, tuple[int, int], str, pathlib.Path], float],
                 heartbeat: Optional[Callable[[str], None]] = None):
        self.matrix = matrix
        self.cache = cache
        self.compile_fn = compile_fn
        self.heartbeat = heartbeat or (lambda msg: None)

    def prewarm_model(self, model: str, buckets: list[tuple[int, int]],
                      version: str = "v1") -> PrewarmResult:
        res = PrewarmResult(namespace=f"{model}@{version}")
        t_all = time.perf_counter()
        for bucket in buckets:
            verdict = self.matrix.verdict_for(model, tuple(bucket))
            if verdict in (PolicyVerdict.NOT_QUALIFIED, PolicyVerdict.INCONCLUSIVE):
                res.skipped.append({"model": model, "bucket": list(bucket),
                                    "verdict": verdict.value,
                                    "action": "SKIPPED_NO_QUALIFIED_VERDICT"})
                continue
            if not self.matrix.production_admissible(model, tuple(bucket)):
                # FA02: review-pending cells (REVIEW_FLAGGED_*) are real
                # artifact states but MUST NOT be compiled into any production
                # namespace until the semantic-quality review passes.
                res.skipped.append({"model": model, "bucket": list(bucket),
                                    "verdict": verdict.value,
                                    "action": "SKIPPED_REVIEW_PENDING_NOT_ADMITTED"})
                continue
            policy = ("skip_benchmark" if verdict in (
                PolicyVerdict.SKIP_BENCHMARK_OFFLINE, PolicyVerdict.SKIP_BENCHMARK_ON_DEMAND)
                else "full_benchmark")
            ns = self.cache.namespace(model, policy, version)
            before = self.cache.snapshot(ns)
            self.heartbeat(f"prewarm {model} {bucket} policy={policy}")
            t0 = time.perf_counter()
            cost = self.compile_fn(model, tuple(bucket), policy, ns)
            row_cost = time.perf_counter() - t0
            after = self.cache.snapshot(ns)
            delta = self.cache.delta(before, after)
            res.plan.append({"model": model, "bucket": list(bucket),
                             "verdict": verdict.value, "policy": policy,
                             "compile_fn_cost_s": round(cost, 3),
                             "wall_cost_s": round(row_cost, 3),
                             "new_mxr": delta["new_files"],
                             "cache_bytes": after["bytes"]})
            res.total_cost_s += row_cost
        snap = {"files": 0, "bytes": 0}
        for pol in ("full_benchmark", "skip_benchmark"):
            s = self.cache.snapshot(self.cache.namespace(model, pol, version))
            snap["files"] += s["files"]; snap["bytes"] += s["bytes"]
        res.cache_files, res.cache_bytes = snap["files"], snap["bytes"]
        res.total_cost_s = time.perf_counter() - t_all
        return res

    def write_report(self, results: list[PrewarmResult], out: pathlib.Path,
                     policy_version: str) -> dict:
        rep = {"schema_version": 1,
               "artifact_id": "FIN012_OFFLINE_PREWARM_REPORT",
               "generated_utc": _utc(),
               "policy_version": policy_version,
               "matrix_artifact_sha256": self.matrix.artifact_sha256,
               "models": [r.as_dict() for r in results]}
        tmp = out.with_suffix(".tmp")
        tmp.write_text(json.dumps(rep, indent=1), encoding="utf-8")
        tmp.replace(out)
        return rep
