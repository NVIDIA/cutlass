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
Unit tests for the SMEM layout of an N-major tf32 B operand.

tcgen05 reads an MN-major tf32 operand correctly only through the MN_SW128_32B
atom, which spans 32 elements of N. ``make_smem_layout_b`` used to fall back to
MN_SW64 / MN_SW32 / MN_INTER when the N extent per CTA was not a multiple of 32
(e.g. a 2-CTA MMA tiler N of 32 or 96, which ``dense_gemm.py`` accepts), and the
MMA then silently computed zeros. It must raise ``CantImplementError`` instead,
like ``sm100_smem_selector`` does in the C++ builders.

The checks are host-only: the layout is built while tracing, nothing is launched.
"""

import unittest

import cutlass
import cutlass.cute as cute
import cutlass.utils.blackwell_helpers as sm100_utils
from cutlass.cute.nvgpu import OperandMajorMode, tcgen05
from cutlass.testing import CantImplementError

ONE, TWO = tcgen05.CtaGroup.ONE, tcgen05.CtaGroup.TWO
K, MN = OperandMajorMode.K, OperandMajorMode.MN


def _make_smem_layout_b(ab_dtype, b_major, cta_group, mma_tiler_mn):
    mma_tiler_k = 128 * 8 // ab_dtype.width  # 128 bytes of K

    @cute.jit
    def f():
        tiled_mma = sm100_utils.make_trivial_tiled_mma(
            ab_dtype, ab_dtype, K, b_major, cutlass.Float32, cta_group, mma_tiler_mn
        )
        sm100_utils.make_smem_layout_b(
            tiled_mma, (*mma_tiler_mn, mma_tiler_k), ab_dtype, 2
        )

    f()


class TestTf32MnMajorSmemLayoutB(unittest.TestCase):
    def test_rejects_n_per_cta_not_multiple_of_32(self):
        for cta_group, mma_tiler_mn in [
            (ONE, (128, 8)),
            (ONE, (128, 16)),
            (ONE, (64, 40)),
            (ONE, (128, 200)),
            (TWO, (256, 32)),
            (TWO, (256, 96)),
            (TWO, (128, 160)),
            (TWO, (256, 224)),
        ]:
            with self.subTest(cta_group=cta_group, mma_tiler_mn=mma_tiler_mn):
                with self.assertRaisesRegex(CantImplementError, "MN_SW128_32B"):
                    _make_smem_layout_b(cutlass.TFloat32, MN, cta_group, mma_tiler_mn)

    def test_accepts_n_per_cta_multiple_of_32(self):
        for cta_group, mma_tiler_mn in [
            (ONE, (128, 32)),
            (ONE, (64, 96)),
            (ONE, (128, 256)),
            (TWO, (256, 64)),
            (TWO, (128, 192)),
            (TWO, (256, 256)),
        ]:
            with self.subTest(cta_group=cta_group, mma_tiler_mn=mma_tiler_mn):
                _make_smem_layout_b(cutlass.TFloat32, MN, cta_group, mma_tiler_mn)

    def test_other_operands_unaffected(self):
        for ab_dtype, b_major, cta_group, mma_tiler_mn in [
            (cutlass.TFloat32, K, ONE, (128, 32)),
            (cutlass.TFloat32, K, TWO, (256, 64)),
            (cutlass.BFloat16, MN, ONE, (128, 16)),
            (cutlass.BFloat16, MN, TWO, (256, 32)),
        ]:
            with self.subTest(
                ab_dtype=ab_dtype, b_major=b_major, mma_tiler_mn=mma_tiler_mn
            ):
                _make_smem_layout_b(ab_dtype, b_major, cta_group, mma_tiler_mn)


if __name__ == "__main__":
    unittest.main()
