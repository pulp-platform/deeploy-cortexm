# SPDX-FileCopyrightText: 2024 ETH Zurich and University of Bologna
#
# SPDX-License-Identifier: Apache-2.0

file(GLOB_RECURSE SOURCES
  "src/**"
)

add_library(deeploycmsis STATIC ${SOURCES})

target_include_directories(deeploycmsis
  PUBLIC
  ${CMAKE_CURRENT_LIST_DIR}/inc
)

target_link_libraries(deeploycmsis PUBLIC deeploystdlib)

# SCHEREMO: CMSIS-NN
add_subdirectory(third_party/CMSIS-NN)
target_compile_options(cmsis-nn
  PRIVATE
  -DARM_MATH_DSP
  -DARM_MATH_LOOPUNROLL
  -O3
  -ffast-math
  # SCHEREMO: Waive CMSIS-NN warnings
  -Wno-sign-conversion
  -Wno-conversion
)

target_link_libraries(deeploycmsis INTERFACE cmsis-nn)
