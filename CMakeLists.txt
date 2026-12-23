# Cartographer 2-D without ROS. Build inside the conda environment that provides libcartographer (environment.yml):
#   micromamba run -n carto cmake -S . -B build -G Ninja && micromamba run -n carto cmake --build build
cmake_minimum_required(VERSION 3.16)
project(cartographer_dev C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
find_package(cartographer REQUIRED)
# the conda package lists the build machine's /usr/lib/libm.so
get_target_property(_carto_libs cartographer INTERFACE_LINK_LIBRARIES)
list(TRANSFORM _carto_libs REPLACE "^/usr/lib/libm\\.so$" "m")
set_target_properties(cartographer PROPERTIES INTERFACE_LINK_LIBRARIES "${_carto_libs}")
add_executable(carto_offline src/carto_offline.cc)
target_link_libraries(carto_offline PRIVATE cartographer)
target_compile_options(carto_offline PRIVATE -O2)
