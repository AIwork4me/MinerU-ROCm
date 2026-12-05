# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""TuningPolicyMatrix — loads the MEASURED Full/Skip decision (F04.3).

Order F04.3: the manager must call the matrix produced by F02
(TUNING_POLICY_DECISION.json / MINERU_TUNING_BEST_PRACTICES.json); hardcoding
an unevaluated best policy is forbidden. This module therefore READS the
artifact and fails closed when a (model, bucket) cell is missing or not
qualified — the caller then applies the conservative route (explicit reject
or isolated compile), never a silent fallback.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import pathlib
from typing import Optional


class PolicyVerdict(str, Enum):
    FULL_BENCHMARK_OFFLINE = "FULL_BENCHMARK_OFFLINE"
    SKIP_BENCHMARK_OFFLINE = "SKIP_BENCHMARK_OFFLINE"
    SKIP_BENCHMARK_ON_DEMAND = "SKIP_BENCHMARK_ON_DEMAND"
    REUSE_EXISTING_QUALIFIED_CACHE = "REUSE_EXISTING_QUALIFIED_CACHE"
    EXPLICIT_COMPATIBILITY_ROUTE = "EXPLICIT_COMPATIBILITY_ROUTE"
    NOT_QUALIFIED = "NOT_QUALIFIED"
    INCONCLUSIVE = "INCONCLUSIVE"
    # Real states present in the frozen f02 artifacts (FA02 contract fix):
    # 4 cells (3x ocr_rec, 1x table_cls) carry this verdict - their numeric
    # error envelope exceeded the preregistered gate and semantic-quality
    # review is pending. They are LOADED but never production-admitted.
    REVIEW_FLAGGED_SKIP_BENCHMARK_OFFLINE = "REVIEW_FLAGGED_SKIP_BENCHMARK_OFFLINE"
    # Model-level entries in MINERU_TUNING_BEST_PRACTICES.json:
    NOT_ADMITTED_GPU = "NOT_ADMITTED_GPU"
    MIGRAPHX_BENCHMARKING_NOT_APPLICABLE = "MIGRAPHX_BENCHMARKING_NOT_APPLICABLE"


# Production-admissible verdicts ONLY. Review-flagged verdicts are real and
# loadable but MUST be strictly rejected for production admission until the
# pending semantic-quality review passes (FA02 / FA03).
VALID = {PolicyVerdict.FULL_BENCHMARK_OFFLINE, PolicyVerdict.SKIP_BENCHMARK_OFFLINE,
         PolicyVerdict.SKIP_BENCHMARK_ON_DEMAND,
         PolicyVerdict.REUSE_EXISTING_QUALIFIED_CACHE}

REVIEW_PENDING = {PolicyVerdict.REVIEW_FLAGGED_SKIP_BENCHMARK_OFFLINE}


@dataclass(frozen=True)
class Cell:
    model: str
    bucket: tuple[int, int]
    verdict: PolicyVerdict
    evidence_ref: str
    quality_gate: str
    policy_version: str


class TuningPolicyMatrix:
    """Read-only view over the frozen tuning-policy decision artifact."""

    def __init__(self, cells: dict[tuple[str, tuple[int, int]], Cell],
                 artifact_sha256: str, policy_version: str):
        self._cells = cells
        self.artifact_sha256 = artifact_sha256
        self.policy_version = policy_version

    # -- loading -----------------------------------------------------------
    @classmethod
    def load(cls, path: str | pathlib.Path,
             expected_sha256: Optional[str] = None,
             expected_policy_version: Optional[str] = None) -> "TuningPolicyMatrix":
        """Load the frozen decision artifact.

        expected_sha256: pin the artifact identity (e.g. RC_SEAL locks).
        expected_policy_version: reject artifacts from a foreign policy
        namespace (wrong generator/version) before any cell is trusted.
        Unknown verdict strings raise (strict contract): a verdict that this
        code does not know how to gate must never enter production silently.
        """
        p = pathlib.Path(path)
        raw = p.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if expected_sha256 is not None and sha != expected_sha256:
            raise ValueError(
                f"policy artifact sha256 mismatch: got {sha}, "
                f"expected {expected_sha256}")
        d = json.loads(raw.decode("utf-8"))
        version = d.get("policy_version") or d.get("generated_utc") or "unknown"
        if expected_policy_version is not None and version != expected_policy_version:
            raise ValueError(
                f"policy namespace mismatch: artifact policy_version={version!r}, "
                f"expected {expected_policy_version!r}")
        cells: dict[tuple[str, tuple[int, int]], Cell] = {}
        for dec in d.get("decisions", []):
            model = dec["model"]
            bucket = tuple(dec["bucket"]) if isinstance(dec.get("bucket"), list) else None
            try:
                verdict = PolicyVerdict(dec["verdict"])
            except ValueError as exc:
                raise ValueError(
                    f"unknown verdict {dec['verdict']!r} at {model}@{bucket}: "
                    "this build cannot gate it - refusing the whole artifact "
                    "(strict contract, FA02)") from exc
            if bucket is None:
                continue
            cells[(model, bucket)] = Cell(model=model, bucket=bucket, verdict=verdict,
                                          evidence_ref=dec.get("evidence_ref", ""),
                                          quality_gate=dec.get("quality_gate", ""),
                                          policy_version=version)
        return cls(cells, sha, version)

    # -- queries -----------------------------------------------------------
    def verdict_for(self, model: str, bucket: tuple[int, int]) -> PolicyVerdict:
        """Exact (model, bucket) lookup; missing cell fails closed."""
        cell = self._cells.get((model, tuple(bucket)))
        if cell is None:
            return PolicyVerdict.NOT_QUALIFIED
        return cell.verdict

    def cell_for(self, model: str, bucket: tuple[int, int]) -> Optional[Cell]:
        return self._cells.get((model, tuple(bucket)))

    def requires_isolated_compile(self, model: str, bucket: tuple[int, int]) -> bool:
        """NOT_QUALIFIED / INCONCLUSIVE cells must compile in isolation (or be
        rejected by the caller); they never silently reuse the shared cache."""
        v = self.verdict_for(model, bucket)
        return v in (PolicyVerdict.NOT_QUALIFIED, PolicyVerdict.INCONCLUSIVE)

    # -- review-pending semantics (FA02) -----------------------------------
    def requires_review(self, model: str, bucket: tuple[int, int]) -> bool:
        """True when the cell's verdict is a real review-pending state.
        These cells exist in the frozen artifact (they are not errors) but
        MUST be strictly rejected for production admission until the pending
        semantic-quality review passes with independent acceptance."""
        return self.verdict_for(model, bucket) in REVIEW_PENDING

    def production_admissible(self, model: str, bucket: tuple[int, int]) -> bool:
        """The single gate every production route must consult:
        admissible ONLY for a measured cell with a VALID (non-review) verdict."""
        return self.verdict_for(model, bucket) in VALID

    def model_review_pending(self, model: str) -> bool:
        """True when EVERY measured cell of a model is review-pending - the
        model as a whole must not be production-admitted (used by runtime
        routing when the concrete bucket is not yet known)."""
        cells = [c for (m, _b), c in self._cells.items() if m == model]
        return bool(cells) and all(c.verdict in REVIEW_PENDING for c in cells)

    def summary(self) -> dict:
        from collections import Counter
        c = Counter(cell.verdict.value for cell in self._cells.values())
        return {"cells": len(self._cells), "by_verdict": dict(c),
                "policy_version": self.policy_version,
                "artifact_sha256": self.artifact_sha256[:16] + "…"}
