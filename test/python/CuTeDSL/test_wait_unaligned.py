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
Unit tests for unaligned named-barrier waits.

``pipeline.wait_unaligned`` and ``NamedBarrier.wait_unaligned`` must emit the
unaligned CTA barrier so warps can rendezvous from distinct instructions.
``bar.sync`` is the aligned form and requires every participant to execute the
same instruction (NVIDIA/cutlass#4141). ``arrive_and_wait`` keeps that aligned
form.
"""

import unittest

import cutlass
import cutlass.cute as cute
from cutlass import pipeline

try:
    import torch
    from cutlass.cute.runtime import from_dlpack

    _HAS_CUDA = torch.cuda.is_available()
except ImportError:  # pragma: no cover - torch is optional for the compile-only tests
    torch = None
    from_dlpack = None
    _HAS_CUDA = False


def _barrier_lines(ptx: str) -> list[str]:
    return [
        line.strip()
        for line in ptx.splitlines()
        if "barrier" in line or "bar." in line
    ]


@cute.kernel
def _free_wait_kernel(src: cute.Tensor, dst: cute.Tensor):
    tidx, _, _ = cute.arch.thread_idx()
    if cute.arch.warp_idx() == 0:
        dst[tidx] = src[tidx]
        pipeline.wait_unaligned(1, 64)
    else:
        pipeline.wait_unaligned(1, 64)
        dst[tidx] = dst[tidx - 32]


@cute.kernel
def _method_wait_kernel(src: cute.Tensor, dst: cute.Tensor):
    tidx, _, _ = cute.arch.thread_idx()
    bar = pipeline.NamedBarrier(barrier_id=1, num_threads=64)
    if cute.arch.warp_idx() == 0:
        dst[tidx] = src[tidx]
        bar.wait_unaligned()
    else:
        bar.wait_unaligned()
        dst[tidx] = dst[tidx - 32]


@cute.kernel
def _aligned_wait_kernel(src: cute.Tensor, dst: cute.Tensor):
    tidx, _, _ = cute.arch.thread_idx()
    dst[tidx] = src[tidx]
    pipeline.arrive_and_wait(1, 64)
    dst[tidx] = dst[tidx] + 1


@cute.jit
def _launch_free(src: cute.Tensor, dst: cute.Tensor):
    _free_wait_kernel(src, dst).launch(grid=(1, 1, 1), block=(64, 1, 1))


@cute.jit
def _launch_method(src: cute.Tensor, dst: cute.Tensor):
    _method_wait_kernel(src, dst).launch(grid=(1, 1, 1), block=(64, 1, 1))


@cute.jit
def _launch_aligned(src: cute.Tensor, dst: cute.Tensor):
    _aligned_wait_kernel(src, dst).launch(grid=(1, 1, 1), block=(64, 1, 1))


@unittest.skipUnless(_HAS_CUDA, "requires a CUDA device")
class TestWaitUnaligned(unittest.TestCase):
    def _compile(self, launch):
        src = torch.arange(64, device="cuda", dtype=torch.int32)
        dst = torch.zeros(64, device="cuda", dtype=torch.int32)
        compiled = cute.compile(
            launch, from_dlpack(src), from_dlpack(dst), options="--keep-ptx"
        )
        return src, dst, compiled

    def _assert_unaligned(self, ptx: str) -> None:
        lines = "\n".join(_barrier_lines(ptx))
        self.assertNotIn("bar.sync", lines)
        self.assertTrue(
            "barrier.sync" in lines or "barrier.cta.sync" in lines,
            lines,
        )

    def test_free_wait_unaligned_emits_unaligned_barrier(self):
        _, _, compiled = self._compile(_launch_free)
        self._assert_unaligned(compiled.__ptx__)

    def test_method_wait_unaligned_emits_unaligned_barrier(self):
        _, _, compiled = self._compile(_launch_method)
        self._assert_unaligned(compiled.__ptx__)

    def test_arrive_and_wait_keeps_aligned_bar_sync(self):
        _, _, compiled = self._compile(_launch_aligned)
        lines = "\n".join(_barrier_lines(compiled.__ptx__))
        self.assertIn("bar.sync", lines)

    def test_free_wait_unaligned_divergent_warps(self):
        src, dst, compiled = self._compile(_launch_free)
        compiled(from_dlpack(src), from_dlpack(dst))
        torch.cuda.synchronize()
        expected = torch.cat((src[:32], src[:32]))
        torch.testing.assert_close(dst.cpu(), expected.cpu())

    def test_method_wait_unaligned_divergent_warps(self):
        src, dst, compiled = self._compile(_launch_method)
        compiled(from_dlpack(src), from_dlpack(dst))
        torch.cuda.synchronize()
        expected = torch.cat((src[:32], src[:32]))
        torch.testing.assert_close(dst.cpu(), expected.cpu())


if __name__ == "__main__":
    unittest.main()
