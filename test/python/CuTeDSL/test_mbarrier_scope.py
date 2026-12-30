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

"""Compile-only checks for local and peer mbarrier synchronization."""

import re
import tempfile
import unittest

import cutlass
from cutlass import cute, pipeline
from cutlass._mlir.dialects import nvvm
from cutlass.experimental.task_scheduling import pipeline as ts


@cute.kernel
def _handoff(remote: cutlass.Constexpr[bool]):
    storage = cutlass.memory.SmemAllocator().allocate_array(cutlass.Int64, num_elems=2)
    group = pipeline.CooperativeGroup(pipeline.Agent.Thread, 32)
    # Only the full barrier receives peer arrivals. The empty barrier is
    # CTA-local even though both CTAs participate in the same launch.
    peer = cute.arch.block_idx_in_cluster() ^ 1 if cutlass.const_expr(remote) else None
    pipe = pipeline.PipelineAsync.create(
        num_stages=1,
        producer_group=group,
        consumer_group=group,
        barrier_storage=storage,
        producer_mask=peer,
        defer_sync=True,
    )
    cute.arch.mbarrier_init_fence()
    cute.arch.cluster_arrive()
    cute.arch.cluster_wait()

    state = pipeline.make_pipeline_state(pipeline.PipelineUserType.Consumer, 1)
    pipe.producer_commit(state)
    if not pipe.sync_object_full.test_wait(0, 0):
        pipe.consumer_wait(state, pipe.consumer_try_wait(state))
    pipe.consumer_release(state)
    pipe.producer_acquire(state, pipe.producer_try_acquire(state))

    cute.arch.cluster_arrive()
    cute.arch.cluster_wait()


@cute.kernel
def _multicast(remote: cutlass.Constexpr[bool]):
    # The cluster has two CTAs along M. Signaling only along N reaches
    # just the local CTA, even though the destination uses a mapped address.
    pipe = pipeline.PipelineTmaAsync.create(
        num_stages=1,
        producer_group=pipeline.CooperativeGroup(pipeline.Agent.Thread, 1),
        consumer_group=pipeline.CooperativeGroup(pipeline.Agent.Thread, 32),
        cta_layout_vmnk=cute.make_layout((1, 2, 1, 1)),
        mcast_mode_mn=(1, 1) if cutlass.const_expr(remote) else (1, 0),
        enable_multicast_signaling=True,
        tx_count=0,
    )
    state = pipeline.make_pipeline_state(pipeline.PipelineUserType.Consumer, 1)
    pipe.consumer_release(state)
    if not pipe.producer_try_acquire(state):
        pipe.sync_object_empty.wait(0, 0)
    cute.arch.cluster_arrive()
    cute.arch.cluster_wait()


@cute.jit
def _launch(remote: cutlass.Constexpr[bool]):
    _handoff(remote).launch(grid=(2, 1, 1), block=(32, 1, 1), cluster=(2, 1, 1))


@cute.jit
def _launch_multicast(remote: cutlass.Constexpr[bool]):
    _multicast(remote).launch(grid=(2, 1, 1), block=(32, 1, 1), cluster=(2, 1, 1))


@cute.kernel
def _array(scoped: cutlass.Constexpr[bool]):
    storage = cutlass.memory.SmemAllocator().allocate_array(cutlass.Int64, num_elems=1)
    agent = (
        pipeline.PipelineOp.AsyncThread,
        pipeline.CooperativeGroup(pipeline.Agent.Thread, 32),
    )
    if cutlass.const_expr(scoped):
        bar = pipeline.MbarrierArray(storage, 1, agent, scope=nvvm.MemScopeKind.CLUSTER)
    else:
        bar = pipeline.MbarrierArray(storage, 1, agent)
    cute.arch.mbarrier_init_fence()
    cute.arch.cluster_arrive()
    cute.arch.cluster_wait()
    bar.arrive(0, cute.arch.block_idx_in_cluster() ^ 1)
    if not bar.test_wait(0, 0) and not bar.try_wait(0, 0):
        bar.wait(0, 0)
    cute.arch.cluster_arrive()
    cute.arch.cluster_wait()


@cute.jit
def _launch_array(scoped: cutlass.Constexpr[bool]):
    _array(scoped).launch(grid=(2, 1, 1), block=(32, 1, 1), cluster=(2, 1, 1))


