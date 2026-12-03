// TC04 — Clang/LLVM compile + run (clang-cl or clang driver).
#include <cstdio>
#include <version>

int main() {
#ifdef __clang__
    std::printf("TC04_OK clang=%d.%d.%d libcpp=%d\n",
                __clang_major__, __clang_minor__, __clang_patchlevel__,
#ifdef _LIBCPP_VERSION
                _LIBCPP_VERSION
#else
                0
#endif
    );
    return 0;
#else
#error "not compiled by clang"
#endif
}
