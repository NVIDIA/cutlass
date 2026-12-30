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

"""Check the combining operation emitted by TensorSSA reductions."""

import unittest

from cutlass import Boolean, Float32, Int32, Uint32
from cutlass._mlir import ir
from cutlass._mlir.dialects import func
from cutlass.cute import ReductionOp, TensorSSA


class TestTensorSSAReduction(unittest.TestCase):
    def test_min_max(self):
        cases = (
            (Int32, 0, ("maxsi", "minsi")),
            (Uint32, 0, ("maxui", "minui")),
            (Float32, 0.0, ("maximumf", "minimumf")),
            (Boolean, False, ("maximumf", "minimumf")),
        )
        for dtype, initial, kinds in cases:
            for op, kind in zip((ReductionOp.MAX, ReductionOp.MIN), kinds):
                for profile in (0, (None, 1)):
                    with self.subTest(dtype=dtype, op=op, profile=profile):
                        with ir.Context(), ir.Location.unknown():
                            module = ir.Module.create()
                            vector_type = ir.VectorType.get([8], dtype.mlir_type)
                            with ir.InsertionPoint(module.body):
                                fn = func.FuncOp(
                                    "test", ir.FunctionType.get([vector_type], [])
                                )
                                with ir.InsertionPoint(fn.add_entry_block()):
                                    TensorSSA(fn.arguments[0], (2, 4), dtype).reduce(
                                        op, dtype(initial), profile
                                    )
                                    func.ReturnOp([])
                            if dtype is Boolean and profile == 0:
                                # Boolean extrema remain unsupported.
                                with self.assertRaises(ir.MLIRError):
                                    module.operation.verify()
                                continue
                            module.operation.verify()
                            self.assertIn(f"<{kind}>", str(module))


if __name__ == "__main__":
    unittest.main()
