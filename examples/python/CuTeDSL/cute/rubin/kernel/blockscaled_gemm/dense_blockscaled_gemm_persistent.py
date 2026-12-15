# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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

import argparse
import os
import sys
from typing import Tuple, Type, Union, Literal, Optional, NamedTuple

import cuda.bindings.driver as cuda
import torch

import cutlass
import cutlass.cute as cute
from cutlass import testing
from cutlass.cute.runtime import from_dlpack, make_ptr
from cutlass.cute.nvgpu import cpasync, tcgen05, OperandMajorMode
from cutlass.cute.nvgpu.tcgen05.mma import CollectorOp
import cutlass.torch as cutlass_torch
import cutlass.utils as utils
import cutlass.pipeline as pipeline
from cutlass.pipeline import pipeline_init_arrive, pipeline_init_wait
import cutlass.utils.blackwell_helpers as sm100_utils
import cutlass.utils.rubin_helpers as sm107_utils
import cutlass.utils.blockscaled_layout as blockscaled_utils
from pathlib import Path

if __name__ == "__main__":
    # `helpers` sits at the examples/CuTeDSL root; running this file as a
    # script only puts its own directory on sys.path.
    cutedsl_dir = str(Path(__file__).resolve().parents[4])
    if cutedsl_dir not in sys.path:
        sys.path.insert(0, cutedsl_dir)

from helpers.static_persistent_tile_scheduler import (
    PersistentTileSchedulerParams,
    StaticPersistentTileScheduler,
)
from helpers.dynamic_persistent_tile_scheduler import (
    ClcDynamicPersistentTileScheduler,
    ClcDynamicPersistentTileSchedulerParams,
)

if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(current_dir, "../../../.."))
    sys.path.insert(0, os.path.join(current_dir, "../../.."))

from blackwell.kernel.blockscaled_gemm.dense_blockscaled_gemm_persistent import (
    Sm100BlockScaledPersistentDenseGemmKernel,
)


"""
This example provides an implementation of the SM107 batched dense blockscaled GEMM kernel, please note that the APIs and implementation details related to this kernel may change in future releases.

A high-performance persistent batched dense blockscaled GEMM example for the NVIDIA Rubin SM107 architecture
using CUTE DSL.
- Matrix A is MxKxL, L is batch dimension, A can be row-major("K") or column-major("M") for MXF8 input type and can only be row-major("K") for NVF4 input type
- Matrix B is NxKxL, L is batch dimension, B can be row-major("N") or column-major("K") for MXF8 input type and can only be row-major("K") for NVF4 input type
- Matrix C is MxNxL, L is batch dimension, C can be row-major("N") or column-major("M")
- Matrix SFA layout is filled internally according to A shape and BlockScaledBasicChunk, which has Mxceil_div(K, sf_vec_size)xL elements respectively
- Matrix SFB layout is filled internally according to B shape and BlockScaledBasicChunk, which has Nxceil_div(K, sf_vec_size)xL elements respectively

This GEMM kernel supports the following features:
    - Utilizes Tensor Memory Access (TMA) for efficient memory operations
    - Utilizes Rubin's tcgen05.mma for matrix multiply-accumulate (MMA) operations (including 2cta mma instructions)
    - Implements the B-keep/B-reuse feature, if applicable
    - Implements TMA multicast with cluster to reduce L2 memory traffic
    - Support persistent tile scheduling to better overlap memory load/store with mma between tiles
    - Support warp specialization to avoid explicit pipelining between mainloop load and mma

This GEMM works as follows:
1. DMA warp: Load A and B matrices from global memory (GMEM) to shared memory (SMEM) using TMA operations.
2. MMA warp:
    - Load scale factor A/B from shared memory (SMEM) to tensor memory (TMEM) using tcgen05.cp instruction.
    - Perform matrix multiply-accumulate (MMA) operations using tcgen05.mma instruction.
3. EPILOGUE warp:
    - Load completed accumulator from tensor memory (TMEM) to registers (RMEM) using tcgen05.ld.
    - Type convert C matrix to output type.
    - Optionally store C matrix from registers (RMEM) to shared memory (SMEM) to global memory (GMEM) with TMA operations,
      or directly store C matrix from registers (RMEM) to global memory (GMEM) without TMA operations.
    - Optionally accept an elementwise lambda function epilogue_op to apply to the output tensor:
      e.g., relu can set epilogue_op = lambda x: cute.where(x > 0, x, cute.full_like(x, 0))

SM107 tcgen05.mma.kind.block_scale instructions operate as follows:
- Read matrix A from SMEM
- Read matrix B from SMEM
- Read scalefactor A from TMEM
- Read scalefactor B from TMEM
- Write accumulator to TMEM
The accumulator in TMEM must then be loaded to registers before writing back to GMEM.

Input arguments to this example is shown below:

.. code-block:: bash

    python examples/cute/rubin/kernel/blockscaled_gemm/dense_blockscaled_gemm_persistent.py              \
        --a_dtype Float4E2M1FN --b_dtype Float4E2M1FN                       \
        --sf_dtype FloatNV8E5M3FNU --sf_vec_size 16                         \
        --c_dtype Float16                                                   \
        --mma_tiler 256,128,256 --mma_inst_shape 128,128,128                \
        --cluster_shape_mn 4,2                                              \
        --swizzle_size 1 --raster_order m                                   \
        --mnkl 8192,8192,1024,1

Constraints:
* Supported input data types: mxf8, nvf4, and mixed FP8/FP4 (both A{FP8}xB{FP4} and A{FP4}xB{FP8})
  see detailed valid dtype combinations in below Sm107BlockScaledPersistentDenseGemmKernel class documentation
* FP4 operands require K-major layout (a_major="k" / b_major="k")
* Mma tiler M must be 128, 256 or 512, MMA instruction shape M can be 128 or 256
* Mma tiler N and MMA instruction shape N must be 64/128/192/256
* B-reuse feature is enabled if (MMA tiler M // MMA instruction shape M) == 2
* Cluster shape M/N must be positive and power of 2, total cluster size <= 16
* Cluster shape M must be multiple of 2 if Mma instruction shape M is 256 (.2CTA)
* The contiguous dimension of A/B/C tensors must be at least 16 bytes aligned,
  i.e, number of elements is a multiple of 16 and 32 for Float8 and Float4, respectively.
"""


class S2TCopyBundle(NamedTuple):
    """Bundle of tiled copy and partitioned tensors for smem-to-tmem copies."""

    tiled_copy: cute.TiledCopy
    sSF_compact: cute.Tensor  # Partitioned source (smem)
    tSF_compact: cute.Tensor  # Partitioned destination (tmem)


