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

"""
Unit tests for Vector reduction fastmath and true division.
"""

import unittest

import cutlass
from cutlass._mlir import ir
from cutlass._mlir.dialects import arith, func
from cutlass._mlir.passmanager import PassManager
from cutlass._mlir_helpers.vector import Vector


def _reduce_ir(fastmath=None):
    """Return the IR for a ``Vector.reduce("add")`` over ``vector<16xf32>``."""
    with ir.Context(), ir.Location.unknown():
        module = ir.Module.create()
        vec_ty = ir.VectorType.get([16], ir.F32Type.get())
        with ir.InsertionPoint(module.body):
            fn = func.FuncOp("test", ir.FunctionType.get([vec_ty], []))
            with ir.InsertionPoint(fn.add_entry_block()):
                Vector(fn.arguments[0]).reduce("add", fastmath=fastmath)
                func.ReturnOp([])
        module.operation.verify()
        return str(module)


class TestVectorReduceFastmath(unittest.TestCase):
    def test_fastmath_flag(self):
        self.assertIn("fastmath<reassoc>", _reduce_ir(arith.FastMathFlags.reassoc))
        self.assertNotIn("reassoc", _reduce_ir())


class TestVectorTrueDiv(unittest.TestCase):
    def test_result_types_and_values(self):
        for dtype in (
            cutlass.Int32,
            cutlass.Int8,
            cutlass.Uint8,
            cutlass.Int64,
            cutlass.Boolean,
            cutlass.Float16,
            cutlass.Float64,
        ):
            for operand in ("int", "float", "scalar", "vector"):
                for reverse in (False, True):
                    with self.subTest(
                        dtype=dtype.__name__, operand=operand, reverse=reverse
                    ):
                        self._check_division(dtype, operand, reverse)

    def _check_division(self, dtype, operand, reverse):
        result_dtype = dtype if dtype.is_float else cutlass.Float32
        values, divisors = (1, -3, 5, -7), (2, 4, 8, 16)
        if dtype is cutlass.Boolean:
            values = (True,) * 4 if reverse else (False, True, False, True)
            divisors = (True,) * 4
        elif dtype is cutlass.Uint8:
            values = (1, 3, 129, 255)
        elif dtype is cutlass.Float64:
            values = (1 + 2**-40, -3, 5, -7)
        scalar = 2 if operand == "int" else 2.5
        other_values = divisors if operand == "vector" else (scalar,) * 4
        expected = [b / a if reverse else a / b for a, b in zip(values, other_values)]
        tolerance = {
            cutlass.Float16: 1e-3,
            cutlass.Float32: 1e-6,
            cutlass.Float64: 1e-13,
        }[result_dtype]
        with ir.Context(), ir.Location.unknown():
            module = ir.Module.create()
            vec_ty = ir.VectorType.get([4], dtype.mlir_type)
            with ir.InsertionPoint(module.body):
                fn = func.FuncOp(
                    "divide",
                    ir.FunctionType.get(
                        [vec_ty, vec_ty, cutlass.Float32.mlir_type],
                        [result_dtype.mlir_type] * 4,
                    ),
                )
                with ir.InsertionPoint(fn.add_entry_block()):
                    x = Vector(fn.arguments[0], dtype=dtype)
                    other = {
                        "int": 2,
                        "float": 2.5,
                        "scalar": cutlass.Float32(fn.arguments[2]),
                        "vector": Vector(fn.arguments[1], dtype=dtype),
                    }[operand]
                    # Vector / Vector normally calls __truediv__; also check
                    # the reflected method explicitly with a Vector operand.
                    if reverse and operand == "vector":
                        result = x.__rtruediv__(other)
                    else:
                        result = other / x if reverse else x / other
                    self.assertIs(result.dtype, result_dtype)
                    self.assertEqual(
                        result.type, ir.VectorType.get([4], result_dtype.mlir_type)
                    )
                    elements = [result[i] for i in range(4)]
                    for element in elements:
                        self.assertIsInstance(element, result_dtype)
                    func.ReturnOp([e.ir_value() for e in elements])
            module.operation.verify()
            self.assertNotIn("arith.fptosi", str(module))
            self.assertNotIn("arith.fptoui", str(module))

            # Fold the same runtime-input IR with known inputs to check that
            # extraction preserves fractions. No CUDA GPU is required.
            with ir.InsertionPoint.at_block_begin(fn.entry_block):
                constants = (
                    Vector.from_elements(values, dtype),
                    Vector.from_elements(divisors, dtype),
                    cutlass.Float32(2.5).ir_value(),
                )
            for argument, constant in zip(fn.arguments, constants):
                argument.replace_all_uses_with(constant)
            PassManager.parse("builtin.module(canonicalize)").run(module.operation)
            module.operation.verify()
            for value, reference in zip(
                fn.entry_block.operations[-1].operands, expected
            ):
                actual = ir.FloatAttr(value.owner.attributes["value"]).value
                self.assertAlmostEqual(
                    actual, reference, delta=max(abs(reference), 1.0) * tolerance
                )


if __name__ == "__main__":
    unittest.main()
