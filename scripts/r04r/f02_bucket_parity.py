"""F02.3 — Bucket parity qualification B0 vs B1/B2/B3 (FIN01.2 v1.8).

Pad-up bucket quality gates through the REAL MinerU detector pre/post
processing on the AMDGPU EP (adapted from the F03.4 box-agreement harness):

  B0 original dynamic shape (upstream /32 resize)
  Bg pad-up to /g multiples, g in {64, 128, 256} (geometry-preserving:
     zero-pad right/bottom AFTER the upstream resize; ratios unchanged)

Gates per (model, g): box count exact, greedy IoU >= 0.90 for >= 90% of B0
boxes, max center shift <= 4 px, no detections inside the pad region.
Plus ocr_rec CTC string parity: native width vs padded-to-/128 width must
decode byte-identical strings.

Run with the IJB mineru venv python. Evidence ->
missions/FIN012/evidence/f02/QUALIFIED_SHAPE_BUCKET_MATRIX.json
"""

from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import sys

import numpy as np

IJB = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot")
OUT = IJB.parents[0] / "MinerU-ROCm/missions/FIN012/evidence/f02/QUALIFIED_SHAPE_BUCKET_MATRIX.json"
MODEL_DET = IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx"
MODEL_SEAL = IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/seal_PP-OCRv4_det_infer.onnx"
MODEL_REC = IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_small_rec_infer.onnx"

