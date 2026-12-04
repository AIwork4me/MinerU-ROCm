"""R04R-06 — real input-shape distribution over the legal dev corpus (CPU-only).

Ground truth chain (all read from the ACTUAL installed stack, not assumed):
  docvortex DEFAULT_PDF_IMAGE_DPI = 200              (page render DPI)
  mineru pytorch_paddle.py: det_limit_type='min', limit_side_len=960, max 4000
  pytorchocr operators.DetResizeForTest.resize_image_type0: min-limit upscale,
  max-4000 clamp, then round-to-NEAREST multiple of 32 (production default;
  the /128 ceil snap is opt-in and failed the F03.4 box gate).

For every page of every synthetic dev PDF (120 docs, legal corpus):
  render pixel dims -> det resize math -> model input shape (h, w).

Emits per-page rows + distribution stats under three vocabularies:
  V32  (production /32 round-nearest)
  V128 (/128 ceil-up - the disclosed snap variant)
  bucket granularities g in {32,64,128,256} with PAD-UP semantics
  (bucket = ceil(dim/g)*g) for finite-bucket design comparison.
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import math
import pathlib
import sys

import pypdfium2 as pdfium

REPO = pathlib.Path(__file__).resolve().parents[2]
DOCS = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001\dev_docs\synthetic\w04")
OUT = REPO / "missions/FIN012/evidence/f02/F02_SHAPE_DISTRIBUTION_W04.json"

DPI = 200
SCALE = DPI / 72.0


def det_resize(h: int, w: int, limit: int = 960, maxside: int = 4000,
               snap: int = 32, mode: str = "round"):
    ratio = 1.0
    if min(h, w) < limit:
        ratio = float(limit) / (h if h < w else w)
    rh, rw = int(h * ratio), int(w * ratio)
    if max(rh, rw) > maxside:
        ratio = float(maxside) / max(rh, rw)
        rh, rw = int(rh * ratio), int(rw * ratio)
    if mode == "round":
        rh = max(round(rh / snap) * snap, snap)
        rw = max(round(rw / snap) * snap, snap)
    else:  # ceil-up
        rh = max(math.ceil(rh / snap) * snap, snap)
        rw = max(math.ceil(rw / snap) * snap, snap)
    return rh, rw


def bucket_ceil(v: int, g: int) -> int:
    return max(math.ceil(v / g) * g, g)


def main() -> int:
    pdfs = sorted(DOCS.rglob("*.pdf"))
    pages = []  # (doc, page_idx, rh_px, rw_px, shape32)
    for p in pdfs:
        try:
            doc = pdfium.PdfDocument(str(p))
            for i in range(len(doc)):
                page = doc[i]
                w_pt, h_pt = page.get_size()
                rot = page.get_rotation() % 360
                # render dims as pdfium produces them at SCALE
                rh_px = int(round(h_pt * SCALE))
                rw_px = int(round(w_pt * SCALE))
                if rot in (90, 270):
                    rh_px, rw_px = rw_px, rh_px
                s32 = det_resize(rh_px, rw_px, snap=32, mode="round")
                pages.append((p.stem, i, rh_px, rw_px, s32))
            doc.close()
        except Exception as e:  # noqa: BLE001
            pages.append((p.stem, -1, 0, 0, ("ERR", str(e)[:40])))
    ok = [r for r in pages if r[4][0] != "ERR"]

    dist32 = collections.Counter(r[4] for r in ok)
    dist128 = collections.Counter(det_resize(r[2], r[3], snap=128, mode="ceil") for r in ok)

    buckets = {}
    for g in (32, 64, 128, 256):
        c = collections.Counter((bucket_ceil(r[4][0], g), bucket_ceil(r[4][1], g)) for r in ok)
        waste = []
        for r in ok:
            bh, bw = bucket_ceil(r[4][0], g), bucket_ceil(r[4][1], g)
            waste.append(1.0 - (r[4][0] * r[4][1]) / (bh * bw))
        buckets[g] = {
            "unique_buckets": len(c),
            "top8": [{"shape": list(k), "pages": v} for k, v in c.most_common(8)],
            "mean_pad_waste_frac": round(sum(waste) / len(waste), 4) if waste else None,
            "coverage_top16_frac": round(sum(v for _, v in c.most_common(16)) / max(1, len(ok)), 4),
        }

    rec = {
        "schema_version": 1,
        "artifact_id": "FIN012_ROOT04_SHAPE_DISTRIBUTION",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "order_ref": "missions/FIN012/MISSION_ORDER_V1_6_AMENDMENT.md R04R-06",
        "corpus": {"root": str(DOCS), "pdfs": len(pdfs), "pages": len(ok),
                   "errors": len(pages) - len(ok)},
        "resize_contract": {
            "render_dpi": DPI,
            "det_limit_type": "min (mineru pytorch_paddle.py:74)",
            "det_limit_side_len": 960,
            "det_max_side_limit": 4000,
            "snap": "round-to-nearest /32 (production default; /128 ceil snap is opt-in FIN012_DET_SNAP_128=1, failed F03.4 IoU gate)"
        },
        "v32_production": {
            "unique_shapes": len(dist32),
            "top12": [{"shape": list(k), "pages": v} for k, v in dist32.most_common(12)],
            "singletons": sum(1 for v in dist32.values() if v == 1),
            "note": "every unique shape here = one cold MIGraphX compile (~65-88 s first inference on cache miss, R04R-04 arm A)"
        },
        "v128_ceil_snap_variant": {
            "unique_shapes": len(dist128),
            "top8": [{"shape": list(k), "pages": v} for k, v in dist128.most_common(8)],
            "note": "geometry-altering (resize ratio change) - failed F03.4 box gate; listed for comparison only"
        },
        "pad_up_bucket_granularities": buckets,
        "per_page_rows": [{"doc": d, "page": i, "render_h": rh, "render_w": rw,
                           "shape32": list(s)} for d, i, rh, rw, s in ok],
        "fixed_shape_components_note": "table cls / table unet inputs are fixed-size in MinerU 4.2.3 (MODEL_LOCK graph notes); ocr_rec dynamic width deferred to its own inventory (unbounded vocab by design)",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(f"pdfs={len(pdfs)} pages={len(ok)} v32_unique={len(dist32)} "
          f"v128_unique={len(dist128)} buckets=" + ",".join(f"g{g}:{buckets[g]['unique_buckets']}" for g in (32, 64, 128, 256)))
    print("top v32:", dist32.most_common(6))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
