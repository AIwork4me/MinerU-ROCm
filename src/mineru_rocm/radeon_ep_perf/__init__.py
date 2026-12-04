# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""radeon_ep_perf — Radeon EP Performance Manager (FIN01.2 v1.8 F04.3).

Modular performance manager for MIGraphX Full-benchmark vs Skip-benchmark
policy on the AMDGPU EP path:

  ShapePlanner        raw shape -> production bucket (pad-up), vocabulary mgmt
  TuningPolicyMatrix  loads the MEASURED decision matrix (no hardcoded policy)
  CacheManager        namespaced cache roots, integrity/verify, lifecycle ops
  PrewarmEngine       offline prewarm driver honoring per-bucket policy
  CompileScheduler    bounded compile queue with heartbeat + cancellation
  PerformanceObserver runtime observation hooks (compile-event sidechannel)

Design rules (order F04.3):
  - policy comes from MINERU_TUNING_BEST_PRACTICES.json / TUNING_POLICY_DECISION
    artifacts; nothing is hardcoded per model without an evidence ref;
  - unadmitted shape -> conservative route (explicit reject or isolated
    compile), never a silent fallback;
  - verify is an independent act: never mutates the cache under verification.
"""

from .shape_planner import ShapePlanner, BucketKind
from .policy import TuningPolicyMatrix, PolicyVerdict
from .cache_manager import CacheManager, CacheIntegrityReport
from .prewarm import PrewarmEngine, PrewarmResult
from .scheduler import CompileScheduler, CompileTicket, TicketState
from .observer import PerformanceObserver, CompileEvent

__all__ = [
    "ShapePlanner", "BucketKind", "TuningPolicyMatrix", "PolicyVerdict",
    "CacheManager", "CacheIntegrityReport", "PrewarmEngine", "PrewarmResult",
    "CompileScheduler", "CompileTicket", "TicketState",
    "PerformanceObserver", "CompileEvent",
]
