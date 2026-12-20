/*
 * SPDX-FileCopyrightText: 2020 ETH Zurich and University of Bologna
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#include "Network.h"
#include "testinputs.h"
#include "testoutputs.h"
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
  deeploy_network_init();

  for (uint32_t i = 0; i < DeeployNetwork_num_inputs; i++) {
    memcpy(DeeployNetwork_inputs[i], test_inputs[i],
           DeeployNetwork_inputs_bytes[i]);
  }

  deeploy_network_run();

  int32_t tot_err = 0;
  uint32_t tot = 0;
  int32_t diff;
  int32_t expected, actual;

  for (uint32_t i = 0; i < DeeployNetwork_num_outputs; i++) {
    tot += DeeployNetwork_outputs_bytes[i];
    for (uint32_t j = 0; j < DeeployNetwork_outputs_bytes[i]; j++) {
      expected = ((char *)test_outputs[i])[j];
      actual = ((char *)DeeployNetwork_outputs[i])[j];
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
