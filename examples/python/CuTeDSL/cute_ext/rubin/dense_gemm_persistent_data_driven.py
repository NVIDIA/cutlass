# Copyright (c) 2025 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:

# 1. Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.

# 2. Redistributions in binary form must reproduce the above copyright notice,
# this list of conditions and the following disclaimer in the documentation
# and/or other materials provided with the distribution.

# 3. Neither the name of the copyright holder nor the names of its
# contributors may be used to endorse or promote products derived from
# this software without specific prior written permission.

# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

import math
import os
import sys
from typing import Tuple, Type, Union, Literal
from functools import lru_cache
from enum import Enum, Flag, auto

import cuda.bindings.driver as cuda

import cutlass
import cutlass.cute as cute
from cutlass import testing
from cutlass.cute import experimental as cute_ext
import cutlass.utils as utils
import cutlass.pipeline as pipeline
from cutlass._mlir.dialects.nvvm import MemScopeKind
from cutlass.pipeline import pipeline_init_arrive, pipeline_init_wait
from cutlass.cute.nvgpu import cpasync, tcgen05


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.normpath(os.path.join(current_dir, "../../cute")))
    sys.path.insert(0, os.path.join(current_dir, "../.."))

from helpers import cli_helper as cli
from helpers.static_persistent_tile_scheduler import (
    PersistentTileSchedulerParams,
    StaticPersistentTileScheduler,
)
from blackwell.kernel.dense_gemm.dense_gemm_persistent import (
    PersistentDenseGemmKernel as BlackwellPersistentDenseGemmKernel,
    _compute_stages,
)


class SyncMode(Enum):
    """How a kernel synchronizes with its neighbours in a producer-consumer chain."""

    # Overlap enabled through PDL (programmatic dependent launch)
    # only. Producer issues griddepcontrol.launch_dependents at kernel
    # start to signal that the consumer kernel can launch. Consumer
    # issues griddepcontrol.wait before any reads, which blocks until
    # the preceding grid has completed and its global-memory writes
    # are visible.
    PDL_ONLY = auto()
    # PDL + data-driven synchronization. Producer issues
    # griddepcontrol.launch_dependents at kernel start to unblock the
    # launch of the consumer kernel. Consumer does NOT issue
    # griddepcontrol.wait, instead it speculatively loads the inputs
    # and checks whether the data has arrived using
    # hardware-accelerated TMA validity check and reissues the loads
    # if sentinel values are detected.
    DATA_DRIVEN = auto()


class Role(Flag):
    """Which ends of the chain a kernel sits on. A middle kernel is both."""

    PRODUCER = auto()
    CONSUMER = auto()

    def __str__(self) -> str:
        # ``roles`` is a Constexpr kernel argument, and the DSL appends
        # ``str(arg)`` to the mangled kernel symbol. Flag's default
        # ``Role.PRODUCER|CONSUMER`` leaves a ``|`` that the mangler does not
        # strip and PTX rejects as an identifier, so spell the members out:
        # ``producer``, ``consumer`` or ``producer_consumer``.
        return "_".join(role.name.lower() for role in Role if role in self)


def _kernel_name_prefix(sync_mode: SyncMode, roles: Role) -> str:
    """Build a kernel-name prefix such as ``data_driven_producer_consumer``."""
    return f"{sync_mode.name.lower()}_{roles}"


@cute.jit
def bmm(
    gemm_op: cutlass.Constexpr,
    a: cute.Tensor,  # (l, m, k)
    b: cute.Tensor,  # (l, k, n)
    c: cute.Tensor,  # (l, m, n)
    max_active_clusters: cutlass.Constexpr,
    stream: cuda.CUstream,
    sync_mode: cutlass.Constexpr,
    roles: cutlass.Constexpr,
    epilogue_op: cutlass.Constexpr = lambda x: x,
):
    """
    Wrapper API for persistent GEMM kernel using data-driven synchronization.

    Permutes tensors from PyTorch's (l,m,k) convention to CuTe's (m,k,l),
    then calls the kernel with the sync_mode and roles params.
    """
    # (l,m,k) -> (m,k,l)
    a = cute.make_tensor(a.iterator, cute.select(a.layout, mode=[1, 2, 0]))
    # (l,k,n) -> (n,k,l)
    b = cute.make_tensor(b.iterator, cute.select(b.layout, mode=[2, 1, 0]))
    # (l,m,n) -> (m,n,l)
    c = cute.make_tensor(c.iterator, cute.select(c.layout, mode=[1, 2, 0]))

    gemm_op(
        a,
        b,
        c,
        max_active_clusters,
        stream,
        sync_mode,
        roles,
        epilogue_op,
    )


