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
  InitNetwork();

  for (uint32_t buf = 0; buf < DeeployNetwork_num_inputs; buf++) {
    memcpy(DeeployNetwork_inputs[buf], testInputVector[buf],
           DeeployNetwork_inputs_bytes[buf]);
  }

  RunNetwork();

  int32_t tot_err = 0;
  uint32_t tot = 0;
  int32_t diff;
  int32_t expected, actual;

  for (uint32_t buf = 0; buf < DeeployNetwork_num_outputs; buf++) {
    tot += DeeployNetwork_outputs_bytes[buf];
    for (uint32_t i = 0; i < DeeployNetwork_outputs_bytes[buf]; i++) {
      expected = ((char *)testOutputVector[buf])[i];
      actual = ((char *)DeeployNetwork_outputs[buf])[i];
      diff = expected - actual;

      if (diff) {
        tot_err += 1;
        printf("Expected: %4" PRId32 "  ", expected);
        printf("Actual: %4" PRId32 "  ", actual);
        printf("Diff: %4" PRId32 " at Index %12" PRIu32 " in Output %" PRIu32
               "\r\n",
               diff, i, buf);
      }
    }
  }
  printf("Errors: %" PRId32 " out of %" PRIu32 " \r\n", tot_err, tot);

  return tot_err;
}
