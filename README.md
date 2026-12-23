# Deeploy for Arm Cortex-M

deeploy-cortexm compiles ONNX networks into C for Arm Cortex-M microcontrollers, using the [CMSIS-NN](https://github.com/ARM-software/CMSIS-NN) kernels. It is a platform for [Deeploy](https://github.com/pulp-platform/Deeploy): the compiler itself comes from the `deeploy-core` package. The repository also holds a test app that runs a compiled network in QEMU and checks its outputs.

## Repository layout

| Folder | Content |
|---|---|
| `deeploy_cortexm/` | The Python platform: deployer, parsers, layers, bindings and templates |
| `lib/` | The C library the generated code links, with CMSIS-NN as a submodule in `lib/third_party/` |
| `cmake/` | Toolchain files (GCC, LLVM) and the Cortex-M4 and QEMU settings |
| `app/` | The test app: copies the test inputs, runs the network and compares the outputs |
| `scripts/deploy.py` | Generates the C code of one network |
| `tests/` | The test networks and `test_qemu.py`, which runs them |

## Setup

Clone with the submodule:
```bash
git clone --recursive https://github.com/pulp-platform/deeploy-cortexm.git
cd deeploy-cortexm
```

### In the container (recommended)

The image has the Arm GCC toolchain with picolibc, CMake, QEMU, the Python dependencies, pytest and clang-format. CI publishes it on every push to `devel`; you can also build it yourself:
```bash
docker pull ghcr.io/pulp-platform/deeploy-cortexm:devel
# or
docker build -t ghcr.io/pulp-platform/deeploy-cortexm:devel .
```

Start it with the repository mounted, then install `deeploy-core` and this package:
```bash
docker run -it --rm -v "$PWD:/app/deeploy-cortexm" -w /app/deeploy-cortexm ghcr.io/pulp-platform/deeploy-cortexm:devel
pip install -e .
```

### Without the container

You need Python 3.12 or later, `arm-none-eabi-gcc` with picolibc, CMake 3.19 or later and `qemu-system-arm`. On Ubuntu 24.04:
```bash
sudo apt install cmake gcc-arm-none-eabi picolibc-arm-none-eabi qemu-system-arm
pip install -e .
```

`pip install -e .` installs `deeploy-core` from Deeploy's `devel` branch.

## Deploy and run a network

A network is a folder with `network.onnx`, `inputs.npz` and `outputs.npz`; the arrays in the npz files match the network's inputs and outputs by position.

```bash
python scripts/deploy.py tests/Kernels/Integer/Add/Regular    # writes build/network
cmake -DGENERATED_SOURCE=build/network -B build
cmake --build build --target qemu_deeploytest
```

The last command builds the test app and runs it in QEMU. It ends with the number of wrong output bytes, for example `Errors: 0 out of 500`.

`deploy.py` writes:
- `deeploy_network.h` and `deeploy_network.c`: the network, with `deeploy_network_init()` and `deeploy_network_run()`, and its input and output buffers. The file names and the C names come from the deployer's name, `deeploy_network`;
- `deeploy_network_test_vectors.c` and `deeploy_network_test_vectors.h`: the test inputs and the expected outputs;
- `deeployStates/`: the graphs Deeploy exports between its compilation stages, for debugging.

To build with LLVM instead of GCC, configure with `-DTOOLCHAIN=LLVM -DTOOLCHAIN_INSTALL_DIR=<LLVM install>`. The install must have picolibc for Arm in `picolibc/arm`, as in Deeploy's container.

## Tests

```bash
pytest -n auto              # all networks in tests/, in parallel
pytest -k WaveFormer        # one network
```

Each test deploys one network from `tests/`, builds it and runs it in QEMU, and passes when no output byte is wrong. A new folder in `tests/` with the three files is a new test.

## Formatting and licenses

[pre-commit](https://pre-commit.com) runs yapf, isort, autoflake and ruff on Python, clang-format on C, yamllint, and `reuse lint`:
```bash
pip install pre-commit
pre-commit run --all-files
pre-commit install          # optional: run on every commit
```

CI runs the same hooks, and the tests in the container. `pre-commit autoupdate` moves the hooks to their latest releases; check that it did not pick a pre-release.

## License

The code is under the [Apache 2.0 license](LICENSES/Apache-2.0.txt). The networks in `tests/` and the Markdown files are under [CC BY-ND 4.0](LICENSES/CC-BY-ND-4.0.txt). CMSIS-NN keeps its own license. `reuse spdx` lists the license of every file.
