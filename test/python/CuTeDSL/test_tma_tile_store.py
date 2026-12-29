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

"""Compile-only checks for the issuing lane of a TMA tile store."""

import re
import tempfile
import unittest

import cutlass
import cutlass.cute as cute
from cutlass.cute.nvgpu import cpasync


@cute.kernel
def _store(atom: cute.CopyAtom, t: cute.Tensor, unroll: cutlass.Constexpr[bool]):
    layout = cute.make_layout((2, 16), stride=(16, 1))
    s = cutlass.memory.SmemAllocator().allocate_tensor(
        cutlass.BFloat16, layout, byte_alignment=128
    )
    tid, _, _ = cute.arch.thread_idx()
    s[tid // 16, tid % 16] = cutlass.BFloat16(1)
    cute.arch.fence_proxy("async.shared", space="cta")
    cute.arch.sync_threads()
    src, dst = cpasync.tma_partition(
        atom, 0, cute.make_layout(1), cute.group_modes(s, 0, 2), cute.group_modes(t, 0, 2)
    )
    if cutlass.const_expr(unroll):
        # The unrolled path issues copy_atom_call instead of cute.copy IR.
        cute.copy(atom, src, dst, unroll_factor=1)
    else:
        cute.copy(atom, src, dst)
    cute.arch.cp_async_bulk_commit_group()
    cute.arch.cp_async_bulk_wait_group(0)
    cute.arch.sync_threads()


@cute.jit
def _launch(g: cute.Tensor, unroll: cutlass.Constexpr[bool]):
    layout = cute.make_layout((2, 16), stride=(16, 1))
    atom, t = cpasync.make_tiled_tma_atom(
        cpasync.CopyBulkTensorTileS2GOp(), g, layout, (2, 16)
    )
    _store(atom, t, unroll).launch(grid=(1, 1, 1), block=(32, 1, 1))


class TestTmaTileStore(unittest.TestCase):
    def test_lane_zero_issues_store(self):
        g = cute.runtime.make_fake_compact_tensor(
            cutlass.BFloat16, (2, 16), stride_order=(1, 0)
        )
        for arch in ("sm_90a", "sm_100a"):
            for unroll in (False, True):
                with (
                    self.subTest(arch=arch, unroll=unroll),
                    tempfile.TemporaryDirectory() as tmp,
                ):
                    ptx = cute.compile(
                        _launch,
                        g,
                        unroll,
                        options=f'--gpu-arch {arch} --keep-ptx --dump-dir "{tmp}"',
                    ).artifacts.PTX
                    self.assertIn(f".target {arch}", ptx)
                    # Nonzero lanes branch over the store and rejoin for the
                    # commit. No full-warp collective may be inside this branch.
                    guard = re.search(
                        r"mov\.u32\s+(%\w+), %laneid;\s+"
                        r"setp\.ne\.\w+\s+(%\w+), \1, 0;\s+"
                        r"@\2 bra\s+(\S+);(.*?)\3:\s+cp\.async\.bulk\.commit_group",
                        ptx,
                        re.DOTALL,
                    )
                    self.assertIsNotNone(guard, ptx)
                    self.assertRegex(
                        guard[4], r"cp\.async\.bulk\.tensor\.\dd\.global\.shared"
                    )
                    self.assertNotIn("elect.sync", guard[4])
                    self.assertNotIn("shfl.sync", guard[4])


if __name__ == "__main__":
    unittest.main()
