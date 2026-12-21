# SPDX-FileCopyrightText: 2023 ETH Zurich and University of Bologna
#
# SPDX-License-Identifier: Apache-2.0
"""C files of a network deployed on Cortex-M."""

import os
import subprocess

import numpy as np

from deeploy import CodeGenVerbosity, NetworkContext, NetworkDeployer
from deeploy.data_types import BaseType
from deeploy.logging import DEFAULT_LOGGER as log

_CLANG_FORMAT_STYLE = "{BasedOnStyle: llvm, IndentWidth: 2, ColumnLimit: 160}"


def _shape_broadcast(ctxt: NetworkContext, value: np.ndarray, name: str) -> np.ndarray:
    if not ctxt.is_global(name):
        return value

    broadcast_shape = ctxt.lookup(name).shape
    broadcast_size = np.prod(broadcast_shape)
    value_size = np.prod(value.shape)
    if broadcast_size % value_size != 0:
        raise ValueError(f"Input {name} has to be broadcastable to shape {broadcast_shape}!")
    repeat_num = np.tile(value, int(broadcast_size // value_size))
    return repeat_num.reshape(-1)


def _c_array(data_type: type[BaseType], name: str, values: np.ndarray) -> str:
    """Returns the C definition of ``values`` as an array named ``name``."""
    values = values.flatten()
    if data_type.type_name == "float32_t":
        elements = [f"{x}f" if not (np.isinf(x) or np.isnan(x)) else str(x) for x in values]
    else:
        elements = [str(int(x)) for x in values]

    # WIESEP: Arrays have to be 4 byte aligned (at least in banshee)
    pad_bytes = (-(values.size * data_type.type_width // 8)) % 4
    if pad_bytes:
        elements += ["0"] * ((pad_bytes * 8 + data_type.type_width - 1) // data_type.type_width)

    return f"const {data_type.type_name} {name}[] ={{{', '.join(elements)}}};\n"


def generate_test_vectors_header(deployer: NetworkDeployer) -> str:
    """Returns ``<name>_test_vectors.h``: the declarations of the test
    inputs and the expected outputs.

    ``<name>`` is the deployer's name.
    """
    name = deployer.name
    return f"""
    #ifndef {name.upper()}_TEST_VECTORS_H
    #define {name.upper()}_TEST_VECTORS_H
    extern const void* const {name}_test_inputs[];
    extern const void* const {name}_test_outputs[];
    #endif
    """


def generate_test_vectors_source(deployer: NetworkDeployer, test_inputs: list[np.ndarray],
                                 test_outputs: list[np.ndarray]) -> str:
    """Returns ``<name>_test_vectors.c``: the test inputs and the
    expected outputs as C arrays.

    ``<name>`` is the deployer's name.
    """
    name = deployer.name
    arrays = ""

    inputs = []
    for index, values in enumerate(test_inputs):
        if np.prod(values.shape) == 0:
            continue

        buffer_name = f"input_{index}"

        # Skip inputs the network does not use
        if not deployer.ctxt.is_buffer(buffer_name):
            continue

        values = _shape_broadcast(deployer.ctxt, values, buffer_name)

        vector_name = f"{name}_test_input_{index}"
        inputs.append(vector_name)
        arrays += _c_array(deployer.ctxt.lookup(buffer_name)._type.referenced_type, vector_name, values)

    outputs = []
    for index, values in enumerate(test_outputs):
        data_type = deployer.ctxt.lookup(f"output_{index}")._type.referenced_type

        vector_name = f"{name}_test_output_{index}"
        outputs.append(vector_name)
        arrays += _c_array(data_type, vector_name, values)

    return f"""
    #include "{name}.h"
    #include "{name}_test_vectors.h"

    {arrays}
    const void* const {name}_test_inputs[{len(inputs)}] = {{{', '.join(inputs)}}};
    const void* const {name}_test_outputs[{len(outputs)}] = {{{', '.join(outputs)}}};
    """


def generate_network_header(deployer: NetworkDeployer) -> str:
    """Returns ``<name>.h``: the I/O buffers and the entry points.

    ``<name>`` is the deployer's name.
    """
    name = deployer.name
    return f"""
    #ifndef {name.upper()}_H
    #define {name.upper()}_H
    #include <stdint.h>
    {deployer.generate_include_string()}
    void {name}_run(void);
    void {name}_init(void);

    {deployer.generate_io_buffer_initialization_code()}
    #endif
    """


def generate_network_source(deployer: NetworkDeployer, verbosity_cfg: CodeGenVerbosity) -> str:
    """Returns ``<name>.c``: ``<name>_run`` and ``<name>_init``.

    ``<name>`` is the deployer's name.
    """
    name = deployer.name
    return f"""#include <stdio.h>
    #include <stdlib.h>
    #include <math.h>

    #include "{name}.h"

    {deployer.generate_buffer_initialization_code()}{deployer.generate_global_definition_code()}
    void {name}_run(void){{
    {deployer.generate_inference_initialization_code()}{deployer.generate_function(verbosity_cfg)}
    }}

    void {name}_init(void){{
    {deployer.generate_engine_initialization_code()}{deployer.generate_buffer_allocation_code()}
    }}
    """


def write_network(deployer: NetworkDeployer, test_inputs: list[np.ndarray], test_outputs: list[np.ndarray],
                  out_dir: str, verbosity_cfg: CodeGenVerbosity) -> None:
    """Writes the network and its test vectors, formatted with clang-format.

    Parameters
    ----------
    deployer : NetworkDeployer
        A prepared deployer.
    test_inputs : list[np.ndarray]
        Input values, one flat array per network input.
    test_outputs : list[np.ndarray]
        Expected outputs, one flat array per network output.
    out_dir : str
        Folder for ``<name>.c``, ``<name>.h``,
        ``<name>_test_vectors.c`` and ``<name>_test_vectors.h``, where
        ``<name>`` is the deployer's name; created if missing.
    verbosity_cfg : CodeGenVerbosity
        Passed to the deployer's code generation.
    """
    assert deployer.prepared, "An unprepared deployer was given"

    os.makedirs(out_dir, exist_ok = True)

    files = {
        f"{deployer.name}_test_vectors.h": generate_test_vectors_header(deployer),
        f"{deployer.name}_test_vectors.c": generate_test_vectors_source(deployer, test_inputs, test_outputs),
        f"{deployer.name}.h": generate_network_header(deployer),
        f"{deployer.name}.c": generate_network_source(deployer, verbosity_cfg),
    }

    for file_name, source in files.items():
        path = os.path.join(out_dir, file_name)
        with open(path, "w") as f:
            f.write(source)
        try:
            subprocess.run(["clang-format", "-i", f"--style={_CLANG_FORMAT_STYLE}", path], check = True)
        except (OSError, subprocess.CalledProcessError) as e:
            log.warning(f"clang-format failed on {path} ({e}); left unformatted")
