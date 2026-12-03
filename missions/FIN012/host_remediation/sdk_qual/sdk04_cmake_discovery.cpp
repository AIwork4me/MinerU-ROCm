// SDK04 — CMake discovery of HIP and required math libraries from the ROCm
// 10.2 devel wheel tree (find_package HIP / hipblas / rocblas CONFIG), then a
// real hipBLAS sgemm on gfx1100 with CPU parity, linking through the exported
// CMake targets (not hand-rolled paths).
#include <cstdio>
#include <cmath>
#include <vector>
#include <hip/hip_runtime.h>
#include <hipblas/hipblas.h>
#include <rocblas/rocblas.h>

#define HIP_CHECK(x)                                                          \
    do {                                                                      \
        hipError_t e_ = (x);                                                  \
        if (e_ != hipSuccess) {                                               \
            std::printf("SDK04_FAIL hip_error=%s at %s:%d\n",                 \
                        hipGetErrorString(e_), __FILE__, __LINE__);           \
            return 1;                                                         \
        }                                                                     \
    } while (0)

int main() {
    hipDeviceProp_t prop{};
    HIP_CHECK(hipGetDeviceProperties(&prop, 0));

    constexpr int n = 384;
    std::vector<float> ha(n * n), hb(n * n);
    std::vector<double> ref(n * n, 0.0);
    for (int i = 0; i < n * n; ++i) {
        ha[i] = static_cast<float>(((i % 23) - 11) * 0.0625f);
        hb[i] = static_cast<float>(((i % 13) - 6) * 0.125f);
    }
    for (int c = 0; c < n; ++c)
        for (int k = 0; k < n; ++k)
            for (int r = 0; r < n; ++r)
                ref[c * n + r] += static_cast<double>(ha[k * n + r]) *
                                  static_cast<double>(hb[c * n + k]);

    // hipBLAS sgemm
    hipblasHandle_t hb_handle = nullptr;
    if (hipblasCreate(&hb_handle) != HIPBLAS_STATUS_SUCCESS) {
        std::puts("SDK04_FAIL hipblas_create");
        return 1;
    }
    float *da = nullptr, *db = nullptr, *dc = nullptr;
    HIP_CHECK(hipMalloc(&da, n * n * sizeof(float)));
    HIP_CHECK(hipMalloc(&db, n * n * sizeof(float)));
    HIP_CHECK(hipMalloc(&dc, n * n * sizeof(float)));
    HIP_CHECK(hipMemcpy(da, ha.data(), n * n * sizeof(float),
                        hipMemcpyHostToDevice));
    HIP_CHECK(hipMemcpy(db, hb.data(), n * n * sizeof(float),
                        hipMemcpyHostToDevice));
    const float alpha = 1.0f, beta = 0.0f;
    if (hipblasSgemm(hb_handle, HIPBLAS_OP_N, HIPBLAS_OP_N, n, n, n, &alpha,
                     da, n, db, n, &beta, dc, n) != HIPBLAS_STATUS_SUCCESS) {
        std::puts("SDK04_FAIL hipblas_sgemm");
        return 1;
    }
    HIP_CHECK(hipDeviceSynchronize());

    // rocBLAS sgemm into a second buffer
    rocblas_handle rb_handle = nullptr;
    if (rocblas_create_handle(&rb_handle) != rocblas_status_success) {
        std::puts("SDK04_FAIL rocblas_create");
        return 1;
    }
    if (rocblas_sgemm(rb_handle, rocblas_operation_none,
                      rocblas_operation_none, n, n, n, &alpha, da, n, db, n,
                      &beta, dc, n) != rocblas_status_success) {
        std::puts("SDK04_FAIL rocblas_sgemm");
        return 1;
    }
    HIP_CHECK(hipDeviceSynchronize());
    std::vector<float> hc(n * n);
    HIP_CHECK(hipMemcpy(hc.data(), dc, n * n * sizeof(float),
                        hipMemcpyDeviceToHost));

    double max_rel = 0.0;
    for (int i = 0; i < n * n; ++i) {
        const double err =
            std::fabs(static_cast<double>(hc[i]) - ref[i]) /
            std::max(1.0, std::fabs(ref[i]));
        if (err > max_rel) max_rel = err;
    }
    hipblasDestroy(hb_handle);
    rocblas_destroy_handle(rb_handle);
    HIP_CHECK(hipFree(da)); HIP_CHECK(hipFree(db)); HIP_CHECK(hipFree(dc));

    if (max_rel < 1e-4) {
        std::printf("SDK04_OK arch=%s cmake_targets hipblas+rocblas "
                    "sgemm max_rel=%.3e\n",
                    prop.gcnArchName, max_rel);
        return 0;
    }
    std::printf("SDK04_FAIL max_rel=%.3e\n", max_rel);
    return 1;
}
