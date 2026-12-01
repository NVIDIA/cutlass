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

"""Regression tests for true division of Vector values.

Integer division produces Float32 vectors, including their extracted elements.
Floating-point vectors retain their dtype. These tests verify runtime-input IR
and constant-folded values without requiring a CUDA GPU.
"""

import unittest

import cutlass
from cutlass._mlir import ir
from cutlass._mlir.dialects import arith, func
from cutlass._mlir.passmanager import PassManager
from cutlass._mlir_helpers.vector import Vector

TYPES = (
    cutlass.Int32,
    cutlass.Int8,
    cutlass.Uint8,
    cutlass.Int64,
    cutlass.Boolean,
    cutlass.Float16,
    cutlass.Float64,
)
OPERANDS = ("python_int", "python_float", "float32_scalar", "vector")


def _inputs(dtype, reverse):
    if dtype is cutlass.Boolean:
        # Exercise both Boolean values, keeping reverse denominators nonzero.
        values = (True, True, True, True) if reverse else (False, True, False, True)
        return values, (True, True, True, True)
    if dtype is cutlass.Uint8:
        return (1, 3, 129, 255), (2, 4, 8, 16)
    if dtype is cutlass.Float64:
        return (1 + 2**-40, -3, 5, -7), (2, 4, 8, 16)
    return (1, -3, 5, -7), (2, 4, 8, 16)


def _folded_returns(module, fn):
    PassManager.parse("builtin.module(canonicalize)").run(module.operation)
    module.operation.verify()
    return [
        ir.FloatAttr(value.owner.attributes["value"]).value
        for value in fn.entry_block.operations[-1].operands
    ]


class VectorTrueDivTest(unittest.TestCase):
    def _check_division(self, dtype, operand_kind, reverse, runtime):
        values, divisors = _inputs(dtype, reverse)
        scalar = 2 if operand_kind == "python_int" else 2.5
        result_dtype = dtype if dtype.is_float else cutlass.Float32
        with ir.Context(), ir.Location.unknown():
            module = ir.Module.create()
            vec_ty = ir.VectorType.get([4], dtype.mlir_type)
            arg_types = [vec_ty, vec_ty, cutlass.Float32.mlir_type] if runtime else []
            with ir.InsertionPoint(module.body):
                fn = func.FuncOp(
                    "divide",
                    ir.FunctionType.get(arg_types, [result_dtype.mlir_type] * 4),
                )
                with ir.InsertionPoint(fn.add_entry_block()):
                    if runtime:
                        x = Vector(fn.arguments[0], dtype=dtype)
                        y = Vector(fn.arguments[1], dtype=dtype)
                        scalar_ir = fn.arguments[2]
                    else:
                        x = Vector.from_elements(values, dtype)
                        y = Vector.from_elements(divisors, dtype)
                        scalar_ir = arith.ConstantOp(
                            cutlass.Float32.mlir_type, float(scalar)
                        ).result
                    other = {
                        "python_int": scalar,
                        "python_float": float(scalar),
                        "float32_scalar": cutlass.Float32(scalar_ir),
                        "vector": y,
                    }[operand_kind]
                    if reverse and operand_kind == "vector":
                        # y / x dispatches to y.__truediv__; explicitly exercise
                        # the reflected method with a Vector operand as well.
                        result = x.__rtruediv__(other)
                    else:
                        result = other / x if reverse else x / other
                    elements = [result[i] for i in range(4)]
                    if runtime:
                        self.assertIsInstance(result, Vector)
                        self.assertIs(result.dtype, result_dtype)
                        self.assertEqual(
                            result.type.element_type, result_dtype.mlir_type
                        )
                        self.assertEqual(tuple(result.type.shape), (4,))
                        for element in elements:
                            self.assertIsInstance(element, result_dtype)
                            value = element.ir_value()
                            self.assertEqual(value.type, result_dtype.mlir_type)
                            self.assertEqual(value.owner.name, "vector.extract")
                    func.ReturnOp([result_dtype(e).ir_value() for e in elements])
            module.operation.verify()
            self.assertNotIn("arith.fptosi", str(module))
            self.assertNotIn("arith.fptoui", str(module))
            if not runtime:
                other_values = divisors if operand_kind == "vector" else (scalar,) * 4
                expected = [
                    b / a if reverse else a / b for a, b in zip(values, other_values)
                ]
                tolerance = {
                    cutlass.Float16: 1e-3,
                    cutlass.Float32: 1e-6,
                    cutlass.Float64: 1e-13,
                }[result_dtype]
                for actual, reference in zip(_folded_returns(module, fn), expected):
                    # Float16 controls round the quotient at half precision.
                    self.assertAlmostEqual(
                        actual, reference, delta=max(abs(reference), 1.0) * tolerance
                    )

    def test_runtime_result_and_element_types(self):
        for dtype in TYPES:
            for operand_kind in OPERANDS:
                for reverse in (False, True):
                    with self.subTest(
                        dtype=dtype.__name__, operand=operand_kind, reverse=reverse
                    ):
                        self._check_division(dtype, operand_kind, reverse, runtime=True)

    def test_extracted_values(self):
        for dtype in TYPES:
            for operand_kind in OPERANDS:
                for reverse in (False, True):
                    with self.subTest(
                        dtype=dtype.__name__, operand=operand_kind, reverse=reverse
                    ):
                        self._check_division(
                            dtype, operand_kind, reverse, runtime=False
                        )

    def test_reciprocal_normalization(self):
        with ir.Context(), ir.Location.unknown():
            module = ir.Module.create()
            with ir.InsertionPoint(module.body):
                fn = func.FuncOp(
                    "normalize",
                    ir.FunctionType.get([], [cutlass.Float32.mlir_type] * 8),
                )
                with ir.InsertionPoint(fn.add_entry_block()):
                    counts = Vector.from_elements((2, 4, 8, 16), cutlass.Int32)
                    weights = 1 / counts
                    # Scale after extraction: stale integer metadata used to
                    # truncate every reciprocal to zero at this point.
                    elements = [weights[i] for i in range(4)]
                    func.ReturnOp(
                        [cutlass.Float32(e).ir_value() for e in elements]
                        + [cutlass.Float32(e * 64).ir_value() for e in elements]
                    )
            module.operation.verify()
            self.assertEqual(
                _folded_returns(module, fn),
                [0.5, 0.25, 0.125, 0.0625, 32.0, 16.0, 8.0, 4.0],
            )


if __name__ == "__main__":
    unittest.main()
