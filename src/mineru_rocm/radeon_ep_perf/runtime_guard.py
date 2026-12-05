# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""RuntimeAdmissionGuard — per-inference production admission (AS02).

Every actual inference is admitted on the tuple

    (model SHA-256, actual tensor shape, precision, approved policy cell)

- exact-shape admission only: a shape with NO measured cell is UNKNOWN and
  routes CPU-isolated (recorded; never auto-approved),
- review-pending cells are strictly rejected (CPU explicit),
- Full/Skip caches live in disjoint namespaces (the EP cache key is
  policy-blind: F02 finding), so a skip-admitted run can never load a
  full-policy-compiled MXR and vice versa,
- model-name-only admission is structurally impossible: the guard refuses to
  answer without a concrete bucket,
- the loaded policy artifact is pinned by sha256 (fail-closed on mismatch),
- every decision is appended to a JSONL runtime ledger (evidence binding).

Pad-up buckets remain NOT_QUALIFIED upstream verdicts; this guard adds no
new qualification paths.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import threading
from dataclasses import dataclass
from typing import Optional

from .policy import PolicyVerdict, TuningPolicyMatrix, VALID, REVIEW_PENDING

ROUTE_EP = "AMDGPUExecutionProvider"
ROUTE_CPU = "CPUExecutionProvider"


def _utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


@dataclass(frozen=True)
class Admission:
    model: str
    bucket: tuple[int, int]
    precision: str
    model_sha256_16: str
    verdict: str            # PolicyVerdict value or "UNKNOWN_SHAPE"
    route: str              # ROUTE_EP / ROUTE_CPU
    cache_namespace: Optional[str]
    reason: str

    @property
    def ep_admissible(self) -> bool:
        return self.route == ROUTE_EP

    def as_dict(self) -> dict:
        return {
            "model": self.model, "bucket": list(self.bucket),
            "precision": self.precision, "model_sha256_16": self.model_sha256_16,
            "verdict": self.verdict, "route": self.route,
            "cache_namespace": self.cache_namespace, "reason": self.reason,
        }


class PolicyPinError(RuntimeError):
    """Raised when the pinned policy artifact fails verification."""


class RuntimeAdmissionGuard:
    def __init__(self, matrix: TuningPolicyMatrix, cache_root: pathlib.Path,
                 ledger_path: Optional[pathlib.Path] = None,
                 policy_pin_sha256: Optional[str] = None):
        self.matrix = matrix
        self.cache_root = pathlib.Path(cache_root)
        self.ledger_path = ledger_path
        self.policy_pin_sha256 = policy_pin_sha256
        self._cache: dict[tuple, Admission] = {}
        self._lock = threading.Lock()
        self._ledger_lock = threading.Lock()

    # -- construction -------------------------------------------------------
    @classmethod
    def load(cls, policy_path: str | pathlib.Path,
             cache_root: str | pathlib.Path,
             ledger_path: str | pathlib.Path | None = None) -> "RuntimeAdmissionGuard":
        """Load the frozen decision artifact with sha pin enforcement.

        The pin file (<artifact>.sha256) is consulted FIRST; a mismatch
        raises PolicyPinError (fail-closed) and the caller must route CPU.
        """
        p = pathlib.Path(policy_path)
        raw = p.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        pin_path = p.with_suffix(".sha256")
        pin = None
        if pin_path.exists():
            pin = pin_path.read_text(encoding="utf-8").strip().split()[0]
            if pin and sha != pin:
                raise PolicyPinError(
                    f"policy artifact sha mismatch at {p} "
                    f"({sha[:16]}.. != pin {pin[:16]}..)")
        matrix = TuningPolicyMatrix.load(p, expected_sha256=pin or None)
        return cls(matrix, cache_root,
                   ledger_path=pathlib.Path(ledger_path) if ledger_path else None,
                   policy_pin_sha256=pin)

    # -- admission ------------------------------------------------------------
    def namespace_for(self, model: str, verdict: PolicyVerdict) -> pathlib.Path:
        """Disjoint cache root per (model, verdict): Full and Skip NEVER share
        a directory (EP cache key is policy-blind - F02 finding)."""
        ns = self.cache_root / f"{model}__{verdict.value}__v1"
        ns.mkdir(parents=True, exist_ok=True)
        return ns

    def admit(self, model: str, bucket: tuple[int, int], precision: str,
              model_sha256_16: str) -> Admission:
        """The single production admission call. Model-name-only admission is
        structurally impossible: bucket must be the ACTUAL tensor (H, W)."""
        bucket = (int(bucket[0]), int(bucket[1]))
        key = (model, bucket, precision, model_sha256_16)
        with self._lock:
            hit = self._cache.get(key)
        if hit is not None:
            return hit
        verdict = self.matrix.verdict_for(model, bucket)
        if verdict in VALID:
            ns = str(self.namespace_for(model, verdict))
            adm = Admission(
                model=model, bucket=bucket, precision=precision,
                model_sha256_16=model_sha256_16, verdict=verdict.value,
                route=ROUTE_EP, cache_namespace=ns,
                reason=f"measured cell {verdict.value}; exact-shape admission")
        elif verdict in REVIEW_PENDING:
            adm = Admission(
                model=model, bucket=bucket, precision=precision,
                model_sha256_16=model_sha256_16, verdict=verdict.value,
                route=ROUTE_CPU, cache_namespace=None,
                reason="review-pending cell: strict production rejection "
                       "(FA02/FA03; independent acceptance pending)")
        else:
            adm = Admission(
                model=model, bucket=bucket, precision=precision,
                model_sha256_16=model_sha256_16, verdict="UNKNOWN_SHAPE",
                route=ROUTE_CPU, cache_namespace=None,
                reason="no measured cell for this exact shape: isolated CPU "
                       "route (unknown shapes never inherit qualification)")
        with self._lock:
            self._cache[key] = adm
        self._ledger(adm)
        return adm

    # -- ledger -----------------------------------------------------------------
    def _ledger(self, adm: Admission) -> None:
        if self.ledger_path is None:
            return
        rec = {"utc": _utc(), **adm.as_dict(),
               "policy_sha256_16": self.matrix.artifact_sha256[:16],
               "policy_version": self.matrix.policy_version}
        try:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            with self._ledger_lock:
                with open(self.ledger_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except OSError:
            pass  # ledger is evidence, never a production blocker

    def summary(self) -> dict:
        s = self.matrix.summary()
        s.update({"cache_root": str(self.cache_root),
                  "policy_pin_sha256_16":
                      (self.policy_pin_sha256 or "")[:16] or None,
                  "decisions_cached": len(self._cache)})
        return s
