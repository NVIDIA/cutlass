# SPDX-FileCopyrightText: Copyright (c) 2025 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: LicenseRef-NvidiaProprietary
#
# Use of this software is governed by the terms and conditions of the
# NVIDIA End User License Agreement (EULA), available at:
# https://docs.nvidia.com/cutlass/latest/media/docs/pythonDSL/license.html
#
# Any use, reproduction, disclosure, or distribution of this software
# and related documentation outside the scope permitted by the EULA
# is strictly prohibited.

import unittest

import cutlass
import cutlass.cute as cute
from cutlass import Int32, Int64


@cute.jit
def _mixed_runtime_step(start: Int32, stop: Int64, step: Int32):
    for i in range(start, stop, step):
        Int64(i)


@cute.jit
def _int64_runtime_step(start: Int64, stop: Int64, step: Int64):
    for i in cutlass.range(start, stop, step):
        Int64(i)


@cute.jit
def _int32_runtime_step(start: Int32, stop: Int32, step: Int32):
    for i in range(start, stop, step):
        Int32(i)


class TestRuntimeRangeStep(unittest.TestCase):
    def test_mixed_width_bounds(self):
        cute.compile(_mixed_runtime_step, Int32(0), Int64(40), Int32(3))

    def test_cutlass_range_with_int64_bounds(self):
        cute.compile(_int64_runtime_step, Int64(40), Int64(0), Int64(-3))

    def test_int32_control(self):
        cute.compile(_int32_runtime_step, Int32(0), Int32(40), Int32(3))


@cute.kernel
def _range_sum_kernel(start: Int64, stop: Int32, step: Int32, out: cute.Pointer):
    result = cute.make_tensor(out, cute.make_layout(2))
    count = Int64(0)
    total = Int64(0)
    for i in range(start, stop, step):
        count += 1
        total += i
    result[0] = count
    result[1] = total


@cute.jit
def _range_sum_launch(start: Int64, stop: Int32, step: Int32, out: cute.Pointer):
    _range_sum_kernel(start, stop, step, out).launch(grid=(1, 1, 1), block=(1, 1, 1))


class TestRuntimeRangeExecution(unittest.TestCase):
    def test_iteration_count_and_sum_match_python(self):
        from ctypes import addressof, c_int64, sizeof

        from cuda.bindings import driver
        from cutlass.cute.runtime import make_ptr

        def check(status, *results):
            self.assertEqual(status, driver.CUresult.CUDA_SUCCESS)
            return results[0] if results else None

        if driver.cuInit(0)[0] != driver.CUresult.CUDA_SUCCESS:
            self.skipTest("requires a CUDA device")
        if not check(*driver.cuDeviceGetCount()):
            self.skipTest("requires a CUDA device")
        cuda_device = check(*driver.cuDeviceGet(0))
        original_context = check(*driver.cuCtxGetCurrent())
        context = check(*driver.cuDevicePrimaryCtxRetain(cuda_device))
        self.addCleanup(lambda: check(*driver.cuDevicePrimaryCtxRelease(cuda_device)))
        check(*driver.cuCtxSetCurrent(context))
        self.addCleanup(lambda: check(*driver.cuCtxSetCurrent(original_context)))
        result = (c_int64 * 2)()
        device = check(*driver.cuMemAlloc(sizeof(result)))
        self.addCleanup(lambda: check(*driver.cuMemFree(device)))
        out = make_ptr(Int64, int(device), cutlass.AddressSpace.gmem)
        compiled = cute.compile(_range_sum_launch, Int64(0), Int32(1), Int32(1), out)

        for start, stop, step in (
            (0, 40, 3), (40, 0, -3), (5, 4, 3), (2**33, 0, -2**30)
        ):
            with self.subTest(start=start, stop=stop, step=step):
                compiled(Int64(start), Int32(stop), Int32(step), out)
                check(*driver.cuCtxSynchronize())
                check(*driver.cuMemcpyDtoH(addressof(result), device, sizeof(result)))
                expected = range(start, stop, step)
                self.assertEqual(tuple(result), (len(expected), sum(expected)))
