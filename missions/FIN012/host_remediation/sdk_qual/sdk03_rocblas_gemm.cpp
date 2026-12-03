// SDK03/SDK05/SDK06 — rocBLAS C++ GEMM compiled against the ROCm 10.2 devel
// wheel headers + import libraries (rocblas.lib, amdhip64.lib), linked by the
// MSVC toolchain, executed on gfx1100, checked against a CPU reference.
// Prints loaded-module inventory (SDK06 runtime identity evidence).
#include <cstdio>
#include <cmath>
#include <vector>
#define NOMINMAX  // keep windows.h from clobbering std::max/min
#include <windows.h>
#include <psapi.h>

#include <hip/hip_runtime.h>
#include <rocblas/rocblas.h>

#define HIP_CHECK(x)                                                          \
    do {                                                                      \
        hipError_t e_ = (x);                                                  \
        if (e_ != hipSuccess) {                                               \
            std::printf("SDK03_FAIL hip_error=%s at %s:%d\n",                 \
                        hipGetErrorString(e_), __FILE__, __LINE__);           \
            return 1;                                                         \
        }                                                                     \
    } while (0)

#define RB_CHECK(s)                                                           \
    do {                                                                      \
        rocblas_status st_ = (s);                                             \
        if (st_ != rocblas_status_success) {                                  \
            std::printf("SDK03_FAIL rocblas_status=%d at %s:%d\n",            \
                        static_cast<int>(st_), __FILE__, __LINE__);           \
            return 1;                                                         \
        }                                                                     \
    } while (0)

static void print_modules(const char* tag) {
    HMODULE mods[1024];
    DWORD needed = 0;
    if (EnumProcessModules(GetCurrentProcess(), mods, sizeof(mods), &needed)) {
        const int n = static_cast<int>(needed / sizeof(HMODULE));
        for (int i = 0; i < n; ++i) {
            wchar_t wpath[MAX_PATH * 2];
            if (GetModuleFileNameExW(GetCurrentProcess(), mods[i], wpath,
                                     MAX_PATH * 2)) {
                char path[MAX_PATH * 2];
                WideCharToMultiByte(CP_UTF8, 0, wpath, -1, path, sizeof(path),
                                    nullptr, nullptr);
                std::printf("MODULE[%s] %s\n", tag, path);
            }
        }
    }
}

template <typename T>
static void run_gemm(rocblas_handle handle, int n, const char* label,
                     double tol_rel, bool* ok) {
    // Column-major C = A*B (row/col-major invariance: compute reference in
    // the same column-major layout).
    std::vector<T> ha(n * n), hb(n * n);
    std::vector<double> ref(n * n, 0.0);
    for (int i = 0; i < n * n; ++i) {
        ha[i] = static_cast<T>(((i % 31) - 15) * 0.03125);
        hb[i] = static_cast<T>(((i % 17) - 8) * 0.0625);
    }
    for (int c = 0; c < n; ++c)
        for (int k = 0; k < n; ++k)
            for (int r = 0; r < n; ++r)
                ref[c * n + r] += static_cast<double>(ha[k * n + r]) *
                                  static_cast<double>(hb[c * n + k]);
    T *da = nullptr, *db = nullptr, *dc = nullptr;
    if (hipMalloc(&da, n * n * sizeof(T)) != hipSuccess ||
        hipMalloc(&db, n * n * sizeof(T)) != hipSuccess ||
        hipMalloc(&dc, n * n * sizeof(T)) != hipSuccess) {
        std::printf("GEMM[%s] FAIL hipMalloc\n", label);
        *ok = false;
        return;
    }
    hipMemcpy(da, ha.data(), n * n * sizeof(T), hipMemcpyHostToDevice);
    hipMemcpy(db, hb.data(), n * n * sizeof(T), hipMemcpyHostToDevice);
    const T alpha = static_cast<T>(1.0), beta = static_cast<T>(0.0);
    rocblas_status st;
    if constexpr (std::is_same_v<T, float>) {
        st = rocblas_sgemm(handle, rocblas_operation_none,
                           rocblas_operation_none, n, n, n, &alpha, da, n,
                           db, n, &beta, dc, n);
    } else {
        st = rocblas_dgemm(handle, rocblas_operation_none,
                           rocblas_operation_none, n, n, n, &alpha, da, n,
                           db, n, &beta, dc, n);
    }
    if (st != rocblas_status_success) {
        std::printf("GEMM[%s] FAIL rocblas_status=%d\n", label,
                    static_cast<int>(st));
        hipFree(da); hipFree(db); hipFree(dc);
        *ok = false;
        return;
    }
    hipDeviceSynchronize();
    std::vector<T> hc(n * n);
    hipMemcpy(hc.data(), dc, n * n * sizeof(T), hipMemcpyDeviceToHost);
    double max_abs = 0.0, max_rel = 0.0;
    for (int i = 0; i < n * n; ++i) {
        const double err = std::fabs(static_cast<double>(hc[i]) - ref[i]);
        const double rel = err / std::max(1.0, std::fabs(ref[i]));
        if (err > max_abs) max_abs = err;
        if (rel > max_rel) max_rel = rel;
    }
    hipFree(da); hipFree(db); hipFree(dc);
    const bool this_ok = max_rel < tol_rel;
    std::printf("GEMM[%s] n=%d max_abs=%.3e max_rel=%.3e tol=%.1e %s\n",
                label, n, max_abs, max_rel, tol_rel, this_ok ? "OK" : "FAIL");
    *ok = *ok && this_ok;
}

int main() {
    hipDeviceProp_t prop{};
    HIP_CHECK(hipGetDeviceProperties(&prop, 0));
    rocblas_handle handle = nullptr;
    RB_CHECK(rocblas_create_handle(&handle));
    print_modules("rocblas");

    bool ok = true;
    run_gemm<float>(handle, 512, "sgemm_f32", 1e-4, &ok);
    run_gemm<double>(handle, 512, "dgemm_f64", 1e-12, &ok);
    RB_CHECK(rocblas_destroy_handle(handle));

    if (ok)
        std::printf("SDK03_OK arch=%s rocblas_sgemm+dgemm_cpu_parity\n",
                    prop.gcnArchName);
    return ok ? 0 : 1;
}
