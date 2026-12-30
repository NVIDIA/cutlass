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
Float ``redux.sync`` (``redux.sync.{min,max}{.abs}{.NaN}.f32``) exists only on the sm_100f family
(sm_100a/f, sm_103a/f, sm_107a/f).  ptxas 13.2 rejects it for every other target, e.g. SM120:
``Instruction 'redux.f32' not supported on .target 'sm_120a'``; through the DSL that surfaced only
late, as ``NVVM backend compilation failed ... Error: unsupported operation``.  The DSL now refuses
it at trace time, at the call, naming the supported targets and the shuffle-based alternative.

Compile-only: no GPU is needed (the target is chosen with ``--gpu-arch``).
"""

import unittest

import cutlass
import cutlass.cute as cute
from cutlass.experimental import primitives as prim


def _host(reduce):
    @cute.kernel
    def kernel(dst: cute.Tensor):
        tidx, _, _ = cute.arch.thread_idx()
        dst[tidx] = reduce(tidx)

    @cute.jit
    def host(dst: cute.Tensor):
        kernel(dst).launch(grid=[1, 1, 1], block=[32, 1, 1])

    return host


def _compile(reduce, arch, dtype=cutlass.Float32):
    dst = cute.runtime.make_fake_tensor(dtype, (32,), stride=(1,), assumed_align=16)
    return cute.compile(_host(reduce), dst, options=f"--gpu-arch {arch}")


_F32_FMAX = lambda t: cute.arch.warp_redux_sync(cutlass.Float32(t), "fmax")  # noqa: E731
_F32_ABS_MAX = lambda t: cute.arch.warp_redux_sync(cutlass.Float32(t), "max", abs=True)  # noqa: E731
_F32_PARTIAL = lambda t: cute.arch.warp_redux_sync(  # noqa: E731
    cutlass.Float32(t), "fmin", mask_and_clamp=0x0000FFFF)
_I32_MAX = lambda t: cute.arch.warp_redux_sync(cutlass.Int32(t), "max")  # noqa: E731
_PRIM_FMAX = lambda t: prim.redux_sync(  # noqa: E731
    cutlass.Float32(t), prim.ReductionKind.FMAX, 0xFFFFFFFF)

_MESSAGE = r"redux\.sync[\s\S]*sm_120a[\s\S]*sm_100a[\s\S]*warp_reduction"


class TestWarpReduxF32Arch(unittest.TestCase):
    def test_f32_redux_rejected_on_sm120a(self):
        for reduce in (_F32_FMAX, _F32_ABS_MAX, _F32_PARTIAL):
            with self.subTest(reduce=reduce):
                with self.assertRaisesRegex(Exception, _MESSAGE):
                    _compile(reduce, "sm_120a")

    def test_primitive_f32_redux_rejected_on_sm120a(self):
        with self.assertRaisesRegex(Exception, _MESSAGE):
            _compile(_PRIM_FMAX, "sm_120a")

    def test_f32_redux_rejected_without_arch_suffix(self):
        # plain sm_100 is not the family target: ptxas rejects redux.f32 there too
        with self.assertRaisesRegex(Exception, r"redux\.sync[\s\S]*sm_100\b"):
            _compile(_F32_FMAX, "sm_100")

    def test_f32_redux_compiles_on_the_sm100f_family(self):
        for arch in ("sm_100a", "sm_103a"):
            with self.subTest(arch=arch):
                _compile(_F32_ABS_MAX, arch)
                _compile(_PRIM_FMAX, arch)

    def test_integer_redux_unaffected_on_sm120a(self):
        _compile(_I32_MAX, "sm_120a", dtype=cutlass.Int32)


if __name__ == "__main__":
    unittest.main()
