// TC03 — program built by CMake + Ninja generator (see CMakeLists.txt).
#include <cstdio>
#ifdef TC03_CMAKE_DEFINE
int main() {
    std::puts("TC03_OK cmake_ninja");
    return 0;
}
#else
#error "TC03_CMAKE_DEFINE not provided by CMake"
#endif
