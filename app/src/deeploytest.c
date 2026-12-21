/*
 * SPDX-FileCopyrightText: 2020 ETH Zurich and University of Bologna
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#include "deeploy_network.h"
#include "deeploy_network_test_vectors.h"
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int32_t compare_outputs(void) {
  int32_t tot_err = 0;
  uint32_t tot = 0;
  int32_t diff;
  int32_t expected, actual;

  for (uint32_t i = 0; i < deeploy_network_num_outputs; i++) {
    tot += deeploy_network_outputs_bytes[i];
    for (uint32_t j = 0; j < deeploy_network_outputs_bytes[i]; j++) {
      expected = ((const char *)deeploy_network_test_outputs[i])[j];
      actual = ((char *)deeploy_network_outputs[i])[j];
      diff = expected - actual;

      if (diff) {
        tot_err += 1;
        printf("Expected: %4" PRId32 "  ", expected);
        printf("Actual: %4" PRId32 "  ", actual);
        printf("Diff: %4" PRId32 " at Index %12" PRIu32 " in Output %" PRIu32
               "\r\n",
               diff, j, i);
      }
    }
  }
  printf("Errors: %" PRId32 " out of %" PRIu32 " \r\n", tot_err, tot);

  return tot_err;
}

int main(void) {
  deeploy_network_init();

  for (uint32_t i = 0; i < deeploy_network_num_inputs; i++) {
    memcpy(deeploy_network_inputs[i], deeploy_network_test_inputs[i],
           deeploy_network_inputs_bytes[i]);
  }

  deeploy_network_run();

  return compare_outputs();
}
