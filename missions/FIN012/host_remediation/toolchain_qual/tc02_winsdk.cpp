// TC02 — Windows SDK API compile + link + run.
// Uses: windows.h types, GetSystemInfo, QueryPerformanceCounter,
// GetModuleFileNameW (kernel32), swprintf_s (CRT secure).
#include <cstdio>
#include <windows.h>

int wmain() {
    SYSTEM_INFO si{};
    GetSystemInfo(&si);
    LARGE_INTEGER freq{}, c1{}, c2{};
    if (!QueryPerformanceFrequency(&freq) || !QueryPerformanceCounter(&c1)) {
        std::puts("TC02_FAIL qpc");
        return 1;
    }
    wchar_t path[MAX_PATH]{};
    const DWORD n = GetModuleFileNameW(nullptr, path, MAX_PATH);
    if (n == 0 || n >= MAX_PATH) {
        std::puts("TC02_FAIL modulefile");
        return 1;
    }
    QueryPerformanceCounter(&c2);
    std::printf("TC02_OK arch=%u processors=%u pathlen=%lu qpc_delta=%lld\n",
                si.wProcessorArchitecture, si.dwNumberOfProcessors,
                static_cast<unsigned long>(n),
                static_cast<long long>(c2.QuadPart - c1.QuadPart));
    return (si.dwNumberOfProcessors > 0) ? 0 : 1;
}
