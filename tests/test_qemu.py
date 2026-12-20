# SPDX-FileCopyrightText: 2026 ETH Zurich and University of Bologna
#
# SPDX-License-Identifier: Apache-2.0
"""Deploys each network in this folder, builds it and runs it in QEMU."""

import subprocess
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).parent
REPO_DIR = TESTS_DIR.parent
TESTS = sorted(path.parent.relative_to(TESTS_DIR) for path in TESTS_DIR.rglob("network.onnx"))


def _run(*args: str | Path) -> str:
    result = subprocess.run(args,
                            cwd = REPO_DIR,
                            stdout = subprocess.PIPE,
                            stderr = subprocess.STDOUT,
                            text = True,
                            timeout = 600)
    assert result.returncode == 0, result.stdout
    return result.stdout


@pytest.mark.parametrize("test", TESTS, ids = str)
def test_qemu(test: Path, tmp_path: Path):
    network_dir = tmp_path / "network"
    build_dir = tmp_path / "build"
    _run(sys.executable, "scripts/deploy.py", TESTS_DIR / test, "-o", network_dir)
    _run("cmake", f"-DGENERATED_SOURCE={network_dir}", "-S", REPO_DIR, "-B", build_dir)
    output = _run("cmake", "--build", build_dir, "--target", "qemu_deeploytest")
    assert "Errors: 0 out of" in output, output
