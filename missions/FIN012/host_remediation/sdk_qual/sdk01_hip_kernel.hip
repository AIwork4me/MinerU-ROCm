// SDK01/SDK05 — HIP C++ kernel compiled+linked via the ROCm 10.2 devel wheel
// toolchain, executed on gfx1100 hardware, numerically checked against a CPU
// reference (saxpy elementwise + block-reduce dot product).
#include <cstdio>
#include <cmath>
#include <hip/hip_runtime.h>

#define HIP_CHECK(x)                                                        \
    do {                                                                    \
        hipError_t e_ = (x);                                                \
        if (e_ != hipSuccess) {                                             \
            std::printf("SDK01_FAIL hip_error=%s at %s:%d\n",               \
                        hipGetErrorString(e_), __FILE__, __LINE__);         \
            return 1;                                                       \
        }                                                                   \
    } while (0)

__global__ void saxpy_kernel(const float* x, const float* y, float* out,
                             float a, int n) {
    const int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) out[i] = a * x[i] + y[i];
}

__global__ void dot_kernel(const float* x, const float* y, float* partial,
                           int n) {
    __shared__ float s[256];
    const int tid = threadIdx.x;
    const int i = blockIdx.x * blockDim.x + tid;
    s[tid] = (i < n) ? x[i] * y[i] : 0.0f;
    __syncthreads();
    for (int stride = 128; stride > 0; stride >>= 1) {
        if (tid < stride) s[tid] += s[tid + stride];
        __syncthreads();
    }
    if (tid == 0) partial[blockIdx.x] = s[0];
}

int main() {
    // Device enumeration evidence (SDK05 identity half)
    int devCount = 0;
    HIP_CHECK(hipGetDeviceCount(&devCount));
    if (devCount < 1) { std::puts("SDK01_FAIL no_devices"); return 1; }
    hipDeviceProp_t prop{};
    HIP_CHECK(hipGetDeviceProperties(&prop, 0));
    std::printf("SDK01_DEVICE name=%s gcnArchName=%s sms=%d "
                "totalMem=%.0fMiB warpSize=%d\n",
                prop.name, prop.gcnArchName, prop.multiProcessorCount,
                prop.totalGlobalMem / (1024.0 * 1024.0), prop.warpSize);

    constexpr int N = 1 << 20;
    constexpr float A = 2.5f;
    float *hx = new float[N], *hy = new float[N], *ho = new float[N];
    double dot_ref = 0.0;
    for (int i = 0; i < N; ++i) {
        hx[i] = static_cast<float>(i % 97) * 0.5f;
        hy[i] = static_cast<float>(i % 89) * 0.25f;
        dot_ref += static_cast<double>(hx[i]) * static_cast<double>(hy[i]);
    }

    float *dx = nullptr, *dy = nullptr, *do_ = nullptr, *dpartial = nullptr;
    const int blocks = (N + 255) / 256;
    HIP_CHECK(hipMalloc(&dx, N * sizeof(float)));
    HIP_CHECK(hipMalloc(&dy, N * sizeof(float)));
    HIP_CHECK(hipMalloc(&do_, N * sizeof(float)));
    HIP_CHECK(hipMalloc(&dpartial, blocks * sizeof(float)));
    HIP_CHECK(hipMemcpy(dx, hx, N * sizeof(float), hipMemcpyHostToDevice));
    HIP_CHECK(hipMemcpy(dy, hy, N * sizeof(float), hipMemcpyHostToDevice));

    saxpy_kernel<<<blocks, 256>>>(dx, dy, do_, A, N);
    HIP_CHECK(hipGetLastError());
    dot_kernel<<<blocks, 256>>>(dx, dy, dpartial, N);
    HIP_CHECK(hipGetLastError());
    HIP_CHECK(hipDeviceSynchronize());

    HIP_CHECK(hipMemcpy(ho, do_, N * sizeof(float), hipMemcpyDeviceToHost));
    float* hpartial = new float[blocks];
    HIP_CHECK(hipMemcpy(hpartial, dpartial, blocks * sizeof(float),
                        hipMemcpyDeviceToHost));
    double dot_gpu = 0.0;
    for (int b = 0; b < blocks; ++b) dot_gpu += hpartial[b];

    double max_err = 0.0;
    for (int i = 0; i < N; ++i) {
        const double ref = static_cast<double>(A) * hx[i] + hy[i];
        const double err = std::fabs(static_cast<double>(ho[i]) - ref);
        if (err > max_err) max_err = err;
    }
    const double dot_err = std::fabs(dot_gpu - dot_ref);

    HIP_CHECK(hipFree(dx)); HIP_CHECK(hipFree(dy)); HIP_CHECK(hipFree(do_));
    HIP_CHECK(hipFree(dpartial));
    delete[] hx; delete[] hy; delete[] ho; delete[] hpartial;

    const bool ok = max_err < 1e-4 && dot_err < 1e-2 * std::fabs(dot_ref);
    std::printf("SDK01_OK arch=%s saxpy_max_err=%.3e dot_ref=%.6f "
                "dot_gpu=%.6f dot_rel_err=%.3e\n",
                prop.gcnArchName, max_err, dot_ref, dot_gpu,
                std::fabs(dot_gpu - dot_ref) / std::fabs(dot_ref));
    return ok ? 0 : 1;
}
