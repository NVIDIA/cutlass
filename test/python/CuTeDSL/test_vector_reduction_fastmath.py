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
Unit tests for Vector reductions and element dtype preservation.
"""

import unittest

import cutlass
from cutlass._mlir import ir
from cutlass._mlir.dialects import arith, func
from cutlass._mlir.passmanager import PassManager
from cutlass._mlir_helpers import vector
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


class TestVectorDtypePreservation(unittest.TestCase):
    def test_helpers_preserve_runtime_dtype(self):
        for dtype in (
            cutlass.Uint8,
            cutlass.Uint16,
            cutlass.Uint32,
            cutlass.Uint64,
            cutlass.Int8,
            cutlass.Float32,
        ):
            with ir.Context(), ir.Location.unknown():
                module = ir.Module.create()
                vec_ty = ir.VectorType.get([2], dtype.mlir_type)
                mask_ty = ir.VectorType.get([2], cutlass.Boolean.mlir_type)
                with ir.InsertionPoint(module.body):
                    fn = func.FuncOp(
                        "test",
                        ir.FunctionType.get([vec_ty, dtype.mlir_type, mask_ty], []),
                    )
                    with ir.InsertionPoint(fn.add_entry_block()):
                        x = Vector(fn.arguments[0], dtype=dtype)
                        scalar = dtype(fn.arguments[1])
                        mask = Vector(fn.arguments[2], dtype=cutlass.Boolean)
                        zero = Vector.from_elements((0, 0), dtype)
                        one = Vector.from_elements((1, 1), dtype)
                        acc = vector.broadcast_to(zero, (2, 2))
                        helpers = {
                            "full_explicit": lambda: cutlass.full((2,), 1, dtype),
                            "full_scalar": lambda: cutlass.full((2,), scalar),
                            "full_like": lambda: cutlass.full_like(x, scalar),
                            "zeros_like": lambda: vector.zeros_like(x),
                            "ones_like": lambda: vector.ones_like(x),
                            "empty_like": lambda: vector.empty_like(x),
                            "broadcast_scalar": lambda: vector.broadcast_to(
                                scalar, (2,)
                            ),
                            "broadcast_vector": lambda: vector.broadcast_to(x, (2, 2)),
                            "where_vectors": lambda: vector.where(mask, x, zero),
                            "where_literal_rhs": lambda: vector.where(mask, x, 0),
                            "where_literal_lhs": lambda: vector.where(mask, 0, x),
                            "where_scalars": lambda: vector.where(
                                mask, scalar, dtype(0)
                            ),
                            "outerproduct": lambda: vector.outerproduct(x, one),
                            "outerproduct_acc": lambda: vector.outerproduct(
                                x, one, acc
                            ),
                        }
                        for name, build in helpers.items():
                            with self.subTest(dtype=dtype.__name__, helper=name):
                                result = build()
                                self.assertIs(result.dtype, dtype)
                                element = result[(0,) * len(result.shape)]
                                self.assertIsInstance(element, dtype)
                                converted = result.to(cutlass.Float32)
                                if not dtype.is_float:
                                    expected = (
                                        "arith.sitofp"
                                        if dtype.signed
                                        else "arith.uitofp"
                                    )
                                    self.assertEqual(converted.owner.name, expected)
                        func.ReturnOp([])
                module.operation.verify()

    def test_untyped_inputs_and_explicit_override(self):
        with ir.Context(), ir.Location.unknown():
            module = ir.Module.create()
            with ir.InsertionPoint(module.body):
                mask = Vector.from_elements((True, False), cutlass.Boolean)
                for value, dtype in (
                    (7, cutlass.Int32),
                    (1.5, cutlass.Float32),
                    (True, cutlass.Boolean),
                ):
                    with self.subTest(dtype=dtype.__name__):
                        self.assertIs(cutlass.full((2,), value).dtype, dtype)
                        self.assertIs(vector.broadcast_to(value, (2,)).dtype, dtype)
                        self.assertIs(vector.where(mask, value, value).dtype, dtype)
                scalar = cutlass.Uint8(255)
                self.assertIs(
                    cutlass.full((2,), scalar, cutlass.Float32).dtype, cutlass.Float32
                )
                self.assertIs(cutlass.full((2,), scalar.ir_value()).dtype, cutlass.Int8)
                self.assertIs(
                    vector.broadcast_to(scalar.ir_value(), (2,)).dtype, cutlass.Int8
                )
            module.operation.verify()

    def test_where_dequantization_values(self):
        with ir.Context(), ir.Location.unknown():
            module = ir.Module.create()
            with ir.InsertionPoint(module.body):
                fn = func.FuncOp(
                    "dequantize",
                    ir.FunctionType.get([], [cutlass.Float32.mlir_type] * 2),
                )
                with ir.InsertionPoint(fn.add_entry_block()):
                    q = Vector.from_elements((128, 255), cutlass.Uint8)
                    zero = Vector.from_elements((0, 0), cutlass.Uint8)
                    mask = Vector.from_elements((True, True), cutlass.Boolean)
                    selected = vector.where(mask, q, zero)
                    out = (selected.to(cutlass.Float32) - 128.0) * 0.5
                    func.ReturnOp([out[0].ir_value(), out[1].ir_value()])
            module.operation.verify()
            PassManager.parse("builtin.module(canonicalize)").run(module.operation)
            module.operation.verify()
            actual = [
                ir.FloatAttr(value.owner.attributes["value"]).value
                for value in fn.entry_block.operations[-1].operands
            ]
            self.assertEqual(actual, [0.0, 63.5])

    def test_unsigned_reduction_ir(self):
        with ir.Context(), ir.Location.unknown():
            module = ir.Module.create()
            vec_ty = ir.VectorType.get([4], cutlass.Uint8.mlir_type)
            mask_ty = ir.VectorType.get([4], cutlass.Boolean.mlir_type)
            with ir.InsertionPoint(module.body):
                fn = func.FuncOp("reduce", ir.FunctionType.get([vec_ty, mask_ty], []))
                with ir.InsertionPoint(fn.add_entry_block()):
                    x = Vector(fn.arguments[0], dtype=cutlass.Uint8)
                    mask = Vector(fn.arguments[1], dtype=cutlass.Boolean)
                    selected = vector.where(mask, x, 0)
                    for kind in ("min", "max"):
                        reduced = selected.reduce(kind)
                        self.assertIsInstance(reduced, cutlass.Uint8)
                        self.assertIn(
                            f"<{kind}ui>",
                            str(reduced.ir_value().owner.attributes["kind"]),
                        )
                        self.assertEqual(
                            reduced.to(cutlass.Float32).ir_value().owner.name,
                            "arith.uitofp",
                        )
                    func.ReturnOp([])
            module.operation.verify()


if __name__ == "__main__":
    unittest.main()
