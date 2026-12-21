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

import pytest

import cutlass
import cutlass.cute as cute
import cutlass.pipeline as pipeline


@pytest.mark.parametrize("ctas", [1, 2])
def test_tma_umma_handoff_scope(ctas, tmp_path):
    # Compile only. A successful probe skips the blocking wait, so both
    # paths must acquire at the scope of the remote completion.
    @cute.kernel
    def kernel():
        storage = cutlass.memory.SmemAllocator().allocate_array(cutlass.Int64, 2)
        group = pipeline.CooperativeGroup(pipeline.Agent.Thread)
        pipe = pipeline.PipelineTmaUmma.create(
            barrier_storage=storage,
            num_stages=1,
            producer_group=group,
            consumer_group=group,
            tx_count=128,
            cta_layout_vmnk=cute.make_layout((ctas, 1, 1, 1)),
        )
        producer, consumer = pipe.make_participants()
        producer.acquire_and_advance(producer.try_acquire())
        consumer.wait_and_advance(consumer.try_wait())

    @cute.jit
    def host():
        kernel().launch(grid=(ctas, 1, 1), block=(32, 1, 1), cluster=(ctas, 1, 1))

    compiled = cute.compile(
        host, options=f"--keep-ptx --dump-dir {tmp_path} --gpu-arch sm_100a"
    )
    ops = [
        line.split()[0]
        for line in compiled.__ptx__.splitlines()
        if line.strip().startswith(("mbarrier.try_wait.", "mbarrier.arrive.expect_tx."))
    ]
    assert sum("try_wait" in op for op in ops) >= 4
    assert any("arrive.expect_tx" in op for op in ops)
    assert all((".cluster." in op) == (ctas == 2) for op in ops)
