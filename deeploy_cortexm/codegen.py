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
        elements = [str(x) for x in values]

    # WIESEP: Arrays have to be 4 byte aligned (at least in banshee)
    pad_bytes = (-(values.size * data_type.type_width // 8)) % 4
    if pad_bytes:
        elements += ["0"] * ((pad_bytes * 8 + data_type.type_width - 1) // data_type.type_width)

    return f"{data_type.type_name} {name}[] ={{{', '.join(elements)}}};\n"


def generate_test_inputs_header(deployer: NetworkDeployer, test_inputs: list[np.ndarray]) -> str:
    """Returns ``testinputs.h``: the input values as C arrays."""
    vectors = []
    ret_str = ""
    for index, values in enumerate(test_inputs):
        if np.prod(values.shape) == 0:
            continue

        buffer_name = f"input_{index}"

        # Skip inputs the network does not use
        if not deployer.ctxt.is_buffer(buffer_name):
            continue

        values = _shape_broadcast(deployer.ctxt, values, buffer_name)

        vector_name = f"testInputVector{index}"
        vectors.append(vector_name)
        ret_str += _c_array(deployer.ctxt.lookup(buffer_name)._type.referenced_type, vector_name, values)

    ret_str += f"void* testInputVector[{len(vectors)}] = {{{', '.join(vectors)}}};\n"

    return ret_str


def generate_test_outputs_header(deployer: NetworkDeployer, test_outputs: list[np.ndarray]) -> str:
    """Returns ``testoutputs.h``: the expected outputs as C arrays."""
    vectors = []
    ret_str = ""
    for index, values in enumerate(test_outputs):
        data_type = deployer.ctxt.lookup(f"output_{index}")._type.referenced_type

        vector_name = f"testOutputVector{index}"
        vectors.append(vector_name)
        ret_str += f"#define OUTPUTTYPE {data_type.type_name}\n"
        ret_str += f"#define ISOUTPUTFLOAT {int(data_type.type_name == 'float32_t')}\n"
        ret_str += _c_array(data_type, vector_name, values)

    ret_str += f"void* testOutputVector[{len(vectors)}] = {{{', '.join(vectors)}}};\n"

    return ret_str


def generate_network_header(deployer: NetworkDeployer) -> str:
    """Returns ``Network.h``: the I/O buffers and the entry points."""
    return f"""
    #ifndef __DEEPLOY_HEADER__
    #define __DEEPLOY_HEADER__
    #include <stdio.h>
    #include <stdint.h>
    #include <stdlib.h>
    {deployer.generate_include_string()}
    void RunNetwork(uint32_t core_id, uint32_t numThreads);
    void InitNetwork(uint32_t core_id, uint32_t numThread);

    {deployer.generate_io_buffer_initialization_code()}
    #endif
    """


def generate_network_implementation(deployer: NetworkDeployer, verbosity_cfg: CodeGenVerbosity) -> str:
    """Returns ``Network.c``: ``RunNetwork`` and ``InitNetwork``."""
    return f"""#include <stdio.h>
    #include <stdlib.h>
    #include <math.h>
    {deployer.generate_include_string()}

    #include "Network.h"

    {deployer.generate_buffer_initialization_code()}{deployer.generate_global_definition_code()}
    void RunNetwork(__attribute__((unused)) uint32_t core_id, __attribute__((unused)) uint32_t numThreads){{
    {deployer.generate_inference_initialization_code()}{deployer.generate_function(verbosity_cfg)}
    }}

    void InitNetwork(__attribute__((unused)) uint32_t core_id, __attribute__((unused)) uint32_t numThreads){{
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
        Folder for ``Network.c``, ``Network.h``, ``testinputs.h`` and
        ``testoutputs.h``; created if missing.
    verbosity_cfg : CodeGenVerbosity
        Passed to the deployer's code generation.
    """
    assert deployer.prepared, "An unprepared deployer was given"

    os.makedirs(out_dir, exist_ok = True)

    files = {
        "testinputs.h": generate_test_inputs_header(deployer, test_inputs),
        "testoutputs.h": generate_test_outputs_header(deployer, test_outputs),
        "Network.h": generate_network_header(deployer),
        "Network.c": generate_network_implementation(deployer, verbosity_cfg),
    }

    for file_name, source in files.items():
        path = os.path.join(out_dir, file_name)
        with open(path, "w") as f:
            f.write(source)
        try:
            subprocess.run(["clang-format", "-i", f"--style={_CLANG_FORMAT_STYLE}", path], check = True)
        except (OSError, subprocess.CalledProcessError) as e:
            log.warning(f"clang-format failed on {path} ({e}); left unformatted")
