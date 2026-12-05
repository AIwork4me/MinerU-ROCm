"""FA00-B fault-state GPU probe: HIP kernel / memcpy / GEMM via torch-rocm.

Fixed inputs and fixed iteration counts; identical script re-run post-reboot
(FA00-D) for before/after comparison. Writes probe_gpu.json next to this file.
"""
import json
import time

import torch

OUT = r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\raw\probe_gpu.json"
REPS = 10


def timed(fn, reps=REPS, warmup=3):
    for _ in range(warmup):
        fn()
    torch.cuda.synchronize()
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        torch.cuda.synchronize()
        ts.append(time.perf_counter() - t0)
    ts.sort()
    return {"median_s": ts[len(ts) // 2], "min_s": ts[0], "max_s": ts[-1]}


def main():
    res = {"torch": torch.__version__, "device": {}}
    assert torch.cuda.is_available(), "CUDA/HIP not available"
    d = torch.cuda.get_device_properties(0)
    free, total = torch.cuda.mem_get_info()
    res["device"] = {
        "name": d.name,
        "gcn_arch": getattr(d, "gcnArchName", ""),
        "total_mem_gb": round(d.total_memory / 2**30, 2),
        "free_mem_gb": round(free / 2**30, 2),
        "multiprocessors": d.multi_processor_count,
    }

    # 1. memcpy bandwidth: 256 MiB fp32
    n = 256 * 2**20 // 4
    a = torch.randn(n, device="cuda", dtype=torch.float32)
    b = torch.empty_like(a)
    r = timed(lambda: b.copy_(a))
    gb = n * 4 / 2**30
    res["d2d_copy_256MiB"] = {**r, "gb_per_s": round(gb / r["median_s"], 1)}

    host = a.cpu()
    r = timed(lambda: a.copy_(host))  # H2D
    res["h2d_copy_256MiB"] = {**r, "gb_per_s": round(gb / r["median_s"], 1)}
    r = timed(lambda: host.copy_(a))  # D2H
    res["d2h_copy_256MiB"] = {**r, "gb_per_s": round(gb / r["median_s"], 1)}

    # 2. elementwise kernel: 1 GiB fp32 saxpy
    n = 2**28
    x = torch.randn(n, device="cuda")
    y = torch.randn(n, device="cuda")
    r = timed(lambda: torch.add(x, y, alpha=1.7))
    bytes_moved = n * 4 * 3
    res["elementwise_1GiB"] = {**r, "gb_per_s": round(bytes_moved / 2**30 / r["median_s"], 1)}

    # 3. reduction kernel
    r = timed(lambda: x.sum())
    res["reduction_1Gi"] = {**r, "gb_per_s": round(n * 4 / 2**30 / r["median_s"], 1)}

    # 4. GEMM fp32 4096^3
    m = k = n2 = 4096
    af = torch.randn(m, k, device="cuda", dtype=torch.float32)
    bf = torch.randn(k, n2, device="cuda", dtype=torch.float32)
    r = timed(lambda: af @ bf)
    flops = 2 * m * k * n2
    res["gemm_fp32_4096"] = {**r, "tflops": round(flops / r["median_s"] / 1e12, 2)}

    # 5. GEMM fp16 4096^3
    ah = af.half()
    bh = bf.half()
    r = timed(lambda: ah @ bh)
    res["gemm_fp16_4096"] = {**r, "tflops": round(flops / r["median_s"] / 1e12, 2)}

    # 6. GEMM fp16 8192x8192x8192 (large, stress)
    m = k = n2 = 8192
    ah = torch.randn(m, k, device="cuda", dtype=torch.float16)
    bh = torch.randn(k, n2, device="cuda", dtype=torch.float16)
    r = timed(lambda: ah @ bh, reps=5, warmup=2)
    flops = 2 * m * k * n2
    res["gemm_fp16_8192"] = {**r, "tflops": round(flops / r["median_s"] / 1e12, 2)}

    res["captured_local"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
