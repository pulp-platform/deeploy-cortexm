# SPDX-FileCopyrightText: 2026 ETH Zurich and University of Bologna
#
# SPDX-License-Identifier: Apache-2.0

FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        cmake \
        gcc-arm-none-eabi \
        git \
        make \
        picolibc-arm-none-eabi \
        python3 \
        python3-venv \
        qemu-system-arm && \
    rm -rf /var/lib/apt/lists/*

ENV PATH=/opt/venv/bin:$PATH

COPY pyproject.toml /tmp/deeploy-cortexm/
RUN python3 -m venv /opt/venv && \
    pip install --no-cache-dir /tmp/deeploy-cortexm clang-format pytest pytest-xdist && \
    pip uninstall -y deeploy-cortexm deeploy-core && \
    rm -r /tmp/deeploy-cortexm
