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
    const bool ok = (acc == 91) && (sizeof(std::string_view) == 8);
    std::printf("TC01_OK acc=%d sv=%zu\n", acc, sizeof(std::string_view));
    return ok ? 0 : 1;
}
