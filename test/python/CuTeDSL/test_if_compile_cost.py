# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: LicenseRef-NvidiaProprietary
#
# Use of this software is governed by the terms and conditions of the
# NVIDIA End User License Agreement (EULA), available at:
# https://docs.nvidia.com/cutlass/latest/media/docs/pythonDSL/license.html
#
# Any use, reproduction, disclosure, or distribution of this software
# and related documentation outside the scope permitted by the EULA
# is strictly prohibited.

"""
Compile cost of runtime ``if`` regions under FrontendNext: the end of an ``if``
arm must not revisit every object the trace has touched.
"""

import sys
import unittest

import cutlass
import cutlass.cute as cute
from cutlass import Int32
from cutlass.cute.runtime import make_fake_compact_tensor


class _Box:
    def __init__(self):
        self.v = None


def _calls(ifs, objects):
    """Python and C calls of one compile: deterministic, unlike its time."""
    boxes = [_Box() for _ in range(objects)]

    @cute.kernel
    def kernel(x: cute.Tensor):
        tid, _, _ = cute.arch.thread_idx()
        for k in cutlass.range_constexpr(objects):
            boxes[k].v = x[k]
        for j in cutlass.range_constexpr(ifs):
            if tid < j:
                x[j] = x[j] + 1

    @cute.jit
    def launch(x: cute.Tensor):
        kernel(x).launch(grid=(1, 1, 1), block=(32, 1, 1))

    x = make_fake_compact_tensor(Int32, (128,))
    count = 0

    def profile(_frame, event, _arg):
        nonlocal count
        if event in ("call", "c_call"):
            count += 1

    previous = sys.getprofile()
    sys.setprofile(profile)
    try:
        cute.compile[cute.FrontendNext](launch, x)
    finally:
        sys.setprofile(previous)
    return count


class TestIfCompileCost(unittest.TestCase):
    def test_if_cost_per_touched_object(self):
        _calls(1, 1)  # process-once work
        ifs, objects = 16, 64
        growth = (
            _calls(ifs, objects) - _calls(ifs, 0) - _calls(0, objects) + _calls(0, 0)
        )
        # Calls per if per object: 35 in 4.8.1, 155 when every arm end rebuilt
        # the attribute key-sets of all those objects, 98 without that.
        self.assertLess(growth / (ifs * objects), 125)


if __name__ == "__main__":
    unittest.main()
