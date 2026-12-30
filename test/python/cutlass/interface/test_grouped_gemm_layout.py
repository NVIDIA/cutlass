#################################################################################################
#
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# 1. Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.
#
# 2. Redistributions in binary form must reproduce the above copyright notice,
# this list of conditions and the following disclaimer in the documentation
# and/or other materials provided with the distribution.
#
# 3. Neither the name of the copyright holder nor the names of its
# contributors may be used to endorse or promote products derived from
# this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
#
#################################################################################################

"""
Regression tests verifying GroupedGemm.construct preserves operand A's layout.
"""

import unittest
from unittest import mock

import cutlass_cppgen
from cutlass_cppgen.library_defaults import OptionRegistry
from cutlass_library import DataType, LayoutType


class TestGroupedGemmLayoutA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(cutlass_cppgen, "_nvcc_version", "12.4.0"):
            cls.registry = OptionRegistry(target_cc=80)

    def _construct_grouped_gemm(self, layout_a, layout_b, layout_c):
        with mock.patch.object(
            cutlass_cppgen.op.op, "get_option_registry", return_value=self.registry
        ):
            plan = cutlass_cppgen.op.GroupedGemm(
                element=DataType.f16,
                layout_A=layout_a,
                layout_B=layout_b,
                layout_C=layout_c,
                cc=80,
            )
            return plan.construct()

    def test_construct_tn_preserves_row_major_a(self):
        op = self._construct_grouped_gemm(
            LayoutType.RowMajor,
            LayoutType.ColumnMajor,
            LayoutType.RowMajor,
        )
        self.assertEqual(op.A.layout, LayoutType.RowMajor)
        self.assertEqual(op.B.layout, LayoutType.ColumnMajor)
        self.assertEqual(op.C.layout, LayoutType.RowMajor)
        self.assertIn("cutlass::half_t, cutlass::layout::RowMajor", op.rt_module.emit())

    def test_construct_nt_preserves_column_major_a(self):
        op = self._construct_grouped_gemm(
            LayoutType.ColumnMajor,
            LayoutType.RowMajor,
            LayoutType.RowMajor,
        )
        self.assertEqual(op.A.layout, LayoutType.ColumnMajor)
        self.assertEqual(op.B.layout, LayoutType.RowMajor)
        self.assertEqual(op.C.layout, LayoutType.RowMajor)
        emitted = op.rt_module.emit()
        self.assertIn("cutlass::half_t, cutlass::layout::ColumnMajor", emitted)


if __name__ == "__main__":
    unittest.main()
