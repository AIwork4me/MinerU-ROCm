// TC05 — real HIP kernel compiled by hipcc, executed on gfx1100,
// compared against a CPU reference at runtime.
#include <cstdio>
#include <cmath>
#include <hip/hip_runtime.h>

#define HIP_CHECK(x)                                                        \
    do {                                                                    \
        hipError_t e_ = (x);                                                \
        if (e_ != hipSuccess) {                                             \
            std::printf("TC05_FAIL hip_error=%s at %s:%d\n",               \
                        hipGetErrorString(e_), __FILE__, __LINE__);         \
            return 1;                                                       \
        }                                                                   \
    } while (0)

__global__ void saxpy_kernel(const float* x, const float* y, float* out,
                             float a, int n) {
    const int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) out[i] = a * x[i] + y[i];
}

int main() {
    hipDeviceProp_t prop{};
    HIP_CHECK(hipGetDeviceProperties(&prop, 0));
    if (prop.gcnArchName[0] == '\0') {
        std::puts("TC05_FAIL no_gcn_arch");
        return 1;
    }

    constexpr int N = 1 << 20;
    constexpr float A = 2.5f;
    float *hx = new float[N], *hy = new float[N], *ho = new float[N];
    for (int i = 0; i < N; ++i) { hx[i] = static_cast<float>(i % 97) * 0.5f;
                                  hy[i] = static_cast<float>(i % 89) * 0.25f; }

    float *dx = nullptr, *dy = nullptr, *do_ = nullptr;
    HIP_CHECK(hipMalloc(&dx, N * sizeof(float)));
    HIP_CHECK(hipMalloc(&dy, N * sizeof(float)));
    HIP_CHECK(hipMalloc(&do_, N * sizeof(float)));
    HIP_CHECK(hipMemcpy(dx, hx, N * sizeof(float), hipMemcpyHostToDevice));
    HIP_CHECK(hipMemcpy(dy, hy, N * sizeof(float), hipMemcpyHostToDevice));

    saxpy_kernel<<<(N + 255) / 256, 256>>>(dx, dy, do_, A, N);
    HIP_CHECK(hipGetLastError());
    HIP_CHECK(hipDeviceSynchronize());
    HIP_CHECK(hipMemcpy(ho, do_, N * sizeof(float), hipMemcpyDeviceToHost));

    // CPU reference + max-abs error
    double max_err = 0.0;
    for (int i = 0; i < N; ++i) {
        const double ref = static_cast<double>(A) * hx[i] + hy[i];
        const double err = std::fabs(static_cast<double>(ho[i]) - ref);
        if (err > max_err) max_err = err;
    }

    HIP_CHECK(hipFree(dx)); HIP_CHECK(hipFree(dy)); HIP_CHECK(hipFree(do_));
    delete[] hx; delete[] hy; delete[] ho;

    std::printf("TC05_OK arch=%s gfx=%x max_err=%.3e tolerance=1e-4\n",
                prop.gcnArchName, prop.gcnArch, max_err);
    return (prop.gcnArchName[0] != '\0' && max_err < 1e-4) ? 0 : 1;
}
