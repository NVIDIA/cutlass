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
Unit tests for list aliasing across dynamic control flow.

A list element written inside a dynamic ``for`` / ``if`` / ``while`` must be
visible through every reference to the same list object, as in Python and as
already happens for dicts. The region results used to be rebuilt as a new list
bound only to the written name, so a second name, or a tuple or list holding
the original list, kept the pre-region values (NVIDIA/cutlass#4104).
"""

import unittest

import cutlass.cute as cute
from cutlass import Int32

try:
    import torch
    from cutlass.cute.runtime import from_dlpack

    _HAS_CUDA = torch.cuda.is_available()
except ImportError:  # pragma: no cover - torch is optional
    torch = None
    _HAS_CUDA = False


@cute.kernel
def _for_tuple_alias_kernel(res: cute.Tensor, a: Int32, n: Int32):
    acc = [a]
    state = (acc, 0)  # state[0] is the same list object as acc
    for i in range(n):
        acc[0] = acc[0] + i
    res[0] = acc[0]
    res[1] = state[0][0]


@cute.kernel
def _if_name_alias_kernel(res: cute.Tensor, a: Int32, n: Int32):
    xs = [a, a]
    ys = xs
    if n > 0:
        xs[1] = a + n
    else:
        xs[1] = a - n
    res[0] = xs[1]
    res[1] = ys[1]


@cute.kernel
def _while_nested_row_kernel(res: cute.Tensor, a: Int32, n: Int32):
    rows = [[a, a], [a, a]]
    r = rows[1]
    i = Int32(0)
    while i < n:
        rows[1][0] = rows[1][0] + Int32(1)
        i = i + Int32(1)
    res[0] = rows[1][0]
    res[1] = r[0]


@cute.kernel
def _alias_read_inside_loop_kernel(res: cute.Tensor, a: Int32, n: Int32):
    acc = [a]
    alias = acc
    total = Int32(0)
    for i in range(n):
        acc[0] = acc[0] + Int32(1)
        total = total + alias[0]
    res[0] = total
    res[1] = alias[0]


@cute.jit
def _launch_for(res: cute.Tensor, a: Int32, n: Int32):
    _for_tuple_alias_kernel(res, a, n).launch(grid=(1, 1, 1), block=(1, 1, 1))


@cute.jit
def _launch_if(res: cute.Tensor, a: Int32, n: Int32):
    _if_name_alias_kernel(res, a, n).launch(grid=(1, 1, 1), block=(1, 1, 1))


@cute.jit
def _launch_while(res: cute.Tensor, a: Int32, n: Int32):
    _while_nested_row_kernel(res, a, n).launch(grid=(1, 1, 1), block=(1, 1, 1))


@cute.jit
def _launch_read_inside(res: cute.Tensor, a: Int32, n: Int32):
    _alias_read_inside_loop_kernel(res, a, n).launch(grid=(1, 1, 1), block=(1, 1, 1))


@unittest.skipUnless(_HAS_CUDA, "requires a CUDA device")
class TestListAliasInDynamicControlFlow(unittest.TestCase):
    def _run(self, launch, a, n):
        res = torch.full((2,), -1, dtype=torch.int32, device="cuda")
        launch(from_dlpack(res), a, n)
        torch.cuda.synchronize()
        return res.tolist()

    def test_for_tuple_alias(self):
        # 3 + 0 + 1 + 2 + 3 = 9 through both references.
        self.assertEqual(self._run(_launch_for, 3, 4), [9, 9])

    def test_if_name_alias(self):
        self.assertEqual(self._run(_launch_if, 3, 4), [7, 7])
        self.assertEqual(self._run(_launch_if, 3, -2), [5, 5])

    def test_while_nested_row_alias(self):
        self.assertEqual(self._run(_launch_while, 3, 4), [7, 7])

    def test_alias_read_inside_loop(self):
        # alias[0] reads 4, 5, 6 on the three iterations.
        self.assertEqual(self._run(_launch_read_inside, 3, 3), [15, 6])

    def test_list_argument_not_mutated(self):
        """A host-side list passed to a jit function must not be overwritten
        with IR values: only control-flow results are written back."""

        @cute.jit
        def entry(res: cute.Tensor, vals: list):
            _for_tuple_alias_kernel(res, vals[0], vals[1]).launch(
                grid=(1, 1, 1), block=(1, 1, 1)
            )

        vals = [Int32(3), Int32(4)]
        before = list(vals)
        res = torch.full((2,), -1, dtype=torch.int32, device="cuda")
        entry(from_dlpack(res), vals)
        torch.cuda.synchronize()
        self.assertEqual(res.tolist(), [9, 9])
        self.assertEqual(len(vals), 2)
        self.assertTrue(all(v is b for v, b in zip(vals, before)))


if __name__ == "__main__":
    unittest.main()