class SM107DDSGemmKernel(BlackwellPersistentDenseGemmKernel):
    """Persistent dense GEMM kernel for Rubin supporting data-driven
    synchronization (DDS) between producer and consumer using Rubin's
    new TMA report_valid feature.

    Inherits from BlackwellPersistentDenseGemmKernel for broad dtype support
    (Float16, BFloat16, etc.) using SM100 MMA instructions (backward compatible
    on SM107). Overrides arch to use Rubin's larger SMEM and TMEM resources.

    When the kernel is a DDS consumer, operand B is TMA-loaded with
    report_valid and a retry warp re-issues the load until the data is valid.
    Operand A is never valid-checked.

    A DDS producer requires a narrowing PZO conversion in the epilogue, so
    Float32 output is unsupported. Consumer-only kernels and PDL-only mode
    do not have this restriction.

    :param sync_mode: PDL-only or data-driven synchronization with neighbouring kernels
    :type sync_mode: SyncMode
    :param roles: Producer, consumer, or both ends of the chain
    :type roles: Role

    """

    def __init__(
        self,
        acc_dtype: Type[cutlass.Numeric],
        use_2cta_instrs: bool,
        mma_tiler_mn: Tuple[int, int],
        cluster_shape_mn: Tuple[int, int],
        use_tma_store: bool,
        swizzle_size: int = 1,
        raster_along: Literal["m", "n"] = "m",
        sync_mode: SyncMode = SyncMode.PDL_ONLY,
        roles: Role = Role.PRODUCER,
        arch: str = "sm_107",
    ):
        super().__init__(
            acc_dtype,
            use_2cta_instrs,
            mma_tiler_mn,
            cluster_shape_mn,
            use_tma_store,
            swizzle_size,
            raster_along,
        )
        # Use Rubin's larger SMEM and TMEM resources.
        self.arch = utils.sm107.canonicalize_rubin_resource_arch(arch)
        self.smem_capacity = cutlass.memory.get_smem_capacity_in_bytes(self.arch)

        self.retry_warp_id = 6
        self.sync_mode = sync_mode
        self.roles = roles
        # The retry warp only exists for DDS consumers.
        if cutlass.const_expr(
            sync_mode is SyncMode.DATA_DRIVEN and Role.CONSUMER in roles
        ):
            self.threads_per_cta += 32

    def _setup_attributes(self):
        # Configure tiled mma
        tiled_mma = self._create_tiled_mma()

        # Compute mma/cluster/tile shapes
        atom_thr_size = cute.size(tiled_mma.thr_id.shape)
        mma_inst_shape_k = cute.size(tiled_mma.shape_mnk, mode=[2])
        mma_inst_tile_k = 4
        self.mma_tiler = (
            self.mma_tiler[0],
            self.mma_tiler[1],
            mma_inst_shape_k * mma_inst_tile_k,
        )
        self.cta_tile_shape_mnk = (
            self.mma_tiler[0] // atom_thr_size,
            self.mma_tiler[1],
            self.mma_tiler[2],
        )

        # Compute cluster layout
        self.cluster_layout_vmnk = cute.tiled_divide(
            cute.make_layout((*self.cluster_shape_mn, 1)),
            (tiled_mma.thr_id.shape,),
        )

        # Compute number of multicast CTAs for A/B
        self.num_mcast_ctas_a = cute.size(self.cluster_layout_vmnk.shape[2])
        self.num_mcast_ctas_b = cute.size(self.cluster_layout_vmnk.shape[1])
        self.is_a_mcast = self.num_mcast_ctas_a > 1
        self.is_b_mcast = self.num_mcast_ctas_b > 1

        # Compute epilogue subtile
        if cutlass.const_expr(self.use_tma_store):
            self.epi_tile = utils.sm100.compute_epilogue_tile_shape(
                self.cta_tile_shape_mnk,
                self.use_2cta_instrs,
                self.c_layout,
                self.c_dtype,
            )
        else:
            self.epi_tile = self.cta_tile_shape_mnk[:2]

        c_smem_layout = None
        if cutlass.const_expr(self.use_tma_store):
            c_smem_layout = utils.sm100.make_smem_layout_epi(
                self.c_dtype, self.c_layout, self.epi_tile, 1
            )

        self.smem_capacity = cutlass.memory.get_smem_capacity_in_bytes(self.arch)

        # Setup A/B/C stage count in shared memory and ACC stage count in tensor memory
        self.num_acc_stage, self.num_ab_stage, self.num_c_stage = _compute_stages(
            tiled_mma,
            self.mma_tiler,
            self.a_dtype,
            self.b_dtype,
            self.c_dtype,
            self.smem_capacity,
            self.occupancy,
            self.use_tma_store,
            c_smem_layout,
        )

        # Compute A/B/C shared memory layout
        self.a_smem_layout_staged = utils.sm100.make_smem_layout_a(
            tiled_mma, self.mma_tiler, self.a_dtype, self.num_ab_stage
        )
        self.b_smem_layout_staged = utils.sm100.make_smem_layout_b(
            tiled_mma, self.mma_tiler, self.b_dtype, self.num_ab_stage
        )

        self.c_smem_layout_staged = None
        if self.use_tma_store:
            self.c_smem_layout_staged = utils.sm100.make_smem_layout_epi(
                self.c_dtype, self.c_layout, self.epi_tile, self.num_c_stage
            )

        # Compute the number of tensor memory allocation columns
        self.num_tmem_alloc_cols = self._compute_num_tmem_alloc_cols(
            tiled_mma, self.mma_tiler, self.num_acc_stage, self.arch
        )

    # Copied from Blackwell dense_gemm_persistent
    @cute.jit
    def __call__(
        self,
        a: cute.Tensor,
        b: cute.Tensor,
        c: cute.Tensor,
        max_active_clusters: cutlass.Constexpr,
        stream: cuda.CUstream,
        sync_mode: cutlass.Constexpr,
        roles: cutlass.Constexpr,
        epilogue_op: cutlass.Constexpr = lambda x: x,
    ):
        # Setup static attributes before smem/grid/tma computation
        self.a_dtype: Type[cutlass.Numeric] = a.element_type
        self.b_dtype: Type[cutlass.Numeric] = b.element_type
        self.c_dtype: Type[cutlass.Numeric] = c.element_type
        self.a_major_mode = cutlass.tensor_utils.LayoutEnum.from_tensor(
            a
        ).mma_major_mode()
        self.b_major_mode = cutlass.tensor_utils.LayoutEnum.from_tensor(
            b
        ).mma_major_mode()
        self.c_layout = cutlass.tensor_utils.LayoutEnum.from_tensor(c)

        # Check if input data types are compatible with MMA instruction
        if cutlass.const_expr(self.a_dtype != self.b_dtype):
            raise TypeError(f"Type must match: {self.a_dtype} != {self.b_dtype}")

        if cutlass.const_expr(
            sync_mode is SyncMode.DATA_DRIVEN
            and Role.PRODUCER in roles
            and self.c_dtype == cutlass.Float32
        ):
            raise TypeError(
                "A data-driven producer requires PZO, which does not support "
                "Float32 output. Use Float16, BFloat16, or Float8 output."
            )

        tiled_mma = self._create_tiled_mma()

        # Setup attributes that dependent on gemm inputs
        self._setup_attributes()

        # Compute grid size
        self.tile_sched_params, grid = self._compute_grid(
            c,
            self.cta_tile_shape_mnk,
            self.cluster_shape_mn,
            self.swizzle_size,
            self.raster_along,
            max_active_clusters,
        )

        # Launch the kernel synchronously
        self.kernel.set_name_prefix(_kernel_name_prefix(sync_mode, roles))
        self.kernel(
            tiled_mma,
            a,
            b,
            c,
            self.cluster_layout_vmnk,
            self.a_smem_layout_staged,
            self.b_smem_layout_staged,
            self.c_smem_layout_staged,
            self.epi_tile,
            self.tile_sched_params,
            sync_mode,
            roles,
            epilogue_op,
        ).launch(
            grid=grid,
            block=[self.threads_per_cta, 1, 1],
            cluster=(*self.cluster_shape_mn, 1),
            stream=stream,
            use_pdl=cutlass.const_expr(Role.CONSUMER in roles),
        )
        return

    # Copied from Blackwell dense_gemm_persistent, with a retry warp added and small pipeline modifications to support
    # Rubin's TMA valid check feature.
    @cute.kernel
    def kernel(
        self,
        tiled_mma: cute.TiledMma,
        a_gmem_mkl: cute.Tensor,
        b_gmem_nkl: cute.Tensor,
        mC_mnl: cute.Tensor,
        cluster_layout_vmnk: cute.Layout,
        a_smem_layout_staged: cute.ComposedLayout,
        b_smem_layout_staged: cute.ComposedLayout,
        c_smem_layout_staged: Union[cute.Layout, cute.ComposedLayout, None],
        epi_tile: cute.Tile,
        tile_sched_params: PersistentTileSchedulerParams,
        sync_mode: cutlass.Constexpr,
        roles: cutlass.Constexpr,
        epilogue_op: cutlass.Constexpr,
    ):
        """
        GPU device kernel performing the Persistent batched GEMM computation
        with data-driven (report_valid) synchronization support.
        """
        is_data_driven = cutlass.const_expr(sync_mode is SyncMode.DATA_DRIVEN)
        is_pdl_only = cutlass.const_expr(sync_mode is SyncMode.PDL_ONLY)
        is_producer = cutlass.const_expr(Role.PRODUCER in roles)
        is_consumer = cutlass.const_expr(Role.CONSUMER in roles)
        is_data_driven_consumer = cutlass.const_expr(is_data_driven and is_consumer)
        is_data_driven_producer = cutlass.const_expr(is_data_driven and is_producer)

        # Signal the runtime that the dependent kernel can now be
        # launched. This is safe in PDL-only mode because the PDL-only
        # consumer will execute griddepcontrol_wait() before reading
        # its inputs. This is safe in data-driven synchronization mode
        # because the consumer will only start computing on the inputs
        # once they are valid (not sentinel values).
        if cutlass.const_expr(is_producer):
            cute.arch.griddepcontrol_launch_dependents()

        warp_idx = cute.arch.warp_idx()
        warp_idx = cute.arch.make_warp_uniform(warp_idx)

        use_2cta_instrs = cute.size(tiled_mma.thr_id.shape) == 2

        #
        # Setup cta/thread coordinates
        #
        # Coords inside cluster
        bidx, bidy, bidz = cute.arch.block_idx()
        mma_tile_coord_v = bidx % cute.size(tiled_mma.thr_id.shape)
        is_leader_cta = mma_tile_coord_v == 0
        cta_rank_in_cluster = cute.arch.make_warp_uniform(
            cute.arch.block_idx_in_cluster()
        )
        tidx, _, _ = cute.arch.thread_idx()

        need_peer_retry = cutlass.const_expr(
            is_data_driven_consumer and self.use_2cta_instrs
        )

        @cute.struct
        class RetryCoord:
            stage: cutlass.Int32
            k_tile: cutlass.Int32
            m: cutlass.Int32
            n: cutlass.Int32
            l: cutlass.Int32

        retry_coord_codec = cute_ext.B32PayloadCodec.from_struct(RetryCoord)
        peer_retry_coord_buf_type = cute.struct.Align[
            cute.struct.MemRange[cutlass.Int32, retry_coord_codec.storage_words], 16
        ]

        @cute.struct
        class SharedStorage:
            ab_full_mbar_ptr: cute.struct.MemRange[cutlass.Int64, self.num_ab_stage * 2]
            acc_full_mbar_ptr: cute.struct.MemRange[
                cutlass.Int64, self.num_acc_stage * 2
            ]
            retry_cluster_mbar_ptr: cute.struct.MemRange[
                cutlass.Int64, self.num_ab_stage
            ]
            tmem_dealloc_mbar: cutlass.Int64
            peer_retry_coord_buf: peer_retry_coord_buf_type
            tmem_holding_buf: cutlass.Int32

        smem = cutlass.memory.SmemAllocator()
        storage = smem.allocate(SharedStorage)

        # Compute peer CTA rank for dsmem addressing (2-CTA: flip V-dim bit)
        peer_cta_rank = None
        if cutlass.const_expr(need_peer_retry):
            peer_cta_rank = cta_rank_in_cluster ^ 1

        num_tma_consumer_ctas = self.num_mcast_ctas_a + self.num_mcast_ctas_b - 1
        if cutlass.const_expr(use_2cta_instrs):
            mma_operation_type = cute_ext.OperationTypeEnum.SM100_MMA_2SM_SS
            if cutlass.const_expr(self.is_a_mcast or self.is_b_mcast):
                tma_operation_type = (
                    cute_ext.OperationTypeEnum.SM100_TMA_LOAD_2SM_MULTICAST
                )
            else:
                tma_operation_type = cute_ext.OperationTypeEnum.SM100_TMA_LOAD_2SM
        else:
            mma_operation_type = cute_ext.OperationTypeEnum.SM100_MMA_1SM_SS
            if cutlass.const_expr(self.is_a_mcast or self.is_b_mcast):
                tma_operation_type = cute_ext.OperationTypeEnum.SM90_TMA_LOAD_MULTICAST
            else:
                tma_operation_type = cute_ext.OperationTypeEnum.SM90_TMA_LOAD

        # Initialize mainloop AB pipeline through LIR. This example intentionally
        # keeps the DDS TMA -> MMA synchronization path on cute_ext APIs.
        ab_arrival_mask = None
        if cutlass.const_expr(self.is_a_mcast or self.is_b_mcast):
            block_in_cluster_coord_vmnk = cluster_layout_vmnk.get_flat_coord(
                cta_rank_in_cluster
            )
            peer_v = (
                (block_in_cluster_coord_vmnk[0] ^ 1)
                if cutlass.const_expr(use_2cta_instrs)
                else block_in_cluster_coord_vmnk[0]
            )
            peer_block_in_cluster_coord_vmnk = (
                peer_v,
                *block_in_cluster_coord_vmnk[1:],
            )
            arrival_mask_a = cpasync.create_tma_multicast_mask(
                cluster_layout_vmnk, block_in_cluster_coord_vmnk, mcast_mode=2
            )
            arrival_mask_b = cpasync.create_tma_multicast_mask(
                cluster_layout_vmnk, block_in_cluster_coord_vmnk, mcast_mode=1
            )
            arrival_mask_a_peer = cpasync.create_tma_multicast_mask(
                cluster_layout_vmnk, peer_block_in_cluster_coord_vmnk, mcast_mode=2
            )
            arrival_mask_b_peer = cpasync.create_tma_multicast_mask(
                cluster_layout_vmnk, peer_block_in_cluster_coord_vmnk, mcast_mode=1
            )
            ab_arrival_mask = (
                arrival_mask_a
                | arrival_mask_a_peer
                | arrival_mask_b
                | arrival_mask_b_peer
            )
        elif cutlass.const_expr(use_2cta_instrs):
            block_in_cluster_coord_vmnk = cluster_layout_vmnk.get_flat_coord(
                cta_rank_in_cluster
            )
            ab_arrival_mask = cute.make_layout_image_mask(
                cluster_layout_vmnk, block_in_cluster_coord_vmnk, mode=0
            )

        num_ab_consumers_per_cta = (
            2 if cutlass.const_expr(is_data_driven_consumer) else 1
        )
        raw_ab_pipeline, ab_producer_state, ab_consumer_state = (
            cute_ext.create_pipeline(
                self.num_ab_stage,
                tma_operation_type,
                mma_operation_type,
                producer_arv_count=1,
                consumer_arv_count=num_ab_consumers_per_cta * num_tma_consumer_ctas,
                arrival_mask=ab_arrival_mask,
                # Only DDS consumers issue report_valid TMA loads.
                producer_report_valid=is_data_driven_consumer,
            )
        )
        ab_pipeline = cute_ext.GenericPipeline(
            raw_ab_pipeline,
            self.num_ab_stage,
            ab_producer_state,
            ab_consumer_state,
        )

        # The leader CTA sends retry coordinates to the peer CTA through a
        # one-slot DSMEM mailbox. The ST_ASYNC_S producer edge models the
        # remote st.async.shared::cluster writes, and the LD_SHARED consumer edge
        # models the peer CTA reading the payload from its local shared memory.
        coord_pipeline = None
        if cutlass.const_expr(need_peer_retry):
            coord_pipeline = cute_ext.GenericPipeline.create(
                num_stages=1,
                producer=cute_ext.OperationTypeEnum.ST_ASYNC_S,
                consumer=cute_ext.OperationTypeEnum.LD_SHARED,
                producer_arv_count=1,
                consumer_arv_count=32,
                locale=cute_ext.cluster_mailbox.CTA_PAIR_PEER_LOCALE,
            )

        # Initialize acc_pipeline (barrier) and states
        acc_pipeline_producer_group = pipeline.CooperativeGroup(pipeline.Agent.Thread)
        num_acc_consumer_threads = len(self.epilogue_warp_id) * (
            2 if use_2cta_instrs else 1
        )
        acc_pipeline_consumer_group = pipeline.CooperativeGroup(
            pipeline.Agent.Thread, num_acc_consumer_threads
        )
        acc_pipeline = pipeline.PipelineUmmaAsync.create(
            barrier_storage=storage.acc_full_mbar_ptr.data_ptr(),
            num_stages=self.num_acc_stage,
            producer_group=acc_pipeline_producer_group,
            consumer_group=acc_pipeline_consumer_group,
            cta_layout_vmnk=cluster_layout_vmnk,
            defer_sync=True,
        )

        tmem_alloc_barrier = pipeline.NamedBarrier(
            barrier_id=self.tmem_alloc_sync_bar_id,
            num_threads=32 * len((self.mma_warp_id, *self.epilogue_warp_id)),
        )
        tmem_dealloc_barrier = None
        if cutlass.const_expr(not self.use_tma_store):
            tmem_dealloc_barrier = pipeline.NamedBarrier(
                barrier_id=self.tmem_dealloc_sync_bar_id,
                num_threads=32 * len(self.epilogue_warp_id),
            )
        # Tensor memory dealloc barrier init
        tmem = cutlass.memory.TmemAllocator(
            storage.tmem_holding_buf.ptr,
            barrier_for_retrieve=tmem_alloc_barrier,
            allocator_warp_id=self.epilogue_warp_id[0],
            is_two_cta=use_2cta_instrs,
            two_cta_tmem_dealloc_mbar_ptr=storage.tmem_dealloc_mbar.ptr,
            arch=self.arch,
        )

        # Initialize retry sync barriers for multicast TMA re-issue coordination
        retry_cluster_mbar = None
        retry_dst_rank = None
        retry_is_signalling = None
        need_retry_sync = cutlass.const_expr(
            is_data_driven_consumer and self.is_b_mcast
        )
        if cutlass.const_expr(need_retry_sync):
            num_mcast = self.num_mcast_ctas_b
            retry_sync_group = pipeline.CooperativeGroup(
                pipeline.Agent.Thread, num_mcast - 1
            )
            retry_cluster_mbar = pipeline.MbarrierArray(
                barrier_storage=storage.retry_cluster_mbar_ptr.data_ptr(),
                num_stages=self.num_ab_stage,
                agent=(pipeline.PipelineOp.AsyncThread, retry_sync_group),
                cluster_scope=True,
            )
            # Compute DSMEM routing: which remote CTAs to signal (exclude self)
            cta_layout_for_retry = (
                cute.make_layout(cluster_layout_vmnk.shape)
                if cluster_layout_vmnk is not None
                else cute.make_layout((1, 1, 1, 1))
            )
            # Only sync with CTAs in B's multicast group: B is multicast across
            # the M-dim, so mcast_mode is (0, 1).
            retry_dst_rank, retry_is_signalling = (
                pipeline.PipelineTmaAsync.init_empty_barrier_arrive_signal(
                    cta_layout_for_retry, tidx, (0, 1)
                )
            )
            retry_is_signalling = retry_is_signalling & (
                retry_dst_rank != cta_rank_in_cluster
            )

        # Cluster arrive after barrier init
        pipeline_init_arrive(cluster_shape_mn=self.cluster_shape_mn, is_relaxed=True)

        #
        # Setup smem tensor A/B/C
        #
        # (MMA, MMA_M, MMA_K, STAGE)
        sA = smem.allocate_tensor(
            element_type=self.a_dtype,
            layout=a_smem_layout_staged.outer,
            byte_alignment=128,
            swizzle=a_smem_layout_staged.inner,
        )
        # (MMA, MMA_N, MMA_K, STAGE)
        sB = smem.allocate_tensor(
            element_type=self.b_dtype,
            layout=b_smem_layout_staged.outer,
            byte_alignment=128,
            swizzle=b_smem_layout_staged.inner,
        )

        #
        # Compute multicast mask for A/B buffer full
        #
        #
        # Local_tile partition global tensor C
        #
        # (bM, bN, RestM, RestN, RestL)
        gC_mnl = cute.local_tile(
            mC_mnl, cute.slice_(self.mma_tiler, (None, None, 0)), (None, None, None)
        )

        num_mma_ctas = cute.size(tiled_mma.thr_id.shape)
        a_lir_tiler_mk = (self.mma_tiler[0], self.mma_tiler[2])
        b_lir_tiler_nk = (self.mma_tiler[1], self.mma_tiler[2])
        gA_lir = cute.zipped_divide(a_gmem_mkl, a_lir_tiler_mk)
        gB_lir = cute.zipped_divide(b_gmem_nkl, b_lir_tiler_nk)
        k_tile_cnt = cute.size(gA_lir, mode=[1, 1])

        #
        # Get the per-CTA TiledMMA slice
        #
        thr_mma = tiled_mma.get_slice(mma_tile_coord_v)
        # (MMA, MMA_M, MMA_N, RestM, RestN, RestL)
        tCgC = thr_mma.partition_C(gC_mnl)

        #
        # Partition shared/tensor memory tensor for TiledMMA_A/B/C
        #
        # (MMA, MMA_M, MMA_K, STAGE)
        tCrA = tiled_mma.make_fragment_A(sA)
        # (MMA, MMA_N, MMA_K, STAGE)
        tCrB = tiled_mma.make_fragment_B(sB)
        # (MMA, MMA_M, MMA_N)
        acc_shape = tiled_mma.partition_shape_C(self.mma_tiler[:2])
        # (MMA, MMA_M, MMA_N, STAGE)
        tCtAcc_fake = tiled_mma.make_fragment_C(
            cute.append(acc_shape, self.num_acc_stage)
        )

        #
        # Cluster wait before tensor memory alloc
        #
        pipeline_init_wait(cluster_shape_mn=self.cluster_shape_mn)

        #
        # Construct the scheduler
        #
        tile_sched = StaticPersistentTileScheduler.create(
            tile_sched_params,
            cute.arch.block_idx(),
            cute.arch.grid_dim(),
        )
        work_tile = tile_sched.initial_work_tile_info()

        #
        # Specialized TMA load warp
        #

        # PDL-only consumer: wait for the producer grid to complete and its
        # memory to become visible. A no-op if no prerequisite grid is in flight.
        if cutlass.const_expr(is_pdl_only and is_consumer):
            cute.arch.griddepcontrol_wait()

        if warp_idx == self.tma_warp_id:
            #
            # Persistent tile scheduling loop
            #
            while work_tile.is_valid_tile:
                # Get tile coord from tile scheduler
                cur_tile_coord = work_tile.tile_idx
                mma_tile_coord_mnl = (
                    cur_tile_coord[0] // cute.size(tiled_mma.thr_id.shape),
                    cur_tile_coord[1],
                    cur_tile_coord[2],
                )
                gA_lir_slice = gA_lir[
                    (None, None),
                    (mma_tile_coord_mnl[0], None, mma_tile_coord_mnl[2]),
                ]
                gB_lir_slice = gB_lir[
                    (None, None),
                    (mma_tile_coord_mnl[1], None, mma_tile_coord_mnl[2]),
                ]
                # Peek (try_wait) AB buffer empty for k_tile = 0
                peek_ab_empty_status = ab_pipeline.producer_try_acquire()

                #
                # Tma load loop
                #
                for tma_k_tile in cutlass.range(0, k_tile_cnt, 1, unroll=1):
                    stage_token, stage_idx = ab_pipeline.producer_acquire_and_get_stage(
                        token=peek_ab_empty_status
                    )
                    tma_bar_ptr = cute_ext.get_mbarrier(stage_token).result
                    tAgA_lir_slice = thr_mma.partition_A(
                        gA_lir_slice[(None, None, tma_k_tile)]
                    )
                    tBgB_lir_slice = thr_mma.partition_B(
                        gB_lir_slice[(None, None, tma_k_tile)]
                    )
                    # DDS consumers load B with report_valid so the TMA reports
                    # sentinel data through the mbarrier. A is never checked.
                    if cutlass.const_expr(self.is_a_mcast or self.is_b_mcast):
                        cute_ext.tma_load(
                            tAgA_lir_slice,
                            sA[(None, None, None, stage_idx)],
                            tma_bar_ptr.value,
                            vmnk_layout=cluster_layout_vmnk,
                            tma_operation_type=tma_operation_type,
                            multicast_mode=2,
                            report_valid=False,
                        )
                        cute_ext.tma_load(
                            tBgB_lir_slice,
                            sB[(None, None, None, stage_idx)],
                            tma_bar_ptr.value,
                            vmnk_layout=cluster_layout_vmnk,
                            tma_operation_type=tma_operation_type,
                            multicast_mode=1,
                            report_valid=is_data_driven_consumer,
                        )
                    else:
                        cute_ext.tma_load(
                            tAgA_lir_slice,
                            sA[(None, None, None, stage_idx)],
                            tma_bar_ptr.value,
                            tma_operation_type=tma_operation_type,
                            internal_type=cutlass.TFloat32
                            if self.a_dtype is cutlass.Float32
                            else None,
                            report_valid=False,
                        )
                        cute_ext.tma_load(
                            tBgB_lir_slice,
                            sB[(None, None, None, stage_idx)],
                            tma_bar_ptr.value,
                            tma_operation_type=tma_operation_type,
                            internal_type=cutlass.TFloat32
                            if self.b_dtype is cutlass.Float32
                            else None,
                            report_valid=is_data_driven_consumer,
                        )
                    ab_pipeline.producer_commit(elect_one_sync=True)
                    ab_pipeline.producer_state = cute_ext.pipeline_advance_iterator(
                        ab_pipeline.raw_pipeline, ab_pipeline.producer_state
                    )

                    # Peek (try_wait) AB buffer empty for next k_tile
                    peek_ab_empty_status = cutlass.Boolean(1)
                    if tma_k_tile + 1 < k_tile_cnt:
                        peek_ab_empty_status = ab_pipeline.producer_try_acquire()

                #
                # Advance to next tile
                #
                tile_sched.advance_to_next_work()
                work_tile = tile_sched.get_current_work()

            ab_pipeline.producer_tail()

        #
        # Specialized Retry warp
        #
        if cutlass.const_expr(is_data_driven_consumer):
            # Only executed by leader CTA because a 2-CTA TMA load only signals leader CTA's full barrier
            if warp_idx == self.retry_warp_id and is_leader_cta:
                state = pipeline.PerStagePipelineState(self.num_ab_stage)

                #
                # Each stage has an mbarrier (retry_cluster_mbar) for multicast re-tries, which the CTAs in a multicast use to
                # synchronize before re-issuing the TMA. Without it, one CTA in the multicast can re-issue a TMA
                # while the previous TMA in a different CTA is completing.
                #
                # retry_sync_states here is tracking:
                #    retry_sync_states[i, 0] = the phase of that barrier
                #    retry_sync_states[i, 1] = whether or not the CTA already arrived,
                #        so we don't arrive multiple times (needed since different CTAs may
                #        process loop iterations in a different order).
                retry_sync_states = None
                if cutlass.const_expr(need_retry_sync):
                    retry_sync_states = cute.make_rmem_tensor(
                        (self.num_ab_stage, 2), cutlass.Int32
                    )
                    retry_sync_states.fill(0)

                tile_sched = StaticPersistentTileScheduler.create(
                    tile_sched_params, cute.arch.block_idx(), cute.arch.grid_dim()
                )
                work_tile = tile_sched.initial_work_tile_info()

                # a new work tile may start in middle stage buffer, so we need to track the start stage offset
                stage_offset = cutlass.Int32(0)
                while work_tile.is_valid_tile:
                    processed_k_tiles = cutlass.Int32(0)
                    state.reset_count()

                    # Compute the tile coordinate used to select the LIR retry slice.
                    cur_tile_coord = work_tile.tile_idx
                    mma_tile_coord_mnl = (
                        cur_tile_coord[0] // cute.size(tiled_mma.thr_id.shape),
                        cur_tile_coord[1],
                        cur_tile_coord[2],
                    )
                    peer_a_lir_coord_m = cur_tile_coord[0] ^ 1
                    peer_b_lir_coord_n = cute.size(
                        tiled_mma.thr_id.shape
                    ) * cur_tile_coord[1] + (mma_tile_coord_v ^ 1)

                    # Cycle over all stages buffers until all k_tiles for an output tile contain valid data
                    while processed_k_tiles < k_tile_cnt:
                        for _ in range(self.num_ab_stage):
                            stage_idx = state.index

                            k_tile_for_stage = (
                                pipeline.PerStagePipelineState.compute_producer_count(
                                    stage_idx,
                                    state.count,
                                    stage_offset,
                                    self.num_ab_stage,
                                )
                            )

                            if k_tile_for_stage < k_tile_cnt:
                                state_lir = cute_ext.create_pipeline_state_at(
                                    ab_pipeline.raw_pipeline,
                                    self.num_ab_stage,
                                    stage_idx,
                                    state.phase,
                                )
                                tma_done, data_valid = ab_pipeline.consumer_test_valid(
                                    state_lir
                                )

                                if tma_done and data_valid:
                                    cute_ext.consumer_release(
                                        ab_pipeline.raw_pipeline,
                                        state_lir,
                                        elect_one_sync=True,
                                    )
                                    state.mark_valid()  # update stage buffer state for next k_tile
                                    processed_k_tiles += 1
                                elif tma_done:
                                    # TMA finished but data is not yet valid - need to retry

                                    # Check if peer multicast CTAs are also ready to re-issue
                                    do_reissue = cutlass.Boolean(True)
                                    if cutlass.const_expr(
                                        need_retry_sync
                                    ):  # ignore if not using TMA multicast
                                        # Arrive on peer's retry sync barrier (once per round)
                                        if not retry_sync_states[stage_idx, 1]:
                                            if retry_is_signalling:
                                                cute.arch.mbarrier_arrive(
                                                    retry_cluster_mbar.get_barrier(
                                                        stage_idx
                                                    ),
                                                    retry_dst_rank,
                                                    num_mcast - 1,
                                                    scope=MemScopeKind.CLUSTER,
                                                )
                                            retry_sync_states[stage_idx, 1] = 1

                                        do_reissue = retry_cluster_mbar.test_wait(
                                            stage_idx,
                                            retry_sync_states[stage_idx, 0],
                                        )

                                    if do_reissue:
                                        # Peer arrived — reset sync flags
                                        if cutlass.const_expr(need_retry_sync):
                                            retry_sync_states[stage_idx, 0] = (
                                                retry_sync_states[stage_idx, 0] ^ 1
                                            )
                                            retry_sync_states[stage_idx, 1] = 0

                                        # Re-arm and re-issue the TMA for B
                                        retry_gB_slice = gB_lir[
                                            (None, None),
                                            (
                                                mma_tile_coord_mnl[1],
                                                None,
                                                mma_tile_coord_mnl[2],
                                            ),
                                        ]
                                        retry_gB_slice = thr_mma.partition_B(
                                            retry_gB_slice[
                                                (None, None, k_tile_for_stage)
                                            ]
                                        )
                                        retry_sB_slice = sB[
                                            (None, None, None, stage_idx)
                                        ]

                                        # Signal peer CTA to re-issue its half of the collaborative cute.copy
                                        if cutlass.const_expr(need_peer_retry):
                                            coord_stage_token, _ = (
                                                coord_pipeline.producer_acquire_and_get_stage()
                                            )
                                            # Keep this helper local to the
                                            # role-specific control-flow region.
                                            # Constructing it is trace-time
                                            # Python work and emits no IR; only
                                            # send_to_pipeline_stage()
                                            # materializes the mailbox protocol.
                                            coord_mailbox = cute_ext.cluster_mailbox.ClusterMailbox(
                                                payload=retry_coord_codec,
                                                storage=storage.peer_retry_coord_buf,
                                            )
                                            coord_mailbox.send_to_pipeline_stage(
                                                coord_stage_token,
                                                peer_rank=peer_cta_rank,
                                                stage=stage_idx,
                                                k_tile=k_tile_for_stage,
                                                m=peer_a_lir_coord_m,
                                                n=peer_b_lir_coord_n,
                                                l=mma_tile_coord_mnl[2],
                                            )
                                            coord_pipeline.producer_commit_and_advance(
                                                elect_one_sync=True
                                            )

                                        state_lir = cute_ext.create_pipeline_state_at(
                                            ab_pipeline.raw_pipeline,
                                            self.num_ab_stage,
                                            stage_idx,
                                            state.phase,
                                        )
                                        stage_token, _ = (
                                            cute_ext.get_pipeline_produce_stage(
                                                ab_pipeline.raw_pipeline, state_lir
                                            )
                                        )
                                        retry_tma_bar_ptr = cute_ext.get_mbarrier(
                                            stage_token
                                        ).result

                                        state.mark_invalid()  # update stage buffer state for re-issuing TMA
                                        if cutlass.const_expr(
                                            self.is_a_mcast or self.is_b_mcast
                                        ):
                                            cute_ext.tma_load(
                                                retry_gB_slice,
                                                retry_sB_slice,
                                                retry_tma_bar_ptr.value,
                                                vmnk_layout=cluster_layout_vmnk,
                                                tma_operation_type=tma_operation_type,
                                                multicast_mode=1,
                                                report_valid=True,
                                            )
                                        else:
                                            cute_ext.tma_load(
                                                retry_gB_slice,
                                                retry_sB_slice,
                                                retry_tma_bar_ptr.value,
                                                tma_operation_type=tma_operation_type,
                                                internal_type=cutlass.TFloat32
                                                if self.b_dtype is cutlass.Float32
                                                else None,
                                                report_valid=True,
                                            )
                                        cute_ext.producer_commit(
                                            ab_pipeline.raw_pipeline,
                                            state_lir,
                                            elect_one_sync=True,
                                        )

                            state.next()  # advance to next stage buffer

                    # Update stage_offset for next tile (TMA continues round-robin)
                    stage_offset = (stage_offset + k_tile_cnt) % self.num_ab_stage
                    tile_sched.advance_to_next_work()
                    work_tile = tile_sched.get_current_work()

                # Signal peer CTA to exit by writing -1 to stage_idx in dsmem
                if cutlass.const_expr(need_peer_retry):
                    coord_stage_token, _ = (
                        coord_pipeline.producer_acquire_and_get_stage()
                    )
                    # Keep the helper local to the sender region; constructing
                    # it emits no IR. See the re-issue mailbox send above.
                    coord_mailbox = cute_ext.cluster_mailbox.ClusterMailbox(
                        payload=retry_coord_codec,
                        storage=storage.peer_retry_coord_buf,
                    )
                    # Send a full payload even though only stage=-1 is observed:
                    # the peer decodes the whole mailbox before checking the
                    # sentinel, and this keeps the mailbox protocol uniform.
                    coord_mailbox.send_to_pipeline_stage(
                        coord_stage_token,
                        peer_rank=peer_cta_rank,
                        stage=cutlass.Int32(-1),
                        k_tile=cutlass.Int32(0),
                        m=cutlass.Int32(0),
                        n=cutlass.Int32(0),
                        l=cutlass.Int32(0),
                    )
                    coord_pipeline.producer_commit_and_advance(elect_one_sync=True)
                    coord_pipeline.producer_tail()

            if cutlass.const_expr(need_peer_retry):
                # Peer CTA simply waits for the leader to send re-issue coordinates through dsmem, and re-issues the copy
                if warp_idx == self.retry_warp_id and not is_leader_cta:
                    retry_stage_idx = 0
                    # -1 indicates that all tiles are done and peer CTA should exit
                    while retry_stage_idx != -1:
                        coord_pipeline.consumer_wait_and_get_stage()
                        # Keep the helper local to the receiver region;
                        # constructing it emits no IR. See the re-issue
                        # mailbox receive above.
                        coord_mailbox = cute_ext.cluster_mailbox.ClusterMailbox(
                            payload=retry_coord_codec,
                            storage=storage.peer_retry_coord_buf,
                        )
                        coord = coord_mailbox.recv()
                        retry_stage_idx = coord.stage
                        retry_k_tile = coord.k_tile
                        retry_coord_n = coord.n
                        retry_coord_l = coord.l
                        retry_mma_n = retry_coord_n // num_mma_ctas

                        coord_pipeline.consumer_release_and_advance()

                        if retry_stage_idx != -1:
                            peer_state_lir = cute_ext.create_pipeline_state_at(
                                ab_pipeline.raw_pipeline,
                                self.num_ab_stage,
                                retry_stage_idx,
                                0,
                            )
                            peer_stage_token, _ = cute_ext.get_pipeline_produce_stage(
                                ab_pipeline.raw_pipeline, peer_state_lir
                            )
                            peer_tma_bar_ptr = cute_ext.get_mbarrier(
                                peer_stage_token
                            ).result

                            retry_gB_slice = gB_lir[
                                (None, None), (retry_mma_n, None, retry_coord_l)
                            ]
                            retry_gB_slice = thr_mma.partition_B(
                                retry_gB_slice[(None, None, retry_k_tile)]
                            )
                            if cutlass.const_expr(self.is_a_mcast or self.is_b_mcast):
                                cute_ext.tma_load(
                                    retry_gB_slice,
                                    sB[(None, None, None, retry_stage_idx)],
                                    peer_tma_bar_ptr.value,
                                    vmnk_layout=cluster_layout_vmnk,
                                    tma_operation_type=tma_operation_type,
                                    multicast_mode=1,
                                    report_valid=True,
                                )
                            else:
                                cute_ext.tma_load(
                                    retry_gB_slice,
                                    sB[(None, None, None, retry_stage_idx)],
                                    peer_tma_bar_ptr.value,
                                    tma_operation_type=tma_operation_type,
                                    internal_type=cutlass.TFloat32
                                    if self.b_dtype is cutlass.Float32
                                    else None,
                                    report_valid=True,
                                )

                    # Reconverge the peer retry warp so ptxas can omit reconvergence
                    # handling in the subsequent MMA warp region.
                    cute.arch.sync_warp()

        #
        # Specialized MMA warp
        #
        if warp_idx == self.mma_warp_id:
            #
            # Retrieving tensor memory ptr and make accumulator tensor
            #
            tmem.wait_for_alloc()
            tmem_ptr = tmem.retrieve_ptr(self.acc_dtype)
            # (MMA, MMA_M, MMA_N, STAGE)
            tCtAcc_base = cute.make_tensor(tmem_ptr, tCtAcc_fake.layout)

            #
            # Persistent tile scheduling loop
            #
            acc_producer_state = pipeline.make_pipeline_state(
                pipeline.PipelineUserType.Producer, self.num_acc_stage
            )

            while work_tile.is_valid_tile:
                # Get tile coord from tile scheduler
                cur_tile_coord = work_tile.tile_idx
                mma_tile_coord_mnl = (
                    cur_tile_coord[0] // cute.size(tiled_mma.thr_id.shape),
                    cur_tile_coord[1],
                    cur_tile_coord[2],
                )

                # Set tensor memory buffer for current tile
                # (MMA, MMA_M, MMA_N)
                tCtAcc = tCtAcc_base[(None, None, None, acc_producer_state.index)]

                # Peek (try_wait) AB buffer full for k_tile = 0
                peek_ab_full_status = cutlass.Boolean(1)
                if is_leader_cta:
                    peek_ab_full_status = ab_pipeline.consumer_try_wait()

                #
                # Wait for accumulator buffer empty
                #
                if is_leader_cta:
                    acc_pipeline.producer_acquire(acc_producer_state)

                #
                # Mma mainloop
                #
                for mma_k_tile in range(k_tile_cnt):
                    if is_leader_cta:
                        _, stage_idx = ab_pipeline.consumer_wait_and_get_stage(
                            token=peek_ab_full_status
                        )

                        # tCtAcc += tCrA * tCrB
                        tiled_mma.set(tcgen05.Field.ACCUMULATE, mma_k_tile != 0)
                        tile_crd = (None, None, None, stage_idx)
                        cute.gemm(
                            tiled_mma,
                            tCtAcc,
                            tCrA[tile_crd],
                            tCrB[tile_crd],
                            tCtAcc,
                        )

                        ab_pipeline.consumer_release(elect_one_sync=True)
                        ab_pipeline.consumer_state = cute_ext.pipeline_advance_iterator(
                            ab_pipeline.raw_pipeline,
                            ab_pipeline.consumer_state,
                        )

                        # Peek (try_wait) AB buffer full for next k_tile
                        peek_ab_full_status = cutlass.Boolean(1)
                        if mma_k_tile + 1 < k_tile_cnt:
                            peek_ab_full_status = ab_pipeline.consumer_try_wait()

                #
                # Async arrive accumulator buffer full
                #
                if is_leader_cta:
                    acc_pipeline.producer_commit(acc_producer_state)
                acc_producer_state.advance()

                #
                # Advance to next tile
                #
                tile_sched.advance_to_next_work()
                work_tile = tile_sched.get_current_work()

            #
            # Wait for accumulator buffer empty
            #
            acc_pipeline.producer_tail(acc_producer_state)

        #
        # Specialized epilogue warps
        #
        if warp_idx < self.mma_warp_id:
            #
            # Alloc tensor memory buffer
            #
            tmem.allocate(self.num_tmem_alloc_cols)

            #
            # Retrieving tensor memory ptr and make accumulator tensor
            #
            tmem.wait_for_alloc()
            tmem_ptr = tmem.retrieve_ptr(self.acc_dtype)
            # (MMA, MMA_M, MMA_N, STAGE)
            tCtAcc_base = cute.make_tensor(tmem_ptr, tCtAcc_fake.layout)
            tCtAcc_lir = utils.gemm.sm100.transform_partitioned_tensor_layout(
                tCtAcc_base
            )

            #
            # Persistent tile scheduling loop for epilogue
            #
            acc_consumer_state = pipeline.make_pipeline_state(
                pipeline.PipelineUserType.Consumer, self.num_acc_stage
            )
            if cutlass.const_expr(self.use_tma_store):
                c_pipeline = cute_ext.TMAStorePipeline(
                    stages=self.num_c_stage,
                    arv_count=32 * len(self.epilogue_warp_id),
                    barrier_id=self.epilog_sync_bar_id,
                    tma_warp_id=self.epilogue_warp_id[0],
                )
            while work_tile.is_valid_tile:
                # Get tile coord from tile scheduler
                cur_tile_coord = work_tile.tile_idx
                mma_tile_coord_mnl = (
                    cur_tile_coord[0] // cute.size(tiled_mma.thr_id.shape),
                    cur_tile_coord[1],
                    cur_tile_coord[2],
                )
                #
                # Pre-advance to next tile
                #
                tile_sched.advance_to_next_work()
                work_tile = tile_sched.get_current_work()

                # To ensure that a producer's output never contains -0.0
                # (data-driven synchronization sentinel value), we
                # apply PZO (positive zeros only) conversion during
                # the epilogue store to ensure that all true negative
                # zero values are not mistaken for sentinels by a
                # consumer. Nobody polls a non-producer's output, so it
                # keeps the regular conversion.
                acc_pipeline.consumer_wait(acc_consumer_state)
                tCtAcc = tCtAcc_lir[(None, None, acc_consumer_state.index)]
                c_pipeline = cute_ext.epilogue_tma_store(
                    self.cta_tile_shape_mnk,
                    use_2cta_instrs,
                    tCtAcc,
                    mC_mnl,
                    cur_tile_coord,
                    c_pipeline,
                    self.epilogue_warp_id[0],
                    epilogue_op,
                    d_major_mode=self.c_layout,
                    tid_x_in_group=tidx,
                    pzo_convert=is_data_driven_producer,
                )
                with cute.arch.elect_one():
                    acc_pipeline.consumer_release(acc_consumer_state)
                acc_consumer_state.advance()

            c_pipeline.tail()
            #
            # Dealloc the tensor memory buffer
            #
            tmem.relinquish_alloc_permit()
            tmem.free(tmem_ptr)


