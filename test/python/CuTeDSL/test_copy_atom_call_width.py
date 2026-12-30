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

"""Explicit universal copy widths must be legal for both operands."""

import tempfile
import unittest
from pathlib import Path

import cutlass
import cutlass.cute as cute
from cutlass.cute.runtime import make_fake_compact_tensor


@cute.kernel
def _kernel(
    src: cute.Tensor,
    dst: cute.Tensor,
    shape: cutlass.Constexpr,
    src_stride: cutlass.Constexpr,
    dst_stride: cutlass.Constexpr,
    atom_dtype: cutlass.Constexpr,
    bits: cutlass.Constexpr,
    unroll: cutlass.Constexpr,
):
    if cutlass.const_expr(src_stride is None):
        src_stride = ((cute.arch.block_idx()[0] + 64, 1),)
    s = cute.make_tensor(src.iterator, cute.make_layout(shape, stride=src_stride))
    d = cute.make_tensor(dst.iterator, cute.make_layout(shape, stride=dst_stride))
    atom = cute.make_copy_atom(
        cute.nvgpu.CopyUniversalOp(), atom_dtype, num_bits_per_copy=bits
    )
    if cutlass.const_expr(unroll):
        cute.copy(atom, s, d, unroll_factor=1)
    else:
        cute.copy_atom_call(atom, s, d)


def _compile(
    src_stride, dst_stride, *, bits=128, shape=((4, 4),), unroll=False,
    atom_dtype=cutlass.Float32,
):
    @cute.jit
    def run(src: cute.Tensor, dst: cute.Tensor):
        _kernel(
            src, dst, shape, src_stride, dst_stride, atom_dtype, bits, unroll
        ).launch(grid=[1, 1, 1], block=[1, 1, 1])

    args = [
        make_fake_compact_tensor(
            cutlass.Float32, (16, 64), stride_order=(1, 0), assumed_align=16
        )
        for _ in range(2)
    ]
    with tempfile.TemporaryDirectory() as path:
        cute.compile(run, *args, options=f"--keep-ptx --dump-dir {path}")
        return next(Path(path).glob("*.ptx")).read_text(encoding="utf-8")



_GOOD = ((1, 64),)
_BAD = ((64, 1),)


class TestCopyAtomCallWidth(unittest.TestCase):
    def test_nonunit_source(self):
        with self.assertRaisesRegex(ValueError, "cannot vectorize src to 4 elements"):
            _compile(_BAD, _GOOD)

    def test_nonunit_destination(self):
        with self.assertRaisesRegex(ValueError, "cannot vectorize dst to 4 elements"):
            _compile(_GOOD, _BAD)

    def test_unrolled_copy(self):
        with self.assertRaisesRegex(ValueError, "cannot vectorize src"):
            _compile(((64, 1), 256), ((1, 64), 256), shape=((4, 4), 2), unroll=True)

    def test_vector_cannot_cross_gap(self):
        with self.assertRaisesRegex(ValueError, "cannot vectorize src"):
            _compile(_GOOD, _GOOD, shape=((2, 4),))
        _compile(_GOOD, _GOOD, bits=64, shape=((2, 4),))

    def test_contiguous_submodes_can_coalesce(self):
        ptx = _compile(((1, 2),), ((1, 2),), shape=((2, 4),))
        for op in ("ld", "st"):
            self.assertRegex(ptx, rf"{op}\.global\.(?:v4\.b32|v2\.b64)\b")

    def test_scalar_copy_accepts_strided_layout(self):
        ptx = _compile(_BAD, _BAD, bits=32)
        self.assertIn("ld.global.b32", ptx)
        self.assertIn("st.global.b32", ptx)

    def test_width_uses_tensor_element_size(self):
        # 128 bits cover four FP32 elements even when the atom uses FP16.
        _compile(_GOOD, _GOOD, atom_dtype=cutlass.Float16)
        with self.assertRaisesRegex(ValueError, "cannot vectorize src to 4 elements"):
            _compile(_BAD, _GOOD, atom_dtype=cutlass.Float16)

    def test_dynamic_leading_stride(self):
        with self.assertRaisesRegex(ValueError, "cannot vectorize src"):
            _compile(None, _GOOD)

    def test_auto_width_is_not_rejected(self):
        _compile(_BAD, _GOOD, bits=0)


if __name__ == "__main__":
    unittest.main()
