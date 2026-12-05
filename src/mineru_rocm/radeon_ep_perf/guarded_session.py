# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""GuardedSession — per-inference EP/CPU dispatch over the admission guard.

Wraps an ONNX Runtime model invocation so that EVERY actual run consults the
RuntimeAdmissionGuard with the concrete input tensor shape and precision:

  admissible (measured cell, VALID verdict)
      -> EP session created against the verdict's OWN cache namespace
  review-pending / unknown shape
      -> CPU session (explicit, recorded)

Sessions are created lazily and cached per route+namespace, so a model never
holds GPU resources for shapes it is not admitted for... a single process
still hosts both sessions; namespace disjointness (never sharing an EP cache
directory between Full and Skip verdicts) is enforced by the guard.

The wrapper speaks the subset of the ORT InferenceSession API that MinerU
model runtime uses (run / get_providers); anything else is delegated.
"""
from __future__ import annotations

import numpy as _np
from typing import Callable, Optional

from .runtime_guard import Admission, RuntimeAdmissionGuard, ROUTE_CPU, ROUTE_EP

_DTYPES = {_np.dtype("float32"): "fp32", _np.dtype("float16"): "fp16",
           _np.dtype("int64"): "int64", _np.dtype("int32"): "int32",
           _np.dtype("uint8"): "uint8", _np.dtype("int8"): "int8"}


def bucket_and_precision(feed: dict) -> Optional[tuple[tuple[int, int], str]]:
    """Derive ((H, W), precision) from the first input tensor.

    NCHW (rank 4): (shape[2], shape[3]). Rank 3 (CHW without batch):
    (shape[1], shape[2]). Other ranks are not admission-shaped (returns
    None -> caller must route CPU and record UNDEF).
    """
    for name in (sorted(feed) if len(feed) > 1 else list(feed)):
        arr = feed.get(name)
        if arr is None:
            continue
        shape = getattr(arr, "shape", None)
        dtype = getattr(arr, "dtype", None)
        if not shape or dtype is None:
            continue
        prec = _DTYPES.get(_np.dtype(dtype), str(_np.dtype(dtype)))
        if len(shape) == 4:
            return (int(shape[2]), int(shape[3])), prec
        if len(shape) == 3:
            return (int(shape[1]), int(shape[2])), prec
        return None
    return None


class GuardedSession:
    """Session-like dispatcher enforcing per-inference admission."""

    def __init__(self, guard: RuntimeAdmissionGuard, model_name: str,
                 model_sha256_16: str,
                 cpu_factory: Callable[[], object],
                 ep_factory: Callable[[str], object],
                 on_decision: Optional[Callable[[Admission], None]] = None):
        self._guard = guard
        self._model = model_name
        self._sha16 = model_sha256_16
        self._cpu_factory = cpu_factory
        self._ep_factory = ep_factory      # ep_factory(cache_namespace) -> session
        self._on_decision = on_decision
        self._cpu: Optional[object] = None
        self._ep_by_ns: dict[str, object] = {}
        self.routes: list[dict] = []       # evidence trail

    # -- dispatch -------------------------------------------------------------
    def run(self, output_names, input_feed, *args, **kwargs):
        bp = bucket_and_precision(input_feed)
        if bp is None:
            adm = None
        else:
            bucket, precision = bp
            adm = self._guard.admit(self._model, bucket, precision,
                                    self._sha16)
        if adm is not None and adm.route == ROUTE_EP:
            sess = self._ep_by_ns.get(adm.cache_namespace)
            if sess is None:
                sess = self._ep_factory(adm.cache_namespace)
                self._ep_by_ns[adm.cache_namespace] = sess
                self.routes.append({"route": ROUTE_EP, "ns": adm.cache_namespace,
                                    "bucket": list(adm.bucket)})
        else:
            if self._cpu is None:
                self._cpu = self._cpu_factory()
                self.routes.append({"route": ROUTE_CPU, "ns": None,
                                    "bucket": list(adm.bucket) if adm else "undef"})
            sess = self._cpu
        if self._on_decision is not None:
            try:
                self._on_decision(adm)
            except Exception:  # noqa: BLE001 - evidence hook never blocks
                pass
        return sess.run(output_names, input_feed, *args, **kwargs)

    # -- introspection passthrough ---------------------------------------------
    def _any_session(self):
        if self._ep_by_ns:
            return next(iter(self._ep_by_ns.values()))
        if self._cpu is None:
            self._cpu = self._cpu_factory()
            self.routes.append({"route": ROUTE_CPU, "ns": None,
                                "bucket": "introspection"})
        return self._cpu

    def get_providers(self):
        if self._ep_by_ns:
            return [ROUTE_EP]
        return [ROUTE_CPU]

    def get_inputs(self):
        return self._any_session().get_inputs()

    def get_outputs(self):
        return self._any_session().get_outputs()

    def get_provider_options(self):
        return self._any_session().get_provider_options()

    def end_profiling(self):
        return self._any_session().end_profiling()

    def get_modelmeta(self):
        return self._any_session().get_modelmeta()

    def input_names(self):
        return [i.name for i in self.get_inputs()]

    def __getattr__(self, name):
        """Delegate any other ORT session attribute (e.g. get_metadata,
        io_binding) to a concrete session; metadata is model-level and
        identical across CPU/EP sessions of the same file."""
        if name.startswith("_"):
            raise AttributeError(name)
        return getattr(self.__dict__["_any_session"](), name)

    def get_session_admissions(self) -> list[str]:
        """Human-readable route evidence for service status surfaces."""
        import pathlib
        out = []
        for r in self.routes:
            ns = pathlib.PurePath(r["ns"]).name if r.get("ns") else ""
            out.append(f"{r['route']}@{r['bucket']}" + (f" ns={ns}" if ns else ""))
        return out
