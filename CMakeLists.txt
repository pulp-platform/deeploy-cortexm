# SPDX-FileCopyrightText: 2026 ETH Zurich and University of Bologna
#
# SPDX-License-Identifier: Apache-2.0

cmake_minimum_required(VERSION 3.19)

set(TOOLCHAIN LLVM CACHE STRING "Toolchain (LLVM, GCC)")
set_property(CACHE TOOLCHAIN PROPERTY STRINGS LLVM GCC)
string(TOLOWER ${TOOLCHAIN} toolchain)
set(CMAKE_TOOLCHAIN_FILE ${CMAKE_CURRENT_LIST_DIR}/cmake/toolchain_${toolchain}.cmake)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)

project(deeploy_cortexm LANGUAGES C ASM)

set(CMAKE_ARCHIVE_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/lib)
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/bin)
set(CMAKE_C_STANDARD 99)
set(CMAKE_EXPORT_COMPILE_COMMANDS TRUE)

if(TOOLCHAIN STREQUAL GCC)
  set(CMAKE_INTERPROCEDURAL_OPTIMIZATION TRUE)
endif()

include(cmake/cmsis.cmake)
include(cmake/qemu.cmake)

add_compile_options(-Wall -Wextra -Wconversion)

find_package(Python3 REQUIRED COMPONENTS Interpreter)
execute_process(
  COMMAND ${Python3_EXECUTABLE} -c "import importlib.resources; print(importlib.resources.files('deeploy.stdlib.kernels'))"
  OUTPUT_VARIABLE DEEPLOY_STDLIB_KERNELS_DIR
  OUTPUT_STRIP_TRAILING_WHITESPACE
  COMMAND_ERROR_IS_FATAL ANY
)
add_subdirectory(${DEEPLOY_STDLIB_KERNELS_DIR} deeploy_stdlib_kernels)

add_subdirectory(lib)
add_subdirectory(app)