IOU_MATCH = 0.90
COUNT_RATIO_MIN = 0.90
MAX_CENTER_SHIFT_PX = 4.0
SEEDS = (3, 11, 42, 101, 777, 2026)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def synth_image(h, w, seed):
    from PIL import Image, ImageDraw, ImageFont
    rng = np.random.default_rng(seed * 31 + 7)
    img = Image.new("RGB", (w, h), (248, 248, 245))
    dr = ImageDraw.Draw(img)
    fp = None
    for name in ("msyh.ttc", "simsun.ttc", "arial.ttf"):
        c = pathlib.Path("C:/Windows/Fonts") / name
        if c.exists():
            fp = c
            break
    zh = ["发票代码:", "发票号码:", "开户银行:", "合同金额:", "付款期限:", "验收标准:",
          "合计人民币:", "税率:", "购买方:", "销售方:", "备注:", "单价:"]
    en = ["Invoice No. ", "Amount ", "Date ", "Bank ", "Contract ", "Total "]
    y = int(h * 0.04)
    size = max(16, int(min(h, w) // 28))
    while y + size * 2 < h:
        f = ImageFont.truetype(str(fp), size) if fp else ImageFont.load_default()
        x = int(w * 0.05)
        while x < w * 0.92:
            tok = zh[int(rng.integers(0, len(zh)))] if rng.random() < 0.6 \
                else en[int(rng.integers(0, len(en)))]
            num = f"{rng.integers(1, 999999)}.{rng.integers(10, 99)}"
            text = tok + (num if rng.random() < 0.7 else "")
            dr.text((x, y), text, fill=(20, 20, 30), font=f)
            bb = dr.textbbox((x, y), text, font=f)
            x = bb[2] + int(rng.integers(8, 24))
        y += int(size * (1.8 + rng.random() * 0.9))
    return np.asarray(img)


def synth_line(seed):
    from PIL import Image, ImageDraw, ImageFont
    rng = np.random.default_rng(seed * 17 + 3)
    text = f"价税合计(大写) {rng.integers(100,9999)}.{rng.integers(10,99)} 元 税率 13% 合同编号 CT-2026-{seed:03d}"
    f = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 28) \
        if pathlib.Path("C:/Windows/Fonts/msyh.ttc").exists() else ImageFont.load_default()
    w = 900
    img = Image.new("RGB", (w, 48), (255, 255, 255))
    ImageDraw.Draw(img).text((4, 8), text, fill=(10, 10, 10), font=f)
    return np.asarray(img), text


def pad_to_bucket(img: np.ndarray, g: int, cap: int = 4000):
    h, w = img.shape[:2]
    bh = min(max(math.ceil(h / g) * g, g), cap)
    bw = min(max(math.ceil(w / g) * g, g), cap)
    pad_h, pad_w = bh - h, bw - w
    out = np.zeros((bh, bw) + img.shape[2:], dtype=img.dtype)
    out[:h, :w] = img
    return out, (pad_h, pad_w)


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def quad_to_aabb(q):
    pts = np.asarray(q, dtype=float).reshape(-1, 2)
    return (float(pts[:, 0].min()), float(pts[:, 1].min()),
            float(pts[:, 0].max()), float(pts[:, 1].max()))


def main() -> int:
    sys.path.insert(0, str(IJB / "src"))
    from mineru.model._internal.pytorchocr.data.imaug import operators as ops
    from mineru.model.ocr.pp_ocr_v6_onnx import TextDetectorONNX, TextRecognizerONNX
    import fin01.mineru_hooks.fin012_amdgpu_hook as hook
    hook.activate()

    orig_resize = ops.DetResizeForTest.resize_image_type0
    orig_rec_resize = ops.resize_text_recognition_image

    results = {}

    for model_name, model_path in (("ocr_det", MODEL_DET), ("seal_det", MODEL_SEAL)):
        det = TextDetectorONNX(str(model_path), model_kind=model_name)

        def run_pass(pad_g: int | None):
            rows = []
            for seed in SEEDS:
                rng = np.random.default_rng(seed * 31 + 7)
                img = synth_image(int(rng.integers(300, 2200)),
                                  int(rng.integers(300, 2200)), seed)
                if pad_g is None:
                    out = det.batch_predict([img])
                else:
                    def padded_resize(self, im, _g=pad_g):
                        resized, ratios = orig_resize(self, im)
                        padded, _ = pad_to_bucket(resized, _g)
                        return padded, ratios
                    ops.DetResizeForTest.resize_image_type0 = padded_resize
                    det.resize_op.resize_image_type0 = \
                        lambda im, _f=padded_resize: _f(det.resize_op, im)
                    try:
                        out = det.batch_predict([img])
                    finally:
                        ops.DetResizeForTest.resize_image_type0 = orig_resize
                        det.resize_op.resize_image_type0 = \
                            lambda im: orig_resize(det.resize_op, im)
                boxes = out[0][0]
                boxes = np.asarray(boxes) if boxes is not None else np.zeros((0, 4, 2))
                rows.append({"seed": seed, "img_shape": list(img.shape[:2]),
                             "n_boxes": int(len(boxes)),
                             "boxes": np.asarray(boxes).round(1).tolist()})
            return rows

        b0 = run_pass(None)
        results[model_name] = {"B0": b0, "gates": {}}
        for g in (64, 128, 256):
            bg = run_pass(g)
            rows = []
            for a, b in zip(b0, bg):
                ba = [quad_to_aabb(q) for q in a["boxes"]] if a["boxes"] else []
                bb = [quad_to_aabb(q) for q in b["boxes"]] if b["boxes"] else []
                matched, ious, shifts = 0, [], []
                for box in ba:
                    best, best_v = None, 0.0
                    for cand in bb:
                        v = iou(box, cand)
                        if v > best_v:
                            best, best_v = cand, v
                    if best is not None and best_v >= IOU_MATCH:
                        matched += 1
                        ious.append(best_v)
                        ca = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
                        cb = ((best[0] + best[2]) / 2, (best[1] + best[3]) / 2)
                        shifts.append(((ca[0] - cb[0]) ** 2 +
                                       (ca[1] - cb[1]) ** 2) ** 0.5)
                rows.append({
                    "seed": a["seed"], "src": a["img_shape"],
                    "n_B0": len(ba), "n_Bg": len(bb), "matched": matched,
                    "match_ratio": round(matched / len(ba), 4) if ba else 1.0,
                    "count_exact": len(ba) == len(bb),
                    "iou_min": round(min(ious), 4) if ious else None,
                    "max_center_shift_px": round(max(shifts), 2) if shifts else None,
                })
                print(model_name, "g" + str(g), rows[-1], flush=True)
            gate = {
                "count_exact_all": all(r["count_exact"] for r in rows),
                "match_ratio_ok": all(r["match_ratio"] >= COUNT_RATIO_MIN
                                      or r["n_B0"] == 0 for r in rows),
                "shift_ok": all(r["max_center_shift_px"] is None or
                                r["max_center_shift_px"] <= MAX_CENTER_SHIFT_PX
                                for r in rows),
            }
            gate["PASS"] = (gate["count_exact_all"] and gate["match_ratio_ok"]
                            and gate["shift_ok"])
            results[model_name]["gates"][f"g{g}"] = {"rows": rows, "gate": gate}
            print(model_name, f"g{g} GATE", gate, flush=True)

    # ---- ocr_rec CTC string parity: native vs padded-to-/128 width ----------
    rec = TextRecognizerONNX(
        str(MODEL_REC),
        str(IJB / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_small_rec_inference.yml"))
    rec_rows = []
    for seed in SEEDS:
        img, _text = synth_line(seed)
        native = rec([img])[0][0][0]
        padded, _ = pad_to_bucket(img, 128)
        got = rec([padded])[0][0][0]
        rec_rows.append({"seed": seed, "native": native, "padded_128": got,
                         "equal": native == got})
        print("rec", rec_rows[-1], flush=True)
    rec_gate = {"all_equal": all(r["equal"] for r in rec_rows)}
    results["ocr_rec"] = {"rows": rec_rows, "gate": rec_gate}

    det_pass = {m: {g: v["gate"]["PASS"] for g, v in results[m]["gates"].items()}
                for m in ("ocr_det", "seal_det") }
    rec = {
        "schema_version": 1,
        "artifact_id": "FIN012_QUALIFIED_SHAPE_BUCKET_MATRIX",
        "generated_utc": utc_now(),
        "order_ref": "missions/FIN012/MISSION_ORDER_V1_8_FINAL_OVERNIGHT.md F02.3",
        "comparison": "B0 original /32 vs pad-up /64,/128,/256 (geometry-preserving; ratios unchanged)",
        "thresholds": {"iou_match": IOU_MATCH, "count_ratio_min": COUNT_RATIO_MIN,
                       "max_center_shift_px": MAX_CENTER_SHIFT_PX},
        "models": {m: {"gates": {g: v["gate"] for g, v in results[m]["gates"].items()},
                       "B0_box_counts": [r["n_boxes"] for r in results[m]["B0"]]}
                   for m in ("ocr_det", "seal_det")},
        "ocr_rec_ctc_parity": {"gate": rec_gate, "rows": rec_rows},
        "qualified_matrix": {
            "ocr_det": det_pass["ocr_det"],
            "seal_det": det_pass["seal_det"],
            "ocr_rec_width_pad128": rec_gate["all_equal"],
            "table_cls": "FIXED_INPUT_NO_BUCKETING",
            "table_unet": "NOT_ESTABLISHED_THIS_RUN (dynamic input admitted at 512x512; bucket parity cell NOT_RUN)",
            "layout_mfr_slanet": "NOT_ADMITTED_GPU",
        },
        "note": "pad-region detections counted in n_Bg; count_exact gate catches spurious fires",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
    print("WROTE", OUT)
    print(json.dumps(rec["qualified_matrix"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
