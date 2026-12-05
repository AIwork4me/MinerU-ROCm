"""FA00-B fault-state AMDGPU EP probe (production-construction).

Replicates the fin012_amdgpu_hook EP session construction exactly:
  register_execution_provider_library -> get_ep_devices -> add_provider_for_devices
  with the persistent MIGraphX cache_dir, SessionOptions-only (no providers=).
If registration or the executable-device probe fails, that failure IS the
fault-state signal. Identical script re-run post-reboot (FA00-D).
"""
import hashlib
import json
import pathlib
import subprocess
import time

import numpy as np
import onnxruntime as ort

OUT = r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\raw\probe_ep.json"
MODEL = (
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home\models"
    r"\MinerU-4_models_onnx\OCR\paddleocr\ch_PP-OCRv6_tiny_det_infer.onnx"
)
CACHE = r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\migx_cache"
SHAPE = (1, 3, 960, 960)


def main():
    res = {"ort_version": ort.__version__, "captured_local": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(MODEL, "rb") as f:
        res["model_sha256_16"] = hashlib.sha256(f.read()).hexdigest()[:16]

    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ep_dll = str(pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll")
    res["ep_dll"] = ep_dll

    # 1. register (same call as production hook)
    ort.register_execution_provider_library("AMDGPUExecutionProvider", ep_dll)
    devs = [d for d in ort.get_ep_devices() if d.ep_name == "AMDGPUExecutionProvider"]
    res["ep_devices"] = [str(d) for d in devs]
    if not devs:
        res["error"] = "no AMDGPU EP devices after registration"

    # 2. production session construction on the first device
    if devs:
        so = ort.SessionOptions()
        so.add_provider_for_devices([devs[0]], {"cache_dir": CACHE})
        t0 = time.perf_counter()
        sess = ort.InferenceSession(MODEL, so)
        res["session_init_s"] = round(time.perf_counter() - t0, 3)
        res["providers"] = sess.get_providers()

        name = sess.get_inputs()[0].name
        rng = np.random.RandomState(42)
        x = rng.randn(*SHAPE).astype(np.float32)
        for _ in range(3):
            sess.run(None, {name: x})
        ts = []
        for _ in range(20):
            t1 = time.perf_counter()
            sess.run(None, {name: x})
            ts.append(time.perf_counter() - t1)
        ts.sort()
        med = ts[len(ts) // 2]
        out = sess.run(None, {name: x})[0]
        res["input_shape"] = list(SHAPE)
        res["median_ms"] = round(med * 1000, 2)
        res["min_ms"] = round(ts[0] * 1000, 2)
        res["max_ms"] = round(ts[-1] * 1000, 2)
        res["output_digest_16"] = hashlib.sha256(out.tobytes()).hexdigest()[:16]
        res["reference_f03_warm_ms"] = "2-9 ms (F03 EP cache evidence)"

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
