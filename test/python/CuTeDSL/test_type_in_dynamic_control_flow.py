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
Unit tests for a type (e.g. a dtype such as ``cutlass.Float32``) assigned inside
runtime control flow. A type is not a runtime value, so the compiler reports
TYPE_DYNAMIC_EXPR_UNSUPPORTED at the ``if`` / ``for``. The tests only compile,
so they need no GPU.
"""

import unittest

import cutlass
import cutlass.cute as cute
from cutlass.base_dsl.common import DSLUserCodeError


@cute.jit
def _type_in_runtime_if(n: cutlass.Int32):
    dtype = cutlass.Float32
    if n > 0:
        dtype = cutlass.Float16
    cute.printf("%d\n", dtype.width)


@cute.jit
def _type_in_runtime_for(n: cutlass.Int32):
    dtype = cutlass.Float32
    for _ in cutlass.range(n):
        dtype = cutlass.Float16
    cute.printf("%d\n", dtype.width)


@cute.jit
def _type_in_constexpr_if(n: cutlass.Int32, half: cutlass.Constexpr[bool]):
    dtype = cutlass.Float32
    if cutlass.const_expr(half):
        dtype = cutlass.Float16
    cute.printf("%d %d\n", n, dtype.width)


class TestTypeInDynamicControlFlow(unittest.TestCase):
    def test_runtime_control_flow_reports_a_diagnostic(self):
        for func in (_type_in_runtime_if, _type_in_runtime_for):
            with self.subTest(func=func.__name__):
                with self.assertRaises(DSLUserCodeError) as ctx:
                    cute.compile(func, cutlass.Int32(1))
                self.assertEqual(ctx.exception.code, "TYPE_DYNAMIC_EXPR_UNSUPPORTED")
                self.assertIn("dtype", str(ctx.exception))
                self.assertIn("`Float32` is a type, not a value", str(ctx.exception))

    def test_compile_time_control_flow_still_compiles(self):
        cute.compile(_type_in_constexpr_if, cutlass.Int32(1), True)


if __name__ == "__main__":
    unittest.main()
