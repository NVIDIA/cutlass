# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

"""Launch an empty CuTeDSL kernel as a minimal CI smoke test."""

import cuda.bindings.runtime as cuda_runtime

import cutlass.cute as cute
from cutlass.base_dsl.runtime.cuda import checkCudaErrors


@cute.kernel
def noop_kernel():
    pass


@cute.jit
def noop():
    noop_kernel().launch(grid=[1, 1, 1], block=[1, 1, 1])


def run():
    cute.compile(noop)()
    checkCudaErrors(cuda_runtime.cudaDeviceSynchronize())
    return "NOOP Deliberate FAIL"


if __name__ == "__main__":
    print(run())
