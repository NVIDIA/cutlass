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
Task Scheduling: a ``TmaAsync`` consumer group must be counted in threads.

TS sizes the empty barrier from the consumer group in threads, while the ``TmaAsync``
consumer release arrives once per consumer warp.  ``CooperativeGroup(Agent.Warp, n)`` used
to pass validation, initialise the barrier to ``n * 32`` arrivals, receive ``n`` and hang.

Compile-only: no GPU is needed.
"""

import unittest

import cuda.bindings.driver as cuda
import cutlass.cute as cute
import cutlass.pipeline as pipeline
from cutlass.experimental.task_scheduling.enums import SignalingThreads
from cutlass.experimental.task_scheduling.memory import SmemAllocator
from cutlass.experimental.task_scheduling.resources import (
    MemoryResource,
    PipelineConfig,
)
from cutlass.experimental.task_scheduling.schedule_builder import domain_loop, schedule
from cutlass.experimental.task_scheduling.task import Task
from cutlass.experimental.task_scheduling.task_manager import TaskManager

CONSUMER_WARPS = 4


def _make_host(consumer_group):
    @cute.kernel
    def kernel():
        res = MemoryResource(
            name="Stages",
            pipeline_config=PipelineConfig.create_tma_async_pipeline_cfg(
                num_stages=1,
                num_bytes=0,
                producer_group=pipeline.CooperativeGroup(pipeline.Agent.Thread, 1),
                consumer_group=consumer_group,
                cta_layout_vmnk=(1, 1, 1, 1),
                producer_signaling_threads=SignalingThreads.All,
                consumer_signaling_threads=SignalingThreads.All,
            ),
        )

        @schedule
        def produce(s: MemoryResource) -> None:
            with domain_loop(0, 2, 1):
                s.acquire()
                s.commit()

        @schedule
        def consume(s: MemoryResource) -> None:
            with domain_loop(0, 2, 1):
                s.wait()
                s.release()

        tasks = [
            Task(
                name="Consumer",
                src_resources=[res],
                dst_resources=[],
                warp_idx=0,
                num_warps=CONSUMER_WARPS,
                schedule=consume(res),
            ),
            Task(
                name="Producer",
                src_resources=[],
                dst_resources=[res],
                warp_idx=CONSUMER_WARPS,
                num_warps=1,
                schedule=produce(res),
            ),
        ]
        alloc = SmemAllocator()
        alloc.add_resource(res)
        alloc.compute_layout()
        tm = TaskManager(
            tasks=tasks,
            resource_dependency_graph={res: []},
            smem_allocator=alloc,
            smem_capacity_bytes=1024,
        )
        tm.setup_resources_and_tasks()
        tm.run()

    @cute.jit
    def host(stream: cuda.CUstream):
        kernel().launch(
            grid=[1, 1, 1], block=[(CONSUMER_WARPS + 1) * 32, 1, 1], stream=stream
        )

    return host


class TestTmaAsyncConsumerGroupAgent(unittest.TestCase):
    def _compile(self, group):
        cute.compile[cute.FrontendNext](_make_host(group), cuda.CUstream(0))

    def test_warp_consumer_group_is_rejected(self):
        with self.assertRaisesRegex(ValueError, r"Agent\.Thread, 4\)"):
            self._compile(
                pipeline.CooperativeGroup(pipeline.Agent.Warp, CONSUMER_WARPS)
            )

    def test_thread_consumer_group_one_per_warp_compiles(self):
        self._compile(pipeline.CooperativeGroup(pipeline.Agent.Thread, CONSUMER_WARPS))


if __name__ == "__main__":
    unittest.main()