@cute.kernel
def _task_pipeline(mode: cutlass.Constexpr[str], paired: cutlass.Constexpr[bool]):
    # Isolate the synchronization instructions, without issuing an MMA.
    storage = cutlass.memory.SmemAllocator().allocate_array(cutlass.Int64, num_elems=2)
    shape = (2, 1, 1, 1) if cutlass.const_expr(paired) else (1, 2, 1, 1)
    layout = cute.make_layout(shape)
    group = pipeline.CooperativeGroup(pipeline.Agent.Thread, 1)
    if cutlass.const_expr(mode == "umma"):
        pipe = ts.TSPipelineUmmaUmma.create(
            num_stages=1,
            producer_group=group,
            consumer_group=group,
            barrier_storage=storage,
            cta_layout_vmnk=layout,
        )
    else:
        op = (
            pipeline.PipelineOp.AsyncLoad
            if cutlass.const_expr(mode == "load")
            else pipeline.PipelineOp.AsyncThread
        )
        threads = 64 if cutlass.const_expr(paired and mode == "thread") else 32
        pipe = ts.TSPipelineAsyncUmma.create(
            num_stages=1,
            producer_group=pipeline.CooperativeGroup(pipeline.Agent.Thread, threads),
            consumer_group=group,
            barrier_storage=storage,
            cta_layout_vmnk=layout,
            producer_op=op,
        )
    state = pipeline.make_pipeline_state(pipeline.PipelineUserType.Consumer, 1)
    leader = cute.arch.block_idx_in_cluster() == 0
    if leader or cutlass.const_expr(not paired or mode != "umma"):
        pipe.producer_commit(state)
    if leader or cutlass.const_expr(not paired or mode != "thread"):
        pipe.consumer_wait(state, pipe.consumer_try_wait(state))
    if leader or cutlass.const_expr(not paired):
        pipe.consumer_release(state)
    pipe.producer_acquire(state, pipe.producer_try_acquire(state))
    cute.arch.cluster_arrive()
    cute.arch.cluster_wait()


@cute.jit
def _launch_task(mode: cutlass.Constexpr[str], paired: cutlass.Constexpr[bool]):
    _task_pipeline(mode, paired).launch(
        grid=(2, 1, 1), block=(32, 1, 1), cluster=(2, 1, 1)
    )


class TestMbarrierScope(unittest.TestCase):
    def compile_ptx(self, arch, launch, *args):
        with tempfile.TemporaryDirectory() as tmp:
            return cute.compile(
                launch,
                *args,
                options=f'--gpu-arch {arch} --keep-ptx --dump-dir "{tmp}"',
            ).artifacts.PTX

    def test_standalone_array_scope(self):
        for arch in ("sm_90a", "sm_100a"):
            for scoped in (False, True):
                with self.subTest(arch=arch, scoped=scoped):
                    ptx = self.compile_ptx(arch, _launch_array, scoped)
                    self.assertEqual("mbarrier.arrive.release.cluster" in ptx, scoped)
                    self.assertRegex(ptx, r"mbarrier\.arrive\S*\.shared::cluster")
                    waits = re.findall(r"mbarrier\.(?:test|try)_wait\.parity\S+", ptx)
                    self.assertEqual(
                        [".acquire.cluster" in w for w in waits], [scoped] * 3
                    )

    def test_task_scheduling_pair(self):
        for mode in ("thread", "load", "umma"):
            for paired in (False, True):
                with self.subTest(mode=mode, paired=paired):
                    ptx = self.compile_ptx("sm_100a", _launch_task, mode, paired)
                    self.assertEqual(ptx.count("mbarrier.try_wait.parity"), 4)
                    self.assertEqual(
                        ptx.count("mbarrier.try_wait.parity.acquire.cluster"),
                        4 if paired else 0,
                    )
                    if mode == "thread":
                        self.assertEqual(
                            "mbarrier.arrive.release.cluster.shared::cluster" in ptx,
                            paired,
                        )
                    elif mode == "load":
                        self.assertIn("cp.async.mbarrier.arrive.noinc", ptx)
                    self.assertEqual(
                        ptx.count("tcgen05.commit.cta_group::2"),
                        (2 if mode == "umma" else 1) if paired else 0,
                    )

    def test_full_and_empty_scopes(self):
        for arch in ("sm_90a", "sm_100a"):
            for remote in (False, True):
                with self.subTest(arch=arch, remote=remote):
                    ptx = self.compile_ptx(arch, _launch, remote)
                    self.assertIn(f".target {arch}", ptx)
                    waits = re.findall(r"mbarrier\.(?:test|try)_wait\.parity\S+", ptx)
                    self.assertEqual(len(waits), 5, ptx)
                    # A successful test or try may skip the blocking wait.
                    # All three must acquire at the same scope.
                    self.assertEqual(
                        [".acquire.cluster" in wait for wait in waits],
                        [remote, remote, remote, False, False],
                    )
                    self.assertEqual(
                        "mbarrier.arrive.release.cluster.shared::cluster" in ptx,
                        remote,
                    )
                    if remote:
                        # A timeout cannot let the consumer proceed. Check the
                        # back edge after the scoped wait with a time hint.
                        self.assertRegex(
                            ptx,
                            r"(?ms)^(\$\w+):\s+[^:]*?"
                            r"mbarrier\.try_wait\.parity\.acquire\.cluster\.shared"
                            r"(?:::cta)?\.b64\s+[^;]+,\s*0,\s*\S+;[^:]*?bra\s+\1;",
                        )

    def test_multicast_release_and_acquire(self):
        for arch in ("sm_90a", "sm_100a"):
            for remote in (False, True):
                with self.subTest(arch=arch, remote=remote):
                    ptx = self.compile_ptx(arch, _launch_multicast, remote)
                    self.assertEqual(
                        "mbarrier.arrive.release.cluster.shared::cluster" in ptx,
                        remote,
                    )
                    self.assertEqual(ptx.count("mbarrier.try_wait.parity"), 2)
                    self.assertEqual(
                        ptx.count("mbarrier.try_wait.parity.acquire.cluster"),
                        2 if remote else 0,
                    )


if __name__ == "__main__":
    unittest.main()
