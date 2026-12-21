# SPDX-FileCopyrightText: 2024 ETH Zurich and University of Bologna
#
# SPDX-License-Identifier: Apache-2.0

set(GENERATED_SOURCE "" CACHE PATH "Folder with the C files written by scripts/deploy.py")

add_library(network OBJECT ${GENERATED_SOURCE}/deeploy_network.c)
target_include_directories(network PUBLIC ${GENERATED_SOURCE})
target_link_libraries(network PUBLIC deeploycmsis)

add_executable(deeploytest src/CycleCounter.c src/deeploytest.c ${GENERATED_SOURCE}/deeploy_network_test_vectors.c)
target_compile_options(deeploytest PRIVATE -fno-inline-functions)
target_include_directories(deeploytest PRIVATE ${CMAKE_CURRENT_LIST_DIR}/inc)
target_link_libraries(deeploytest PRIVATE network)

add_binary_dump(deeploytest)
add_qemu_emulation(deeploytest)
