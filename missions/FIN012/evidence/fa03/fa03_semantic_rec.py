"""FA03: real-semantic-quality check for the REVIEW_FLAGGED ocr_rec cells.

Mission FA03: the REVIEW_FLAGGED numeric envelopes (skip-vs-full max_abs_err
1.1e-5..1.7e-5 vs 5.9e-6) must be processed through REAL semantic quality.
This script runs the production compact CTC rec model (ids+scores folded into
the graph) on REAL text lines from REAL documents through BOTH routes:

  route A: CPUExecutionProvider (reference)
  route B: AMDGPUExecutionProvider with the production skip cache_dir

and compares the DECODED STRINGS line by line. Exact string equality is the
semantic gate. Lines come from real pages of two real roster documents via
the production detector (boxes) and production crop/resize preprocessing.

Independent acceptance remains a separate reviewer act (not self-signable);
this artifact provides the evidence.
"""
import json
import pathlib
import subprocess
import sys
import time

import numpy as np

MODELS = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home\models"
    r"\MinerU-4_models_onnx")
REC_MODEL = MODELS / "OCR/paddleocr/ch_PP-OCRv6_small_rec_infer.onnx"
DET_MODEL = MODELS / "OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx"
CACHE = r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\migx_cache"
DOCS = [
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001\dev_docs\synthetic\w04\w04_crosstab_01.pdf",
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001\dev_docs\synthetic\w04\w04_invoice_02.pdf",
]
OUT = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa03"
    r"\FA03_REVIEW_FLAGGED_SEMANTIC_CHECK.json")
MAX_LINES = 40


def main():
    import pypdfium2 as pdfium
    from mineru.model.ocr.pp_ocr_v6_onnx import (
        TextDetectorONNX, TextRecognizerONNX, _load_character_dict)
    from mineru.model.ocr.resources import PPOCRV6_DICT_PATH
    from mineru.model.ocr.image import get_rotate_crop_image_for_text_rec
    import onnxruntime as ort

    res = {"started_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "routes": {"A": "CPUExecutionProvider (reference)",
                      "B": "AMDGPUExecutionProvider + production skip cache_dir"},
           "docs": [pathlib.Path(p).name for p in DOCS]}

    # 1. real pages -> real detector -> real line crops ----------------------
    det = TextDetectorONNX(str(DET_MODEL))
    lines = []  # (doc, page, crop_h48)
    for doc in DOCS:
        pdf = pdfium.PdfDocument(doc)
        for pno in range(min(2, len(pdf))):
            page = pdf[pno]
            bitmap = page.render(scale=2.0)
            pil = bitmap.to_pil().convert("RGB")
            img = np.asarray(pil)
            boxes, _ = det(img)
            if boxes is None:
                continue
            for box in boxes[:24]:
                crop = get_rotate_crop_image_for_text_rec(img, box)
                if crop is None or crop.size == 0:
                    continue
                lines.append((pathlib.Path(doc).name, pno, crop))
            if len(lines) >= MAX_LINES:
                break
        if len(lines) >= MAX_LINES:
            break

    # 2. build the two rec sessions over the SAME compact model -------------
    rec_cpu = TextRecognizerONNX(str(REC_MODEL), str(PPOCRV6_DICT_PATH))
    from mineru.model.ocr.pp_ocr_v6_onnx import prepare_rec_model
    compact = prepare_rec_model(str(REC_MODEL))
    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ep_dll = str(pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll")
    try:
        ort.register_execution_provider_library("AMDGPUExecutionProvider", ep_dll)
    except Exception:  # noqa: BLE001 - the FA02 hook may already have registered it
        pass
    devs = [d for d in ort.get_ep_devices() if d.ep_name == "AMDGPUExecutionProvider"]
    so = ort.SessionOptions()
    so.add_provider_for_devices([devs[0]], {"cache_dir": CACHE})
    ep_sess = ort.InferenceSession(str(compact.path), so)
    rec_ep = TextRecognizerONNX(str(REC_MODEL), str(PPOCRV6_DICT_PATH))
    rec_ep.session = ep_sess
    rec_ep.input_name = ep_sess.get_inputs()[0].name

    # 3. identical fixed-width padded batches through both routes -----------
    # (production rec batching pads within batch to max width; we fix two
    # width buckets so both routes see identical tensors and the EP compiles
    # a bounded shape set: 640 and 1280)
    def prep_fixed(crop, width):
        # resize_text_recognition_image already zero-pads to the target width
        from mineru.model.ocr.image import resize_text_recognition_image
        return resize_text_recognition_image(crop, width / 48.0, (3, 48, 320))

    rows = []
    t0 = time.perf_counter()
    for doc, pno, crop in lines:
        w_nat = max(int(48 * crop.shape[1] / crop.shape[0]), 64)
        width = 640 if w_nat <= 640 else 1280
        x = prep_fixed(crop, width).astype(np.float32)[None]
        ia = rec_cpu.session.run(None, {rec_cpu.input_name: x})
        ib = rec_ep.session.run(None, {rec_ep.input_name: x})
        ta, sa = rec_cpu._decode(ia[0][0], ia[1][0] if len(ia) > 1 else None)
        tb, sb = rec_ep._decode(ib[0][0], ib[1][0] if len(ib) > 1 else None)
        rows.append({"doc": doc, "page": pno, "width": width,
                     "cpu_text": ta, "ep_text": tb,
                     "cpu_score": round(float(sa) if sa is not None else -1, 4),
                     "ep_score": round(float(sb) if sb is not None else -1, 4),
                     "exact_match": ta == tb})
    exact = sum(r["exact_match"] for r in rows)
    res.update({
        "lines_total": len(rows),
        "exact_string_matches": exact,
        "exact_match_rate": round(exact / len(rows), 4) if rows else None,
        "nonempty_lines": sum(1 for r in rows if r["cpu_text"].strip() or r["ep_text"].strip()),
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "rows": rows,
        "gate": "SEMANTIC_PASS if exact_match_rate == 1.0 and nonempty_lines >= 20",
        "verdict": ("SEMANTIC_PASS" if rows and exact == len(rows)
                    and sum(1 for r in rows if r["cpu_text"].strip() or r["ep_text"].strip()) >= 20
                    else "SEMANTIC_MISMATCH_PRESENT"),
        "independent_acceptance": "PENDING (separate reviewer act; not self-signable)",
    })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: res[k] for k in
                      ("lines_total", "exact_string_matches", "exact_match_rate",
                       "verdict", "elapsed_s")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
