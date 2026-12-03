# SDK04 — CMake discovery of the ROCm 10.2 devel wheel packages.
# Configure with:
#   cmake -S <this dir> -B <build> -G Ninja -DCMAKE_BUILD_TYPE=Release \
#         -DCMAKE_PREFIX_PATH="<site-packages>/_rocm_sdk_devel" \
#         -DAMDDeviceLibs_PATH="<site-packages>/_rocm_sdk_devel/lib/llvm/amdgcn/bitcode"
cmake_minimum_required(VERSION 3.21)
project(fin012_sdk04_discovery LANGUAGES CXX)

find_package(HIP CONFIG REQUIRED)
find_package(hipblas CONFIG REQUIRED)
find_package(rocblas CONFIG REQUIRED)

message(STATUS "HIP version: ${HIP_VERSION}")
message(STATUS "HIP compiler: ${HIP_COMPILER}")
message(STATUS "hipblas include: ${hipblas_INCLUDE_DIR}")
message(STATUS "rocblas include: ${rocblas_INCLUDE_DIR}")

add_executable(sdk04 sdk04_cmake_discovery.cpp)
# TheRock-exported target names: roc::<lib> for math libraries, hip::host for
# the HIP host API (verified from hipblas-targets.cmake / hip-targets.cmake).
target_link_libraries(sdk04 PRIVATE hip::host roc::hipblas roc::rocblas)