@lru_cache(maxsize=1)
def compile_bmm(
    mnkl: Tuple[int, int, int, int],
    a: cute.Tensor,
    b: cute.Tensor,
    c: cute.Tensor,
    acc_dtype: Type[cutlass.Numeric],
    a_major: str,
    b_major: str,
    c_major: str,
    mma_tiler: Tuple[int, int] = (256, 256),
    cluster_shape_mn: Tuple[int, int] = (2, 1),
    max_active_clusters: cutlass.Constexpr = None,
    use_2cta_instrs: bool = True,
    use_tma_store: bool = True,
    swizzle_size: int = 1,
    raster_along: Literal["m", "n"] = "m",
    sync_mode: cutlass.Constexpr = None,
    roles: cutlass.Constexpr = None,
    epilogue_op: cutlass.Constexpr = lambda x: x,
    arch: str = "sm_107",
):
    from cutlass.cute.runtime import make_fake_stream

    if sync_mode is None:
        raise ValueError("sync_mode must be explicitly specified")
    if roles is None:
        raise ValueError("roles must be explicitly specified")

    gemm = SM107DDSGemmKernel(
        acc_dtype,
        use_2cta_instrs,
        mma_tiler,
        cluster_shape_mn,
        use_tma_store,
        swizzle_size,
        raster_along,
        sync_mode,
        roles,
        arch,
    )

    # Check if configuration can be implemented
    can_implement = gemm.can_implement(
        mnkl, a.element_type, b.element_type, c.element_type, a_major, b_major, c_major
    )
    if not can_implement:
        raise testing.CantImplementError(
            f"The current config which is invalid/unsupported: use_2cta_instrs = {use_2cta_instrs}, "
            f"mma_tiler = {mma_tiler}, cluster_shape_mn = {cluster_shape_mn}, "
            f"use_tma_store = {use_tma_store}, "
            f"swizzle_size = {swizzle_size}, "
            f"raster_along = {raster_along}"
        )

    stream = make_fake_stream()
    func = cute.compile(
        bmm,
        gemm,
        a,
        b,
        c,
        max_active_clusters,
        stream,
        sync_mode,
        roles,
        epilogue_op,
        # Avoid a local libNVVM crash on sm_107a with V1 mbarriers and
        # generated LLVM debug metadata.
        options="",
    )

    return func


