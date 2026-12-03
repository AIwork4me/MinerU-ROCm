// TC01 — C++20 compile + link + run under MSVC v143.
#include <cstdio>
#include <string_view>
#include <array>

constexpr int square(int x) { return x * x; }

int main() {
    struct Point { int x; int y; };
    constexpr std::array<Point, 3> pts{{{1, 2}, {3, 4}, {5, 6}}};
    static_assert(square(7) == 49);
    int acc = 0;
    for (auto [x, y] : pts) acc += square(x) + square(y);
    // MSVC x64: string_view = pointer + size = 16 bytes (gcc ABI also 16;
    // only 32-bit builds differ). Assert the pointer-size-relative layout.
    const bool ok = (acc == 91) && (sizeof(std::string_view) == 2 * sizeof(void *));
    std::printf("TC01_OK acc=%d sv=%zu\n", acc, sizeof(std::string_view));
    return ok ? 0 : 1;
}
