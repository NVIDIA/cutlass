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

"""Compile-only checks for TMA tile store issue and descriptor reuse."""

import re
import tempfile
import unittest

import cutlass
import cutlass.cute as cute
from cutlass.cute.nvgpu import cpasync
from cutlass.tensor_utils import TensorMapManager, TensorMapUpdateMode


@cute.jit
def _prepare_store(atom: cute.CopyAtom, t: cute.Tensor, smem):
    layout = cute.make_layout((2, 16), stride=(16, 1))
    s = smem.allocate_tensor(cutlass.BFloat16, layout, byte_alignment=128)
    tid, _, _ = cute.arch.thread_idx()
    s[tid // 16, tid % 16] = cutlass.BFloat16(1)
    cute.arch.fence_proxy("async.shared", space="cta")
    cute.arch.sync_threads()
    return cpasync.tma_partition(
        atom, 0, cute.make_layout(1), cute.group_modes(s, 0, 2), cute.group_modes(t, 0, 2)
    )


@cute.kernel
def _store(atom: cute.CopyAtom, t: cute.Tensor, unroll: cutlass.Constexpr[bool]):
    src, dst = _prepare_store(atom, t, cutlass.memory.SmemAllocator())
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


@cute.kernel
def _reuse(
    atom: cute.CopyAtom,
    t: cute.Tensor,
    g: cute.Tensor,
    workspace: cute.Tensor,
    mode: cutlass.Constexpr[TensorMapUpdateMode],
):
    manager = TensorMapManager(mode, 128)
    desc = manager.get_tensormap_ptr(workspace.iterator)
    smem = cutlass.memory.SmemAllocator()
    scratch = None
    if cutlass.const_expr(mode == TensorMapUpdateMode.SMEM):
        scratch = smem.allocate(128, byte_alignment=128)
        manager.init_tensormap_from_atom(atom, scratch, 0)
    src, dst = _prepare_store(atom, t, smem)
    # The workspace holds the previous group's C descriptor.
    ptr = manager.get_tensormap_ptr(desc, cutlass.AddressSpace.generic)
    cute.copy(atom, src, dst, tma_desc_ptr=ptr)
    manager.update_tensormap((g,), (atom,), (desc,), 0, (scratch,))
    manager.fence_tensormap_update(desc)


@cute.jit
def _launch_reuse(
    g: cute.Tensor, workspace: cute.Tensor, mode: cutlass.Constexpr[TensorMapUpdateMode]
):
    layout = cute.make_layout((2, 16), stride=(16, 1))
    atom, t = cpasync.make_tiled_tma_atom(
        cpasync.CopyBulkTensorTileS2GOp(), g, layout, (2, 16)
    )
    _reuse(atom, t, g, workspace, mode).launch(grid=(1, 1, 1), block=(32, 1, 1))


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

    def test_warp_drains_before_descriptor_reuse(self):
        g = cute.runtime.make_fake_compact_tensor(
            cutlass.BFloat16, (2, 16), stride_order=(1, 0)
        )
        workspace = cute.runtime.make_fake_compact_tensor(
            cutlass.Int64, (16,), assumed_align=128
        )
        for arch in ("sm_90a", "sm_100a"):
            for mode in (TensorMapUpdateMode.GMEM, TensorMapUpdateMode.SMEM):
                with (
                    self.subTest(arch=arch, mode=mode),
                    tempfile.TemporaryDirectory() as tmp,
                ):
                    ptx = cute.compile(
                        _launch_reuse,
                        g,
                        workspace,
                        mode,
                        options=f'--gpu-arch {arch} --keep-ptx --dump-dir "{tmp}"',
                    ).artifacts.PTX
                    self.assertIn(f".target {arch}", ptx)
                    # A single lane may prepare the SMEM copy before the wait.
                    # All lanes must drain before the live GMEM map changes.
                    start = ptx.index("cp.async.bulk.tensor.")
                    if mode == TensorMapUpdateMode.SMEM:
                        start = ptx.index(
                            "tensormap.replace.tile.global_address.shared", start
                        )
                        publish = "tensormap.cp_fenceproxy.global.shared"
                    else:
                        publish = "tensormap.replace.tile.global_address.global"
                    before_publish = ptx[start : ptx.index(publish, start)]
                    commit = before_publish.index("cp.async.bulk.commit_group")
                    self.assertNotIn("elect.sync", before_publish[:commit])
                    self.assertRegex(
                        before_publish,
                        r"(?m)^\S+:\s+cp\.async\.bulk\.commit_group;\s+"
                        r"cp\.async\.bulk\.wait_group\.read\s+0;\s+"
                        r"bar\.warp\.sync\s+-1;",
                    )


if __name__ == "__main__":
    unittest.main()
