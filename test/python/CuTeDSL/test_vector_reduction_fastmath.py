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
        with ir.Context(), ir.Location.unknown():
            module = ir.Module.create()
            vec_ty = ir.VectorType.get([2], cutlass.Uint8.mlir_type)
            mask_ty = ir.VectorType.get([2], cutlass.Boolean.mlir_type)
            with ir.InsertionPoint(module.body):
                fn = func.FuncOp(
                    "test",
                    ir.FunctionType.get([vec_ty, cutlass.Uint8.mlir_type, mask_ty], []),
                )
                with ir.InsertionPoint(fn.add_entry_block()):
                    x = Vector(fn.arguments[0], dtype=cutlass.Uint8)
                    scalar = cutlass.Uint8(fn.arguments[1])
                    mask = Vector(fn.arguments[2], dtype=cutlass.Boolean)
                    zero = Vector.from_elements((0, 0), cutlass.Uint8)
                    one = Vector.from_elements((1, 1), cutlass.Uint8)
                    helpers = {
                        "full_explicit": lambda: cutlass.full((2,), 255, cutlass.Uint8),
                        "full_scalar": lambda: cutlass.full((2,), scalar),
                        "broadcast_scalar": lambda: vector.broadcast_to(scalar, (2,)),
                        "broadcast_vector": lambda: vector.broadcast_to(x, (2, 2)),
                        "where_vectors": lambda: vector.where(mask, x, zero),
                        "where_literal_lhs": lambda: vector.where(mask, 0, x),
                        "where_scalars": lambda: vector.where(
                            mask, scalar, cutlass.Uint8(0)
                        ),
                        "outerproduct": lambda: vector.outerproduct(x, one),
                    }
                    for name, build in helpers.items():
                        with self.subTest(helper=name):
                            result = build()
                            self.assertIs(result.dtype, cutlass.Uint8)
                            self.assertIsInstance(
                                result[(0,) * len(result.shape)], cutlass.Uint8
                            )
                            self.assertEqual(
                                result.to(cutlass.Float32).owner.name, "arith.uitofp"
                            )
                    selected = vector.where(mask, x, 0)
                    for kind in ("min", "max"):
                        kind_attr = (
                            selected.reduce(kind).ir_value().owner.attributes["kind"]
                        )
                        self.assertIn(f"<{kind}ui>", str(kind_attr))
                    func.ReturnOp([])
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


if __name__ == "__main__":
    unittest.main()
