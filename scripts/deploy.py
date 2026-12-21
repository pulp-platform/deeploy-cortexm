# SPDX-FileCopyrightText: 2022 ETH Zurich and University of Bologna
#
# SPDX-License-Identifier: Apache-2.0
"""Generates the C code of an ONNX network for Cortex-M.

Reads ``network.onnx``, ``inputs.npz`` and ``outputs.npz`` from one
folder and writes the network, ``deeploy_network.c`` and ``.h``, and
its test vectors, ``deeploy_network_test_vectors.c`` and ``.h``. The
arrays in the npz files are matched to the network's inputs and
outputs by position.
"""

import argparse
import os

import numpy as np
import onnx
import onnx_graphsurgeon as gs

from deeploy import NO_VERBOSITY
from deeploy.data_types import Pointer, minimal_float_type, minimal_integer_type, pointer_class, \
    signed_integer_data_types

from deeploy_cortexm.codegen import write_network
from deeploy_cortexm.deployer import CMSISDeployer
from deeploy_cortexm.platform import CMSISPlatform, cmsis_optimizer


def _input_type_and_offset(values: np.ndarray, original_dtype: np.dtype) -> tuple[type[Pointer], int]:
    """Returns the smallest type that holds ``values``, and its offset.

    Unsigned integers become the signed type of the same width, offset
    by half its range, since the Cortex-M deployer propagates signs.
    """
    if np.all(values == 0):
        is_integer = not np.issubdtype(original_dtype, np.floating)
    else:
        is_integer = np.abs(values.astype(int) - values).max() <= 0.001

    if not is_integer:
        return pointer_class(minimal_float_type(values)), 0

    data_type = minimal_integer_type(values)
    if data_type.signed:
        return pointer_class(data_type), 0

    signed_type = {t.type_width: t for t in signed_integer_data_types}[data_type.type_width]
    return pointer_class(signed_type), 2**(signed_type.type_width - 1)


def deploy(test_dir: str, out_dir: str) -> None:
    """Generates the network in ``test_dir`` into ``out_dir``."""
    graph = gs.import_onnx(onnx.load_model(os.path.join(test_dir, "network.onnx")))
    inputs = np.load(os.path.join(test_dir, "inputs.npz"))
    outputs = np.load(os.path.join(test_dir, "outputs.npz"))

    input_arrays = [inputs[name] for name in inputs.files]
    test_inputs = [array.reshape(-1).astype(np.float64) for array in input_arrays]
    test_outputs = [outputs[name].reshape(-1).astype(np.float64) for name in outputs.files]

    input_types = {}
    input_offsets = {}
    for index, (array, values) in enumerate(zip(input_arrays, test_inputs)):
        if values.size == 0:
            continue
        input_types[f"input_{index}"], input_offsets[f"input_{index}"] = _input_type_and_offset(values, array.dtype)

    deployer = CMSISDeployer(graph,
                             CMSISPlatform(),
                             input_types,
                             cmsis_optimizer,
                             lambda graph: graph.nodes,
                             name = "deeploy_network",
                             default_channels_first = False,
                             deeploy_state_dir = os.path.join(out_dir, "deeployStates"),
                             input_offsets = input_offsets)
    deployer.prepare(NO_VERBOSITY)

    # Shift the test vectors by the same offsets as the network
    test_inputs = [values - input_offsets[f"input_{index}"] for index, values in enumerate(test_inputs)]
    for index, values in enumerate(test_outputs):
        buffer = deployer.ctxt.lookup(f"output_{index}")
        if buffer._type.referenced_type.type_name != "float32_t" and not buffer._signed:
            values -= buffer.n_levels // 2

    write_network(deployer, test_inputs, test_outputs, out_dir, NO_VERBOSITY)


def main() -> None:
    parser = argparse.ArgumentParser(description = "Generates the C code of an ONNX network for Cortex-M.")
    parser.add_argument("test_dir", help = "folder with network.onnx, inputs.npz and outputs.npz")
    parser.add_argument("-o",
                        "--out-dir",
                        default = os.path.join("build", "network"),
                        help = "folder for the generated files (default: build/network)")
    args = parser.parse_args()
    deploy(args.test_dir, args.out_dir)


if __name__ == "__main__":
    main()