def run_lir_data_driven_producer_consumer(
    ms: Tuple[int, ...],
    n: int,
    k: int,
    mma_tiler: Tuple[int, int],
    cluster_shape_mn: Tuple[int, int],
    use_2cta_instrs: bool,
    tolerance: float = 1e-1,
    sync_mode: SyncMode = SyncMode.DATA_DRIVEN,
    warmup_iterations: int = 10,
    iterations: int = 100,
    chunk_size: int = 1,
) -> float:
    import torch
    import cutlass.torch as cutlass_torch
    from cutlass.cute.runtime import from_dlpack

    if iterations < 1:
        raise ValueError(f"iterations must be at least 1, got {iterations}")
    if chunk_size < 1:
        raise ValueError(f"chunk_size must be at least 1, got {chunk_size}")

    chunk_size = min(chunk_size, iterations)
    num_chunks = (iterations + chunk_size - 1) // chunk_size
    total_iterations = num_chunks * chunk_size
    warmup_iterations = min(warmup_iterations, iterations)
    warmup_replays = (warmup_iterations + chunk_size - 1) // chunk_size

    cuda.cuInit(0)

    def make_random_tensor(size, dtype, scale=1.0):
        return torch.randint(-1, 2, size, dtype=dtype, device="cuda") * scale

    def make_sentinel_tensor(size, dtype):
        return torch.full(size, -0.0, dtype=dtype, device="cuda")

    l = 1
    torch.manual_seed(1111)
    dtype = cutlass_torch.dtype(cutlass.Float16)

    def make_workspace():
        # Keep the torch handles: they share memory with the CuTe tensors and are
        # what the reference check below reads back.
        A_torch = []
        B_torch = [make_random_tensor((l, n, k), dtype).transpose(1, 2)]
        k_i = k
        for i, m in enumerate(ms):
            # Each GEMM grows the values by about sqrt(k_i); left unchecked a chain
            # overflows fp16 within a few layers. Scale A[i] by the power of two
            # nearest 1/sqrt(k_i) to hold the magnitude roughly constant.
            a_scale = 2.0 ** -round(math.log2(k_i) / 2)
            A_torch.append(make_random_tensor((l, m, k_i), dtype, a_scale))
            k_i = m
            B_torch.append(make_sentinel_tensor((l, n, k_i), dtype).transpose(1, 2))

        # Construct inputs such that the accumulator contains -2^-28,
        # which is representable in fp32 but not fp16. During normal fp32
        # -> fp16 conversion this turns into -0.0, the DDS sentinel value
        # for fp16. We expect however that this value is then further
        # converted to +0.0 in the epilogue, thus avoiding the consumer
        # hang. Disabling PZO instead should cause the consumer to hang.
        A_torch[0][0, :, 0] = 0.0
        A_torch[0][0, 0, :] = 0.0
        B_torch[0][0, 0, :] = 0.0
        A_torch[0][0, 0, 0] = 2.0**-14
        B_torch[0][0, 0, 0] = -(2.0**-14)
        # Match the regular GEMM drivers' dynamic layouts. A is (L, M, K)
        # with contiguous K; B and the intermediate outputs are (L, K, N)
        # with contiguous K after the transpose above.
        A = [
            from_dlpack(t, assumed_align=16).mark_layout_dynamic(leading_dim=2)
            for t in A_torch
        ]
        B = [
            from_dlpack(t, assumed_align=16).mark_layout_dynamic(leading_dim=1)
            for t in B_torch
        ]
        return A_torch, B_torch, A, B

    workspaces = [make_workspace() for _ in range(chunk_size)]
    A_torch, B_torch, A, B = workspaces[0]

    max_active_clusters = utils.HardwareInfo().get_max_active_clusters(
        cluster_shape_mn[0] * cluster_shape_mn[1]
    )
    GEMM = []
    k_i = k
    for i, m in enumerate(ms):
        roles = Role.PRODUCER | Role.CONSUMER
        is_first = i == 0
        is_last = i == len(ms) - 1
        if is_first:
            roles &= ~Role.CONSUMER
        if is_last:
            roles &= ~Role.PRODUCER
        GEMM.append(
            compile_bmm(
                mnkl=(m, n, k_i, l),
                a=A[i],
                b=B[i],
                c=B[i + 1],
                acc_dtype=cutlass.Float32,
                a_major="k",
                b_major="k",
                c_major="m",
                mma_tiler=mma_tiler,
                cluster_shape_mn=cluster_shape_mn,
                max_active_clusters=max_active_clusters,
                use_2cta_instrs=use_2cta_instrs,
                # This helps satisfy the 16B chunk write atomicity
                # (hardware only checks the first element out of 16B).
                use_tma_store=True,
                sync_mode=sync_mode,
                roles=roles,
            )
        )
        k_i = m

    torch_nondefault_stream = torch.cuda.Stream()
    capture_stream = cuda.CUstream(torch_nondefault_stream.cuda_stream)

    def run_chain(A, B):
        for i in range(len(ms)):
            GEMM[i](A[i], B[i], B[i + 1], capture_stream)

    def reset_buffers():
        for _, workspace_b_torch, _, _ in workspaces:
            for b in workspace_b_torch[1:]:
                b.fill_(-0.0)

    graph = torch.cuda.CUDAGraph()
    with torch.cuda.graph(
        graph, stream=torch_nondefault_stream, capture_error_mode="thread_local"
    ):
        for _, _, workspace_a, workspace_b in workspaces:
            run_chain(workspace_a, workspace_b)

    start_events = [torch.cuda.Event(enable_timing=True) for _ in range(num_chunks)]
    end_events = [torch.cuda.Event(enable_timing=True) for _ in range(num_chunks)]
    # Prepare buffers identically in both modes, outside the timed interval.
    # Resets, events, and graph replays are ordered on the same stream.
    with torch.cuda.stream(torch_nondefault_stream):
        for _ in range(warmup_replays):
            reset_buffers()
            graph.replay()
        for start, end in zip(start_events, end_events):
            reset_buffers()
            start.record()
            graph.replay()
            end.record()
    end_events[-1].synchronize()

    total_ms = sum(s.elapsed_time(e) for s, e in zip(start_events, end_events))
    mean_us = total_ms * 1e3 / total_iterations
    flops = sum(2 * m * n * k_i for m, k_i in zip(ms, (k, *ms[:-1])))
    print(
        f"[DSL INFO] {sync_mode.name.lower()} chain of {len(ms)} GEMMs: "
        f"mean {mean_us:.1f} us per chain over {total_iterations} chains "
        f"({num_chunks} replays of {chunk_size}), "
        f"{flops / mean_us / 1e6:.1f} TFLOP/s"
    )

    max_diff = 0.0
    for i in range(len(ms)):
        out = B_torch[i + 1]
        ref = torch.bmm(A_torch[i].float(), B_torch[i].float()).to(dtype)
        # assert_close treats two infinities as equal and the max diff of
        # inf - inf is NaN, so overflow must be rejected explicitly.
        if not torch.isfinite(out).all():
            raise AssertionError(f"GEMM {i}: output holds non-finite values")
        if not torch.isfinite(ref).all():
            raise AssertionError(
                f"GEMM {i}: reference overflows fp16; the inputs need more scaling"
            )
        diff = (out.float() - ref.float()).abs().max().item()
        max_diff = max(max_diff, diff)
        print(f"[DSL INFO] GEMM {i}: max_diff: {diff}")
        torch.testing.assert_close(out.cpu(), ref.cpu(), atol=tolerance, rtol=1e-5)
        # Only producers canonicalize -0.0, so the last GEMM's output may
        # legitimately hold it.
        if sync_mode is SyncMode.DATA_DRIVEN and i < len(ms) - 1:
            num_sentinels = (torch.signbit(out) & (out == 0)).sum().item()
            if num_sentinels != 0:
                raise AssertionError(
                    f"GEMM {i}: {num_sentinels} output elements still hold the "
                    "-0.0 sentinel"
                )
    return max_diff


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="LIR GEMM chain: each GEMM's output is the next GEMM's B "
        "operand. Consecutive GEMMs use data-driven synchronization (DDS) or "
        "griddepcontrol alone (PDL only)."
    )
    parser.add_argument(
        "--sync_mode",
        choices=[mode.name.lower() for mode in SyncMode],
        default=SyncMode.DATA_DRIVEN.name.lower(),
        help="data_driven (DDS): consumers use TMA report_valid on the produced operand "
        "and retry if necessary; "
        "pdl_only: consumers griddepcontrol.wait for the producer grid",
    )
    parser.add_argument(
        "--m_list",
        type=cli.comma_separated_ints,
        default=(1024, 2048, 512),
        help="M of each GEMM in the chain; GEMM i+1 uses M_i as its K",
    )
    parser.add_argument(
        "--nk",
        type=cli.comma_separated_ints_of(2),
        default=(512, 1024),
        help="shared N and the first GEMM's K",
    )
    cli.add_mma_tiler_arg(parser, strict_length=True)
    cli.add_cluster_shape_arg(parser, default=(1, 1), strict_length=True)
    parser.add_argument("--use_2cta_instrs", action="store_true", default=False)
    parser.add_argument("--tolerance", type=float, default=1e-1)
    parser.add_argument(
        "--warmup_iterations",
        type=int,
        default=10,
        help="Warmup chains, rounded up to full chunks",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=100,
        help="Timed chains, rounded up to full chunks",
    )
    parser.add_argument(
        "--chunk_size", type=int, default=1, help="Independent chains per graph replay"
    )
    args = parser.parse_args()

    n, k = args.nk
    run_lir_data_driven_producer_consumer(
        ms=tuple(args.m_list),
        n=n,
        k=k,
        mma_tiler=tuple(args.mma_tiler_mn),
        cluster_shape_mn=tuple(args.cluster_shape_mn),
        use_2cta_instrs=args.use_2cta_instrs,
        tolerance=args.tolerance,
        sync_mode=SyncMode[args.sync_mode.upper()],
        warmup_iterations=args.warmup_iterations,
        iterations=args.iterations,
        chunk_size=args.chunk_size,
    )
    print("PASS")
