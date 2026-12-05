# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""ShapePlanner — raw input shape -> production bucket (F04.3).

Implements the pad-up transform family frozen in
ROOT04_PRODUCTION_BUCKET_CONFIG.json (geometry-preserving pad-up, NOT the
resize-snap variant that failed the F03.4 IoU gate):
  detection models (ocr_det, seal_det): pad-up to /N multiples, crop the
  output map back to the /32 geometry region, ratio contract unchanged;
  recognition (ocr_rec): width pad-up within [320, 2560] at h=48 (upstream
  already zero-pads width — CTC-benign per parity gate);
  fixed models (table_cls, table_unet): identity.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Optional


class BucketKind(str, Enum):
    DYNAMIC_PADUP = "dynamic_padup"
    REC_WIDTH_PADUP = "rec_width_padup"
    FIXED = "fixed"


@dataclass(frozen=True)
class ShapePlan:
    model: str
    raw_shape: tuple[int, int]          # (h, w) entering the model today
    bucket_shape: tuple[int, int]       # padded shape actually compiled
    bucket_kind: BucketKind
    granularity: int
    pad_h: int
    pad_w: int
    crop_back: tuple[int, int]          # output-map region carrying real content
    transform_note: str


class ShapePlanner:
    """Plans shape routing; pad-up bucketing is DISABLED BY DEFAULT.

    F02.3 verdict (2026-12-05): pad-up FAILED every preregistered parity gate
    on this EP build (det box shifts > 4px / lost boxes; rec CTC decode
    corruption). Exact-shape inventories are the only qualified mitigation;
    enable_pad_up() requires an explicit override + evidence reference."""

    DET_MAX_SIDE = 4000
    DET_GRANULARITY = 128               # NOT_QUALIFIED (F02.3 gates failed)
    PAD_UP_QUALIFIED = False
    REC_HEIGHT = 48
    REC_WIDTH_MIN = 320
    REC_WIDTH_MAX = 2560
    REC_GRANULARITY = 128

    def __init__(self, granularity_det: int = 128, granularity_rec: int = 128,
                 admitted_fixed: Optional[dict[str, tuple[int, int]]] = None,
                 enable_pad_up: bool = False, pad_up_evidence_ref: str = ""):
        self.g_det = granularity_det
        self.g_rec = granularity_rec
        self.admitted_fixed = dict(admitted_fixed or {})
        self.pad_up = enable_pad_up and bool(pad_up_evidence_ref)
        if enable_pad_up and not self.pad_up:
            raise ValueError("pad-up bucketing NOT_QUALIFIED (F02.3 gates failed "
                             "2026-12-05); explicit evidence reference required")

    # -- detection (ocr_det, seal_det) ------------------------------------
    def plan_det(self, model: str, h: int, w: int) -> ShapePlan:
        if not self.pad_up:
            # qualified route: EXACT shape (R04R-07 inventory semantics)
            if h <= 0 or w <= 0:
                raise ValueError(f"{model}: degenerate shape {(h, w)}")
            if max(h, w) > self.DET_MAX_SIDE:
                raise ValueError(f"{model}: side beyond pipeline cap")
            return ShapePlan(model=model, raw_shape=(h, w), bucket_shape=(h, w),
                             bucket_kind=BucketKind.DYNAMIC_PADUP, granularity=1,
                             pad_h=0, pad_w=0, crop_back=(h, w),
                             transform_note="EXACT shape (pad-up NOT_QUALIFIED per F02.3)")
        if h <= 0 or w <= 0:
            raise ValueError(f"{model}: degenerate shape {(h, w)}")
        if max(h, w) > self.DET_MAX_SIDE:
            raise ValueError(
                f"{model}: side {max(h, w)} exceeds det max {self.DET_MAX_SIDE}; "
                "input violates the pipeline contract (refuse, never silent-resize)")
        # cap 4000 semantics frozen in ROOT04_PRODUCTION_BUCKET_CONFIG: buckets
        # are /N-aligned where possible and clamp at the cap (the prewarm
        # inventory legitimately contains 4000px non-aligned buckets)
        bh = min(max(math.ceil(h / self.g_det) * self.g_det, self.g_det), self.DET_MAX_SIDE)
        bw = min(max(math.ceil(w / self.g_det) * self.g_det, self.g_det), self.DET_MAX_SIDE)
        return ShapePlan(model=model, raw_shape=(h, w), bucket_shape=(bh, bw),
                         bucket_kind=BucketKind.DYNAMIC_PADUP, granularity=self.g_det,
                         pad_h=bh - h, pad_w=bw - w,
                         crop_back=self._crop_back_det(h, w),
                         transform_note="zero-pad right/bottom; crop output map to /32 geometry region; ratios unchanged")

    @staticmethod
    def _crop_back_det(h: int, w: int) -> tuple[int, int]:
        # detection heads output /32 maps of the (already /32-snapped) input
        return (math.ceil(h / 32), math.ceil(w / 32))

    # -- recognition -------------------------------------------------------
    def plan_rec(self, width: int, height: int = 48) -> ShapePlan:
        if height != self.REC_HEIGHT:
            raise ValueError(f"ocr_rec height must be {self.REC_HEIGHT}, got {height}")
        if width <= 0:
            raise ValueError(f"ocr_rec: degenerate width {width}")
        if not self.pad_up:
            # qualified route (F02.3): EXACT width - width pad-up corrupts CTC
            # decoding (e.g. 价税合计 -> 价社合计大)50993... on this EP build)
            if width > self.REC_WIDTH_MAX:
                raise ValueError(
                    f"ocr_rec width {width} exceeds admitted max "
                    f"{self.REC_WIDTH_MAX}; explicit route required")
            return ShapePlan(model="ocr_rec", raw_shape=(height, width),
                             bucket_shape=(height, width),
                             bucket_kind=BucketKind.FIXED, granularity=1,
                             pad_h=0, pad_w=0, crop_back=(height, width),
                             transform_note="EXACT width (rec pad-up NOT_QUALIFIED per F02.3 CTC corruption)")
        bw = max(math.ceil(width / self.g_rec) * self.g_rec, self.REC_WIDTH_MIN)
        bw = min(bw, self.REC_WIDTH_MAX)
        if bw < width:
            raise ValueError(f"ocr_rec width {width} exceeds admitted max {self.REC_WIDTH_MAX}; explicit route required")
        return ShapePlan(model="ocr_rec", raw_shape=(height, width),
                         bucket_shape=(height, bw),
                         bucket_kind=BucketKind.REC_WIDTH_PADUP, granularity=self.g_rec,
                         pad_h=0, pad_w=bw - width, crop_back=(height, width),
                         transform_note="extends the existing upstream zero pad; CTC treats trailing blanks as no-label (parity-gated)")

    # -- fixed -------------------------------------------------------------
    def plan_fixed(self, model: str, h: int, w: int) -> ShapePlan:
        admitted = self.admitted_fixed.get(model)
        if admitted is None:
            raise ValueError(f"{model}: no admitted fixed shape on record; refusing (order: no silent fallback)")
        if (h, w) != admitted:
            raise ValueError(f"{model}: shape {(h, w)} != admitted fixed {admitted}")
        return ShapePlan(model=model, raw_shape=(h, w), bucket_shape=(h, w),
                         bucket_kind=BucketKind.FIXED, granularity=1,
                         pad_h=0, pad_w=0, crop_back=(h, w),
                         transform_note="fixed input; identity")

    def plan(self, model: str, h: int, w: int) -> ShapePlan:
        if model in ("ocr_det", "seal_det"):
            return self.plan_det(model, h, w)
        if model == "ocr_rec":
            return self.plan_rec(w, h)
        return self.plan_fixed(model, h, w)
