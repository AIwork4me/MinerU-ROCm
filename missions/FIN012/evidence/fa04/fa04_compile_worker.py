"""FA04-E compile worker: REAL AMDGPU-EP compile of an unplanned shape, run as
an isolated process (the only reliable kill path for uninterruptible native
MIGraphX compiles). Writes heartbeats to a file and a result JSON; exits 0 on
success. Killed externally for timeout/cancel/cleanup scenarios."""
import json
import pathlib
import subprocess
import sys
import time

import numpy as np


def main():
    model_path, h, w, cache_dir, hb_path, out_path = sys.argv[1:7]
    h, w = int(h), int(w)
    hb_file = pathlib.Path(hb_path)
    out_file = pathlib.Path(out_path)

    def hb(msg):
        hb_file.write_text(json.dumps({"t": time.time(), "msg": msg}) + "\n", encoding="utf-8")

    hb("worker-start")
    import onnxruntime as ort
    loc = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    ep_dll = str(pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll")
    try:
        ort.register_execution_provider_library("AMDGPUExecutionProvider", ep_dll)
    except Exception:  # noqa: BLE001 - already registered in this process tree
        pass
    hb("ep-registered")
    devs = [d for d in ort.get_ep_devices() if d.ep_name == "AMDGPUExecutionProvider"]
    so = ort.SessionOptions()
    so.add_provider_for_devices([devs[0]], {"cache_dir": cache_dir})
    t0 = time.perf_counter()
    sess = ort.InferenceSession(model_path, so)
    hb(f"session-created {time.perf_counter()-t0:.1f}s")
    name = sess.get_inputs()[0].name
    rng = np.random.RandomState(7)
    x = rng.randn(1, 3, h, w).astype(np.float32)
    t1 = time.perf_counter()
    out = sess.run(None, {name: x})[0]   # unplanned shape -> real MIGraphX compile
    infer_s = time.perf_counter() - t1
    import hashlib
    res = {"ok": True, "shape": [h, w], "first_inference_s": round(infer_s, 2),
           "providers": sess.get_providers(),
           "digest16": hashlib.sha256(out.tobytes()).hexdigest()[:16],
           "pid": __import__("os").getpid()}
    out_file.write_text(json.dumps(res), encoding="utf-8")
    hb("worker-done")
    print(json.dumps(res))


if __name__ == "__main__":
    main()
