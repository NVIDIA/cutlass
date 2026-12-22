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
Unit tests for the M-mode of the wide-K SM107 tcgen05 MMA Ops.

The wide-K forms (SM107MmaFP8Op with Mma-K = 64, SM107MmaMXF4NVF4Op with
Mma-K = 96 / 128, SM107BlockScaledMmaMXF8F6F4Op) need 128 rows per CTA:
Mma-M = 128 with CtaGroup.ONE and 256 with CtaGroup.TWO. The Ops used to accept
1-CTA M=64 (FP8) and 2-CTA M=128, which assemble but raise an illegal
instruction on the GPU. They must raise DSLUserCodeError instead. The base-K
forms keep their M values.

The Ops check the target arch, so the tests skip unless it is sm_107
(an sm_107 GPU or CUTE_DSL_ARCH=sm_107a). Nothing is launched.
"""

import unittest

from cutlass import (
    Float4E2M1FN,
    Float6E2M3FN,
    Float8E4M3FN,
    Float8E8M0FNU,
    Float32,
    base_dsl,
)
from cutlass.cutlass_dsl import BaseDSL, DSLUserCodeError
from cutlass.cute.nvgpu import OperandMajorMode, tcgen05

ONE, TWO = tcgen05.CtaGroup.ONE, tcgen05.CtaGroup.TWO
K = OperandMajorMode.K
SMEM = tcgen05.OperandSource.SMEM


def _is_sm107() -> bool:
    try:
        arch = BaseDSL._get_dsl().get_arch_enum()
    except Exception:  # pragma: no cover - no GPU and no CUTE_DSL_ARCH
        return False
    return arch in (base_dsl.Arch.sm_107, base_dsl.Arch.sm_107a, base_dsl.Arch.sm_107f)


def _fp8(shape, cta_group):
    return tcgen05.SM107MmaFP8Op(
        Float8E4M3FN, Float8E4M3FN, Float32, shape, cta_group, SMEM, K, K
    )


def _mxf4nvf4(shape, cta_group):
    return tcgen05.SM107MmaMXF4NVF4Op(Float8E8M0FNU, 32, shape, cta_group, SMEM)


def _mxf8f6f4(shape, cta_group):
    return tcgen05.SM107BlockScaledMmaMXF8F6F4Op(
        Float8E4M3FN, Float6E2M3FN, Float8E8M0FNU, 32, shape, cta_group, SMEM, K, K
    )


@unittest.skipUnless(_is_sm107(), "needs sm_107 as the target arch")
class TestSm107WideKMmaShape(unittest.TestCase):
    def test_rejects_wide_k_with_64_rows_per_cta(self):
        for make, shape, cta_group in [
            (_fp8, (64, 128, 64), ONE),
            (_fp8, (64, 128), ONE),  # Mma-K defaults to 64
            (_fp8, (128, 128, 64), TWO),
            (_mxf4nvf4, (128, 128, 96), TWO),
            (_mxf4nvf4, (128, 128, 128), TWO),
            (_mxf4nvf4, (128, 128), TWO),  # Mma-K defaults to 128
            (_mxf8f6f4, (128, 128, 64), TWO),
        ]:
            with self.subTest(op=make.__name__, shape=shape, cta_group=cta_group):
                with self.assertRaisesRegex(DSLUserCodeError, "M-mode"):
                    make(shape, cta_group)

    def test_accepts_128_rows_per_cta(self):
        for make, shape, cta_group in [
            (_fp8, (128, 8, 64), ONE),
            (_fp8, (256, 16, 64), TWO),
            (_mxf4nvf4, (128, 8, 128), ONE),
            (_mxf4nvf4, (256, 16, 96), TWO),
            (_mxf8f6f4, (128, 8, 64), ONE),
            (_mxf8f6f4, (256, 16, 64), TWO),
        ]:
            with self.subTest(op=make.__name__, shape=shape, cta_group=cta_group):
                make(shape, cta_group)

    def test_base_k_keeps_m(self):
        for make, shape, cta_group in [
            (_fp8, (64, 128, 32), ONE),
            (_fp8, (128, 128, 32), TWO),
            (_mxf4nvf4, (128, 128, 64), TWO),
        ]:
            with self.subTest(op=make.__name__, shape=shape, cta_group=cta_group):
                make(shape, cta_group)


if __name__ == "__main__":
    unittest.main()
