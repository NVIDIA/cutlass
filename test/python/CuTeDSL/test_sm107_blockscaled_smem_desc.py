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
Unit tests for the SMEM descriptors of the SM100 block-scaled tcgen05 MMA Ops
when compiling for sm_107.

sm_107 allows 327 KiB of SMEM per CTA, but the SM100 block-scaled atom type
encoded the descriptor start address in the 14-bit SM100 field, so an operand
whose buffer starts at or above 256 KiB was read from 256 KiB lower. The tests
build the A and B fragments of each Op for buffers below and above 256 KiB and
decode the start address from the descriptor. They need an sm_107 GPU and skip
without one.
"""

import unittest

import torch

import cutlass
import cutlass.cute as cute
import cutlass.utils.blackwell_helpers as sm100_utils
from cutlass import Float4E2M1FN, Float8E4M3FN
from cutlass.cute.nvgpu import OperandMajorMode, tcgen05
from cutlass.cute.runtime import from_dlpack

K_MAJOR = OperandMajorMode.K
SMEM = tcgen05.OperandSource.SMEM
CTA_1 = tcgen05.CtaGroup.ONE


def _make_op(kind):
    if kind == "mxf8f6f4":
        return tcgen05.MmaMXF8F6F4Op(
            Float8E4M3FN, Float4E2M1FN, (128, 64, 32), CTA_1, SMEM, K_MAJOR, K_MAJOR
        )
    if kind == "mxf4":
        return tcgen05.MmaMXF4Op((128, 64, 64), CTA_1, SMEM)
    if kind == "mxf4nvf4":
        return tcgen05.MmaMXF4NVF4Op(Float8E4M3FN, (128, 64, 64), CTA_1, SMEM)
    raise ValueError(kind)


@cute.kernel
def _descriptors(
    out: cute.Tensor,
    tiled_mma: cute.TiledMma,
    a_layout: cute.ComposedLayout,
    b_layout: cute.ComposedLayout,
    a_dtype: cutlass.Constexpr,
    b_dtype: cutlass.Constexpr,
    offset: cutlass.Constexpr[int],
):
    # The fragments are only described, never read, so the buffers need no allocation.
    ptr = cute.make_ptr(
        cutlass.Uint8, offset, cutlass.AddressSpace.smem, assumed_align=1024
    )
    sA = cute.make_tensor(
        cute.recast_ptr(ptr, a_layout.inner, dtype=a_dtype), a_layout.outer
    )
    sB = cute.make_tensor(
        cute.recast_ptr(ptr, b_layout.inner, dtype=b_dtype), b_layout.outer
    )
    out[0] = tcgen05.smem_descriptor_to_int(tiled_mma.make_fragment_A(sA).iterator)
    out[1] = tcgen05.smem_descriptor_to_int(tiled_mma.make_fragment_B(sB).iterator)


@cute.jit
def _launch(
    out: cute.Tensor, kind: cutlass.Constexpr[str], offset: cutlass.Constexpr[int]
):
    op = _make_op(kind)
    tiled_mma = cute.make_tiled_mma(cute.make_mma_atom(op))
    tile_k = 4 * op.shape_mnk[2]
    a_layout = sm100_utils.make_smem_layout_a(
        tiled_mma, (128, 64, tile_k), op.a_dtype, 1
    )
    b_layout = sm100_utils.make_smem_layout_b(
        tiled_mma, (128, 64, tile_k), op.b_dtype, 1
    )
    _descriptors(
        out, tiled_mma, a_layout, b_layout, op.a_dtype, op.b_dtype, offset
    ).launch(grid=[1, 1, 1], block=[32, 1, 1])


def _is_sm107():
    return torch.cuda.is_available() and torch.cuda.get_device_capability() == (10, 7)


@unittest.skipUnless(_is_sm107(), "needs an sm_107 GPU")
class TestSM107BlockScaledSmemDesc(unittest.TestCase):
    # 261120 and 262144 straddle the 256 KiB boundary; 333824 starts the last 1 KiB
    # of sm_107's 327 KiB (334848 B) per-CTA limit.
    OFFSETS = (4096, 261120, 262144, 264192, 333824)

    def descriptors(self, kind, offset):
        out = torch.zeros(2, dtype=torch.int64, device="cuda")
        cute.compile(_launch, from_dlpack(out), kind, offset)(from_dlpack(out))
        return [int(d) for d in out.cpu()]

    def check(self, kind):
        low = self.descriptors(kind, self.OFFSETS[0])
        for offset in self.OFFSETS:
            for operand, desc, ref in zip("AB", self.descriptors(kind, offset), low):
                with self.subTest(operand=operand, offset=offset):
                    # Bits 0-14: start address >> 4. The other fields don't depend on it.
                    self.assertEqual((desc & 0x7FFF) << 4, offset)
                    self.assertEqual(desc & ~0x7FFF, ref & ~0x7FFF)

    def test_mxf8f6f4(self):
        self.check("mxf8f6f4")

    def test_mxf4(self):
        self.check("mxf4")

    def test_mxf4nvf4(self):
        self.check("mxf4nvf4")


if __name__ == "__main__":
    unittest.main()
