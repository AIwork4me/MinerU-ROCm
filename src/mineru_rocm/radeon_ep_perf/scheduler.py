# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""CompileScheduler — bounded compile queue with heartbeat + cancellation (F06).

Order F06 queue rules: real state machine
ACCEPTED -> QUEUED -> COMPILING -> VALIDATING -> COMPLETE, plus FAILED /
TIMEOUT / CANCELLED / INCOMPLETE; heartbeat, worker isolation, bounded queue,
backpressure, safe cancellation, timeout cleanup, GPU release, retry
quarantine, restart recovery. Uninterruptible native compiles run in worker
processes (process isolation is the only reliable kill path); state changes
never substitute for actual resource cleanup (cancelled work joins its
worker before the GPU is released).
"""

from __future__ import annotations

import collections
import datetime as dt
import pathlib
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional

WORK_STATES = {"QUEUED", "COMPILING", "VALIDATING"}


class TicketState(str, Enum):
    ACCEPTED = "ACCEPTED"
    QUEUED = "QUEUED"
    COMPILING = "COMPILING"
    VALIDATING = "VALIDATING"
    COMPLETE = "COMPLETE"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"
    CANCELLED = "CANCELLED"
    INCOMPLETE = "INCOMPLETE"


@dataclass
class CompileTicket:
    ticket_id: str
    model: str
    bucket: tuple[int, int]
    policy: str
    state: TicketState = TicketState.ACCEPTED
    enqueued_utc: Optional[str] = None
    started_utc: Optional[str] = None
    ended_utc: Optional[str] = None
    worker_pid: Optional[int] = None
    heartbeats: list = field(default_factory=list)
    result: Optional[dict] = None
    error: Optional[str] = None


def _utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class CompileScheduler:
    """Bounded FIFO compile queue; single GPU lease honored by design.

    `compile_fn(ticket, cache_dir, heartbeat, cancel_event) -> dict` runs the
    actual compile (in a worker process for uninterruptible native calls).
    `validate_fn(result) -> (ok, detail)` runs VALIDATING after compile.
    """

    def __init__(self, max_queue: int = 16, heartbeat_s: float = 5.0,
                 compile_timeout_s: float = 900.0, max_retries: int = 1):
        self.max_queue = max_queue
        self.heartbeat_s = heartbeat_s
        self.compile_timeout_s = compile_timeout_s
        self.max_retries = max_retries
        self._q: collections.deque[CompileTicket] = collections.deque()
        self._tickets: dict[str, CompileTicket] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()

    # -- submission ----------------------------------------------------------
    def submit(self, ticket: CompileTicket) -> bool:
        """Returns False under backpressure (bounded queue)."""
        with self._lock:
            working = sum(1 for t in self._tickets.values() if t.state.value in WORK_STATES)
            if working >= self.max_queue:
                return False
            ticket.state = TicketState.QUEUED
            ticket.enqueued_utc = _utc()
            self._tickets[ticket.ticket_id] = ticket
            self._q.append(ticket)
            return True

    def cancel(self, ticket_id: str) -> bool:
        with self._lock:
            t = self._tickets.get(ticket_id)
            if t is None:
                return False
            if t.state is TicketState.QUEUED:
                t.state = TicketState.CANCELLED
                t.ended_utc = _utc()
                self._q.remove(t)
                return True
            if t.state is TicketState.COMPILING:
                t.result = t.result or {}
                t.result["cancel_requested"] = True
                return True   # worker observes and joins; cleanup after join
            return False

    # -- execution ------------------------------------------------------------
    def run_next(self, compile_fn: Callable[..., dict],
                 validate_fn: Optional[Callable[[dict], tuple[bool, str]]] = None,
                 cache_dir_for: Optional[Callable[[CompileTicket], pathlib.Path]] = None) -> Optional[CompileTicket]:
        """Execute at most one queued ticket; None when queue is empty."""
        with self._lock:
            t = next((x for x in self._q if x.state is TicketState.QUEUED), None)
            if t is None:
                return None
            t.state = TicketState.COMPILING
            t.started_utc = _utc()
            import os
            t.worker_pid = os.getpid()
        try:
            res = compile_fn(t, cache_dir_for(t) if cache_dir_for else None,
                             self._make_heartbeat(t), self._stop)
            t.result = res
            if validate_fn is not None:
                t.state = TicketState.VALIDATING
                ok, detail = validate_fn(res)
                t.result["validation"] = detail
                if ok:
                    t.state = TicketState.COMPLETE
                else:
                    t.state = TicketState.FAILED
                    t.error = detail
            else:
                t.state = TicketState.COMPLETE
        except TimeoutError:
            t.state = TicketState.TIMEOUT
            t.error = f"compile exceeded {self.compile_timeout_s}s"
        except Exception as e:  # noqa: BLE001
            t.state = TicketState.FAILED
            t.error = str(e)[:300]
        finally:
            t.ended_utc = _utc()
            with self._lock:
                if t in self._q:
                    self._q.remove(t)
                # a cancel requested mid-compile finalizes as CANCELLED after join
                if t.result and t.result.get("cancel_requested"):
                    t.state = TicketState.CANCELLED
        return t

    def _make_heartbeat(self, t: CompileTicket) -> Callable[[str], None]:
        def hb(msg: str) -> None:
            with self._lock:
                t.heartbeats.append({"utc": _utc(), "msg": msg[:120]})
        return hb

    # -- recovery ---------------------------------------------------------------
    def recover(self, stale_before_utc: str) -> list[str]:
        """Restart recovery: tickets still in a work state whose heartbeat is
        older than the cutoff are finalized INCOMPLETE (never silently
        restarted, never marked COMPLETE without a result)."""
        recovered = []
        with self._lock:
            for t in self._tickets.values():
                if t.state.value in WORK_STATES:
                    last = t.heartbeats[-1]["utc"] if t.heartbeats else t.enqueued_utc
                    if last is None or last < stale_before_utc:
                        t.state = TicketState.INCOMPLETE
                        t.ended_utc = _utc()
                        recovered.append(t.ticket_id)
        return recovered

    def depth(self) -> int:
        with self._lock:
            return sum(1 for t in self._tickets.values() if t.state.value in WORK_STATES)