class Sm107BlockScaledPersistentDenseGemmKernel(
    Sm100BlockScaledPersistentDenseGemmKernel
):
    """Persistent dense block scaled GEMM kernel for Rubin
    This class implements batched matrix multiplication (C = A x SFA x B x SFB) with support for various data types
    and architectural features specific to Rubin GPUs with persistent tile scheduling and warp specialization.

    :param sf_vec_size: Scalefactor vector size.
    :type sf_vec_size: int
    :param mma_inst_shape: Shape of the Matrix Multiply-Accumulate (MMA) instruction (M,N,K)
    :type mma_inst_shape: Tuple[int, int, int]
    :param mma_tiler: Shape of the Matrix Multiply-Accumulate (MMA) instruction (M,N,K)
    :type mma_tiler: Tuple[int, int, int]
    :param cluster_shape_mn: Cluster dimensions (M,N) for parallel processing
    :type cluster_shape_mn: Tuple[int, int]
    :param swizzle_size: Swizzling size in the unit of cluster for improving L2 cache hit rate, defaults to 1
    :type swizzle_size: int
    :param raster_order: Rasterization order of clusters ('m' or 'n'), defaults to 'm'
    :type raster_order: Literal["m", "n"]

    :note: Supported combinations of A/B data types, SF data typs and SF vector size:
        - MXF8: A/B: Float8E5M2/Float8E4M3FN + SF: Float8E8M0FNU + sf_vec_size: 32
        - MXF8xF4: A: Float8E5M2/Float8E4M3FN, B: Float4E2M1FN + SF: Float8E8M0FNU + sf_vec_size: 32
        - MXF4xF8: A: Float4E2M1FN, B: Float8E5M2/Float8E4M3FN + SF: Float8E8M0FNU + sf_vec_size: 32
        - NVF4: A/B: Float4E2M1FN + SF: Float8E8M0FNU/Float8E4M3FN/FloatNV8E5M3FNU + sf_vec_size: 16/32

    :note: Supported accumulator data types:
        - Float32

    :note: Supported C data types:
        - Float32
        - Float16/BFloat16

    :note: Constraints:
        - Mma tiler M must be 128, 256 or 512, MMA instruction shape M can be 128 or 256
        - Mma tiler N and MMA instruction shape N must be 64/128/192/256
        - B-reuse feature is enabled if (MMA tiler M // MMA instruction shape M) == 2
        - Cluster shape M must be multiple of 2 if Mma tiler M is 256
        - Cluster shape M/N must be positive and power of 2, total cluster size <= 16
        - Also, Cluster shape M/N must be <= 4 for scale factor multicasts due to limited size of scale factors

    Example:
        >>> gemm = Sm107BlockScaledPersistentDenseGemmKernel(
        ...     sf_vec_size=16,
        ...     mma_inst_shape=(128,128,128),
        ...     mma_tiler=(256, 128, 256),
        ...     cluster_shape_mn=(2, 1),
        ...     swizzle_size=1,
        ...     raster_order="m"
        ... )
        >>> gemm(a_tensor, b_tensor, sfa_tensor, sfb_tensor, c_tensor, max_active_clusters, stream)
    """

    def __init__(
        self,
        sf_vec_size: int,
        mma_inst_shape: Tuple[int, int, int],
        mma_tiler: Tuple[int, int, int],
        cluster_shape_mn: Tuple[int, int],
        prefetch_dist: Union[int, Literal["auto"]] = 0,
        swizzle_size: int = 1,
        raster_order: Literal["m", "n"] = "m",
        scheduler_type: Type = None,
    ):
        super().__init__(sf_vec_size, (mma_tiler[0], mma_tiler[1]), cluster_shape_mn)

        self.mma_inst_shape = mma_inst_shape
        self.mma_tiler = mma_tiler
        self.use_2cta_instrs = mma_inst_shape[0] == 256
        self.cta_group = (
            tcgen05.CtaGroup.TWO if self.use_2cta_instrs else tcgen05.CtaGroup.ONE
        )
        self.arch = "sm_107"
        self.smem_capacity = cutlass.memory.get_smem_capacity_in_bytes(self.arch)
        self.num_tmem_alloc_cols = cute.arch.get_max_tmem_alloc_cols(self.arch)
        self.swizzle_size = swizzle_size
        self.raster_order = raster_order

        if scheduler_type is None:
            scheduler_type = StaticPersistentTileScheduler
        self.scheduler_type = scheduler_type
        self.use_clc_dynamic_scheduler = issubclass(
            self.scheduler_type, ClcDynamicPersistentTileScheduler
        )

        # CLC scheduling requires a dedicated scheduler warp (warp 6)
        self.sched_warp_id = 6
        self.num_clc_stage = 1 if self.use_clc_dynamic_scheduler else 0
        self.num_clc_response_bytes = 16
        if self.use_clc_dynamic_scheduler:
            self.threads_per_cta = self.threads_per_warp * (
                len(self.epilog_warp_id) + 3  # epilogue + mma + tma + sched
            )

        self.epilogue_warp_id = self.epilog_warp_id
        self.epilog_sync_bar_id = self.epilog_sync_barrier.barrier_id

        # Bkeep-Breuse pattern is controlled by mma_inst_shape and mma_tiler
        self.enable_breuse = True if mma_tiler[0] // mma_inst_shape[0] == 2 else False

        # Prefetch configuration: None=auto (num_ab_stage), 0=disable, >0=explicit distance
        self.prefetch_dist_param = prefetch_dist

    def _get_mma_permutation_mnk(self):
        if cutlass.const_expr(self.use_2cta_instrs and self.enable_breuse):
            m_layout = cute.make_layout(
                shape=(self.mma_inst_shape[0] // 2, 2, 2),
                stride=(1, self.mma_inst_shape[0], self.mma_inst_shape[0] // 2),
            )
            return (m_layout, self.mma_inst_shape[1], self.mma_inst_shape[2])

        else:
            return (1, 1, 1)

    @staticmethod
    def _compute_stages(
        tiled_mma: cute.TiledMma,
        mma_tiler_mnk: Tuple[int, int, int],
        a_dtype: Type[cutlass.Numeric],
        b_dtype: Type[cutlass.Numeric],
        epi_tile: cute.Tile,
        c_dtype: Type[cutlass.Numeric],
        c_layout: cutlass.tensor_utils.LayoutEnum,
        sf_dtype: Type[cutlass.Numeric],
        sf_vec_size: int,
        smem_capacity: int,
        occupancy: int,
        with_breuse: bool,
    ) -> Tuple[int, int, int]:
        """Computes the number of stages for A/B/C operands based on heuristics.

        :param tiled_mma: The tiled MMA object defining the core computation.
        :type tiled_mma: cute.TiledMma
        :param mma_tiler_mnk: The shape (M, N, K) of the MMA tiler.
        :type mma_tiler_mnk: tuple[int, int, int]
        :param a_dtype: Data type of operand A.
        :type a_dtype: type[cutlass.Numeric]
        :param b_dtype: Data type of operand B.
        :type b_dtype: type[cutlass.Numeric]
        :param epi_tile: The epilogue tile shape.
        :type epi_tile: cute.Tile
        :param c_dtype: Data type of operand C (output).
        :type c_dtype: type[cutlass.Numeric]
        :param c_layout: Layout enum of operand C.
        :type c_layout: cutlass.tensor_utils.LayoutEnum
        :param sf_dtype: Data type of Scale factor.
        :type sf_dtype: type[cutlass.Numeric]
        :param sf_vec_size: Scale factor vector size.
        :type sf_vec_size: int
        :param smem_capacity: Total available shared memory capacity in bytes.
        :type smem_capacity: int
        :param occupancy: Target number of CTAs per SM (occupancy).
        :type occupancy: int

        :return: A tuple containing the computed number of stages for:
                 (ACC stages, A/B operand stages, C stages)
        :rtype: tuple[int, int, int]
        """
        # ACC stages
        # Note that here we have assumed the kernel have access to all TMEM capacity
        # associated with sm_107 architecture.
        num_acc_stage = 1 if (with_breuse and mma_tiler_mnk[1] in {192, 256}) else 2

        # Default C stages
        num_c_stage = 2

        # Calculate smem layout and size for one stage of A, B, SFA, SFB and C
        a_smem_layout_stage_one = sm100_utils.make_smem_layout_a(
            tiled_mma,
            mma_tiler_mnk,
            a_dtype,
            1,  # a tmp 1 stage is provided
        )
        b_smem_layout_staged_one = sm100_utils.make_smem_layout_b(
            tiled_mma,
            mma_tiler_mnk,
            b_dtype,
            1,  # a tmp 1 stage is provided
        )
        sfa_smem_layout_staged_one = blockscaled_utils.make_smem_layout_sfa(
            tiled_mma,
            mma_tiler_mnk,
            sf_vec_size,
            1,  # a tmp 1 stage is provided
        )
        sfb_smem_layout_staged_one = blockscaled_utils.make_smem_layout_sfb(
            tiled_mma,
            mma_tiler_mnk,
            sf_vec_size,
            1,  # a tmp 1 stage is provided
        )

        c_smem_layout_staged_one = sm100_utils.make_smem_layout_epi(
            c_dtype,
            c_layout,
            epi_tile,
            1,
        )

        ab_bytes_per_stage = (
            cute.size_in_bytes(a_dtype, a_smem_layout_stage_one)
            + cute.size_in_bytes(b_dtype, b_smem_layout_staged_one)
            + cute.size_in_bytes(sf_dtype, sfa_smem_layout_staged_one)
            + cute.size_in_bytes(sf_dtype, sfb_smem_layout_staged_one)
        )
        mbar_helpers_bytes = 1024
        c_bytes_per_stage = cute.size_in_bytes(c_dtype, c_smem_layout_staged_one)
        c_bytes = c_bytes_per_stage * num_c_stage

        # Calculate A/B/SFA/SFB stages:
        # Start with total smem per CTA (capacity / occupancy)
        # Subtract reserved bytes and initial C stages bytes
        # Divide remaining by bytes needed per A/B/SFA/SFB stage
        num_ab_stage = (
            smem_capacity // occupancy - (mbar_helpers_bytes + c_bytes)
        ) // ab_bytes_per_stage

        # Refine epilogue stages:
        # Calculate remaining smem after allocating for A/B/SFA/SFB stages and reserved bytes
        # Add remaining unused smem to epilogue
        num_c_stage += (
            smem_capacity
            - occupancy * ab_bytes_per_stage * num_ab_stage
            - occupancy * (mbar_helpers_bytes + c_bytes)
        ) // (occupancy * c_bytes_per_stage)

        return num_acc_stage, num_ab_stage, num_c_stage

    def _setup_attributes(self):
        """Set up configurations that are dependent on GEMM inputs

        This method configures various attributes based on the input tensor properties
        (data types, leading dimensions) and kernel settings:
        - Configuring tiled MMA
        - Computing MMA/cluster/tile shapes
        - Computing cluster layout
        - Computing multicast CTAs for A/B/SFA/SFB
        - Computing epilogue subtile
        - Setting up A/B/SFA/SFB/C stage counts in shared memory
        - Computing A/B/SFA/SFB/C shared memory layout
        """
        # Compute mma instruction shapes
        # (CTA_Tile_Shape_M, Round_Up(MMA_Tile_Shape_N, 128), MMA_Inst_Shape_K)
        self.mma_inst_shape_sfb = (
            self.mma_inst_shape[0] // (2 if self.use_2cta_instrs else 1),
            cute.round_up(self.mma_inst_shape[1], 128),
            self.mma_inst_shape[2],
        )

        tiled_mma = sm107_utils.make_blockscaled_trivial_tiled_mma(
            self.a_dtype,
            self.b_dtype,
            self.a_major_mode,
            self.b_major_mode,
            self.sf_dtype,
            self.sf_vec_size,
            self.cta_group,
            self.mma_inst_shape,
            a_collector_op=CollectorOp.DISCARD,
            b_collector_op=CollectorOp.DISCARD,
            atom_layout_mnk=(1, 1, 1),
            permutation_mnk=self._get_mma_permutation_mnk(),
        )

        tiled_mma_sfb = sm107_utils.make_blockscaled_trivial_tiled_mma(
            self.a_dtype,
            self.b_dtype,
            self.a_major_mode,
            self.b_major_mode,
            self.sf_dtype,
            self.sf_vec_size,
            cute.nvgpu.tcgen05.CtaGroup.ONE,
            self.mma_inst_shape_sfb,
            a_collector_op=CollectorOp.DISCARD,
            b_collector_op=CollectorOp.DISCARD,
        )

        # Compute mma/cluster/tile shapes
        self.mma_tiler_sfb = (
            self.mma_inst_shape_sfb[0],
            self.mma_inst_shape_sfb[1],
            self.mma_tiler[2],
        )

        self.cta_tile_shape_mnk = (
            self.mma_tiler[0] // cute.size(tiled_mma.thr_id.shape),
            self.mma_tiler[1],
            self.mma_tiler[2],
        )
        self.cta_tile_shape_mnk_sfb = (
            self.mma_tiler_sfb[0] // cute.size(tiled_mma.thr_id.shape),
            self.mma_tiler_sfb[1],
            self.mma_tiler_sfb[2],
        )

        # Compute cluster layout
        self.cluster_layout_vmnk = cute.tiled_divide(
            cute.make_layout((*self.cluster_shape_mn, 1)),
            (tiled_mma.thr_id.shape,),
        )
        self.cluster_layout_sfb_vmnk = cute.tiled_divide(
            cute.make_layout((*self.cluster_shape_mn, 1)),
            (tiled_mma_sfb.thr_id.shape,),
        )

        # Compute number of multicast CTAs for A/B
        self.num_mcast_ctas_a = cute.size(self.cluster_layout_vmnk.shape[2])
        self.num_mcast_ctas_b = cute.size(self.cluster_layout_vmnk.shape[1])
        self.num_mcast_ctas_sfb = cute.size(self.cluster_layout_sfb_vmnk.shape[1])
        self.is_a_mcast = self.num_mcast_ctas_a > 1
        self.is_b_mcast = self.num_mcast_ctas_b > 1
        self.is_sfb_mcast = self.num_mcast_ctas_sfb > 1

        # Compute epilogue subtile
        self.epi_tile = sm107_utils.compute_epilogue_tile_shape(
            tiled_mma.op,
            self.cta_tile_shape_mnk,
            self.use_2cta_instrs,
            self.c_layout,
            self.c_dtype,
        )

        print(f"[DSL INFO] Epilogue subtile is {self.epi_tile}")
        self.epi_tile_n = cute.size(self.epi_tile[1])

        # Setup A/B/C stage count in shared memory and ACC stage count in tensor memory
        self.num_acc_stage, self.num_ab_stage, self.num_c_stage = self._compute_stages(
            tiled_mma,
            self.mma_tiler,
            self.a_dtype,
            self.b_dtype,
            self.epi_tile,
            self.c_dtype,
            self.c_layout,
            self.sf_dtype,
            self.sf_vec_size,
            self.smem_capacity,
            self.occupancy,
            self.enable_breuse,
        )

        print(
            f"[DSL INFO] Stage counts: "
            f"Load = {self.num_ab_stage}, Epilogue = {self.num_c_stage}, Acc = {self.num_acc_stage}"
        )

        # Compute A/B/SFA/SFB/C shared memory layout
        self.a_smem_layout_staged = sm100_utils.make_smem_layout_a(
            tiled_mma,
            self.mma_tiler,
            self.a_dtype,
            self.num_ab_stage,
        )
        self.b_smem_layout_staged = sm100_utils.make_smem_layout_b(
            tiled_mma,
            self.mma_tiler,
            self.b_dtype,
            self.num_ab_stage,
        )
        self.sfa_smem_layout_staged = blockscaled_utils.make_smem_layout_sfa(
            tiled_mma,
            self.mma_tiler,
            self.sf_vec_size,
            self.num_ab_stage,
        )
        self.sfb_smem_layout_staged = blockscaled_utils.make_smem_layout_sfb(
            tiled_mma,
            self.mma_tiler,
            self.sf_vec_size,
            self.num_ab_stage,
        )
        self.c_smem_layout_staged = sm100_utils.make_smem_layout_epi(
            self.c_dtype,
            self.c_layout,
            self.epi_tile,
            self.num_c_stage,
        )

        # Compute number of TMEM columns for SFA/SFB/Accumulator
        self.tCtSFA_layout = blockscaled_utils.make_tmem_layout_sfa(
            tiled_mma,
            self.mma_tiler,
            self.sf_vec_size,
            cute.select(
                self.sfa_smem_layout_staged,
                mode=list(range(cute.rank(self.sfa_smem_layout_staged) - 1)),
            ),
        )
        self.tCtSFB_layout = blockscaled_utils.make_tmem_layout_sfb(
            tiled_mma,
            self.mma_tiler,
            self.sf_vec_size,
            cute.select(
                self.sfb_smem_layout_staged,
                mode=list(range(cute.rank(self.sfb_smem_layout_staged) - 1)),
            ),
        )

        # Each column entry in TMEM is 32-bit wide, and so we recast the TMEM layout
        # from its original data type to a 32-bit wide data type. Moreover, TMEM
        # addresses are expressed as (row << 16) | col, which in CUTE are expressed
        # as an affine transformation row * (1<<16) + col, which can be seen as a CUTE
        # layout of (row, col):(1<<16, 1). As a result, by masking out the upper 16 bits
        # (keeping only the lower 16 bits), we extract the cosize corresponding
        # to only the columns.
        self.num_sfa_tmem_cols = (
            cute.cosize(cute.recast_layout(32, self.sf_dtype.width, self.tCtSFA_layout))
            & 0x0000FFFF
        )
        self.num_sfb_tmem_cols = (
            cute.cosize(cute.recast_layout(32, self.sf_dtype.width, self.tCtSFB_layout))
            & 0x0000FFFF
        )
        self.num_sf_tmem_cols = self.num_sfa_tmem_cols + self.num_sfb_tmem_cols
        self.num_accumulator_tmem_cols = (
            self.cta_tile_shape_mnk[1]
            * self.num_acc_stage
            * (2 if self.enable_breuse else 1)
        )

        # Set prefetch distance for both initial and rolling prefetch (unified control)
        # "auto" = use num_ab_stage, 0 = disable prefetch (default), >0 = explicit distance
        if self.prefetch_dist_param == "auto":
            self.prefetch_dist = self.num_ab_stage
        else:
            self.prefetch_dist = self.prefetch_dist_param

        print(f"[DSL INFO] Prefetch distance: {self.prefetch_dist}")

        # Check if prefetch is enabled (prefetch_dist > 0)
        self.prefetch_enabled = self.prefetch_dist > 0

    def _is_interleaved_utccp(self) -> bool:
        # Enable interleaving tcgen05.cp for Bkeep-Breuse case when both operands are FP4
        return (
            self.a_dtype.width == 4 and self.b_dtype.width == 4 and self.enable_breuse
        )

    def _compute_grid(
        self,
        c: cute.Tensor,
        cta_tile_shape_mnk: Tuple[int, int, int],
        cluster_shape_mn: Tuple[int, int],
        max_active_clusters,
        swizzle_size: int = 1,
        raster_along_m: bool = True,
    ):
        """Compute grid and tile scheduler params, with CLC dynamic scheduling support."""
        c_shape = cute.slice_(cta_tile_shape_mnk, (None, None, 0))
        gc = cute.zipped_divide(c, tiler=c_shape)
        num_ctas_mnl = gc[(0, (None, None, None))].shape
        cluster_shape_mnl = (*cluster_shape_mn, 1)

        if self.use_clc_dynamic_scheduler:
            tile_sched_params = ClcDynamicPersistentTileSchedulerParams(
                num_ctas_mnl, cluster_shape_mnl, swizzle_size, raster_along_m
            )
            grid = ClcDynamicPersistentTileScheduler.get_grid_shape(tile_sched_params)
        else:
            tile_sched_params = PersistentTileSchedulerParams(
                num_ctas_mnl, cluster_shape_mnl, swizzle_size, raster_along_m
            )
            grid = StaticPersistentTileScheduler.get_grid_shape(
                tile_sched_params, max_active_clusters
            )
        return tile_sched_params, grid

    # A jit frame, so the preprocessor stages the `if` on the runtime slot count.
    @cute.jit
    def _zero_sf_padding(self, sf_ptr, stage_bytes, stage, valid_slots, lane_idx):
        """Zero the scale slots past K in one stage of one scale buffer.

        A stage is a row of 512-byte atoms, one per 128 rows (M for SFA, N
        for SFB) by 4 K slots; when a K tile spans several atoms along K
        (fp4), the K atoms of one 128-row block are stored back to back.
        Inside an atom, row r keeps its 4 slots in one 4-byte group::

            byte(r, slot) = 16 * (r % 32) + 4 * (r // 32) + slot

                        bytes +0..3  | +4..7   | +8..11  | +12..15
            lane  0 @   0: row   0   | row  32 | row  64 | row  96
            lane  1 @  16: row   1   | row  33 | row  65 | row  97
            ...
            lane 31 @ 496: row  31   | row  63 | row  95 | row 127

        so lane t of the MMA warp (``cute.arch.lane_idx()``) owns the 16
        bytes at 16t: slots 0..3 of rows t, t+32, t+64 and t+96.  Slot j of
        the tile's K atom kb is padding when ``4 * kb + j >= valid_slots``;
        the lane stores a zero byte over it in each of its four rows.  Byte
        stores through a pointer, so the same code zeroes the peer CTA's
        stage via a DSMEM pointer (tensor stores reject that address space).
        """
        k_atoms = self.mma_tiler[2] // (4 * self.sf_vec_size)
        base = sf_ptr + (stage * stage_bytes + lane_idx * 16)
        for atom in cutlass.range_constexpr(stage_bytes // 512):
            kb = atom % k_atoms
            for j in cutlass.range_constexpr(4):
                if valid_slots <= 4 * kb + j:
                    for row_group in cutlass.range_constexpr(4):
                        (base + (atom * 512 + row_group * 4 + j)).store(
                            cutlass.Uint8(0)
                        )

    def _zero_sf_padding_stage(
        self, stage, sSFA, sSFB, valid_slots, cta_rank_in_cluster
    ):
        """Zero the scale slots past K in one stage of SFA and SFB right
        before the stage is copied SMEM->TMEM.  Under 2-CTA the leader (the
        CTA running this loop; its barrier covers both CTAs' TMA loads) also
        zeroes the peer's stage through distributed SMEM; the peer is the
        next cluster rank since V is the stride-1 cluster mode.  The proxy
        fence orders the stores before the tcgen05.cp that reads them."""
        lane_idx = cute.arch.lane_idx()
        for sSF in (sSFA, sSFB):
            stage_bytes = cute.cosize(sSF.layout) // self.num_ab_stage
            sf_ptr = cute.recast_ptr(sSF.iterator, dtype=cutlass.Uint8)
            self._zero_sf_padding(sf_ptr, stage_bytes, stage, valid_slots, lane_idx)
            if cutlass.const_expr(self.use_2cta_instrs):
                peer_ptr = cute.arch.map_dsmem_ptr(sf_ptr, cta_rank_in_cluster + 1)
                self._zero_sf_padding(
                    peer_ptr, stage_bytes, stage, valid_slots, lane_idx
                )
        if cutlass.const_expr(self.use_2cta_instrs):
            cute.arch.fence_proxy("async.shared", space="cluster")
        else:
            cute.arch.fence_proxy("async.shared", space="cta")

    def _mainloop_s2t_copy_and_partition(
        self,
        sSF: cute.Tensor,
        tSF: cute.Tensor,
    ) -> S2TCopyBundle:
        """
        Make tiledCopy for smem to tmem load for scale factor tensor, then use it to partition smem memory (source) and tensor memory (destination).

        :param sSF: The scale factor tensor in smem
        :type sSF: cute.Tensor
        :param tSF: The scale factor tensor in tmem
        :type tSF: cute.Tensor

        :return: A named tuple containing (tiled_copy_s2t, tCsSF_compact_s2t, tCtSF_compact_s2t) where:
            - tiled_copy_s2t: The tiled copy operation for smem to tmem load for scale factor tensor(s2t)
            - tCsSF_compact_s2t: The partitioned scale factor tensor in smem
            - tSF_compact_s2t: The partitioned scale factor tensor in tmem
        :rtype: S2TCopyBundle
        """

        # (MMA, MMA_MN, MMA_K, STAGE)
        tCsSF_compact = cute.filter_zeros(sSF)
        # (MMA, MMA_MN, MMA_K)
        tCtSF_compact = cute.filter_zeros(tSF)

        # Make S2T CopyAtom and tiledCopy
        copy_atom_s2t = cute.make_copy_atom(
            tcgen05.Cp4x32x128bOp(self.cta_group),
            self.sf_dtype,
        )
        tiled_copy_s2t = tcgen05.make_s2t_copy(copy_atom_s2t, tCtSF_compact)
        thr_copy_s2t = tiled_copy_s2t.get_slice(0)

        # A 4x32dp128bit copy replicates one SMEM core matrix across four TMEM ones,
        # and the tiled copy takes its tiler from TMEM, so the source has to spell the
        # replication out before it can be partitioned with that tiler. Without it, a
        # vector size 16 scale factor, whose MMA mode holds two core matrices, gets a
        # partitioned layout that reaches outside the MMA mode.
        tCsSF_compact_bcast = tcgen05.append_s2t_broadcast_mode(
            copy_atom_s2t.op, tCsSF_compact
        )

        # ((ATOM_V, REST_V), Rest_Tiler, MMA_MN, MMA_K, STAGE)
        tCsSF_compact_s2t_ = thr_copy_s2t.partition_S(tCsSF_compact_bcast)

        # ((ATOM_V, REST_V), Rest_Tiler, MMA_MN, MMA_K, STAGE)
        tCsSF_compact_s2t = tcgen05.get_s2t_smem_desc_tensor(
            tiled_copy_s2t, tCsSF_compact_s2t_
        )

        # ((ATOM_V, REST_V), Rest_Tiler, MMA_MN, MMA_K)
        tCtSF_compact_s2t = thr_copy_s2t.partition_D(tCtSF_compact)

        return S2TCopyBundle(tiled_copy_s2t, tCsSF_compact_s2t, tCtSF_compact_s2t)

    def _mainloop_s2t_copies(
        self,
        stage_idx: int,
        sfa_s2t_bundle: S2TCopyBundle,
        sfb_s2t_bundle: S2TCopyBundle,
    ):
        # ((ATOM_V, REST_V), Rest_Tiler, MMA_MN, MMA_K, STAGE)
        s2t_stage_coord = (
            None,
            None,
            None,
            None,
            stage_idx,
        )

        cute.copy(
            sfa_s2t_bundle.tiled_copy,
            sfa_s2t_bundle.sSF_compact[s2t_stage_coord],
            sfa_s2t_bundle.tSF_compact,
        )
        cute.copy(
            sfb_s2t_bundle.tiled_copy,
            sfb_s2t_bundle.sSF_compact[s2t_stage_coord],
            sfb_s2t_bundle.tSF_compact,
        )

    def _mainloop_s2t_interleaved_copies(
        self,
        k_block: int,
        stage_idx: int,
        sfa_s2t_bundle: S2TCopyBundle,
        sfb_s2t_bundle: S2TCopyBundle,
    ):
        # Two MMA atom along M-dimension -- fine grained control over
        # SFA and SFB
        #                       ┌─────┐
        #                       │ B0  │
        #                       ├─────┤
        #                       │ B1  │
        #                       └─────┘
        #     ┌─────┬─────┐     ┌─────┐
        #     │ A0  │ A2  │     │MMA0 │
        #     ├─────┼─────┤     ├─────┤
        #     │ A1  │ A3  │     │MMA1 │
        #     └─────┴─────┘     └─────┘
        # k_block 0 UTCCP SFA: A0 -> SFB: B0 -> SFA: A1 -> MMA0 & MMA1
        # k_block 1 UTCCP SFA: A2 -> SFB: B1 -> SFA: A3 -> MMA0 & MMA1

        # ((ATOM_V, REST_V), Rest_Tiler, MMA_MN, MMA_K, STAGE)
        s_sfa_crd_keep = (None, 0, None, k_block, stage_idx)
        s_sfa_crd_reuse = (None, 1, None, k_block, stage_idx)
        s_sfb_crd = (None, None, None, k_block, stage_idx)

        # ((ATOM_V, REST_V), Rest_Tiler, MMA_MN, MMA_K)
        t_sfa_crd_keep = (None, 0, None, k_block)
        t_sfa_crd_reuse = (None, 1, None, k_block)
        t_sfb_crd = (None, None, None, k_block)

        # SFA (A0/A2)
        cute.copy(
            sfa_s2t_bundle.tiled_copy,
            sfa_s2t_bundle.sSF_compact[s_sfa_crd_keep],
            sfa_s2t_bundle.tSF_compact[t_sfa_crd_keep],
        )

        # SFB (B0/B1)
        cute.copy(
            sfb_s2t_bundle.tiled_copy,
            sfb_s2t_bundle.sSF_compact[s_sfb_crd],
            sfb_s2t_bundle.tSF_compact[t_sfb_crd],
        )

        # SFA (A1/A3)
        cute.copy(
            sfa_s2t_bundle.tiled_copy,
            sfa_s2t_bundle.sSF_compact[s_sfa_crd_reuse],
            sfa_s2t_bundle.tSF_compact[t_sfa_crd_reuse],
        )

    @cute.jit
    def __call__(
        self,
        a_ptr: cute.Pointer,
        b_ptr: cute.Pointer,
        sfa_ptr: cute.Pointer,
        sfb_ptr: cute.Pointer,
        c_ptr: cute.Pointer,
        layouts: cutlass.Constexpr[
            Tuple[OperandMajorMode, OperandMajorMode, cutlass.tensor_utils.LayoutEnum]
        ],
        problem_mnkl: Tuple[int, int, int, int],
        max_active_clusters: cutlass.Constexpr,
        stream: cuda.CUstream,
        epilogue_op: cutlass.Constexpr = lambda x: x,
        sfd_ptr: Optional[cute.Pointer] = None,
        norm_const_tensor: Optional[cute.Tensor] = None,
        sfd_vec_size: cutlass.Constexpr[Optional[int]] = None,
    ):
        """Execute the GEMM operation in steps:
        - Setup static attributes before smem/grid/tma computation
        - Setup TMA load/store atoms and tensors
        - Compute grid size with regard to hardware constraints
        - Define shared storage for kernel
        - Launch the kernel synchronously

        :param a_tensor: Input tensor A
        :type a_tensor: cute.Tensor
        :param b_tensor: Input tensor B
        :type b_tensor: cute.Tensor
        :param sfa_tensor: Scale factor tensor A
        :type sfa_tensor: cute.Tensor
        :param sfb_tensor: Scale factor tensor B
        :type sfb_tensor: cute.Tensor
        :param c_tensor: Output tensor C
        :type c_tensor: cute.Tensor
        :param max_active_clusters: Maximum number of active clusters
        :type max_active_clusters: cutlass.Constexpr
        :param stream: CUDA stream for asynchronous execution
        :type stream: cuda.CUstream
        :param epilogue_op: Optional elementwise lambda function to apply to the output tensor
        :type epilogue_op: cutlass.Constexpr
        :param sfd_ptr: Optional pointer to the block-scaled D (SFD) output
            tensor. When provided, the epilogue generates per-vector scale
            factors for the output and quantizes C accordingly.
        :type sfd_ptr: Optional[cute.Pointer]
        :param norm_const_tensor: Optional 1-element f32 tensor with the
            matrix-wide norm constant St used for SFD generation (default 1.0)
        :type norm_const_tensor: Optional[cute.Tensor]
        :param sfd_vec_size: Scale factor vector size for SFD along N
            (16 or 32); defaults to ``sf_vec_size`` when None
        :type sfd_vec_size: cutlass.Constexpr[Optional[int]]
        :raises TypeError: If input data types are incompatible with the MMA instruction.
        """

        # Setup static attributes before smem/grid/tma computation
        self.a_dtype: Type[cutlass.Numeric] = a_ptr.value_type
        self.b_dtype: Type[cutlass.Numeric] = b_ptr.value_type
        self.sf_dtype: Type[cutlass.Numeric] = sfa_ptr.value_type
        self.c_dtype: Type[cutlass.Numeric] = c_ptr.value_type

        m, n, k, l = problem_mnkl
        self.a_major_mode, self.b_major_mode, self.c_layout = layouts

        # Setup attributes that dependent on gemm inputs
        self._setup_attributes()

        cute.assume(m, 32)
        cute.assume(n, 32)
        cute.assume(k, 32)

        a_layout = cute.make_ordered_layout((m, k, l), order=(0, 1, 2))
        if cutlass.const_expr(self.a_major_mode == OperandMajorMode.K):
            a_layout = cute.make_ordered_layout((m, k, l), order=(1, 0, 2))
        b_layout = cute.make_ordered_layout((n, k, l), order=(0, 1, 2))
        if cutlass.const_expr(self.b_major_mode == OperandMajorMode.K):
            b_layout = cute.make_ordered_layout((n, k, l), order=(1, 0, 2))
        c_layout = cute.make_ordered_layout((m, n, l), order=(0, 1, 2))
        if cutlass.const_expr(
            self.c_layout == cutlass.tensor_utils.LayoutEnum.ROW_MAJOR
        ):
            c_layout = cute.make_ordered_layout((m, n, l), order=(1, 0, 2))
        a_tensor = cute.make_tensor(a_ptr, a_layout)
        b_tensor = cute.make_tensor(b_ptr, b_layout)
        c_tensor = cute.make_tensor(c_ptr, c_layout)

        # Setup sfa/sfb tensor by filling A/B tensor to scale factor atom layout
        # ((Atom_M, Rest_M),(Atom_K, Rest_K),RestL)
        sfa_layout = blockscaled_utils.tile_atom_to_shape_SF(
            a_tensor.shape, self.sf_vec_size
        )
        sfa_tensor = cute.make_tensor(sfa_ptr, sfa_layout)

        # ((Atom_N, Rest_N),(Atom_K, Rest_K),RestL)
        sfb_layout = blockscaled_utils.tile_atom_to_shape_SF(
            b_tensor.shape, self.sf_vec_size
        )
        sfb_tensor = cute.make_tensor(sfb_ptr, sfb_layout)

        # Setup optional block-scaled D (SFD) output tensor in SF atom layout
        self.generate_sfd = sfd_ptr is not None
        sfd_tensor = None
        if cutlass.const_expr(self.generate_sfd):
            self.sfd_dtype: Type[cutlass.Numeric] = sfd_ptr.value_type
            self.sfd_vec_size = (
                self.sf_vec_size if sfd_vec_size is None else sfd_vec_size
            )
            # Single source of truth for SFD pre-conditions; raises ValueError
            # so direct cute.compile users get a clear error before tracing
            # descends into the kernel. Executed at trace time (plain Python
            # helper on constexpr values).
            utils.gemm.sm100.validate_sfd_output(
                self.sfd_dtype,
                self.sfd_vec_size,
                self.c_dtype,
                c_is_row_major=self.c_layout
                == cutlass.tensor_utils.LayoutEnum.ROW_MAJOR,
                is_2cta_mma=self.cta_group != tcgen05.CtaGroup.ONE,
                is_b_reuse=self.enable_breuse,
            )
            # Note: N % sfd_vec_size divisibility cannot be validated here —
            # problem_mnkl is dynamic at compile time. It is enforced by
            # can_implement() on the run()/test path.
            # ((Atom_M, Rest_M),(Atom_N, Rest_N),RestL)
            sfd_layout = blockscaled_utils.tile_atom_to_shape_SF(
                c_tensor.shape, self.sfd_vec_size
            )
            sfd_tensor = cute.make_tensor(sfd_ptr, sfd_layout)

        atom_layout_mnk = (1, 1, 1)
        permutation_mnk = self._get_mma_permutation_mnk()

        tiled_mma = sm107_utils.make_blockscaled_trivial_tiled_mma(
            self.a_dtype,
            self.b_dtype,
            self.a_major_mode,
            self.b_major_mode,
            self.sf_dtype,
            self.sf_vec_size,
            self.cta_group,
            self.mma_inst_shape,
            a_collector_op=CollectorOp.DISCARD,
            b_collector_op=CollectorOp.DISCARD,
            atom_layout_mnk=atom_layout_mnk,
            permutation_mnk=permutation_mnk,
        )

        tiled_mma.set(tcgen05.Field.NEGATE_A, False)
        tiled_mma.set(tcgen05.Field.NEGATE_B, False)

        tiled_mma_sfb = sm107_utils.make_blockscaled_trivial_tiled_mma(
            self.a_dtype,
            self.b_dtype,
            self.a_major_mode,
            self.b_major_mode,
            self.sf_dtype,
            self.sf_vec_size,
            cute.nvgpu.tcgen05.CtaGroup.ONE,
            self.mma_inst_shape_sfb,
            a_collector_op=CollectorOp.DISCARD,
            b_collector_op=CollectorOp.DISCARD,
        )

        tiled_mma_sfb.set(tcgen05.Field.NEGATE_A, False)
        tiled_mma_sfb.set(tcgen05.Field.NEGATE_B, False)

        atom_thr_size = cute.size(tiled_mma.thr_id.shape)

        # Setup TMA load for A
        a_op = sm100_utils.cluster_shape_to_tma_atom_A(
            self.cluster_shape_mn, tiled_mma.thr_id
        )
        a_smem_layout = cute.select(
            self.a_smem_layout_staged,
            mode=list(range(cute.rank(self.a_smem_layout_staged) - 1)),
        )
        tma_atom_a, tma_tensor_a = cute.nvgpu.make_tiled_tma_atom_A(
            a_op,
            a_tensor,
            a_smem_layout,
            self.mma_tiler,
            tiled_mma,
            self.cluster_layout_vmnk.shape,
        )

        # Setup TMA load for B
        b_op = sm100_utils.cluster_shape_to_tma_atom_B(
            self.cluster_shape_mn, tiled_mma.thr_id
        )
        b_smem_layout = cute.select(
            self.b_smem_layout_staged,
            mode=list(range(cute.rank(self.b_smem_layout_staged) - 1)),
        )
        tma_atom_b, tma_tensor_b = cute.nvgpu.make_tiled_tma_atom_B(
            b_op,
            b_tensor,
            b_smem_layout,
            self.mma_tiler,
            tiled_mma,
            self.cluster_layout_vmnk.shape,
        )

        # Setup TMA load for SFA
        sfa_op = sm100_utils.cluster_shape_to_tma_atom_A(
            self.cluster_shape_mn, tiled_mma.thr_id
        )
        sfa_smem_layout = cute.slice_(
            self.sfa_smem_layout_staged, (None, None, None, 0)
        )
        tma_atom_sfa, tma_tensor_sfa = cute.nvgpu.make_tiled_tma_atom_A(
            sfa_op,
            sfa_tensor,
            sfa_smem_layout,
            self.mma_tiler,
            tiled_mma,
            self.cluster_layout_vmnk.shape,
            internal_type=cutlass.Int16,
        )

        # Setup TMA load for SFB
        sfb_op = sm100_utils.cluster_shape_to_tma_atom_SFB(
            self.cluster_shape_mn, tiled_mma.thr_id
        )
        sfb_smem_layout = cute.slice_(
            self.sfb_smem_layout_staged, (None, None, None, 0)
        )
        tma_atom_sfb, tma_tensor_sfb = cute.nvgpu.make_tiled_tma_atom_B(
            sfb_op,
            sfb_tensor,
            sfb_smem_layout,
            self.mma_tiler_sfb,
            tiled_mma_sfb,
            self.cluster_layout_sfb_vmnk.shape,
            internal_type=cutlass.Int16,
        )

        if cutlass.const_expr(self.cta_tile_shape_mnk[1] == 192):
            x = tma_tensor_sfb.stride[0][1]
            y = cute.ceil_div(tma_tensor_sfb.shape[0][1], 4)

            new_shape = (
                (tma_tensor_sfb.shape[0][0], ((2, 2), y)),
                tma_tensor_sfb.shape[1],
                tma_tensor_sfb.shape[2],
            )
            # Use right multiplication for ScaledBasis (3 * x instead of x * 3)
            x_times_3 = 3 * x
            new_stride = (
                (tma_tensor_sfb.stride[0][0], ((x, x), x_times_3)),
                tma_tensor_sfb.stride[1],
                tma_tensor_sfb.stride[2],
            )
            tma_tensor_sfb_new_layout = cute.make_layout(new_shape, stride=new_stride)
            tma_tensor_sfb = cute.make_tensor(
                tma_tensor_sfb.iterator, tma_tensor_sfb_new_layout
            )

        a_copy_size = cute.size_in_bytes(self.a_dtype, a_smem_layout)
        b_copy_size = cute.size_in_bytes(self.b_dtype, b_smem_layout)
        sfa_copy_size = cute.size_in_bytes(self.sf_dtype, sfa_smem_layout)
        sfb_copy_size = cute.size_in_bytes(self.sf_dtype, sfb_smem_layout)
        self.num_tma_load_bytes = (
            a_copy_size + b_copy_size + sfa_copy_size + sfb_copy_size
        ) * atom_thr_size

        # Setup TMA store for C
        epi_smem_layout = cute.select(
            self.c_smem_layout_staged,
            mode=list(range(cute.rank(self.c_smem_layout_staged) - 1)),
        )

        c_store_op = cpasync.CopyBulkTensorTileS2GOp()
        tma_atom_c, tma_tensor_c = cpasync.make_tiled_tma_atom(
            c_store_op,
            c_tensor,
            epi_smem_layout,
            self.epi_tile,
        )

        effective_swizzle = self.swizzle_size
        effective_raster_along_m = self.raster_order == "m"

        # Compute grid size
        self.tile_sched_params, grid = self._compute_grid(
            c_tensor,
            self.cta_tile_shape_mnk,
            self.cluster_shape_mn,
            max_active_clusters,
            effective_swizzle,
            effective_raster_along_m,
        )

        self.buffer_align_bytes = 1024

        # Define shared storage for kernel
        @cute.struct
        class SharedStorage:
            ab_full_mbar_ptr: cute.struct.MemRange[cutlass.Int64, self.num_ab_stage]
            ab_empty_mbar_ptr: cute.struct.MemRange[cutlass.Int64, self.num_ab_stage]
            acc_full_mbar_ptr: cute.struct.MemRange[cutlass.Int64, self.num_acc_stage]
            acc_empty_mbar_ptr: cute.struct.MemRange[cutlass.Int64, self.num_acc_stage]
            tmem_dealloc_mbar: cutlass.Int64
            tmem_holding_buf: cutlass.Int32
            # CLC dynamic scheduler barriers and response buffer.
            # CLC hardware writes a 128-bit (16-byte) opaque response.
            clc_mbar_ptr: cute.struct.MemRange[cutlass.Int64, self.num_clc_stage * 2]
            clc_response: cute.struct.MemRange[
                cutlass.Int32, self.num_clc_response_bytes // 4
            ]
            # (EPI_TILE_M, EPI_TILE_N, STAGE)
            sC: cute.struct.Align[
                cute.struct.MemRange[
                    self.c_dtype,
                    cute.cosize(self.c_smem_layout_staged.outer),
                ],
                self.buffer_align_bytes,
            ]
            # (MMA, MMA_M, MMA_K, STAGE)
            sA: cute.struct.Align[
                cute.struct.MemRange[
                    self.a_dtype, cute.cosize(self.a_smem_layout_staged.outer)
                ],
                self.buffer_align_bytes,
            ]
            # (MMA, MMA_N, MMA_K, STAGE)
            sB: cute.struct.Align[
                cute.struct.MemRange[
                    self.b_dtype, cute.cosize(self.b_smem_layout_staged.outer)
                ],
                self.buffer_align_bytes,
            ]
            # (MMA, MMA_M, MMA_K, STAGE)
            sSFA: cute.struct.Align[
                cute.struct.MemRange[
                    self.sf_dtype, cute.cosize(self.sfa_smem_layout_staged)
                ],
                self.buffer_align_bytes,
            ]
            # (MMA, MMA_N, MMA_K, STAGE)
            sSFB: cute.struct.Align[
                cute.struct.MemRange[
                    self.sf_dtype, cute.cosize(self.sfb_smem_layout_staged)
                ],
                self.buffer_align_bytes,
            ]

        self.shared_storage = SharedStorage

        # Launch the kernel synchronously
        self.kernel(
            tiled_mma,
            tiled_mma_sfb,
            tma_atom_a,
            tma_tensor_a,
            tma_atom_b,
            tma_tensor_b,
            tma_atom_sfa,
            tma_tensor_sfa,
            tma_atom_sfb,
            tma_tensor_sfb,
            tma_atom_c,
            tma_tensor_c,
            sfd_tensor,
            norm_const_tensor,
            self.cluster_layout_vmnk,
            self.cluster_layout_sfb_vmnk,
            self.a_smem_layout_staged,
            self.b_smem_layout_staged,
            self.sfa_smem_layout_staged,
            self.sfb_smem_layout_staged,
            self.tCtSFA_layout,
            self.tCtSFB_layout,
            self.c_smem_layout_staged,
            self.epi_tile,
            self.tile_sched_params,
            epilogue_op,
        ).launch(
            grid=grid,
            block=[self.threads_per_cta, 1, 1],
            cluster=(*self.cluster_shape_mn, 1),
            stream=stream,
            min_blocks_per_mp=1,
        )
        return

    # GPU device kernel
    @cute.jit
    def kernel_impl(
        self,
        tiled_mma: cute.TiledMma,
        tiled_mma_sfb: cute.TiledMma,
        tma_atom_a: cute.CopyAtom,
        mA_mkl: cute.Tensor,
        tma_atom_b: cute.CopyAtom,
        mB_nkl: cute.Tensor,
        tma_atom_sfa: cute.CopyAtom,
        mSFA_mkl: cute.Tensor,
        tma_atom_sfb: cute.CopyAtom,
        mSFB_nkl: cute.Tensor,
        tma_atom_c: cute.CopyAtom,
        mC_mnl: cute.Tensor,
        cluster_layout_vmnk: cute.Layout,
        cluster_layout_sfb_vmnk: cute.Layout,
        a_smem_layout_staged: cute.ComposedLayout,
        b_smem_layout_staged: cute.ComposedLayout,
        sfa_smem_layout_staged: cute.Layout,
        sfb_smem_layout_staged: cute.Layout,
        tCtSFA_layout: cute.Layout,
        tCtSFB_layout: cute.Layout,
        c_smem_layout_staged: Union[cute.Layout, cute.ComposedLayout],
        epi_tile: cute.Tile,
        tile_sched_params,
        epilogue_op: cutlass.Constexpr,
        cluster_shape_mn: Tuple[int, int],
        is_a_mcast: bool,
        is_b_mcast: bool,
        mSFD_mnl: Optional[cute.Tensor] = None,
        norm_const_tensor: Optional[cute.Tensor] = None,
    ):
        """
        GPU device kernel implementation performing the Persistent batched GEMM computation.
        Supports both static persistent and CLC dynamic persistent tile scheduling.
        When CLC dynamic is enabled, a dedicated scheduler warp drives CLC queries
        and all other warps consume tile assignments via the CLC pipeline.
        """
        warp_idx = cute.arch.warp_idx()
        warp_idx = cute.arch.make_warp_uniform(warp_idx)

        #
        # Prefetch tma desc
        #
        if warp_idx == self.tma_warp_id:
            cpasync.prefetch_descriptor(tma_atom_a)
            cpasync.prefetch_descriptor(tma_atom_b)
            cpasync.prefetch_descriptor(tma_atom_sfa)
            cpasync.prefetch_descriptor(tma_atom_sfb)
            cpasync.prefetch_descriptor(tma_atom_c)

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
        block_in_cluster_coord_vmnk = cluster_layout_vmnk.get_flat_coord(
            cta_rank_in_cluster
        )
        block_in_cluster_coord_sfb_vmnk = cluster_layout_sfb_vmnk.get_flat_coord(
            cta_rank_in_cluster
        )
        # Coord inside cta
        tidx, _, _ = cute.arch.thread_idx()

        #
        # Alloc and init: a+b full/empty, accumulator full/empty, tensor memory dealloc barrier
        #
        smem = cutlass.memory.SmemAllocator()
        storage = smem.allocate(self.shared_storage)

        # Initialize mainloop ab_pipeline (barrier) and states
        ab_pipeline_producer_group = pipeline.CooperativeGroup(pipeline.Agent.Thread)
        ab_pipeline_consumer_group = pipeline.CooperativeGroup(pipeline.Agent.Warp)
        ab_pipeline = pipeline.PipelineTmaUmma.create(
            barrier_storage=storage.ab_full_mbar_ptr.data_ptr(),
            num_stages=self.num_ab_stage,
            producer_group=ab_pipeline_producer_group,
            consumer_group=ab_pipeline_consumer_group,
            tx_count=self.num_tma_load_bytes,
            cta_layout_vmnk=cluster_layout_vmnk,
            enable_multicast_signaling=True,
            defer_sync=True,
        )

        # Initialize acc_pipeline (barrier) and states
        acc_pipeline_producer_group = pipeline.CooperativeGroup(pipeline.Agent.Thread)
        num_acc_consumer_threads = len(self.epilog_warp_id) * (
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

        # Initialize CLC pipeline for dynamic tile scheduling
        clc_pipeline = None
        clc_response_ptr = None
        clc_consumer_state = None
        if cutlass.const_expr(self.use_clc_dynamic_scheduler):
            clc_pipeline_producer_group = pipeline.CooperativeGroup(
                pipeline.Agent.Thread
            )
            # Use the per-branch cluster shape (differs from self.cluster_shape_mn
            # in the mixed-cluster kernel's fallback branch).
            cluster_size = cute.size(cluster_shape_mn)
            num_clc_consumer_threads = 32 * len(
                (
                    self.sched_warp_id,
                    *(
                        cluster_size
                        * (
                            self.tma_warp_id,
                            self.mma_warp_id,
                            *self.epilog_warp_id,
                        )
                    ),
                )
            )
            clc_pipeline_consumer_group = pipeline.CooperativeGroup(
                pipeline.Agent.Thread, num_clc_consumer_threads
            )
            clc_pipeline = pipeline.PipelineClcFetchAsync.create(
                barrier_storage=storage.clc_mbar_ptr.data_ptr(),
                num_stages=self.num_clc_stage,
                producer_group=clc_pipeline_producer_group,
                consumer_group=clc_pipeline_consumer_group,
                tx_count=self.num_clc_response_bytes,
                cta_layout_vmnk=cluster_layout_vmnk,
                defer_sync=True,
            )
            clc_response_ptr = storage.clc_response.data_ptr()
            clc_consumer_state = pipeline.make_pipeline_state(
                pipeline.PipelineUserType.Consumer, self.num_clc_stage
            )

        # Tensor memory dealloc barrier init
        tmem = cutlass.memory.TmemAllocator(
            storage.tmem_holding_buf.ptr,
            barrier_for_retrieve=self.tmem_alloc_barrier,
            allocator_warp_id=self.epilog_warp_id[0],
            is_two_cta=use_2cta_instrs,
            two_cta_tmem_dealloc_mbar_ptr=storage.tmem_dealloc_mbar.ptr,
            arch=self.arch,
        )

        # Cluster arrive after barrier init
        pipeline_init_arrive(cluster_shape_mn=cluster_shape_mn, is_relaxed=True)

        #
        # Setup smem tensor A/B/SFA/SFB/C
        #
        # (EPI_TILE_M, EPI_TILE_N, STAGE)
        sC = storage.sC.get_tensor(
            c_smem_layout_staged.outer, swizzle=c_smem_layout_staged.inner
        )
        # (MMA, MMA_M, MMA_K, STAGE)
        sA = storage.sA.get_tensor(
            a_smem_layout_staged.outer, swizzle=a_smem_layout_staged.inner
        )
        # (MMA, MMA_N, MMA_K, STAGE)
        sB = storage.sB.get_tensor(
            b_smem_layout_staged.outer, swizzle=b_smem_layout_staged.inner
        )
        # (MMA, MMA_M, MMA_K, STAGE)
        sSFA = storage.sSFA.get_tensor(sfa_smem_layout_staged)
        # (MMA, MMA_N, MMA_K, STAGE)
        sSFB = storage.sSFB.get_tensor(sfb_smem_layout_staged)

        #
        # Compute multicast mask for A/B/SFA/SFB buffer full
        #
        a_full_mcast_mask = None
        b_full_mcast_mask = None
        sfa_full_mcast_mask = None
        sfb_full_mcast_mask = None
        if cutlass.const_expr(is_a_mcast or is_b_mcast or use_2cta_instrs):
            a_full_mcast_mask = cpasync.create_tma_multicast_mask(
                cluster_layout_vmnk, block_in_cluster_coord_vmnk, mcast_mode=2
            )
            b_full_mcast_mask = cpasync.create_tma_multicast_mask(
                cluster_layout_vmnk, block_in_cluster_coord_vmnk, mcast_mode=1
            )
            sfa_full_mcast_mask = cpasync.create_tma_multicast_mask(
                cluster_layout_vmnk, block_in_cluster_coord_vmnk, mcast_mode=2
            )
            sfb_full_mcast_mask = cpasync.create_tma_multicast_mask(
                cluster_layout_sfb_vmnk, block_in_cluster_coord_sfb_vmnk, mcast_mode=1
            )

        #
        # Local_tile partition global tensors
        #
        # (bM, bK, RestM, RestK, RestL)
        gA_mkl = cute.local_tile(
            mA_mkl, cute.slice_(self.mma_tiler, (None, 0, None)), (None, None, None)
        )
        # (bN, bK, RestN, RestK, RestL)
        gB_nkl = cute.local_tile(
            mB_nkl, cute.slice_(self.mma_tiler, (0, None, None)), (None, None, None)
        )
        # (bM, bK, RestM, RestK, RestL)
        gSFA_mkl = cute.local_tile(
            mSFA_mkl, cute.slice_(self.mma_tiler, (None, 0, None)), (None, None, None)
        )
        # (bN, bK, RestN, RestK, RestL)
        gSFB_nkl = cute.local_tile(
            mSFB_nkl,
            cute.slice_(self.mma_tiler_sfb, (0, None, None)),
            (None, None, None),
        )
        # (bM, bN, RestM, RestN, RestL)
        gC_mnl = cute.local_tile(
            mC_mnl, cute.slice_(self.mma_tiler, (None, None, 0)), (None, None, None)
        )
        k_tile_cnt = cute.size(gA_mkl, mode=[3])
        #
        # Partition global tensor for TiledMMA_A/B/C
        #
        thr_mma = tiled_mma.get_slice(mma_tile_coord_v)
        thr_mma_sfb = tiled_mma_sfb.get_slice(mma_tile_coord_v)
        # (MMA, MMA_M, MMA_K, RestM, RestK, RestL)
        tCgA = thr_mma.partition_A(gA_mkl)
        # (MMA, MMA_N, MMA_K, RestN, RestK, RestL)
        tCgB = thr_mma.partition_B(gB_nkl)
        # (MMA, MMA_M, MMA_K, RestM, RestK, RestL)
        tCgSFA = thr_mma.partition_A(gSFA_mkl)
        # (MMA, MMA_N, MMA_K, RestN, RestK, RestL)
        tCgSFB = thr_mma_sfb.partition_B(gSFB_nkl)
        # (MMA, MMA_M, MMA_N, RestM, RestN, RestL)
        tCgC = thr_mma.partition_C(gC_mnl)

        #
        # Partition global/shared tensor for TMA load A/B
        #
        # TMA load A partition_S/D
        a_cta_layout = cute.make_layout(
            cute.slice_(cluster_layout_vmnk, (0, 0, None, 0)).shape
        )
        # ((atom_v, rest_v), STAGE)
        # ((atom_v, rest_v), RestM, RestK, RestL)
        tAsA, tAgA = cpasync.tma_partition(
            tma_atom_a,
            block_in_cluster_coord_vmnk[2],
            a_cta_layout,
            cute.group_modes(sA, 0, 3),
            cute.group_modes(tCgA, 0, 3),
        )
        # TMA load B partition_S/D
        b_cta_layout = cute.make_layout(
            cute.slice_(cluster_layout_vmnk, (0, None, 0, 0)).shape
        )
        # ((atom_v, rest_v), STAGE)
        # ((atom_v, rest_v), RestN, RestK, RestL)
        tBsB, tBgB = cpasync.tma_partition(
            tma_atom_b,
            block_in_cluster_coord_vmnk[1],
            b_cta_layout,
            cute.group_modes(sB, 0, 3),
            cute.group_modes(tCgB, 0, 3),
        )

        # TMA load SFA partition_S/D
        sfa_cta_layout = a_cta_layout
        # ((atom_v, rest_v), STAGE)
        # ((atom_v, rest_v), RestM, RestK, RestL)
        tAsSFA, tAgSFA = cute.nvgpu.cpasync.tma_partition(
            tma_atom_sfa,
            block_in_cluster_coord_vmnk[2],
            sfa_cta_layout,
            cute.group_modes(sSFA, 0, 3),
            cute.group_modes(tCgSFA, 0, 3),
        )
        tAsSFA = cute.filter_zeros(tAsSFA)
        tAgSFA = cute.filter_zeros(tAgSFA)

        # TMA load SFB partition_S/D
        sfb_cta_layout = cute.make_layout(
            cute.slice_(cluster_layout_sfb_vmnk, (0, None, 0, 0)).shape
        )
        # ((atom_v, rest_v), STAGE)
        # ((atom_v, rest_v), RestN, RestK, RestL)
        tBsSFB, tBgSFB = cute.nvgpu.cpasync.tma_partition(
            tma_atom_sfb,
            block_in_cluster_coord_sfb_vmnk[1],
            sfb_cta_layout,
            cute.group_modes(sSFB, 0, 3),
            cute.group_modes(tCgSFB, 0, 3),
        )
        tBsSFB = cute.filter_zeros(tBsSFB)
        tBgSFB = cute.filter_zeros(tBgSFB)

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
        pipeline_init_wait(cluster_shape_mn=cluster_shape_mn)

        #
        # Construct the scheduler
        #
        if cutlass.const_expr(self.use_clc_dynamic_scheduler):
            tile_sched = ClcDynamicPersistentTileScheduler.create(
                tile_sched_params,
                cute.arch.block_idx(),
                cute.arch.grid_dim(),
                clc_response_ptr,
            )
        else:
            tile_sched = StaticPersistentTileScheduler.create(
                tile_sched_params, cute.arch.block_idx(), cute.arch.grid_dim()
            )
        work_tile = tile_sched.initial_work_tile_info()

        #
        # Specialized TMA load warp
        #
        if warp_idx == self.tma_warp_id:
            #
            # Persistent tile scheduling loop
            #
            ab_producer_state = pipeline.make_pipeline_state(
                pipeline.PipelineUserType.Producer, self.num_ab_stage
            )

            while work_tile.is_valid_tile:
                # Get tile coord from tile scheduler
                cur_tile_coord = work_tile.tile_idx
                mma_tile_coord_mnl = (
                    cur_tile_coord[0] // cute.size(tiled_mma.thr_id.shape),
                    cur_tile_coord[1],
                    cur_tile_coord[2],
                )

                # First K tile of this work tile (a Python 0 folds away in the
                # load indexing below)
                k_tile_start = 0
                #
                # Slice to per mma tile index
                #
                # ((atom_v, rest_v), RestK)
                tAgA_slice = tAgA[
                    (None, mma_tile_coord_mnl[0], None, mma_tile_coord_mnl[2])
                ]
                # ((atom_v, rest_v), RestK)
                tBgB_slice = tBgB[
                    (None, mma_tile_coord_mnl[1], None, mma_tile_coord_mnl[2])
                ]

                # ((atom_v, rest_v), RestK)
                tAgSFA_slice = tAgSFA[
                    (None, mma_tile_coord_mnl[0], None, mma_tile_coord_mnl[2])
                ]

                slice_n = mma_tile_coord_mnl[1]
                if cutlass.const_expr(self.cta_tile_shape_mnk[1] == 64):
                    slice_n = mma_tile_coord_mnl[1] // 2

                # ((atom_v, rest_v), RestK)
                tBgSFB_slice = tBgSFB[(None, slice_n, None, mma_tile_coord_mnl[2])]

                #
                # Prefetch: Initial batch of prefetches to prime the pipeline
                #
                if self.prefetch_enabled:
                    for pf_k_tile in cutlass.range(
                        0, min(self.prefetch_dist, k_tile_cnt), unroll=1
                    ):
                        pf_k = k_tile_start + pf_k_tile
                        cute.prefetch(tma_atom_a, tAgA_slice[(None, pf_k)])
                        cute.prefetch(tma_atom_b, tBgB_slice[(None, pf_k)])
                        cute.prefetch(tma_atom_sfa, tAgSFA_slice[(None, pf_k)])
                        cute.prefetch(tma_atom_sfb, tBgSFB_slice[(None, pf_k)])

                # Peek (try_wait) AB buffer empty for k_tile = prefetch_k_tile_cnt
                ab_producer_state.reset_count()
                peek_ab_empty_status = cutlass.Boolean(1)
                if ab_producer_state.count < k_tile_cnt:
                    peek_ab_empty_status = ab_pipeline.producer_try_acquire(
                        ab_producer_state
                    )
                #
                # Tma load loop
                #
                for k_tile in cutlass.range(0, k_tile_cnt, 1, unroll=1):
                    # Conditionally wait for AB buffer empty
                    ab_pipeline.producer_acquire(
                        ab_producer_state, peek_ab_empty_status
                    )

                    # TMA load A/B/SFA/SFB
                    load_k = k_tile_start + ab_producer_state.count
                    cute.copy(
                        tma_atom_a,
                        tAgA_slice[(None, load_k)],
                        tAsA[(None, ab_producer_state.index)],
                        tma_bar_ptr=ab_pipeline.producer_get_barrier(ab_producer_state),
                        mcast_mask=a_full_mcast_mask,
                    )
                    cute.copy(
                        tma_atom_b,
                        tBgB_slice[(None, load_k)],
                        tBsB[(None, ab_producer_state.index)],
                        tma_bar_ptr=ab_pipeline.producer_get_barrier(ab_producer_state),
                        mcast_mask=b_full_mcast_mask,
                    )
                    cute.copy(
                        tma_atom_sfa,
                        tAgSFA_slice[(None, load_k)],
                        tAsSFA[(None, ab_producer_state.index)],
                        tma_bar_ptr=ab_pipeline.producer_get_barrier(ab_producer_state),
                        mcast_mask=sfa_full_mcast_mask,
                    )
                    cute.copy(
                        tma_atom_sfb,
                        tBgSFB_slice[(None, load_k)],
                        tBsSFB[(None, ab_producer_state.index)],
                        tma_bar_ptr=ab_pipeline.producer_get_barrier(ab_producer_state),
                        mcast_mask=sfb_full_mcast_mask,
                    )

                    # Prefetch: Rolling prefetch for next tiles
                    if self.prefetch_enabled:
                        if k_tile < k_tile_cnt - self.prefetch_dist:
                            future_k_tile = load_k + self.prefetch_dist
                            cute.prefetch(
                                tma_atom_a,
                                tAgA_slice[(None, future_k_tile)],
                            )
                            cute.prefetch(
                                tma_atom_b,
                                tBgB_slice[(None, future_k_tile)],
                            )
                            cute.prefetch(
                                tma_atom_sfa,
                                tAgSFA_slice[(None, future_k_tile)],
                            )
                            cute.prefetch(
                                tma_atom_sfb,
                                tBgSFB_slice[(None, future_k_tile)],
                            )

                    # Peek (try_wait) AB buffer empty for k_tile = prefetch_k_tile_cnt + k_tile + 1
                    ab_producer_state.advance()
                    peek_ab_empty_status = cutlass.Boolean(1)
                    if ab_producer_state.count < k_tile_cnt:
                        peek_ab_empty_status = ab_pipeline.producer_try_acquire(
                            ab_producer_state
                        )

                #
                # Advance to next tile
                #
                if cutlass.const_expr(self.use_clc_dynamic_scheduler):
                    clc_pipeline.consumer_wait(clc_consumer_state)
                    work_tile = tile_sched.get_current_work()
                    clc_pipeline.consumer_release(clc_consumer_state)
                    clc_consumer_state.advance()
                else:
                    tile_sched.advance_to_next_work()
                    work_tile = tile_sched.get_current_work()

            #
            # Wait A/B buffer empty
            #
            ab_pipeline.producer_tail(ab_producer_state)

        #
        # Specialized MMA warp
        #
        if warp_idx == self.mma_warp_id:
            # MMA warp needs its own tile_sched for CLC response reads
            if cutlass.const_expr(self.use_clc_dynamic_scheduler):
                tile_sched = ClcDynamicPersistentTileScheduler.create(
                    tile_sched_params,
                    cute.arch.block_idx(),
                    cute.arch.grid_dim(),
                    clc_response_ptr,
                )
            #
            # Bar sync for retrieve tensor memory ptr from shared mem
            #
            tmem.wait_for_alloc()

            #
            # Retrieving tensor memory ptr and make accumulator/SFA/SFB tensor
            #
            acc_tmem_ptr = tmem.retrieve_ptr(self.acc_dtype)
            # Make accumulator tmem tensor
            # (MMA, MMA_M, MMA_N, STAGE)
            tCtAcc_base = cute.make_tensor(acc_tmem_ptr, tCtAcc_fake.layout)

            # Make SFA tmem tensor
            sfa_tmem_ptr = cute.recast_ptr(
                acc_tmem_ptr + self.num_accumulator_tmem_cols,
                dtype=self.sf_dtype,
            )
            # (MMA, MMA_M, MMA_K)
            tCtSFA = cute.make_tensor(sfa_tmem_ptr, tCtSFA_layout)

            # Make SFB tmem tensor
            sfb_tmem_ptr = cute.recast_ptr(
                acc_tmem_ptr + self.num_accumulator_tmem_cols + self.num_sfa_tmem_cols,
                dtype=self.sf_dtype,
            )
            # (MMA, MMA_N, MMA_K)
            tCtSFB = cute.make_tensor(sfb_tmem_ptr, tCtSFB_layout)

            #
            # Partition for S2T copy of SFA/SFB
            #
            sfa_s2t_bundle = self._mainloop_s2t_copy_and_partition(sSFA, tCtSFA)
            sfb_s2t_bundle = self._mainloop_s2t_copy_and_partition(sSFB, tCtSFB)
            # Scale slots past K when K is not a tile multiple: the
            # last K tile zeroes them in SMEM (_zero_sf_padding_stage).
            sf_k_rem = cute.size(mA_mkl, mode=[1]) % self.mma_tiler[2]
            sf_valid_slots = cute.ceil_div(sf_k_rem, self.sf_vec_size)
            has_sf_k_pad = sf_k_rem != 0

            #
            # Persistent tile scheduling loop
            #
            ab_consumer_state = pipeline.make_pipeline_state(
                pipeline.PipelineUserType.Consumer, self.num_ab_stage
            )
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
                # Get accumulator stage index
                acc_stage_index = acc_producer_state.index

                # Set tensor memory buffer for current tile
                # (MMA, MMA_M, MMA_N)
                tCtAcc = tCtAcc_base[(None, None, None, acc_stage_index)]

                # Peek (try_wait) AB buffer full for k_tile = 0
                ab_consumer_state.reset_count()
                peek_ab_full_status = cutlass.Boolean(1)
                if ab_consumer_state.count < k_tile_cnt and is_leader_cta:
                    peek_ab_full_status = ab_pipeline.consumer_try_wait(
                        ab_consumer_state
                    )

                #
                # Wait for accumulator buffer empty
                #
                if is_leader_cta:
                    acc_pipeline.producer_acquire(acc_producer_state)

                tCtSFB_mma = tCtSFB
                if cutlass.const_expr(self.cta_tile_shape_mnk[1] in {64, 192}):
                    # If this is an ODD tile, shift the TMEM start address for
                    # cta_tile_shape_n=192 or 64 case by two words (ignores first 64 columns of SFB)
                    offset = cutlass.Int32((mma_tile_coord_mnl[1] % 2) * 2)
                    shifted_ptr = cute.recast_ptr(
                        acc_tmem_ptr
                        + self.num_accumulator_tmem_cols
                        + self.num_sfa_tmem_cols
                        + offset,
                        dtype=self.sf_dtype,
                    )
                    tCtSFB_mma = cute.make_tensor(shifted_ptr, tCtSFB_layout)

                #
                # Mma mainloop
                #
                for k_tile in range(k_tile_cnt):
                    if is_leader_cta:
                        # Conditionally wait for AB buffer full
                        ab_pipeline.consumer_wait(
                            ab_consumer_state, peek_ab_full_status
                        )

                        # Last K tile of a ragged K: zero the scale slots past K
                        # (TMA zero-fills A/B there; the slots hold the buffer's
                        # padding) before the stage is copied to TMEM.
                        if k_tile == k_tile_cnt - 1:
                            if has_sf_k_pad:
                                self._zero_sf_padding_stage(
                                    ab_consumer_state.index,
                                    sSFA,
                                    sSFB,
                                    sf_valid_slots,
                                    cta_rank_in_cluster,
                                )
                        if cutlass.const_expr(not self._is_interleaved_utccp()):
                            # Unless UTCCPs are to be interleaved, all SFA/SFB for all
                            # k_blocks are copied before MMA are executed
                            self._mainloop_s2t_copies(
                                ab_consumer_state.index, sfa_s2t_bundle, sfb_s2t_bundle
                            )

                        # tCtAcc += tCrA * tCrSFA * tCrB * tCrSFB
                        num_kblocks = cute.size(tCrA, mode=[2])
                        for k_block in cutlass.range(num_kblocks, unroll_full=True):
                            if cutlass.const_expr(
                                self.enable_breuse
                                and cute.size(tCtAcc.layout, mode=[1]) == 2
                                and cute.size(tCtAcc.layout, mode=[2]) == 1
                            ):
                                tCtAcc_bkeep = tCtAcc[(None, 0, 0)]
                                tCtAcc_breuse = tCtAcc[(None, 1, 0)]

                                a_kblk_crd_keep = (
                                    None,
                                    0,
                                    k_block,
                                    ab_consumer_state.index,
                                )
                                a_kblk_crd_reuse = (
                                    None,
                                    1,
                                    k_block,
                                    ab_consumer_state.index,
                                )
                                b_kblk_crd = (None, 0, k_block, ab_consumer_state.index)

                                sfa_kblk_crd_keep = (None, 0, k_block)
                                sfa_kblk_crd_reuse = (None, 1, k_block)
                                sfb_kblk_crd = (None, 0, k_block)

                                if cutlass.const_expr(self._is_interleaved_utccp()):
                                    self._mainloop_s2t_interleaved_copies(
                                        k_block,
                                        ab_consumer_state.index,
                                        sfa_s2t_bundle,
                                        sfb_s2t_bundle,
                                    )

                                # Keep
                                cute.gemm(
                                    tiled_mma.with_bkeep(
                                        accumulate=k_tile != 0 or k_block != 0
                                    ),
                                    tCtAcc_bkeep,
                                    [tCrA[a_kblk_crd_keep], tCtSFA[sfa_kblk_crd_keep]],
                                    [tCrB[b_kblk_crd], tCtSFB_mma[sfb_kblk_crd]],
                                    tCtAcc_bkeep,
                                )
                                # Reuse
                                cute.gemm(
                                    tiled_mma.with_breuse(
                                        accumulate=k_tile != 0 or k_block != 0
                                    ),
                                    tCtAcc_breuse,
                                    [
                                        tCrA[a_kblk_crd_reuse],
                                        tCtSFA[sfa_kblk_crd_reuse],
                                    ],
                                    [tCrB[b_kblk_crd], tCtSFB_mma[sfb_kblk_crd]],
                                    tCtAcc_breuse,
                                )
                            else:
                                kblk_crd = (
                                    None,
                                    None,
                                    k_block,
                                    ab_consumer_state.index,
                                )
                                sf_kblk_crd = (None, None, k_block)

                                tiled_mma.set(
                                    tcgen05.Field.ACCUMULATE,
                                    k_tile != 0 or k_block != 0,
                                )
                                cute.gemm(
                                    tiled_mma,
                                    tCtAcc,
                                    [tCrA[kblk_crd], tCtSFA[sf_kblk_crd]],
                                    [tCrB[kblk_crd], tCtSFB_mma[sf_kblk_crd]],
                                    tCtAcc,
                                )

                        # Async arrive AB buffer empty
                        ab_pipeline.consumer_release(ab_consumer_state)

                    # Peek (try_wait) AB buffer full for k_tile = k_tile + 1
                    ab_consumer_state.advance()
                    peek_ab_full_status = cutlass.Boolean(1)
                    if ab_consumer_state.count < k_tile_cnt:
                        if is_leader_cta:
                            peek_ab_full_status = ab_pipeline.consumer_try_wait(
                                ab_consumer_state
                            )

                #
                # Async arrive accumulator buffer full
                #
                if is_leader_cta:
                    acc_pipeline.producer_commit(acc_producer_state)
                acc_producer_state.advance()

                #
                # Advance to next tile
                #
                if cutlass.const_expr(self.use_clc_dynamic_scheduler):
                    clc_pipeline.consumer_wait(clc_consumer_state)
                    work_tile = tile_sched.get_current_work()
                    clc_pipeline.consumer_release(clc_consumer_state)
                    clc_consumer_state.advance()
                else:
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
            # Bar sync for retrieve tensor memory ptr from shared memory
            #
            tmem.wait_for_alloc()

            #
            # Retrieving tensor memory ptr and make accumulator tensor
            #
            acc_tmem_ptr = tmem.retrieve_ptr(self.acc_dtype)

            tCtAcc = cute.make_tensor(acc_tmem_ptr, tCtAcc_fake.layout)

            #
            # Persistent tile scheduling loop
            #
            acc_consumer_state = pipeline.make_pipeline_state(
                pipeline.PipelineUserType.Consumer, self.num_acc_stage
            )
            c_producer_group = pipeline.CooperativeGroup(
                pipeline.Agent.Thread,
                32 * len(self.epilogue_warp_id),
            )
            c_pipeline = pipeline.PipelineTmaStore.create(
                num_stages=self.num_c_stage, producer_group=c_producer_group
            )
            epi_tiles_executed = cutlass.Int32(0)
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
                if cutlass.const_expr(self.use_clc_dynamic_scheduler):
                    clc_pipeline.consumer_wait(clc_consumer_state)
                    work_tile = tile_sched.get_current_work()
                    clc_pipeline.consumer_release(clc_consumer_state)
                    clc_consumer_state.advance()
                    epi_tiles_executed += 1
                else:
                    tile_sched.advance_to_next_work()
                    work_tile = tile_sched.get_current_work()
                    epi_tiles_executed += 1
                num_tiles_executed = epi_tiles_executed
                sfd_config = None
                if cutlass.const_expr(mSFD_mnl is not None):
                    # Validating factory: every config that reaches the
                    # epilogue has passed the SFD pre-condition checks.
                    sfd_config = utils.gemm.sm100.make_sfd_output_config(
                        mSFD_mnl,
                        self.sfd_vec_size,
                        self.c_dtype,
                        norm_const_tensor,
                        c_is_row_major=self.c_layout
                        == cutlass.tensor_utils.LayoutEnum.ROW_MAJOR,
                        is_2cta_mma=self.cta_group != tcgen05.CtaGroup.ONE,
                        is_b_reuse=self.enable_breuse,
                    )
                acc_consumer_state = utils.gemm.sm100.epilogue_tma_store(
                    self,
                    tidx,
                    warp_idx,
                    tma_atom_c,
                    tCtAcc,
                    sC,
                    tCgC,
                    epi_tile,
                    num_tiles_executed,
                    epilogue_op,
                    mma_tile_coord_mnl,
                    acc_consumer_state,
                    acc_pipeline,
                    c_pipeline,
                    sfd_config=sfd_config,
                )

            # Wait for C store complete
            c_pipeline.producer_tail()

            #
            # Dealloc the tensor memory buffer
            #
            tmem.relinquish_alloc_permit()
            tmem.free(acc_tmem_ptr)

        #
        # Specialized scheduler warp (CLC dynamic only)
        #
        if cutlass.const_expr(self.use_clc_dynamic_scheduler):
            is_first_cta_in_cluster = cta_rank_in_cluster == 0
            if warp_idx == self.sched_warp_id and is_first_cta_in_cluster:
                clc_producer_state = pipeline.make_pipeline_state(
                    pipeline.PipelineUserType.ProducerConsumer, self.num_clc_stage
                )
                while work_tile.is_valid_tile:
                    clc_pipeline.producer_acquire(clc_producer_state)
                    mbarrier_addr = clc_pipeline.producer_get_barrier(
                        clc_producer_state
                    )
                    tile_sched.advance_to_next_work(mbarrier_addr)
                    clc_producer_state.advance()
                    clc_pipeline.consumer_wait(clc_consumer_state)
                    work_tile = tile_sched.get_current_work()
                    clc_pipeline.consumer_release(clc_consumer_state)
                    clc_consumer_state.advance()
                clc_pipeline.producer_tail(clc_producer_state)

    # GPU device kernel
    @cute.kernel
    def kernel(
        self,
        tiled_mma: cute.TiledMma,
        tiled_mma_sfb: cute.TiledMma,
        tma_atom_a: cute.CopyAtom,
        mA_mkl: cute.Tensor,
        tma_atom_b: cute.CopyAtom,
        mB_nkl: cute.Tensor,
        tma_atom_sfa: cute.CopyAtom,
        mSFA_mkl: cute.Tensor,
        tma_atom_sfb: cute.CopyAtom,
        mSFB_nkl: cute.Tensor,
        tma_atom_c: cute.CopyAtom,
        mC_mnl: cute.Tensor,
        mSFD_mnl: Optional[cute.Tensor],
        norm_const_tensor: Optional[cute.Tensor],
        cluster_layout_vmnk: cute.Layout,
        cluster_layout_sfb_vmnk: cute.Layout,
        a_smem_layout_staged: cute.ComposedLayout,
        b_smem_layout_staged: cute.ComposedLayout,
        sfa_smem_layout_staged: cute.Layout,
        sfb_smem_layout_staged: cute.Layout,
        tCtSFA_layout: cute.Layout,
        tCtSFB_layout: cute.Layout,
        c_smem_layout_staged: Union[cute.Layout, cute.ComposedLayout],
        epi_tile: cute.Tile,
        tile_sched_params,
        epilogue_op: cutlass.Constexpr,
    ):
        """
        GPU device kernel performing the Persistent batched GEMM computation.
        """
        self.kernel_impl(
            tiled_mma,
            tiled_mma_sfb,
            tma_atom_a,
            mA_mkl,
            tma_atom_b,
            mB_nkl,
            tma_atom_sfa,
            mSFA_mkl,
            tma_atom_sfb,
            mSFB_nkl,
            tma_atom_c,
            mC_mnl,
            cluster_layout_vmnk,
            cluster_layout_sfb_vmnk,
            a_smem_layout_staged,
            b_smem_layout_staged,
            sfa_smem_layout_staged,
            sfb_smem_layout_staged,
            tCtSFA_layout,
            tCtSFB_layout,
            c_smem_layout_staged,
            epi_tile,
            tile_sched_params,
            epilogue_op,
            self.cluster_shape_mn,
            self.is_a_mcast,
            self.is_b_mcast,
            mSFD_mnl,
            norm_const_tensor,
        )

    @staticmethod
    def is_valid_dtypes_and_scale_factor_vec_size(
        a_dtype: Type[cutlass.Numeric],
        b_dtype: Type[cutlass.Numeric],
        sf_dtype: Type[cutlass.Numeric],
        sf_vec_size: int,
        c_dtype: Type[cutlass.Numeric],
        sfd_dtype: Optional[Type[cutlass.Numeric]] = None,
        sfd_vec_size: Optional[int] = None,
    ):
        """
        Check if the dtypes and sf_vec_size are valid combinations

        :param a_dtype: The data type of the A operand
        :type a_dtype: Type[cutlass.Numeric]
        :param b_dtype: The data type of the B operand
        :type b_dtype: Type[cutlass.Numeric]
        :param sf_dtype: The data type of the scale factor
        :type sf_dtype: Type[cutlass.Numeric]
        :param sf_vec_size: The vector size of the scale factor
        :type sf_vec_size: int
        :param c_dtype: The data type of the output tensor
        :type c_dtype: Type[cutlass.Numeric]
        :param sfd_dtype: Optional data type of the block-scaled D scale factor
        :type sfd_dtype: Optional[Type[cutlass.Numeric]]
        :param sfd_vec_size: Optional vector size of the block-scaled D scale factor
        :type sfd_vec_size: Optional[int]

        :raises testing.CantImplementError: If data types and/or scale factors are invalid
        """

        # Check valid
        # Supported combinations of (a_dtype, b_dtype, sf_dtype, sf_vec_size)
        valid_combinations = {
            # FP4 pair
            (cutlass.Float4E2M1FN, cutlass.Float4E2M1FN, cutlass.Float8E8M0FNU, 16),
            (cutlass.Float4E2M1FN, cutlass.Float4E2M1FN, cutlass.Float8E8M0FNU, 32),
            (cutlass.Float4E2M1FN, cutlass.Float4E2M1FN, cutlass.Float8E4M3FN, 16),
            (cutlass.Float4E2M1FN, cutlass.Float4E2M1FN, cutlass.Float8E4M3FN, 32),
            (cutlass.Float4E2M1FN, cutlass.Float4E2M1FN, cutlass.FloatNV8E5M3FNU, 16),
            (cutlass.Float4E2M1FN, cutlass.Float4E2M1FN, cutlass.FloatNV8E5M3FNU, 32),
            # FP8xFP8
            (cutlass.Float8E5M2, cutlass.Float8E5M2, cutlass.Float8E8M0FNU, 32),
            (cutlass.Float8E5M2, cutlass.Float8E4M3FN, cutlass.Float8E8M0FNU, 32),
            (cutlass.Float8E4M3FN, cutlass.Float8E4M3FN, cutlass.Float8E8M0FNU, 32),
            (cutlass.Float8E4M3FN, cutlass.Float8E5M2, cutlass.Float8E8M0FNU, 32),
            # FP8xFP4
            (cutlass.Float8E4M3FN, cutlass.Float4E2M1FN, cutlass.Float8E8M0FNU, 32),
            (cutlass.Float8E5M2, cutlass.Float4E2M1FN, cutlass.Float8E8M0FNU, 32),
            # FP4xFP8
            (cutlass.Float4E2M1FN, cutlass.Float8E4M3FN, cutlass.Float8E8M0FNU, 32),
            (cutlass.Float4E2M1FN, cutlass.Float8E5M2, cutlass.Float8E8M0FNU, 32),
        }

        # Check if the current combination is valid
        current_combination = (a_dtype, b_dtype, sf_dtype, sf_vec_size)
        if current_combination not in valid_combinations:
            raise testing.CantImplementError(
                f"Unsupported combination of data types and scale factor vector size: "
                f"a_dtype={a_dtype}, b_dtype={b_dtype}, sf_dtype={sf_dtype}, sf_vec_size={sf_vec_size}. "
                f"Please refer to the supported combinations in the function documentation."
            )

        # Check valid c_dtype. With SFD, output-dtype constraints are
        # validated together with the other SFD pre-conditions in
        # can_implement() via utils.gemm.sm100.validate_sfd_output().
        if sfd_dtype is None and c_dtype not in {
            cutlass.Float32,
            cutlass.Float16,
            cutlass.BFloat16,
        }:
            raise testing.CantImplementError(f"Unsupported output data type: {c_dtype}")

    @staticmethod
    def is_valid_layouts(
        a_dtype: Type[cutlass.Numeric],
        b_dtype: Type[cutlass.Numeric],
        c_dtype: Type[cutlass.Numeric],
        a_major: Literal["m", "k"],
        b_major: Literal["n", "k"],
        c_major: Literal["m", "n"],
    ):
        """
        Check if layouts and dtypes are valid combinations

        :param a_dtype: The data type of the A operand
        :type a_dtype: Type[cutlass.Numeric]
        :param b_dtype: The data type of the B operand
        :type b_dtype: Type[cutlass.Numeric]
        :param c_dtype: The data type of the output tensor
        :type c_dtype: Type[cutlass.Numeric]
        :param a_major: The major dimension of the A tensor
        :type a_major: Literal["m", "k"]
        :param b_major: The major dimension of the B tensor
        :type b_major: Literal["n", "k"]
        :param c_major: The major dimension of the C tensor
        :type c_major: Literal["m", "n"]

        :raises testing.CantImplementError if invalid input/output layouts
        """

        if a_dtype is cutlass.Float4E2M1FN and a_major != "k":
            raise testing.CantImplementError(
                f"FP4 operand A requires K-major layout, got a_major={a_major}"
            )
        if b_dtype is cutlass.Float4E2M1FN and b_major != "k":
            raise testing.CantImplementError(
                f"FP4 operand B requires K-major layout, got b_major={b_major}"
            )
    @staticmethod
    def is_valid_cluster_shape(
        cluster_shape_mn: Tuple[int, int],
        mma_inst_shape_m: int,
    ):
        """Check that the cluster shape is valid for the given MMA instruction M dimension.

        :param cluster_shape_mn: The (ClusterM, ClusterN) shape of the CTA cluster.
        :type cluster_shape_mn: Tuple[int, int]
        :param mma_inst_shape_m: M dimension of the MMA instruction shape.
            When 256, the kernel uses 2CTA mode which requires cluster_m to be even.
        :type mma_inst_shape_m: int

        :raises testing.CantImplementError: If cluster shape is invalid.
        """
        # 2CTA MMA requires cluster_m to be a multiple of 2
        if cluster_shape_mn[0] % (2 if mma_inst_shape_m == 256 else 1) != 0:
            raise testing.CantImplementError(
                f"Invalid cluster shape for a 2CTA MMA, cluster_shape_m: {cluster_shape_mn[0]}"
            )
        is_power_of_2 = lambda x: x > 0 and (x & (x - 1)) == 0
        if (
            cluster_shape_mn[0] * cluster_shape_mn[1] > 16
            or cluster_shape_mn[0] <= 0
            or cluster_shape_mn[1] <= 0
            # Special cluster shape check for scale factor multicasts.
            # Due to limited size of scale factors, we can't multicast among more than 4 CTAs.
            or cluster_shape_mn[0] > 4
            or cluster_shape_mn[1] > 4
            or not is_power_of_2(cluster_shape_mn[0])
            or not is_power_of_2(cluster_shape_mn[1])
        ):
            raise testing.CantImplementError(
                f"Unsupported cluster shape: ({cluster_shape_mn[0]}, {cluster_shape_mn[1]})"
            )

    @staticmethod
    def is_valid_mma_tiler(
        a_dtype: Type[cutlass.Numeric],
        b_dtype: Type[cutlass.Numeric],
        mma_inst_shape: Tuple[int, int, int],
        mma_tiler: Tuple[int, int, int],
    ):
        """
        Check if the mma tiler and instruction shapes are valid.

        :param a_dtype: The data type of the A operand
        :type a_dtype: Type[cutlass.Numeric]
        :param b_dtype: The data type of the B operand
        :type b_dtype: Type[cutlass.Numeric]
        :param mma_inst_shape: The (M, N, K) shape of the MMA instruction
        :type mma_inst_shape: Tuple[int, int, int]
        :param mma_tiler: The (M, N, K) shape of the MMA tiler
        :type mma_tiler: Tuple[int, int, int]

        :raises testing.CantImplementError: If mma tiler or instruction shapes are invalid
        """

        # Skip invalid mma tile shape
        if mma_inst_shape[0] not in [128, 256]:
            raise testing.CantImplementError(
                f"Invalid mma_inst_shape_m: {mma_inst_shape[0]}"
            )
        if mma_inst_shape[1] not in [64, 128, 192, 256]:
            raise testing.CantImplementError(
                f"Invalid mma_inst_shape_n: {mma_inst_shape[1]}"
            )
        if mma_tiler[0] not in [128, 256, 512]:
            raise testing.CantImplementError(f"Invalid mma_tiler_m: {mma_tiler[0]}")
        if mma_tiler[1] not in [64, 128, 192, 256]:
            raise testing.CantImplementError(f"Invalid mma_tiler_n: {mma_tiler[1]}")

        # Checking for valid MMA tilers versus MMA instructions.
        b_reuse = mma_tiler[0] // mma_inst_shape[0] == 2
        if mma_tiler[0] != mma_inst_shape[0] and not b_reuse:
            raise testing.CantImplementError(
                f"Unsupported M-mode for the MMA tiler/instruction shape. "
                f"mma_tiler: {mma_tiler}, mma_inst_shape: {mma_inst_shape}"
            )
        if mma_tiler[1] != mma_inst_shape[1]:
            raise testing.CantImplementError(
                f"Unsupported N-mode for the MMA tiler/instruction shape. "
                f"mma_tiler: {mma_tiler}, mma_inst_shape: {mma_inst_shape}"
            )

        # MXF8F6F4 blockscaled kernels (FP8xFP8, FP8xFP4, FP4xFP8): mma_tiler_k=128, mma_inst_shape_k=64
        _is_mxf8f6f4 = (
            a_dtype in {cutlass.Float8E4M3FN, cutlass.Float8E5M2, cutlass.Float4E2M1FN}
            and b_dtype
            in {cutlass.Float8E4M3FN, cutlass.Float8E5M2, cutlass.Float4E2M1FN}
            and not (
                a_dtype is cutlass.Float4E2M1FN and b_dtype is cutlass.Float4E2M1FN
            )
        )
        if _is_mxf8f6f4:
            if mma_tiler[2] != 128 or mma_inst_shape[2] != 64:
                raise testing.CantImplementError(
                    f"Unsupported K-mode for the MMA tiler/instruction shape. "
                    f"mma_tiler: {mma_tiler}, mma_inst_shape: {mma_inst_shape}"
                )
        else:
            # FP4-pair blockscaled kernels only support mma_tiler_k=256,
            # mma_inst_shape_k=128
            if mma_tiler[2] != 256 or mma_inst_shape[2] != 128:
                raise testing.CantImplementError(
                    f"Unsupported K-mode for the MMA tiler/instruction shape. "
                    f"mma_tiler: {mma_tiler}, mma_inst_shape: {mma_inst_shape}"
                )

    @staticmethod
    def is_valid_tensor_alignment(
        m: int,
        n: int,
        k: int,
        l: int,
        a_dtype: Type[cutlass.Numeric],
        b_dtype: Type[cutlass.Numeric],
        c_dtype: Type[cutlass.Numeric],
        a_major: Literal["m", "k"],
        b_major: Literal["n", "k"],
        c_major: Literal["m", "n"],
    ):
        """
        Check if the tensor alignment is valid

        :param m: The number of rows in the A tensor
        :type m: int
        :param n: The number of columns in the B tensor
        :type n: int
        :param k: The number of columns in the A tensor
        :type k: int
        :param l: The number of columns in the C tensor
        :type l: int
        :param a_dtype: The data type of the A operand
        :type a_dtype: Type[cutlass.Numeric]
        :param b_dtype: The data type of the B operand
        :type b_dtype: Type[cutlass.Numeric]
        :param c_dtype: The data type of the output tensor
        :type c_dtype: Type[cutlass.Numeric]
        :param a_major: The major axis of the A tensor
        :type a_major: Literal["m", "k"]
        :param b_major: The major axis of the B tensor
        :type b_major: Literal["n", "k"]
        :param c_major: The major axis of the C tensor
        :type c_major: Literal["m", "n"]

        :raises testing.CantImplementError: If misaligned tensors.
        """

        def check_contigous_16B_alignment(dtype, is_mode0_major, tensor_shape):
            major_mode_idx = 0 if is_mode0_major else 1
            num_major_elements = tensor_shape[major_mode_idx]
            num_contiguous_elements = 16 * 8 // dtype.width
            return num_major_elements % num_contiguous_elements == 0

        if (
            not check_contigous_16B_alignment(a_dtype, a_major == "m", (m, k, l))
            or not check_contigous_16B_alignment(b_dtype, b_major == "n", (n, k, l))
            or not check_contigous_16B_alignment(c_dtype, c_major == "m", (m, n, l))
        ):
            raise testing.CantImplementError("Invalid tensor alignment")

    @staticmethod
    def can_implement(
        mnkl: Tuple[int, int, int, int],
        a_dtype: Type[cutlass.Numeric],
        b_dtype: Type[cutlass.Numeric],
        sf_dtype: Type[cutlass.Numeric],
        c_dtype: Type[cutlass.Numeric],
        a_major: Literal["m", "k"],
        b_major: Literal["n", "k"],
        c_major: Literal["m", "n"],
        sf_vec_size: int,
        mma_tiler: Tuple[int, int, int],
        mma_inst_shape: Tuple[int, int, int],
        cluster_shape_mn: Tuple[int, int],
        sfd_dtype: Optional[Type[cutlass.Numeric]] = None,
        sfd_vec_size: Optional[int] = None,
    ) -> bool:
        """
        Check if the gemm can be implemented

        :param mnkl: The problem size as a tuple (M, N, K, L).
        :type mnkl: Tuple[int, int, int, int]
        :param a_dtype: The data type of the A operand
        :type a_dtype: Type[cutlass.Numeric]
        :param b_dtype: The data type of the B operand
        :type b_dtype: Type[cutlass.Numeric]
        :param sf_dtype: The data type of the scale factor tensor
        :type sf_dtype: Type[cutlass.Numeric]
        :param a_major: The major axis of the A tensor
        :type a_major: Literal["m", "k"]
        :param b_major: The major axis of the B tensor
        :type b_major: Literal["n", "k"]
        :param c_major: The major axis of the C tensor
        :type c_major: Literal["m", "n"]
        :param sf_vec_size: The vector size
        :type sf_vec_size: int
        :param c_dtype: The data type of the output tensor
        :type c_dtype: Type[cutlass.Numeric]
        :param mma_tiler: The (M, N, K) shape of the MMA tiler
        :type mma_tiler: Tuple[int, int, int]
        :param mma_inst_shape: The (M, N, K) shape of the MMA instruction
        :type mma_inst_shape: Tuple[int, int, int]
        :param cluster_shape_mn: The (ClusterM, ClusterN) shape of the CTA cluster
        :type cluster_shape_mn: Tuple[int, int]
        :return: True if the gemm can be implemented, False otherwise
        :rtype: bool
        """

        try:
            # Skip unsupported types
            Sm107BlockScaledPersistentDenseGemmKernel.is_valid_dtypes_and_scale_factor_vec_size(
                a_dtype,
                b_dtype,
                sf_dtype,
                sf_vec_size,
                c_dtype,
                sfd_dtype,
                sfd_vec_size,
            )
            # Skip unsupported layouts
            Sm107BlockScaledPersistentDenseGemmKernel.is_valid_layouts(
                a_dtype, b_dtype, c_dtype, a_major, b_major, c_major
            )
            if sfd_dtype is not None:
                effective_sfd_vec_size = (
                    sf_vec_size if sfd_vec_size is None else sfd_vec_size
                )
                # Same single source of truth as __call__; translate the hard
                # error into the skip semantics of can_implement().
                try:
                    utils.gemm.sm100.validate_sfd_output(
                        sfd_dtype,
                        effective_sfd_vec_size,
                        c_dtype,
                        c_is_row_major=c_major == "n",
                        is_2cta_mma=mma_inst_shape[0] == 256,
                        is_b_reuse=mma_tiler[0] // mma_inst_shape[0] == 2,
                    )
                except ValueError as e:
                    raise testing.CantImplementError(str(e)) from e
                # Shape-dependent check, only possible where mnkl is concrete.
                if mnkl[1] % effective_sfd_vec_size != 0:
                    raise testing.CantImplementError(
                        f"N ({mnkl[1]}) must be divisible by the SFD vector "
                        f"size ({effective_sfd_vec_size})"
                    )
            # Skip invalid mma tile shape
            Sm107BlockScaledPersistentDenseGemmKernel.is_valid_mma_tiler(
                a_dtype, b_dtype, mma_inst_shape, mma_tiler
            )
            # Skip invalid cluster shape
            Sm107BlockScaledPersistentDenseGemmKernel.is_valid_cluster_shape(
                cluster_shape_mn, mma_inst_shape[0]
            )
            # Skip illegal problem shape for load/store alignment
            m, n, k, l = mnkl
            Sm107BlockScaledPersistentDenseGemmKernel.is_valid_tensor_alignment(
                m, n, k, l, a_dtype, b_dtype, c_dtype, a_major, b_major, c_major
            )
        except testing.CantImplementError as e:
            print(f"[DSL ERROR] CantImplementError: {e}")
            return False
        return True


# Helper function for ceil division
def ceil_div(a, b):
    return (a + b - 1) // b


@cute.jit
def cvt_sf_MKL_to_M32x4xrm_K4xrk_L(
    sf_ref_tensor: cute.Tensor,
    sf_mma_tensor: cute.Tensor,
):
    """Convert scale factor tensor from MKL layout to mma specification M(32x4xrest_m)xK(4xrest_k)xL layout"""
    # sf_mma_tensor has flatten shape (32, 4, rest_m, 4, rest_k, l)
    # group to ((32, 4, rest_m), (4, rest_k), l)
    sf_mma_tensor = cute.group_modes(sf_mma_tensor, 0, 3)
    sf_mma_tensor = cute.group_modes(sf_mma_tensor, 1, 3)
    for i in cutlass.range(cute.size(sf_ref_tensor)):
        mkl_coord = sf_ref_tensor.layout.get_hier_coord(i)
        sf_mma_tensor[mkl_coord] = sf_ref_tensor[mkl_coord]


@cute.jit
def cvt_sf_M32x4xrm_K4xrk_L_to_MKL(
    sf_mma_tensor: cute.Tensor,
    sf_ref_tensor: cute.Tensor,
):
    """Convert scale factor tensor from mma specification M(32x4xrest_m)xK(4xrest_k)xL layout back to MKL layout"""
    # sf_mma_tensor has flatten shape (32, 4, rest_m, 4, rest_k, l)
    # group to ((32, 4, rest_m), (4, rest_k), l)
    sf_mma_tensor = cute.group_modes(sf_mma_tensor, 0, 3)
    sf_mma_tensor = cute.group_modes(sf_mma_tensor, 1, 3)
    for i in cutlass.range(cute.size(sf_ref_tensor)):
        mkl_coord = sf_ref_tensor.layout.get_hier_coord(i)
        sf_ref_tensor[mkl_coord] = sf_mma_tensor[mkl_coord]


# Creates f32 tensors (a/b/c/sfa/sfb), regardless of their actual data type
# Later these tensors will be properly converted to the intended data types
def create_and_init_tensors_emulated(
    mnkl: Tuple[int, int, int, int],
    sf_vec_size: int,
    c_dtype: Type[cutlass.Numeric],
    a_major: Literal["m", "k"],
    b_major: Literal["n", "k"],
    c_major: Literal["m", "n"],
    init_normal: bool = False,
    normal_mean: float = 0.0,
    normal_std: float = 1.0,
    c_as_f32: bool = False,
    stream_ab: bool = False,
    allocate_c: bool = True,
):
    m, n, k, l = mnkl
    sf_k = ceil_div(k, sf_vec_size)

    # Create tensor SFA/SFB with values in [0, 3)
    sfa = torch.randint(0, 3, (l, m, sf_k), dtype=torch.float32).permute(1, 2, 0)
    sfb = torch.randint(0, 3, (l, n, sf_k), dtype=torch.float32).permute(1, 2, 0)

    # Create tensor A/B.
    # stream_ab skips the full-tensor FP32 staging entirely (A/B come back as
    # None): the caller then builds the kernel operands batch-slice by
    # batch-slice via construct_ab_cute_pointers_emulated_streamed. A full FP32
    # A would require m * k * l * 4 device bytes. Perf-only runs do not use
    # the FP32 references.
    if stream_ab:
        a = None
        b = None
    else:
        if a_major == "k":
            a = torch.empty((l, m, k), dtype=torch.float32, device="cuda").permute(1, 2, 0)
        else:
            a = torch.empty((l, k, m), dtype=torch.float32, device="cuda").permute(2, 1, 0)
        if b_major == "k":
            b = torch.empty((l, n, k), dtype=torch.float32, device="cuda").permute(1, 2, 0)
        else:
            b = torch.empty((l, k, n), dtype=torch.float32, device="cuda").permute(2, 1, 0)

        # Initialize A/B tensors with either normal distribution or random integers
        for tensor in [a, b]:
            if init_normal:
                tensor.normal_(mean=normal_mean, std=normal_std)
            else:
                tensor.copy_(
                    torch.randint(-2, 2, tensor.shape, dtype=torch.float32, device="cuda")
                )

    # Narrow output types (e.g. Float4E2M1FN) have no torch dtype; the caller
    # stages C in f32 and packs it via cutlass_torch.cute_tensor_like instead.
    # allocate_c=False defers the output buffer. Perf-only callers build C
    # inside the benchmark workspace generator.
    if allocate_c:
        c_torch_dtype = torch.float32 if c_as_f32 else cutlass_torch.dtype(c_dtype)
        if c_major == "n":
            c = torch.zeros((l, m, n), dtype=c_torch_dtype, device="cuda").permute(1, 2, 0)
        else:
            c = torch.zeros((l, n, m), dtype=c_torch_dtype, device="cuda").permute(2, 1, 0)
    else:
        c = None
    return a, b, c, sfa, sfb


# Create scale factor tensor SFA/SFB.
# include_ref=False skips building the dense device FP32 scale-factor
# reference (an operand-sized mn * k * l * 4 byte tensor). Perf-only callers
# pass include_ref=False and receive None for the unused reference.
def create_scale_factor_tensor(
    l, mn, k, sf_vec_size, dtype, torch_tensor_f32, include_ref: bool = True
):
    sf_k = ceil_div(k, sf_vec_size)

    atom_m = (32, 4)
    atom_k = 4
    mma_shape = (
        l,
        ceil_div(mn, atom_m[0] * atom_m[1]),
        ceil_div(sf_k, atom_k),
        atom_m[0],
        atom_m[1],
        atom_k,
    )

    mma_permute_order = (3, 4, 1, 5, 2, 0)

    # Create f32 cute torch tensor (cpu)
    cute_f32_torch_tensor_cpu = torch.ones(mma_shape, dtype=torch.float32).permute(
        mma_permute_order
    )

    # Convert (reorder) ref f32 tensor to cute f32 tensor
    cvt_sf_MKL_to_M32x4xrm_K4xrk_L(
        from_dlpack(torch_tensor_f32),
        from_dlpack(cute_f32_torch_tensor_cpu),
    )
    cute_f32_torch_tensor = cute_f32_torch_tensor_cpu.cuda()

    # Perf-only runs (skip_ref_check=True) never read the dense reference, so
    # skip materializing the operand-sized tensor. The expansion stays on the
    # host when reference checks are enabled.
    if include_ref:
        # reshape makes memory contiguous
        ref_f32_torch_tensor_cpu = (
            torch_tensor_f32.permute(2, 0, 1)
            .unsqueeze(-1)
            .expand(l, mn, sf_k, sf_vec_size)
            .reshape(l, mn, sf_k * sf_vec_size)
            .permute(1, 2, 0)
        )
        # prune to mkl for reference check.
        ref_f32_torch_tensor_cpu = ref_f32_torch_tensor_cpu[:, :k, :]
    else:
        ref_f32_torch_tensor_cpu = None

    # Create dtype cute torch tensor (cpu)
    cute_tensor, torch_tensor = cutlass_torch.cute_tensor_like(
        cute_f32_torch_tensor_cpu,
        dtype,
        is_dynamic_layout=True,
        assumed_align=16,
    )

    # Convert f32 cute tensor to dtype cute tensor
    cute_tensor = cutlass_torch.convert_cute_tensor(
        cute_f32_torch_tensor,
        cute_tensor,
        dtype,
        is_dynamic_layout=True,
    )
    return ref_f32_torch_tensor_cpu, cute_tensor, torch_tensor


_DTYPE_ABS_MAX = {
    cutlass.Float8E4M3FN: 448.0,
    cutlass.Float4E2M1FN: 6.0,
}


# Allocate a zero-filled SFD output buffer in the scale factor atom layout
# M(32x4xrest_m) x N(4xrest_n) x L (same atom as SFA with K replaced by N).
def create_sfd_output_tensor(l, m, n, sfd_vec_size, sfd_dtype):
    sf_n = ceil_div(n, sfd_vec_size)

    atom_m = (32, 4)
    atom_n = 4
    mma_shape = (
        l,
        ceil_div(m, atom_m[0] * atom_m[1]),
        ceil_div(sf_n, atom_n),
        atom_m[0],
        atom_m[1],
        atom_n,
    )
    mma_permute_order = (3, 4, 1, 5, 2, 0)
    sfd_torch = torch.zeros(mma_shape, dtype=torch.uint8, device="cuda").permute(
        mma_permute_order
    )
    sfd_ptr = make_ptr(
        sfd_dtype, sfd_torch.data_ptr(), cutlass.AddressSpace.gmem, assumed_align=16
    )
    return sfd_torch, sfd_ptr


# Decode raw SFD bytes written by the kernel to f32 values (layout preserving)
def decode_sfd_bytes_to_f32(sfd_bytes: torch.Tensor, sfd_dtype) -> torch.Tensor:
    if sfd_dtype == cutlass.Float8E8M0FNU:
        return torch.exp2(sfd_bytes.to(torch.float32) - 127.0)
    if sfd_dtype == cutlass.Float8E4M3FN:
        return sfd_bytes.view(torch.float8_e4m3fn).to(torch.float32)
    raise ValueError(f"Unsupported SFD dtype: {sfd_dtype}")


# Compute the reference SFD tensor and the SFD-rescaled f32 output, mirroring
# the device epilogue: per-vector amax -> SFD (round-toward-+inf for UE8M0,
# RN for E4M3) -> rescale by 1 / SFD.
def compute_sfd_reference(
    ref_f32: torch.Tensor,  # (m, n, l) f32
    sfd_vec_size: int,
    sfd_dtype,
    c_dtype,
    norm_const: float = 1.0,
):
    m, n, l = ref_f32.shape
    sf_n = ceil_div(n, sfd_vec_size)
    amax = (
        ref_f32.abs().permute(2, 0, 1).reshape(l, m, sf_n, sfd_vec_size).amax(dim=3)
    )  # (l, m, sf_n)
    pvscale = amax * norm_const / _DTYPE_ABS_MAX[c_dtype]
    if sfd_dtype == cutlass.Float8E8M0FNU:
        # Round toward +inf to the next power of two; UE8M0 has no zero, the
        # smallest representable value is 2^-127 (matches cvt.rp.ue8m0 of 0.0)
        sfd_ref = torch.exp2(torch.ceil(torch.log2(pvscale)).clamp(-127.0, 127.0))
    elif sfd_dtype == cutlass.Float8E4M3FN:
        sfd_ref = pvscale.to(torch.float8_e4m3fn).to(torch.float32)
    else:
        raise ValueError(f"Unsupported SFD dtype: {sfd_dtype}")

    fp32_max = torch.finfo(torch.float32).max
    acc_scale = (norm_const / sfd_ref).clamp(max=fp32_max)  # (l, m, sf_n)
    d_scaled_f32 = ref_f32 * acc_scale.unsqueeze(-1).expand(
        l, m, sf_n, sfd_vec_size
    ).reshape(l, m, n).permute(1, 2, 0)  # (m, n, l)
    sfd_ref = sfd_ref.permute(1, 2, 0)  # (m, sf_n, l)
    return sfd_ref, d_scaled_f32


# Construct CuTe Pointers for the persistent dense blockscaled GEMM operation (emulated version)
def construct_abc_cute_pointers_emulated(
    a: torch.Tensor,
    b: torch.Tensor,
    c: torch.Tensor,
    a_dtype: Type[cutlass.Numeric],
    b_dtype: Type[cutlass.Numeric],
    c_dtype: Type[cutlass.Numeric],
):
    a_cute, _ = cutlass_torch.cute_tensor_like(
        a.cpu(),
        a_dtype,
        is_dynamic_layout=True,
        assumed_align=16,
    )
    a_cute = cutlass_torch.convert_cute_tensor(
        a,
        a_cute,
        a_dtype,
        is_dynamic_layout=True,
    )
    b_cute, _ = cutlass_torch.cute_tensor_like(
        b.cpu(),
        b_dtype,
        is_dynamic_layout=True,
        assumed_align=16,
    )
    b_cute = cutlass_torch.convert_cute_tensor(
        b,
        b_cute,
        b_dtype,
        is_dynamic_layout=True,
    )
    a_ptr = a_cute.iterator
    b_ptr = b_cute.iterator

    c_ptr = make_ptr(c_dtype, c.data_ptr(), cutlass.AddressSpace.gmem, assumed_align=16)
    return a_ptr, b_ptr, c_ptr, a_cute, b_cute


def construct_ab_cute_pointers_emulated_streamed(
    mnkl: Tuple[int, int, int, int],
    a_dtype: Type[cutlass.Numeric],
    b_dtype: Type[cutlass.Numeric],
    a_major: Literal["m", "k"],
    b_major: Literal["n", "k"],
    init_normal: bool = False,
    normal_mean: float = 0.0,
    normal_std: float = 1.0,
):
    """Build the kernel A/B cute tensors one batch slice at a time.

    Structurally identical to create_and_init_tensors_emulated(...) followed by
    construct_abc_cute_pointers_emulated(...): the destination buffers get the
    same shape/strides/storage dtype cutlass.torch.cute_tensor_like would
    allocate for the full operand, and are filled through the same
    cute_tensor_like + convert_cute_tensor path with the same i.i.d.
    randint(-2, 2) / normal_() value distribution.  The only difference is
    that FP32 staging uses rows * cols * 4 bytes per slice
    instead of rows * cols * l * 4 bytes for a full operand.

    :return: (a_cute, a_torch, b_cute, b_torch); the cute tensors manage the
        torch buffers (same lifetime rule as cute_tensor_like).  The caller
        must keep them alive through JitArguments.add_to_scope.
    """
    m, n, k, l = mnkl

    def _storage_dtype(cutlass_dtype: Type[cutlass.Numeric]):
        # Mirror cutlass.torch.cute_tensor_like's destination dtype rule.
        if (cutlass_dtype.is_float and cutlass_dtype.width <= 8) or (
            cutlass_dtype.is_integer and cutlass_dtype.width == 4
        ):
            return torch.uint8
        return cutlass_torch.dtype(cutlass_dtype)

    def _make_and_fill(rows: int, cols: int, cutlass_dtype, mn_major: bool):
        """Convert+pack one FP32 slice and byte-copy it into the flat packing."""
        # Logical (rows, cols, batch) view over one contiguous device buffer,
        # with the exact strides create_and_init_tensors_emulated produces for
        # the FP32 tensor: k-major -> contiguous (l, rows, cols) storage;
        # mn-major -> contiguous (l, cols, rows) storage.
        if mn_major:
            strides = (1, rows, rows * cols)
        else:
            strides = (cols, 1, rows * cols)
        # Bytes one batch occupies once full_cute.element_type is set below: the
        # batch stride is rows*cols ELEMENTS, i.e. rows*cols*width//8 bytes. For
        # sub-byte dtypes (FP4) this is smaller than the uint8 storage stride
        # rows*cols, so each slice must be written at this packed byte offset,
        # not through the (rows, cols, l) uint8 view -- otherwise batches 1..l-1
        # are written where CuTe never reads them.
        packed_slice_bytes = (rows * cols * cutlass_dtype.width) // 8
        if packed_slice_bytes % 16 != 0:
            raise RuntimeError(
                "streamed A/B construction needs 16B-aligned batch slices; got "
                f"{packed_slice_bytes} bytes per slice -- use the non-streamed "
                "construct_abc_cute_pointers_emulated path instead"
            )
        # Flat backing holds the l batches back-to-back at their packed byte
        # offsets; the strided view hands CuTe the same shape/strides/storage
        # dtype cute_tensor_like allocates for the full operand.
        backing = torch.empty(
            rows * cols * l, dtype=_storage_dtype(cutlass_dtype), device="cuda"
        )
        dst_torch = torch.as_strided(backing, (rows, cols, l), strides)
        backing_bytes = backing.view(torch.uint8)
        for li in range(l):
            # Generate one FP32 slice at a time: staging is rows*cols*4B
            # instead of l*rows*cols*4B.
            if mn_major:
                src = torch.empty(
                    (cols, rows), dtype=torch.float32, device="cuda"
                ).permute(1, 0)
            else:
                src = torch.empty((rows, cols), dtype=torch.float32, device="cuda")
            if init_normal:
                src.normal_(mean=normal_mean, std=normal_std)
            else:
                src.copy_(
                    torch.randint(
                        -2, 2, tuple(src.shape), dtype=torch.float32, device="cuda"
                    )
                )
            # cute_tensor_like already converts the slice internally and packs
            # narrow dtypes into the first packed_slice_bytes of its buffer
            # (nibble-packed for sub-byte types), so no second convert is needed.
            _dst_slice_cute, dst_slice_torch = cutlass_torch.cute_tensor_like(
                src, cutlass_dtype, is_dynamic_layout=True, assumed_align=16
            )
            # Copy the packed bytes in storage order -- a logical reshape would
            # reorder column-major (mn-major) slices -- so the copy is a pure
            # byte move, never a numerical cast into uint8 storage.
            slice_bytes = torch.as_strided(
                dst_slice_torch, (dst_slice_torch.numel(),), (1,)
            ).view(torch.uint8)
            backing_bytes[
                li * packed_slice_bytes : (li + 1) * packed_slice_bytes
            ].copy_(slice_bytes[:packed_slice_bytes])
            # Drop the view as well: it references the slice's whole storage,
            # so without this the previous slice stays alive while the next
            # round's buffers are allocated, inflating peak device memory.
            del src, _dst_slice_cute, dst_slice_torch, slice_bytes
        full_cute = from_dlpack(dst_torch, assumed_align=16)
        full_cute.element_type = cutlass_dtype
        full_cute = full_cute.mark_layout_dynamic(
            leading_dim=cutlass_torch.get_leading_dim(dst_torch)
        )
        return full_cute, dst_torch

    a_cute, a_torch = _make_and_fill(m, k, a_dtype, a_major == "m")
    b_cute, b_torch = _make_and_fill(n, k, b_dtype, b_major == "n")
    return a_cute, a_torch, b_cute, b_torch


# Compile wrapper. Extends the Blackwell `scaled_mm` with optional block-scaled
# D (SFD) output support, which is only available on the Sm107 kernel.
def scaled_mm(
    gemm_obj: Sm107BlockScaledPersistentDenseGemmKernel,
    a_dtype: Type[cutlass.Numeric],
    b_dtype: Type[cutlass.Numeric],
    c_dtype: Type[cutlass.Numeric],
    sf_dtype: Type[cutlass.Numeric],
    a_major: Literal["m", "k"],
    b_major: Literal["n", "k"],
    c_major: Literal["m", "n"],
    max_active_clusters: cutlass.Constexpr,
    stream: cuda.CUstream,
    epilogue_op: cutlass.Constexpr = lambda x: x,
    options: str = "",
    sfd_dtype: Optional[Type[cutlass.Numeric]] = None,
    sfd_vec_size: Optional[int] = None,
    norm_const_tensor: Optional[cute.Tensor] = None,
):
    # Construct CuTe Pointers
    a_ptr = make_ptr(a_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=16)
    b_ptr = make_ptr(b_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=16)
    c_ptr = make_ptr(c_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=16)
    sfa_ptr = make_ptr(sf_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=32)
    sfb_ptr = make_ptr(sf_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=32)
    sfd_ptr = (
        make_ptr(sfd_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=16)
        if sfd_dtype is not None
        else None
    )

    a_major_mode = OperandMajorMode.K if a_major == "k" else OperandMajorMode.MN
    b_major_mode = OperandMajorMode.K if b_major == "k" else OperandMajorMode.MN
    c_layout = (
        cutlass.tensor_utils.LayoutEnum.ROW_MAJOR
        if c_major == "n"
        else cutlass.tensor_utils.LayoutEnum.COL_MAJOR
    )
    # Only append the SFD trailing arguments when SFD output is requested:
    # this driver is shared with kernels (mxfp6 dense/grouped, mixed clusters)
    # whose __call__ does not take them, and passing the extra positional
    # arguments — even as None — fails signature binding for those kernels.
    sfd_args = (
        (sfd_ptr, norm_const_tensor, sfd_vec_size) if sfd_dtype is not None else ()
    )
    return cute.compile(
        gemm_obj,
        a_ptr,
        b_ptr,
        sfa_ptr,
        sfb_ptr,
        c_ptr,
        (a_major_mode, b_major_mode, c_layout),
        (cutlass.Int32(0), cutlass.Int32(0), cutlass.Int32(0), cutlass.Int32(0)),
        max_active_clusters,
        stream,
        epilogue_op,
        *sfd_args,
        options=options,
    )


def run_scaled_mm_with_emulated_dtype(
    gemm_obj: Sm107BlockScaledPersistentDenseGemmKernel,
    mnkl: Tuple[int, int, int, int],
    a_dtype: Type[cutlass.Numeric],
    b_dtype: Type[cutlass.Numeric],
    sf_dtype: Type[cutlass.Numeric],
    sf_vec_size: int,
    c_dtype: Type[cutlass.Numeric],
    a_major: Literal["m", "k"],
    b_major: Literal["n", "k"],
    c_major: Literal["m", "n"],
    mma_tiler_mn: Tuple[int, int],
    cluster_shape_mn: Tuple[int, int],
    tolerance: float = 1e-01,
    warmup_iterations: int = 0,
    iterations: int = 1,
    skip_ref_check: bool = False,
    use_cold_l2: bool = False,
    benchmark: str = "default",
    init_normal: bool = False,
    normal_mean: float = 0.0,
    normal_std: float = 1.0,
    prefetch_dist: Union[int, Literal["auto"]] = 0,
    sfd_dtype: Optional[Type[cutlass.Numeric]] = None,
    sfd_vec_size: Optional[int] = None,
    norm_const: float = 1.0,
    **kwargs,
):
    """Execute a persistent batched dense blockscaled GEMM operation on Rubin architecture with performance benchmarking (emulated dtypes).

    This function prepares input tensors, configures and launches the persistent GEMM kernel,
    optionally performs reference validation, and benchmarks the execution performance.

    :param gemm_obj: A gemm object which is created and passed along to be used
    :type gemm_obj: A gemm_obj of Sm107BlockScaledPersistentDenseGemmKernel
    :param mnkl: Problem size (M, N, K, L)
    :type mnkl: Tuple[int, int, int, int]
    :param a_dtype: Data type for input tensor A
    :type a_dtype: Type[cutlass.Numeric]
    :param b_dtype: Data type for input tensor B
    :type b_dtype: Type[cutlass.Numeric]
    :param sf_dtype: Data type for scale factor tensor
    :type sf_dtype: Type[cutlass.Numeric]
    :param sf_vec_size: Vector size for scale factor tensor
    :type sf_vec_size: int
    :param c_dtype: Data type for output tensor C
    :type c_dtype: Type[cutlass.Numeric]
    :param a_major/b_major/c_major: Memory layout of tensor A/B/C
    :type a_major/b_major/c_major: Literal["m", "n","k"]
    :param mma_tiler_mn: MMA tiling size.
    :type mma_tiler_mn: Tuple[int, int]
    :param cluster_shape_mn: Cluster shape.
    :type cluster_shape_mn: Tuple[int, int]
    :param tolerance: Tolerance value for reference validation comparison, defaults to 1e-01
    :type tolerance: float, optional
    :param warmup_iterations: Number of warmup iterations before benchmarking, defaults to 0
    :type warmup_iterations: int, optional
    :param iterations: Number of benchmark iterations to run, defaults to 1
    :type iterations: int, optional
    :param skip_ref_check: Whether to skip reference result validation, defaults to False
    :type skip_ref_check: bool, optional
    :param use_cold_l2: Whether to use circular buffer strategy to ensure cold L2 cache, defaults to False
    :type use_cold_l2: bool, optional
    :param prefetch_dist: Prefetch distance for TMA operations ("auto"=use num_ab_stage, 0=disable, >0=explicit).
    :type prefetch_dist: Union[int, Literal["auto"]], optional
    :raises RuntimeError: If CUDA GPU is not available
    :raises ValueError: If the configuration is invalid or unsupported by the kernel
    :return: Execution time of the GEMM kernel
    :rtype: float
    """
    print(f"Running {gemm_obj.__class__.__name__} test (Emulated) with:")
    print(f"mnkl: {mnkl}")
    print(
        f"A dtype: {a_dtype}, B dtype: {b_dtype}, SF dtype: {sf_dtype}, SF Vec size: {sf_vec_size}"
    )
    print(f"C dtype: {c_dtype}")
    print(f"Matrix majors - A: {a_major}, B: {b_major}, C: {c_major}")
    print(f"Mma Tiler (M, N): {mma_tiler_mn}, Cluster Shape (M, N): {cluster_shape_mn}")
    print(f"Tolerance: {tolerance}")
    print(f"Warmup iterations: {warmup_iterations}")
    print(f"Iterations: {iterations}")
    print(f"Skip reference checking: {skip_ref_check}")
    print(f"Use cold L2: {'True' if use_cold_l2 else 'False'}")
    if prefetch_dist == "auto":
        print("Prefetch distance: auto (num_ab_stage)")
    elif prefetch_dist == 0:
        print("Prefetch: Disabled")
    else:
        print(f"Prefetch distance: {prefetch_dist}")

    # Unpack parameters
    m, n, k, l = mnkl

    if not torch.cuda.is_available():
        raise RuntimeError("GPU is required to run this example!")

    torch.manual_seed(1111)

    generate_sfd = sfd_dtype is not None
    effective_sfd_vec_size = (
        (sf_vec_size if sfd_vec_size is None else sfd_vec_size)
        if generate_sfd
        else None
    )

    # Get current CUDA stream from PyTorch
    torch_stream = torch.cuda.current_stream()
    # Get the raw stream pointer as a CUstream
    current_stream = cuda.CUstream(torch_stream.cuda_stream)

    # Check if configuration can be implemented
    max_active_clusters = utils.HardwareInfo().get_max_active_clusters(
        cluster_shape_mn[0] * cluster_shape_mn[1]
    )

    # Matrix-wide norm constant (St) for SFD generation. Created before the
    # compile so the same tensor serves as compile-time argument and runtime
    # argument.
    norm_const_torch = None
    norm_const_cute = None
    if generate_sfd:
        norm_const_torch = torch.tensor(
            [norm_const], dtype=torch.float32, device="cuda"
        )
        norm_const_cute = from_dlpack(norm_const_torch)

    # Compile gemm kernel with fake tensors
    compiled_gemm = scaled_mm(
        gemm_obj,
        a_dtype,
        b_dtype,
        c_dtype,
        sf_dtype,
        a_major,
        b_major,
        c_major,
        max_active_clusters,
        current_stream,
        sfd_dtype=sfd_dtype,
        sfd_vec_size=sfd_vec_size,
        norm_const_tensor=norm_const_cute,
    )

    # Full-tensor FP32 staging of A/B costs [(m+n)*k + max(m,n)*k] * l * 4
    # device bytes at peak. Perf-only runs (skip_ref_check=True) do not use
    # the FP32 references, so when the
    # staging peak cannot fit into the currently-free device memory the
    # operands are generated and converted one batch slice at a time instead.
    # (generate_sfd keeps the classic path: its f32 C staging already assumes
    # the full budget.)
    free_bytes = torch.cuda.mem_get_info()[0]
    staging_peak_bytes = ((m + n) * k + max(m, n) * k) * l * 4
    stream_ab = (
        skip_ref_check
        and not generate_sfd
        and staging_peak_bytes > int(free_bytes * 0.8)
    )

    # Create Torch Tensors for A, scale factor A, B, scale factor B, C
    a_f32_ref, b_f32_ref, c, sfa_f32, sfb_f32 = create_and_init_tensors_emulated(
        mnkl,
        sf_vec_size,
        c_dtype,
        a_major,
        b_major,
        c_major,
        init_normal=init_normal,
        normal_mean=normal_mean,
        normal_std=normal_std,
        c_as_f32=generate_sfd,
        stream_ab=stream_ab,
        allocate_c=not stream_ab,
    )
    sfa_f32_ref, sfa_reordered, sfa_torch = create_scale_factor_tensor(
        l, m, k, sf_vec_size, sf_dtype, sfa_f32, include_ref=not skip_ref_check
    )
    sfb_f32_ref, sfb_reordered, sfb_torch = create_scale_factor_tensor(
        l, n, k, sf_vec_size, sf_dtype, sfb_f32, include_ref=not skip_ref_check
    )
    # Construct CuTe Pointers.
    # In streamed perf-only mode the benchmark loop rebuilds a full operand set
    # per workspace; building another set here would double the residency for
    # no use (the main-path pointers only feed the skipped reference check), so
    # skip it and size the cold-L2 accounting arithmetically below.
    if stream_ab:
        a_cute = a_torch = b_cute = b_torch = None
        a_ptr = b_ptr = c_ptr = None
    else:
        # Keep a_cute/b_cute alive: they own the converted A/B device buffers the
        # kernel reads from. Discarding them frees the storage, and any later
        # device allocation (e.g. the packed C tensor) may reuse and clobber it.
        a_ptr, b_ptr, c_ptr, a_cute, b_cute = construct_abc_cute_pointers_emulated(
            a_f32_ref,
            b_f32_ref,
            c,
            a_dtype,
            b_dtype,
            c_dtype,
        )

    sfd_torch = None
    sfd_ptr = None
    c_cute = None
    if generate_sfd:
        # Narrow output: pack C via a cute tensor (f32 staging in `c`)
        c_cute, c_cute_torch = cutlass_torch.cute_tensor_like(
            c.cpu(),
            c_dtype,
            is_dynamic_layout=True,
            assumed_align=16,
        )
        c_ptr = c_cute.iterator
        sfd_torch, sfd_ptr = create_sfd_output_tensor(
            l, m, n, effective_sfd_vec_size, sfd_dtype
        )

    def launch_gemm():
        if generate_sfd:
            compiled_gemm(
                a_ptr,
                b_ptr,
                sfa_reordered.iterator,
                sfb_reordered.iterator,
                c_ptr,
                (m, n, k, l),
                current_stream,
                sfd_ptr,
                norm_const_cute,
            )
        else:
            compiled_gemm(
                a_ptr,
                b_ptr,
                sfa_reordered.iterator,
                sfb_reordered.iterator,
                c_ptr,
                (m, n, k, l),
                current_stream,
            )

    # Compute reference result
    if not skip_ref_check:
        # Execute kernel once for reference checking
        launch_gemm()

        res_a = torch.einsum("mkl,mkl->mkl", a_f32_ref, sfa_f32_ref.cuda())
        res_b = torch.einsum("nkl,nkl->nkl", b_f32_ref, sfb_f32_ref.cuda())
        ref = torch.einsum("mkl,nkl->mnl", res_a, res_b)

        if generate_sfd:
            torch.cuda.synchronize()
            sf_n = ceil_div(n, effective_sfd_vec_size)

            # Reference SFD and SFD-rescaled output. Computed on CPU: exp2 /
            # log2 on CUDA tensors go through torch's jiterator (nvrtc), which
            # may not support bring-up architectures.
            sfd_ref, d_ref_f32 = compute_sfd_reference(
                ref.cpu(),
                effective_sfd_vec_size,
                sfd_dtype,
                c_dtype,
                norm_const=norm_const,
            )

            # Quantize the rescaled reference through c_dtype (f32 -> c -> f32)
            d_ref_narrow_ = torch.empty(
                (l, m, n), dtype=torch.uint8, device="cuda"
            ).permute(1, 2, 0)
            d_ref_narrow = from_dlpack(
                d_ref_narrow_, assumed_align=16
            ).mark_layout_dynamic(leading_dim=1)
            d_ref_narrow.element_type = c_dtype
            d_ref_device = (
                d_ref_f32.permute(2, 0, 1).contiguous().permute(1, 2, 0).cuda()
            )
            d_ref_tensor = from_dlpack(
                d_ref_device, assumed_align=16
            ).mark_layout_dynamic(leading_dim=1)
            cute.testing.convert(d_ref_tensor, d_ref_narrow)
            cute.testing.convert(d_ref_narrow, d_ref_tensor)

            # Kernel output C -> f32 for comparison
            c_f32_check_ = torch.zeros(
                (l, m, n), dtype=torch.float32, device="cuda"
            ).permute(1, 2, 0)
            cute.testing.convert(
                c_cute,
                from_dlpack(c_f32_check_, assumed_align=16).mark_layout_dynamic(
                    leading_dim=1
                ),
            )
            # Kernel SFD (atom layout bytes) -> f32 -> MKL order. Decoded on
            # CPU (exp2 goes through torch's jiterator, unavailable on
            # bring-up architectures).
            sfd_kernel_f32_mma = decode_sfd_bytes_to_f32(sfd_torch.cpu(), sfd_dtype)
            sfd_kernel_mkl = (
                torch.zeros((l, m, sf_n), dtype=torch.float32).permute(1, 2, 0).cpu()
            )
            cvt_sf_M32x4xrm_K4xrk_L_to_MKL(
                from_dlpack(sfd_kernel_f32_mma),
                from_dlpack(sfd_kernel_mkl),
            )

            debug_dump = os.environ.get("SFD_DEBUG_DUMP", "")
            if debug_dump:
                torch.save(
                    {
                        "c_kernel_f32": c_f32_check_.cpu(),
                        "d_ref_f32_quant": d_ref_device.cpu(),
                        "d_ref_f32_raw": d_ref_f32.cpu(),
                        "ref_f32": ref.cpu(),
                        "sfd_kernel_mkl": sfd_kernel_mkl,
                        "sfd_ref": sfd_ref.cpu(),
                        "sfd_bytes_mma": sfd_torch.cpu(),
                    },
                    debug_dump,
                )
                print(f"[SFD-DEBUG] tensors dumped to {debug_dump}")

            # Compare SFD first: the output rescale depends on it, so an SFD
            # mismatch is the more fundamental signal.
            torch.testing.assert_close(
                sfd_kernel_mkl, sfd_ref.cpu(), atol=tolerance, rtol=tolerance
            )
            torch.testing.assert_close(
                c_f32_check_.cpu(), d_ref_device.cpu(), atol=tolerance, rtol=tolerance
            )
        else:
            c_ref = ref.to(dtype=cutlass_torch.dtype(c_dtype))
            torch.testing.assert_close(c, c_ref, atol=tolerance, rtol=tolerance)

    if benchmark == "none":
        return 0

    def generate_inputs():
        # Create Torch Tensors for A, scale factor A, B, scale factor B, C
        a_f32_ref, b_f32_ref, c, sfa_f32, sfb_f32 = create_and_init_tensors_emulated(
            mnkl,
            sf_vec_size,
            c_dtype,
            a_major,
            b_major,
            c_major,
            init_normal=init_normal,
            normal_mean=normal_mean,
            normal_std=normal_std,
            c_as_f32=generate_sfd,
            stream_ab=stream_ab,
        )
        _, sfa_reordered, sfa_torch = create_scale_factor_tensor(
            l, m, k, sf_vec_size, sf_dtype, sfa_f32, include_ref=not skip_ref_check
        )
        _, sfb_reordered, sfb_torch = create_scale_factor_tensor(
            l, n, k, sf_vec_size, sf_dtype, sfb_f32, include_ref=not skip_ref_check
        )
        # Construct CuTe Pointers
        if stream_ab:
            a_cute, a_torch, b_cute, b_torch = (
                construct_ab_cute_pointers_emulated_streamed(
                    mnkl,
                    a_dtype,
                    b_dtype,
                    a_major,
                    b_major,
                    init_normal=init_normal,
                    normal_mean=normal_mean,
                    normal_std=normal_std,
                )
            )
            a_ptr = a_cute.iterator
            b_ptr = b_cute.iterator
            c_ptr = make_ptr(
                c_dtype, c.data_ptr(), cutlass.AddressSpace.gmem, assumed_align=16
            )
            scope_tensors = [
                a_cute,
                b_cute,
                a_torch,
                b_torch,
                sfa_reordered,
                sfb_reordered,
                c,
            ]
        else:
            a_ptr, b_ptr, c_ptr, a_cute, b_cute = construct_abc_cute_pointers_emulated(
                a_f32_ref,
                b_f32_ref,
                c,
                a_dtype,
                b_dtype,
                c_dtype,
            )

            scope_tensors = [
                a_f32_ref,
                b_f32_ref,
                sfa_reordered,
                sfb_reordered,
                c,
                a_cute,
                b_cute,
            ]
        if generate_sfd:
            c_cute_ws, c_cute_ws_torch = cutlass_torch.cute_tensor_like(
                c.cpu(),
                c_dtype,
                is_dynamic_layout=True,
                assumed_align=16,
            )
            c_ptr = c_cute_ws.iterator
            sfd_torch_ws, sfd_ptr_ws = create_sfd_output_tensor(
                l, m, n, effective_sfd_vec_size, sfd_dtype
            )
            norm_const_torch_ws = torch.tensor(
                [norm_const], dtype=torch.float32, device="cuda"
            )
            norm_const_cute_ws = from_dlpack(norm_const_torch_ws)
            scope_tensors += [
                c_cute_ws,
                c_cute_ws_torch,
                sfd_torch_ws,
                norm_const_torch_ws,
                norm_const_cute_ws,
            ]
            jit_args = cutlass.testing.JitArguments(
                a_ptr,
                b_ptr,
                sfa_reordered.iterator,
                sfb_reordered.iterator,
                c_ptr,
                (m, n, k, l),
                current_stream,
                sfd_ptr_ws,
                norm_const_cute_ws,
            )
        else:
            jit_args = cutlass.testing.JitArguments(
                a_ptr,
                b_ptr,
                sfa_reordered.iterator,
                sfb_reordered.iterator,
                c_ptr,
                (m, n, k, l),
                current_stream,
            )
        # Keep references to external variables (e.g., Torch tensors when taking a view)
        jit_args.add_to_scope(scope_tensors)
        return jit_args

    workspace_count = 1
    if use_cold_l2:
        if stream_ab:
            # The outer reference tensors do not exist in streamed perf mode;
            # size the workspace arithmetically (uint8 for width<=8 floats and
            # int4, matching cute_tensor_like's storage rule).
            def _storage_elem_bytes(dt):
                if (dt.is_float and dt.width <= 8) or (
                    dt.is_integer and dt.width == 4
                ):
                    return 1
                return dt.width // 8

            compute_workspace_bytes = (
                m * k * l * _storage_elem_bytes(a_dtype)
                + n * k * l * _storage_elem_bytes(b_dtype)
                + m * n * l * _storage_elem_bytes(c_dtype)
            )
        else:
            compute_workspace_bytes = (
                a_f32_ref.numel() * a_f32_ref.element_size()
                + b_f32_ref.numel() * b_f32_ref.element_size()
                + c.numel() * c.element_size()
            )
        one_workspace_bytes = (
            compute_workspace_bytes
            + sfa_torch.numel() * sfa_torch.element_size()
            + sfb_torch.numel() * sfb_torch.element_size()
        )
        workspace_count = cutlass.testing.get_workspace_count(
            one_workspace_bytes, warmup_iterations, iterations
        )

    exec_time = cutlass.testing.benchmark(
        compiled_gemm,
        workspace_generator=generate_inputs,
        workspace_count=workspace_count,
        stream=current_stream,
        warmup_iterations=warmup_iterations,
        iterations=iterations,
        use_cupti=benchmark == "cupti",
    )

    return exec_time  # Return execution time in microseconds


def run(
    mnkl: Tuple[int, int, int, int],
    a_dtype: Type[cutlass.Numeric],
    b_dtype: Type[cutlass.Numeric],
    sf_dtype: Type[cutlass.Numeric],
    sf_vec_size: int,
    c_dtype: Type[cutlass.Numeric],
    a_major: Literal["m", "k"],
    b_major: Literal["n", "k"],
    c_major: Literal["m", "n"],
    mma_tiler: Tuple[int, int, int],
    mma_inst_shape: Tuple[int, int, int],
    cluster_shape_mn: Tuple[int, int],
    swizzle_size: int = 1,
    raster_order: Literal["m", "n"] = "m",
    scheduler: str = "static_persistent",
    tolerance: float = 1e-01,
    warmup_iterations: int = 0,
    iterations: int = 1,
    skip_ref_check: bool = False,
    use_cold_l2: bool = False,
    benchmark: str = "default",
    init_normal: bool = False,
    normal_mean: float = 0.0,
    normal_std: float = 1.0,
    prefetch_dist: Union[int, Literal["auto"]] = 0,
    sfd_dtype: Optional[Type[cutlass.Numeric]] = None,
    sfd_vec_size: Optional[int] = None,
    norm_const: float = 1.0,
    **kwargs,
):
    """
    Execute the appropriate GEMM function based on dtype.
    """
    scheduler_map = {
        "static_persistent": StaticPersistentTileScheduler,
        "clc_dynamic_persistent": ClcDynamicPersistentTileScheduler,
    }
    scheduler_type = scheduler_map.get(scheduler, StaticPersistentTileScheduler)

    # Skip unsupported testcase
    if not Sm107BlockScaledPersistentDenseGemmKernel.can_implement(
        mnkl,
        a_dtype,
        b_dtype,
        sf_dtype,
        c_dtype,
        a_major,
        b_major,
        c_major,
        sf_vec_size,
        mma_tiler,
        mma_inst_shape,
        cluster_shape_mn,
        sfd_dtype=sfd_dtype,
        sfd_vec_size=sfd_vec_size,
    ):
        m, n, k, l = mnkl
        raise testing.CantImplementError(
            (
                f"Unsupported testcase a_dtype: {a_dtype}, b_dtype: {b_dtype}, sf_dtype: {sf_dtype}, "
                f"sf_vec_size: {sf_vec_size}, c_dtype: {c_dtype}, "
                f"sfd_dtype: {sfd_dtype}, sfd_vec_size: {sfd_vec_size}, "
                f"mma_tiler: {mma_tiler}, mma_inst_shape: {mma_inst_shape}, "
                f"cluster_shape: {cluster_shape_mn}, "
                f"mnkl: ({m}, {n}, {k}, {l}), "
                f"a_major: {a_major}, b_major: {b_major}, c_major: {c_major}"
            )
        )

    m, n, k, l = mnkl
    gemm = Sm107BlockScaledPersistentDenseGemmKernel(
        sf_vec_size,
        mma_inst_shape,
        mma_tiler,
        cluster_shape_mn,
        prefetch_dist,
        swizzle_size,
        raster_order,
        scheduler_type,
    )

    exec_time = run_scaled_mm_with_emulated_dtype(
        gemm,
        mnkl,
        a_dtype,
        b_dtype,
        sf_dtype,
        sf_vec_size,
        c_dtype,
        a_major,
        b_major,
        c_major,
        mma_tiler,
        cluster_shape_mn,
        tolerance,
        warmup_iterations,
        iterations,
        skip_ref_check,
        use_cold_l2,
        benchmark,
        init_normal,
        normal_mean,
        normal_std,
        prefetch_dist,
        sfd_dtype=sfd_dtype,
        sfd_vec_size=sfd_vec_size,
        norm_const=norm_const,
    )

    print(f"[DSL INFO] Execution time: {exec_time} microseconds per iteration")
    return exec_time


def prepare_parser():
    def parse_comma_separated_ints(s: str) -> Tuple[int, ...]:
        try:
            return tuple(int(x.strip()) for x in s.split(","))
        except ValueError:
            raise argparse.ArgumentTypeError(
                "Invalid format. Expected comma-separated integers."
            )

    parser = argparse.ArgumentParser(
        description="Example of Rubin (Sm107) Dense Persistent BlockScaled GEMM."
    )

    parser.add_argument(
        "--mnkl",
        type=parse_comma_separated_ints,
        default=(512, 256, 256, 1),
        help="mnkl dimensions (comma-separated)",
    )
    parser.add_argument(
        "--mma_tiler",
        type=parse_comma_separated_ints,
        default=(128, 128, 256),
        help="Mma tile shape (M, N, K) (comma-separated)",
    )
    parser.add_argument(
        "--mma_inst_shape",
        type=parse_comma_separated_ints,
        default=(128, 128, 128),
        help="Mma inst shape (M, N, K) (comma-separated)",
    )
    parser.add_argument(
        "--cluster_shape_mn",
        type=parse_comma_separated_ints,
        default=(1, 1),
        help="Cluster shape (comma-separated)",
    )
    parser.add_argument("--a_dtype", type=cutlass.dtype, default=cutlass.Float4E2M1FN)
    parser.add_argument("--b_dtype", type=cutlass.dtype, default=cutlass.Float4E2M1FN)
    parser.add_argument("--sf_dtype", type=cutlass.dtype, default=cutlass.Float8E8M0FNU)
    parser.add_argument("--sf_vec_size", type=int, default=16)
    parser.add_argument("--c_dtype", type=cutlass.dtype, default=cutlass.Float16)
    parser.add_argument(
        "--sfd_dtype",
        type=cutlass.dtype,
        default=None,
        help="Scale factor dtype for block-scaled D output (enables SFD generation)",
    )
    parser.add_argument(
        "--sfd_vec_size",
        type=int,
        default=None,
        help="Scale factor vector size for block-scaled D output (defaults to sf_vec_size)",
    )
    parser.add_argument(
        "--norm_const",
        type=float,
        default=1.0,
        help="Global normalization constant applied to SFD computation (1.0 for MX formats)",
    )
    parser.add_argument("--a_major", choices=["k", "m"], type=str, default="k")
    parser.add_argument("--b_major", choices=["k", "n"], type=str, default="k")
    parser.add_argument("--c_major", choices=["n", "m"], type=str, default="n")
    parser.add_argument(
        "--tolerance", type=float, default=1e-01, help="Tolerance for validation"
    )
    parser.add_argument(
        "--warmup_iterations", type=int, default=0, help="Warmup iterations"
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=1,
        help="Number of iterations to run the kernel",
    )
    parser.add_argument(
        "--skip_ref_check", action="store_true", help="Skip reference checking"
    )
    parser.add_argument(
        "--use_cold_l2",
        action="store_true",
        default=False,
        help="Use circular buffer tensor sets to ensure L2 cold cache",
    )
    parser.add_argument(
        "--benchmark",
        type=str,
        default="default",
        choices=["cupti", "default", "none"],
        help="Benchmark the kernel with cupti or default (cutlass.testing.benchmark) or none",
    )
    parser.add_argument(
        "--init_normal",
        action="store_true",
        help="Use normal distribution for tensor initialization instead of random integers",
    )
    parser.add_argument(
        "--normal_mean",
        type=float,
        default=0.0,
        help="Mean for normal distribution initialization",
    )
    parser.add_argument(
        "--normal_std",
        type=float,
        default=1.0,
        help="Standard deviation for normal distribution initialization",
    )
    parser.add_argument(
        "--swizzle_size",
        type=int,
        default=1,
        help="Swizzling size in the unit of cluster for improving L2 cache hit rate",
    )
    parser.add_argument(
        "--raster_order",
        type=str,
        choices=["m", "n"],
        default="m",
        help="Rasterization order of clusters",
    )
    parser.add_argument(
        "--prefetch_dist",
        type=lambda v: "auto" if v == "auto" else int(v),
        default=0,
        help="Prefetch distance for TMA operations (default: 0=disable, 'auto'=use num_ab_stage, >0=explicit distance)",
    )
    parser.add_argument(
        "--scheduler",
        type=str,
        choices=["static_persistent", "clc_dynamic_persistent"],
        default="static_persistent",
        help="Tile scheduler type: static_persistent (default) or clc_dynamic_persistent (CLC-based)",
    )
    return parser


if __name__ == "__main__":
    parser = prepare_parser()
    args = parser.parse_args()

    if len(args.mnkl) != 4:
        parser.error("--mnkl must contain exactly 4 values")

    if len(args.mma_tiler) != 3:
        parser.error("--mma_tiler must contain exactly 3 values (M, N, K)")

    if len(args.mma_inst_shape) != 3:
        parser.error("--mma_inst_shape must contain exactly 3 values (M, N, K)")

    if len(args.cluster_shape_mn) != 2:
        parser.error("--cluster_shape_mn must contain exactly 2 values")

    print("[DSL INFO] Compiling Rubin Persistent Dense Blockscaled GEMM with:")
    print(
        f"[DSL INFO] A dtype: {args.a_dtype}, B dtype: {args.b_dtype}, C dtype: {args.c_dtype}"
    )
    print(f"[DSL INFO] SF dtype: {args.sf_dtype}, SF vector size: {args.sf_vec_size}")
    print(
        f"[DSL INFO] Matrix majors - A: {args.a_major}, B: {args.b_major}, C: {args.c_major}"
    )
    print(f"[DSL INFO] Mma Tiler (M, N, K): {args.mma_tiler}")
    print(f"[DSL INFO] Mma inst shape (M, N, K): {args.mma_inst_shape}")
    print(
        f"[DSL INFO] B-reuse feature is {'enabled' if args.mma_tiler[0] // args.mma_inst_shape[0] == 2 else 'disabled'}"
    )
    print(f"[DSL INFO] Cluster Shape (M, N): {args.cluster_shape_mn}")
    print(f"[DSL INFO] Swizzle Size: {args.swizzle_size}")
    print(f"[DSL INFO] Raster Order: {args.raster_order}")
    print(f"[DSL INFO] Scheduler: {args.scheduler}")
    # Execute GEMM with appropriate function based on dtype
    run(
        args.mnkl,
        args.a_dtype,
        args.b_dtype,
        args.sf_dtype,
        args.sf_vec_size,
        args.c_dtype,
        args.a_major,
        args.b_major,
        args.c_major,
        args.mma_tiler,
        args.mma_inst_shape,
        args.cluster_shape_mn,
        args.swizzle_size,
        args.raster_order,
        args.scheduler,
        args.tolerance,
        args.warmup_iterations,
        args.iterations,
        args.skip_ref_check,
        args.use_cold_l2,
        args.benchmark,
        args.init_normal,
        args.normal_mean,
        args.normal_std,
        args.prefetch_dist,
        sfd_dtype=args.sfd_dtype,
        sfd_vec_size=args.sfd_vec_size,
        norm_const=args.norm_const,
    )
    print("PASS")
