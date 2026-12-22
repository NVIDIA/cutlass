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
from functools import partial
from types import SimpleNamespace
from typing import Tuple, Type, Union, Literal

import cuda.bindings.driver as cuda
import torch

import cutlass
import cutlass.cute as cute
from cutlass import testing
from cutlass.cute.runtime import make_ptr
from cutlass.cute.nvgpu import cpasync, tcgen05, OperandMajorMode
from cutlass.cute.nvgpu.tcgen05.mma import CollectorOp
import cutlass.torch as cutlass_torch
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

from helpers.cuda_utils import get_hardware_info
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
    sys.path.insert(0, os.path.join(current_dir, "../../.."))
    sys.path.insert(0, os.path.join(current_dir, "../../../.."))

from rubin.kernel.blockscaled_gemm.dense_blockscaled_gemm_persistent import (
    Sm107BlockScaledPersistentDenseGemmKernel,
    create_and_init_tensors_emulated,
    create_scale_factor_tensor,
    construct_abc_cute_pointers_emulated,
    construct_ab_cute_pointers_emulated_streamed,
)


"""
This example provides an implementation of the SM107 batched dense blockscaled GEMM kernel, please note that the APIs and implementation details related to this kernel may change in future releases.

The primary goal of this example, compared to the one in examples/cute/rubin/kernel/blockscaled_gemm/dense_blockscaled_gemm_persistent.py,
is around the usage of mixed cluster launches: If there are not enough resources to schedule a cluster with 
preferred_cluster_shape_mn, then a fallback_cluster_shape_mn is used.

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
    - Support persistent tile scheduling to better overlap memory load/store with mma between tiles,
      with either a static schedule or CLC (Cluster Launch Control) dynamic scheduling
      (--scheduler clc_dynamic_persistent), where running clusters steal unlaunched work
      via CLC queries for near-perfect load balancing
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

    python dense_blockscaled_gemm_persistent_mixed_clusters.py                  \
        --a_dtype Float4E2M1FN --b_dtype Float4E2M1FN                           \
        --sf_dtype Float8E8M0FNU --sf_vec_size 32                               \
        --c_dtype Float16                                                       \
        --mma_tiler 256,128,256 --mma_inst_shape 128,128,128                    \
        --preferred_cluster_shape_mn 4,2                                        \
        --fallback_cluster_shape_mn 2,1                                         \
        --mnkl 8192,8192,1024,1

Constraints:
* Supported input data types: mxf8, nvf4
  see detailed valid dtype combinations in below Sm107BlockScaledPersistentDenseGemmMixedClustersKernel class documentation
* Mma tiler M must be 128, 256 or 512, MMA instruction shape M can be 128 or 256
* Mma tiler N and MMA instruction shape N must be 64/128/192/256
* B-reuse feature is enabled if (MMA tiler M // MMA instruction shape M) == 2
* Cluster shape M/N must be positive and power of 2, total cluster size <= 16
* Cluster shape M must be multiple of 2 if Mma instruction shape M is 256 (.2CTA)
* The contiguous dimension of A/B/C tensors must be at least 16 bytes aligned,
  i.e, number of elements is a multiple of 16 and 32 for Float8 and Float4, respectively.
"""


class Sm107BlockScaledPersistentDenseGemmMixedClustersKernel(
    Sm107BlockScaledPersistentDenseGemmKernel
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
    :param scheduler_type: Tile scheduler class; StaticPersistentTileScheduler (default)
        or ClcDynamicPersistentTileScheduler for CLC dynamic scheduling
    :type scheduler_type: Type

    :note: Supported combinations of A/B data types, SF data typs and SF vector size:
        - MXF8: A/B: Float8E5M2/Float8E4M3FN + SF: Float8E8M0FNU + sf_vec_size: 32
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
        >>> gemm = Sm107BlockScaledPersistentDenseGemmMixedClustersKernel(
        ...     sf_vec_size=16,
        ...     mma_inst_shape=(128,128,128),
        ...     mma_tiler=(256, 128, 256),
        ...     preferred_cluster_shape_mn=(4, 2),
        ...     fallback_cluster_shape_mn=(2, 1)
        ... )
        >>> gemm = cute.compile(
        ...     a_ptr,
        ...     b_ptr,
        ...     sfa_ptr,
        ...     sfb_ptr,
        ...     c_ptr,
        ...     layouts,
        ...     problem_mnkl,
        ...     preferred_max_cluster_size,
        ...     fallback_max_cluster_size,
        ...     stream,
        ...     epilogue_op
        ... )
        >>> gemm(
        ...     a_tensor,
        ...     b_tensor,
        ...     sfa_tensor,
        ...     sfb_tensor,
        ...     c_tensor,
        ...     preferred_max_active_clusters,
        ...     fallback_max_active_clusters,
        ...     stream
        ... )
    """

    def __init__(
        self,
        sf_vec_size: int,
        mma_inst_shape: Tuple[int, int, int],
        mma_tiler: Tuple[int, int, int],
        preferred_cluster_shape_mn: Tuple[int, int],
        fallback_cluster_shape_mn: Tuple[int, int],
        prefetch_dist: Union[int, Literal["auto"]] = 0,
        swizzle_size: int = 1,
        raster_order: Literal["m", "n"] = "m",
        scheduler_type: Type = None,
    ):
        super().__init__(
            sf_vec_size,
            mma_inst_shape,
            mma_tiler,
            preferred_cluster_shape_mn,
            prefetch_dist,
            swizzle_size,
            raster_order,
            scheduler_type=scheduler_type,
        )

        # Providing explicit cluster shapes for preferred and fallback
        self.preferred_cluster_shape_mn = preferred_cluster_shape_mn
        self.fallback_cluster_shape_mn = fallback_cluster_shape_mn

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
        self.preferred_cluster_layout_vmnk = cute.tiled_divide(
            cute.make_layout((*self.preferred_cluster_shape_mn, 1)),
            (tiled_mma.thr_id.shape,),
        )
        self.preferred_cluster_layout_sfb_vmnk = cute.tiled_divide(
            cute.make_layout((*self.preferred_cluster_shape_mn, 1)),
            (tiled_mma_sfb.thr_id.shape,),
        )

        self.fallback_cluster_layout_vmnk = cute.tiled_divide(
            cute.make_layout((*self.fallback_cluster_shape_mn, 1)),
            (tiled_mma.thr_id.shape,),
        )
        self.fallback_cluster_layout_sfb_vmnk = cute.tiled_divide(
            cute.make_layout((*self.fallback_cluster_shape_mn, 1)),
            (tiled_mma_sfb.thr_id.shape,),
        )

        # Compute number of multicast CTAs for A/B
        self.num_preferred_mcast_ctas_a = cute.size(
            self.preferred_cluster_layout_vmnk.shape[2]
        )
        self.num_preferred_mcast_ctas_b = cute.size(
            self.preferred_cluster_layout_vmnk.shape[1]
        )
        self.is_preferred_a_mcast = self.num_preferred_mcast_ctas_a > 1
        self.is_preferred_b_mcast = self.num_preferred_mcast_ctas_b > 1

        self.num_fallback_mcast_ctas_a = cute.size(
            self.fallback_cluster_layout_vmnk.shape[2]
        )
        self.num_fallback_mcast_ctas_b = cute.size(
            self.fallback_cluster_layout_vmnk.shape[1]
        )
        self.is_fallback_a_mcast = self.num_fallback_mcast_ctas_a > 1
        self.is_fallback_b_mcast = self.num_fallback_mcast_ctas_b > 1

        # Compute epilogue subtile
        self.epi_tile = sm107_utils.compute_epilogue_tile_shape(
            tiled_mma.op,
            self.cta_tile_shape_mnk,
            self.use_2cta_instrs,
            self.c_layout,
            self.c_dtype,
        )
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
        # addresses are expressed as (row << 16) | col, which in CuTe are expressed
        # as an affine transformation row * (1<<16) + col, which can be seen as a CuTe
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
        preferred_max_active_clusters: cutlass.Constexpr,
        fallback_max_active_clusters: cutlass.Constexpr,
        stream: cuda.CUstream,
        epilogue_op: cutlass.Constexpr = lambda x: x,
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
        :param preferred_max_active_clusters: Maximum number of preferred active clusters
        :type preferred_max_active_clusters: cutlass.Constexpr
        :param fallback_max_active_clusters: Maximum number of fallback active clusters
        :type fallback_max_active_clusters: cutlass.Constexpr
        :param stream: CUDA stream for asynchronous execution
        :type stream: cuda.CUstream
        :param epilogue_op: Optional elementwise lambda function to apply to the output tensor
        :type epilogue_op: cutlass.Constexpr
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
        a_smem_layout = cute.select(
            self.a_smem_layout_staged,
            mode=list(range(cute.rank(self.a_smem_layout_staged) - 1)),
        )
        tma_atom_a, tma_tensor_a = cute.nvgpu.make_tiled_tma_atom_A(
            sm100_utils.cluster_shape_to_tma_atom_A(
                self.preferred_cluster_shape_mn, tiled_mma.thr_id
            ),
            a_tensor,
            a_smem_layout,
            self.mma_tiler,
            tiled_mma,
            self.preferred_cluster_layout_vmnk.shape,
        )
        tma_atom_a_fallback, tma_tensor_a_fallback = cute.nvgpu.make_tiled_tma_atom_A(
            sm100_utils.cluster_shape_to_tma_atom_A(
                self.fallback_cluster_shape_mn, tiled_mma.thr_id
            ),
            a_tensor,
            a_smem_layout,
            self.mma_tiler,
            tiled_mma,
            self.fallback_cluster_layout_vmnk.shape,
        )

        # Setup TMA load for B
        b_smem_layout = cute.select(
            self.b_smem_layout_staged,
            mode=list(range(cute.rank(self.b_smem_layout_staged) - 1)),
        )
        tma_atom_b, tma_tensor_b = cute.nvgpu.make_tiled_tma_atom_B(
            sm100_utils.cluster_shape_to_tma_atom_B(
                self.preferred_cluster_shape_mn, tiled_mma.thr_id
            ),
            b_tensor,
            b_smem_layout,
            self.mma_tiler,
            tiled_mma,
            self.preferred_cluster_layout_vmnk.shape,
        )

        tma_atom_b_fallback, tma_tensor_b_fallback = cute.nvgpu.make_tiled_tma_atom_B(
            sm100_utils.cluster_shape_to_tma_atom_B(
                self.fallback_cluster_shape_mn, tiled_mma.thr_id
            ),
            b_tensor,
            b_smem_layout,
            self.mma_tiler,
            tiled_mma,
            self.fallback_cluster_layout_vmnk.shape,
        )

        # Setup TMA load for SFA
        sfa_smem_layout = cute.slice_(
            self.sfa_smem_layout_staged, (None, None, None, 0)
        )
        tma_atom_sfa, tma_tensor_sfa = cute.nvgpu.make_tiled_tma_atom_A(
            sm100_utils.cluster_shape_to_tma_atom_A(
                self.preferred_cluster_shape_mn, tiled_mma.thr_id
            ),
            sfa_tensor,
            sfa_smem_layout,
            self.mma_tiler,
            tiled_mma,
            self.preferred_cluster_layout_vmnk.shape,
            internal_type=cutlass.Int16,
        )

        tma_atom_sfa_fallback, tma_tensor_sfa_fallback = (
            cute.nvgpu.make_tiled_tma_atom_A(
                sm100_utils.cluster_shape_to_tma_atom_A(
                    self.fallback_cluster_shape_mn, tiled_mma.thr_id
                ),
                sfa_tensor,
                sfa_smem_layout,
                self.mma_tiler,
                tiled_mma,
                self.fallback_cluster_layout_vmnk.shape,
                internal_type=cutlass.Int16,
            )
        )

        # Setup TMA load for SFB
        sfb_smem_layout = cute.slice_(
            self.sfb_smem_layout_staged, (None, None, None, 0)
        )
        tma_atom_sfb, tma_tensor_sfb = cute.nvgpu.make_tiled_tma_atom_B(
            sm100_utils.cluster_shape_to_tma_atom_SFB(
                self.preferred_cluster_shape_mn, tiled_mma.thr_id
            ),
            sfb_tensor,
            sfb_smem_layout,
            self.mma_tiler_sfb,
            tiled_mma_sfb,
            self.preferred_cluster_layout_sfb_vmnk.shape,
            internal_type=cutlass.Int16,
        )

        tma_atom_sfb_fallback, tma_tensor_sfb_fallback = (
            cute.nvgpu.make_tiled_tma_atom_B(
                sm100_utils.cluster_shape_to_tma_atom_SFB(
                    self.fallback_cluster_shape_mn, tiled_mma.thr_id
                ),
                sfb_tensor,
                sfb_smem_layout,
                self.mma_tiler_sfb,
                tiled_mma_sfb,
                self.fallback_cluster_layout_sfb_vmnk.shape,
                internal_type=cutlass.Int16,
            )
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
        tma_atom_c, tma_tensor_c = cpasync.make_tiled_tma_atom(
            cpasync.CopyBulkTensorTileS2GOp(),
            c_tensor,
            epi_smem_layout,
            self.epi_tile,
        )

        # Compute grid size
        self.tile_sched_params, self.fallback_tile_sched_params, grid = (
            self._compute_grid(
                c_tensor,
                self.cta_tile_shape_mnk,
                self.preferred_cluster_shape_mn,
                self.fallback_cluster_shape_mn,
                preferred_max_active_clusters,
                fallback_max_active_clusters,
            )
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
        self.mixed_cluster_kernel(
            tiled_mma,
            tiled_mma_sfb,
            (tma_atom_a, tma_atom_a_fallback),
            (tma_tensor_a, tma_tensor_a_fallback),
            (tma_atom_b, tma_atom_b_fallback),
            (tma_tensor_b, tma_tensor_b_fallback),
            (tma_atom_sfa, tma_atom_sfa_fallback),
            (tma_tensor_sfa, tma_tensor_sfa_fallback),
            (tma_atom_sfb, tma_atom_sfb_fallback),
            (tma_tensor_sfb, tma_tensor_sfb_fallback),
            tma_atom_c,
            tma_tensor_c,
            (self.preferred_cluster_layout_vmnk, self.fallback_cluster_layout_vmnk),
            (
                self.preferred_cluster_layout_sfb_vmnk,
                self.fallback_cluster_layout_sfb_vmnk,
            ),
            self.a_smem_layout_staged,
            self.b_smem_layout_staged,
            self.sfa_smem_layout_staged,
            self.sfb_smem_layout_staged,
            self.tCtSFA_layout,
            self.tCtSFB_layout,
            self.c_smem_layout_staged,
            self.epi_tile,
            self.tile_sched_params,
            self.fallback_tile_sched_params,
            epilogue_op,
        ).launch(
            grid=grid,
            block=[self.threads_per_cta, 1, 1],
            cluster=(*self.preferred_cluster_shape_mn, 1),
            fallback_cluster=(*self.fallback_cluster_shape_mn, 1),
            stream=stream,
            min_blocks_per_mp=1,
            smem_merge_branch_allocs=True,
        )
        return

    # GPU device kernel with preferred & fallback cluster sizes.
    @cute.kernel
    def mixed_cluster_kernel(
        self,
        tiled_mma: cute.TiledMma,
        tiled_mma_sfb: cute.TiledMma,
        tma_atom_a: Tuple[cute.CopyAtom, cute.CopyAtom],
        mA_mkl: Tuple[cute.Tensor, cute.Tensor],
        tma_atom_b: Tuple[cute.CopyAtom, cute.CopyAtom],
        mB_nkl: Tuple[cute.Tensor, cute.Tensor],
        tma_atom_sfa: Tuple[cute.CopyAtom, cute.CopyAtom],
        mSFA_mkl: Tuple[cute.Tensor, cute.Tensor],
        tma_atom_sfb: Tuple[cute.CopyAtom, cute.CopyAtom],
        mSFB_nkl: Tuple[cute.Tensor, cute.Tensor],
        tma_atom_c: cute.CopyAtom,
        mC_mnl: cute.Tensor,
        cluster_layout_vmnk: Tuple[cute.Layout, cute.Layout],
        cluster_layout_sfb_vmnk: Tuple[cute.Layout, cute.Layout],
        a_smem_layout_staged: cute.ComposedLayout,
        b_smem_layout_staged: cute.ComposedLayout,
        sfa_smem_layout_staged: cute.Layout,
        sfb_smem_layout_staged: cute.Layout,
        tCtSFA_layout: cute.Layout,
        tCtSFB_layout: cute.Layout,
        c_smem_layout_staged: Union[cute.Layout, cute.ComposedLayout],
        epi_tile: cute.Tile,
        tile_sched_params,
        fallback_tile_sched_params,
        epilogue_op: cutlass.Constexpr,
    ):
        """
        GPU device kernel performing the Persistent batched GEMM computation.

        This kernel implements mixed cluster shapes, meaning that it tries to launch with
        the preferred_cluster_shape_mn as its priority, but if at runtime, there is not enough
        resources available to do so, it then uses the fallback_cluster_shape_mn
        """

        # Get cluster coordinates to determine if this is a preferred cluster
        cbdim_x, cbdim_y, cbdim_z = cute.arch.block_in_cluster_dim()
        is_preferred_cluster = (
            cbdim_x == self.preferred_cluster_shape_mn[0]
            and cbdim_y == self.preferred_cluster_shape_mn[1]
            and cbdim_z == 1
        )

        # mega-kernel approach has 2 mutually exclusive code branches, only one path runs per launch,
        # specify `smem_merge_branch_allocs=True` at launch to enables shared memory reuse between two paths
        if is_preferred_cluster:
            self.kernel_impl(
                tiled_mma,
                tiled_mma_sfb,
                tma_atom_a[0],
                mA_mkl[0],
                tma_atom_b[0],
                mB_nkl[0],
                tma_atom_sfa[0],
                mSFA_mkl[0],
                tma_atom_sfb[0],
                mSFB_nkl[0],
                tma_atom_c,
                mC_mnl,
                cluster_layout_vmnk[0],
                cluster_layout_sfb_vmnk[0],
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
                self.preferred_cluster_shape_mn,
                self.is_preferred_a_mcast,
                self.is_preferred_b_mcast,
            )
        else:
            self.kernel_impl(
                tiled_mma,
                tiled_mma_sfb,
                tma_atom_a[1],
                mA_mkl[1],
                tma_atom_b[1],
                mB_nkl[1],
                tma_atom_sfa[1],
                mSFA_mkl[1],
                tma_atom_sfb[1],
                mSFB_nkl[1],
                tma_atom_c,
                mC_mnl,
                cluster_layout_vmnk[1],
                cluster_layout_sfb_vmnk[1],
                a_smem_layout_staged,
                b_smem_layout_staged,
                sfa_smem_layout_staged,
                sfb_smem_layout_staged,
                tCtSFA_layout,
                tCtSFB_layout,
                c_smem_layout_staged,
                epi_tile,
                fallback_tile_sched_params,
                epilogue_op,
                self.fallback_cluster_shape_mn,
                self.is_fallback_a_mcast,
                self.is_fallback_b_mcast,
            )

    def _compute_grid(
        self,
        c: cute.Tensor,
        cta_tile_shape_mnk: Tuple[int, int, int],
        preferred_cluster_shape_mn: Tuple[int, int],
        fallback_cluster_shape_mn: Tuple[int, int],
        preferred_max_active_clusters: cutlass.Constexpr,
        fallback_max_active_clusters: cutlass.Constexpr,
    ) -> Tuple[
        PersistentTileSchedulerParams,
        Tuple[int, int, int],
    ]:
        """Use persistent tile scheduler to compute the grid size for the output tensor C.

        :param c: The output tensor C
        :type c: cute.Tensor
        :param cta_tile_shape_mnk: The shape (M, N, K) of the CTA tile.
        :type cta_tile_shape_mnk: tuple[int, int, int]
        :param preferred_cluster_shape_mn: Shape of each cluster in M, N dimensions.
        :type preferred_cluster_shape_mn: tuple[int, int]
        :param fallback_cluster_shape_mn: Shape of each cluster in M, N dimensions.
        :type fallback_cluster_shape_mn: tuple[int, int]
        :param preferred_max_active_clusters: Maximum number of preferred active clusters.
        :type preferred_max_active_clusters: cutlass.Constexpr
        :param fallback_max_active_clusters: Maximum number of fallback active clusters.
        :type fallback_max_active_clusters: cutlass.Constexpr

        :return: A tuple containing:
            - preferred_tile_sched_params: Parameters for the preferred persistent tile scheduler.
            - grid: Grid shape for kernel launch.
        :rtype: Tuple[
            PersistentTileSchedulerParams,
            tuple[int, int, int]
        ]
        """
        c_shape = cute.slice_(cta_tile_shape_mnk, (None, None, 0))
        gc = cute.zipped_divide(c, tiler=c_shape)
        num_ctas_mnl = gc[(0, (None, None, None))].shape

        # CLC dynamic scheduling: launch the full tile grid (one CTA per output
        # tile, rounded up to the preferred cluster shape); running clusters
        # steal unlaunched work via CLC queries. Each cluster-shape branch gets
        # scheduler params built with its own cluster shape so that
        # cta_id_in_cluster and rasterization match the runtime cluster.
        raster_along_m = self.raster_order == "m"
        if self.use_clc_dynamic_scheduler:
            preferred_tile_sched_params = ClcDynamicPersistentTileSchedulerParams(
                num_ctas_mnl,
                (*preferred_cluster_shape_mn, 1),
                self.swizzle_size,
                raster_along_m,
            )
            fallback_tile_sched_params = ClcDynamicPersistentTileSchedulerParams(
                num_ctas_mnl,
                (*fallback_cluster_shape_mn, 1),
                self.swizzle_size,
                raster_along_m,
            )
            grid = ClcDynamicPersistentTileScheduler.get_grid_shape(
                preferred_tile_sched_params
            )
            return (
                preferred_tile_sched_params,
                fallback_tile_sched_params,
                grid,
            )

        # Note that the grid calculation here is only valid for a static persistent
        # tile scheduler.

        # Tile scheduler and grid shape for the preferred cluster
        preferred_cluster_shape_mnl = (*preferred_cluster_shape_mn, 1)

        preferred_tile_sched_params = PersistentTileSchedulerParams(
            num_ctas_mnl, preferred_cluster_shape_mnl, self.swizzle_size, raster_along_m
        )
        preferred_grid = StaticPersistentTileScheduler.get_grid_shape(
            preferred_tile_sched_params, preferred_max_active_clusters
        )

        # Tile scheduler and grid shape for the fallback cluster
        fallback_cluster_shape_mnl = (*fallback_cluster_shape_mn, 1)

        fallback_tile_sched_params = PersistentTileSchedulerParams(
            num_ctas_mnl, fallback_cluster_shape_mnl, self.swizzle_size, raster_along_m
        )
        fallback_grid = StaticPersistentTileScheduler.get_grid_shape(
            fallback_tile_sched_params, fallback_max_active_clusters
        )

        # Align preferred grid to cluster shape
        preferred_grid = cute.round_up(preferred_grid, preferred_cluster_shape_mnl)

        # Compute max preferred clusters: total blocks <= fallback total,
        # and is multiple of cluster size
        preferred_cluster_size_mn = (
            preferred_cluster_shape_mn[0] * preferred_cluster_shape_mn[1]
        )
        max_ctas_for_fallback_cluster = (
            fallback_grid[0] * fallback_grid[1] * fallback_grid[2]
        )
        # Use floor division (not ceil_div) to compute max preferred cluster count.
        # The preferred cluster total CTA count must not exceed the fallback total,
        # otherwise when the division is not exact, the extra partial wave of
        # preferred clusters may force the hardware to schedule one additional wave,
        # causing significant performance regression.

        # It is possible to end up with a small problem size where
        # max_ctas_for_fallback_cluster < preferred_cluster_size_mn, which leads to
        # max_preferred_cluster_count being zero; in this case, we
        # cannot even fill a single wave, and so we are not concerned with performance
        # implications rather we choose to still be able to execute properly instead of
        # erroring out.
        max_preferred_cluster_count = cutlass.max(
            1, max_ctas_for_fallback_cluster // preferred_cluster_size_mn
        )
        preferred_grid = (
            preferred_grid[0],
            preferred_grid[1],
            max_preferred_cluster_count,
        )

        # The static scheduler uses the preferred params in both branches
        # (tile assignment is CTA-linear over the same launch grid).
        return (
            preferred_tile_sched_params,
            preferred_tile_sched_params,
            preferred_grid,
        )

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
        preferred_cluster_shape_mn: Tuple[int, int],
        fallback_cluster_shape_mn: Tuple[int, int],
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
        :param preferred_cluster_shape_mn: The (ClusterM, ClusterN) shape of the CTA cluster
        :type preferred_cluster_shape_mn: Tuple[int, int]
        :param fallback_cluster_shape_mn: The (ClusterM, ClusterN) shape of the CTA cluster
        :type fallback_cluster_shape_mn: Tuple[int, int]
        :return: True if the gemm can be implemented, False otherwise
        :rtype: bool
        """

        try:
            # Most can_implement rules are the same with the base kernel
            # (with preferred_cluster_shape_mn as its cluster shape)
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
                preferred_cluster_shape_mn,
            ):
                return False

            if (
                fallback_cluster_shape_mn[0] % (2 if mma_inst_shape[0] == 256 else 1)
                != 0
            ):
                raise testing.CantImplementError(
                    f"Invalid fallback cluster shape for a 2CTA MMA, fallback_cluster_shape_m: {fallback_cluster_shape_mn[0]}"
                )

            # Check preferred is multiple of fallback
            if (
                preferred_cluster_shape_mn[0] % fallback_cluster_shape_mn[0] != 0
                or preferred_cluster_shape_mn[1] % fallback_cluster_shape_mn[1] != 0
            ):
                raise testing.CantImplementError(
                    f"Preferred cluster shape {preferred_cluster_shape_mn} must be "
                    f"integer multiple of fallback cluster shape {fallback_cluster_shape_mn}"
                )

        except testing.CantImplementError as e:
            print(f"[DSL ERROR] CantImplementError: {e}")
            return False
        return True


def _create_benchmark_args(
    *,
    a_dtype,
    a_major,
    b_dtype,
    b_major,
    c_dtype,
    c_major,
    current_stream,
    init_normal,
    mnkl,
    normal_mean,
    normal_std,
    sf_dtype,
    sf_vec_size,
    skip_ref_check,
    stream_ab,
):
    m, n, k, batch = mnkl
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
        stream_ab=stream_ab,
    )

    _, sfa_reordered, sfa_torch = create_scale_factor_tensor(
        batch, m, k, sf_vec_size, sf_dtype, sfa_f32, include_ref=not skip_ref_check
    )
    _, sfb_reordered, sfb_torch = create_scale_factor_tensor(
        batch, n, k, sf_vec_size, sf_dtype, sfb_f32, include_ref=not skip_ref_check
    )
    # Construct CuTe Pointers
    if stream_ab:
        a_cute, a_torch, b_cute, b_torch = construct_ab_cute_pointers_emulated_streamed(
            mnkl,
            a_dtype,
            b_dtype,
            a_major,
            b_major,
            init_normal=init_normal,
            normal_mean=normal_mean,
            normal_std=normal_std,
        )
        a_ptr = a_cute.iterator
        b_ptr = b_cute.iterator
        c_ptr = make_ptr(
            c_dtype, c.data_ptr(), cutlass.AddressSpace.gmem, assumed_align=16
        )
        scope_tensors = [a_cute, b_cute, a_torch, b_torch]
    else:
        a_ptr, b_ptr, c_ptr, a_cute, b_cute = construct_abc_cute_pointers_emulated(
            a_f32_ref,
            b_f32_ref,
            c,
            a_dtype,
            b_dtype,
            c_dtype,
        )
        scope_tensors = [a_f32_ref, b_f32_ref, a_cute, b_cute]

    jit_args = cutlass.testing.JitArguments(
        a_ptr,
        b_ptr,
        sfa_reordered.iterator,
        sfb_reordered.iterator,
        c_ptr,
        (m, n, k, batch),
        current_stream,
    )
    # Keep references to external variables (e.g., Torch tensors when taking a view)
    jit_args.add_to_scope(
        [sfa_reordered, sfb_reordered, sfa_torch, sfb_torch, c] + scope_tensors
    )
    return jit_args


def _storage_elem_bytes(dt):
    if (dt.is_float and dt.width <= 8) or (dt.is_integer and dt.width == 4):
        return 1
    return dt.width // 8


def _resolve_config(
    gemm_obj: Sm107BlockScaledPersistentDenseGemmMixedClustersKernel,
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
    preferred_cluster_shape_mn: Tuple[int, int],
    fallback_cluster_shape_mn: Tuple[int, int],
    tolerance: float = 1e-01,
    warmup_iterations: int = 0,
    iterations: int = 1,
    skip_ref_check: bool = False,
    use_cold_l2: bool = False,
    init_normal: bool = False,
    normal_mean: float = 0.0,
    normal_std: float = 1.0,
    prefetch_dist: Union[int, Literal["auto"]] = 0,
    *,
    benchmark: str = "default",
    **kwargs,
):
    hardware_info = get_hardware_info()
    preferred_max_active_clusters = hardware_info.get_max_active_clusters(
        preferred_cluster_shape_mn[0] * preferred_cluster_shape_mn[1]
    )
    fallback_max_active_clusters = hardware_info.get_max_active_clusters(
        fallback_cluster_shape_mn[0] * fallback_cluster_shape_mn[1]
    )

    a_major_mode = OperandMajorMode.K if a_major == "k" else OperandMajorMode.MN
    b_major_mode = OperandMajorMode.K if b_major == "k" else OperandMajorMode.MN
    c_layout = (
        cutlass.tensor_utils.LayoutEnum.ROW_MAJOR
        if c_major == "n"
        else cutlass.tensor_utils.LayoutEnum.COL_MAJOR
    )
    return SimpleNamespace(
        a_dtype=a_dtype,
        a_major=a_major,
        a_major_mode=a_major_mode,
        b_dtype=b_dtype,
        b_major=b_major,
        b_major_mode=b_major_mode,
        benchmark=benchmark,
        c_dtype=c_dtype,
        c_layout=c_layout,
        c_major=c_major,
        fallback_cluster_shape_mn=fallback_cluster_shape_mn,
        fallback_max_active_clusters=fallback_max_active_clusters,
        gemm_obj=gemm_obj,
        init_normal=init_normal,
        iterations=iterations,
        kwargs=kwargs,
        mma_tiler_mn=mma_tiler_mn,
        mnkl=mnkl,
        normal_mean=normal_mean,
        normal_std=normal_std,
        preferred_cluster_shape_mn=preferred_cluster_shape_mn,
        preferred_max_active_clusters=preferred_max_active_clusters,
        prefetch_dist=prefetch_dist,
        sf_dtype=sf_dtype,
        sf_vec_size=sf_vec_size,
        skip_ref_check=skip_ref_check,
        tolerance=tolerance,
        use_cold_l2=use_cold_l2,
        warmup_iterations=warmup_iterations,
    )


def _compile_kernel(params):
    from cutlass.cute.runtime import make_fake_stream

    current_stream = make_fake_stream()

    a_ptr = make_ptr(params.a_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=16)
    b_ptr = make_ptr(params.b_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=16)
    c_ptr = make_ptr(params.c_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=16)
    sfa_ptr = make_ptr(params.sf_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=32)
    sfb_ptr = make_ptr(params.sf_dtype, 0, cutlass.AddressSpace.gmem, assumed_align=32)

    compiled_gemm = cute.compile(
        params.gemm_obj,
        a_ptr,
        b_ptr,
        sfa_ptr,
        sfb_ptr,
        c_ptr,
        (params.a_major_mode, params.b_major_mode, params.c_layout),
        (cutlass.Int32(0), cutlass.Int32(0), cutlass.Int32(0), cutlass.Int32(0)),
        params.preferred_max_active_clusters,
        params.fallback_max_active_clusters,
        current_stream,
        lambda x: x,
    )
    return compiled_gemm


def _create_workspace(params):
    if params.benchmark not in ("default", "cupti", "none"):
        raise ValueError(f"Unsupported benchmark mode: {params.benchmark}")

    print(f"Running {params.gemm_obj.__class__.__name__} test (Emulated) with:")
    print(f"mnkl: {params.mnkl}")
    print(
        f"A dtype: {params.a_dtype}, B dtype: {params.b_dtype}, SF dtype: {params.sf_dtype}, SF Vec size: {params.sf_vec_size}"
    )
    print(f"C dtype: {params.c_dtype}")
    print(
        f"Matrix majors - A: {params.a_major}, B: {params.b_major}, C: {params.c_major}"
    )
    print(f"Mma Tiler (M, N): {params.mma_tiler_mn}")
    print(f"Preferred cluster Shape (M, N): {params.preferred_cluster_shape_mn}")
    print(f"Fallback cluster Shape (M, N): {params.fallback_cluster_shape_mn}")
    print(f"Tolerance: {params.tolerance}")
    print(f"Warmup iterations: {params.warmup_iterations}")
    print(f"Iterations: {params.iterations}")
    print(f"Skip reference checking: {params.skip_ref_check}")
    print(f"Use cold L2: {'True' if params.use_cold_l2 else 'False'}")
    if params.prefetch_dist == "auto":
        print("Prefetch distance: auto (num_ab_stage)")
    elif params.prefetch_dist == 0:
        print("Prefetch: Disabled")
    else:
        print(f"Prefetch distance: {params.prefetch_dist}")

    # Unpack parameters
    m, n, k, batch = params.mnkl

    if not torch.cuda.is_available():
        raise RuntimeError("GPU is required to run this example!")

    torch.manual_seed(1111)

    # Get current CUDA stream from PyTorch
    torch_stream = torch.cuda.current_stream()
    # Get the raw stream pointer as a CUstream
    current_stream = cuda.CUstream(torch_stream.cuda_stream)

    # Full-tensor FP32 staging of A/B costs [(m+n)*k + max(m,n)*k] * batch * 4
    # device bytes at peak. Perf-only runs (skip_ref_check=True) do not use
    # the FP32 references, so when the staging peak cannot fit
    # into the currently-free memory, the operands are generated and converted
    # one batch slice at a time instead (byte-identical destination buffers;
    # only the staging is streamed).
    free_bytes = torch.cuda.mem_get_info()[0]
    staging_peak_bytes = ((m + n) * k + max(m, n) * k) * batch * 4
    stream_ab = params.skip_ref_check and staging_peak_bytes > int(free_bytes * 0.8)

    # Create Torch Tensors for A, scale factor A, B, scale factor B, C
    a_f32_ref, b_f32_ref, c, sfa_f32, sfb_f32 = create_and_init_tensors_emulated(
        params.mnkl,
        params.sf_vec_size,
        params.c_dtype,
        params.a_major,
        params.b_major,
        params.c_major,
        init_normal=params.init_normal,
        normal_mean=params.normal_mean,
        normal_std=params.normal_std,
        stream_ab=stream_ab,
        allocate_c=True,
    )

    sfa_f32_ref, sfa_reordered, sfa_torch = create_scale_factor_tensor(
        batch,
        m,
        k,
        params.sf_vec_size,
        params.sf_dtype,
        sfa_f32,
        include_ref=not params.skip_ref_check,
    )
    sfb_f32_ref, sfb_reordered, sfb_torch = create_scale_factor_tensor(
        batch,
        n,
        k,
        params.sf_vec_size,
        params.sf_dtype,
        sfb_f32,
        include_ref=not params.skip_ref_check,
    )
    # Streamed mode still prepares a complete workspace.
    # The workspace owns both the CuTe views and their Torch storage.
    a_torch = b_torch = None
    if stream_ab:
        a_cute, a_torch, b_cute, b_torch = construct_ab_cute_pointers_emulated_streamed(
            params.mnkl,
            params.a_dtype,
            params.b_dtype,
            params.a_major,
            params.b_major,
            init_normal=params.init_normal,
            normal_mean=params.normal_mean,
            normal_std=params.normal_std,
        )
        a_ptr = a_cute.iterator
        b_ptr = b_cute.iterator
        c_ptr = make_ptr(
            params.c_dtype, c.data_ptr(), cutlass.AddressSpace.gmem, assumed_align=16
        )
    else:
        a_ptr, b_ptr, c_ptr, a_cute, b_cute = construct_abc_cute_pointers_emulated(
            a_f32_ref,
            b_f32_ref,
            c,
            params.a_dtype,
            params.b_dtype,
            params.c_dtype,
        )
    launch_args = (
        a_ptr,
        b_ptr,
        sfa_reordered.iterator,
        sfb_reordered.iterator,
        c_ptr,
        (m, n, k, batch),
        current_stream,
    )

    # Save scalar benchmark sizing before releasing the initial workspace.
    workspace_count = 1
    if params.use_cold_l2:
        if stream_ab:
            # Streamed inputs have no FP32 references. Account for the storage
            # allocated by cute_tensor_like for each operand.
            compute_workspace_bytes = (
                m * k * batch * _storage_elem_bytes(params.a_dtype)
                + n * k * batch * _storage_elem_bytes(params.b_dtype)
                + m * n * batch * _storage_elem_bytes(params.c_dtype)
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
            one_workspace_bytes, params.warmup_iterations, params.iterations
        )
    return {
        "launch_args": launch_args,
        "storage": SimpleNamespace(
            a_cute=a_cute,
            a_torch=a_torch,
            b_cute=b_cute,
            b_torch=b_torch,
            c=c,
            current_stream=current_stream,
            sfa_reordered=sfa_reordered,
            sfa_torch=sfa_torch,
            sfb_reordered=sfb_reordered,
            sfb_torch=sfb_torch,
            stream_ab=stream_ab,
            torch_stream=torch_stream,
        ),
        "reference": SimpleNamespace(
            a_f32_ref=a_f32_ref,
            b_f32_ref=b_f32_ref,
            sfa_f32=sfa_f32,
            sfa_f32_ref=sfa_f32_ref,
            sfb_f32=sfb_f32,
            sfb_f32_ref=sfb_f32_ref,
        ),
        "workspace_count": workspace_count,
        "metadata": params,
    }


def _verify_output(executable, tensors, params):
    storage = tensors["storage"]
    references = tensors["reference"]

    # Compute reference result
    if not params.skip_ref_check:
        res_a = torch.einsum(
            "mkl,mkl->mkl", references.a_f32_ref, references.sfa_f32_ref.cuda()
        )
        res_b = torch.einsum(
            "nkl,nkl->nkl", references.b_f32_ref, references.sfb_f32_ref.cuda()
        )
        ref = torch.einsum("mkl,nkl->mnl", res_a, res_b)
        c_ref = ref.to(dtype=cutlass_torch.dtype(params.c_dtype))

        torch.testing.assert_close(
            storage.c, c_ref, atol=params.tolerance, rtol=params.tolerance
        )

    storage.torch_stream.synchronize()


def _benchmark(executable, tensors, params):
    current_stream = tensors["storage"].current_stream
    stream_ab = tensors["storage"].stream_ab
    workspace_count = tensors["workspace_count"]
    if params.benchmark == "none":
        return 0

    # _verify_output synchronized the initial launch. Release its tensors
    # before allocating the benchmark workspaces.
    tensors.clear()
    return cutlass.testing.benchmark(
        executable,
        workspace_generator=partial(
            _create_benchmark_args,
            a_dtype=params.a_dtype,
            a_major=params.a_major,
            b_dtype=params.b_dtype,
            b_major=params.b_major,
            c_dtype=params.c_dtype,
            c_major=params.c_major,
            current_stream=current_stream,
            init_normal=params.init_normal,
            mnkl=params.mnkl,
            normal_mean=params.normal_mean,
            normal_std=params.normal_std,
            sf_dtype=params.sf_dtype,
            sf_vec_size=params.sf_vec_size,
            skip_ref_check=params.skip_ref_check,
            stream_ab=stream_ab,
        ),
        workspace_count=workspace_count,
        stream=current_stream,
        warmup_iterations=params.warmup_iterations,
        iterations=params.iterations,
        use_cupti=params.benchmark == "cupti",
    )


def _make_dynamic_gemm(
    mnkl,
    a_dtype,
    b_dtype,
    c_dtype,
    sf_vec_size,
    mma_tiler,
    mma_inst_shape,
    preferred_cluster_shape_mn,
    fallback_cluster_shape_mn,
    prefetch_dist=0,
    scheduler="static_persistent",
    swizzle_size=1,
    raster_order="m",
    **kwargs,
):
    scheduler_map = {
        "static_persistent": StaticPersistentTileScheduler,
        "clc_dynamic_persistent": ClcDynamicPersistentTileScheduler,
    }
    scheduler_type = scheduler_map.get(scheduler, StaticPersistentTileScheduler)

    return Sm107BlockScaledPersistentDenseGemmMixedClustersKernel(
        sf_vec_size,
        mma_inst_shape,
        mma_tiler,
        preferred_cluster_shape_mn,
        fallback_cluster_shape_mn,
        prefetch_dist,
        swizzle_size,
        raster_order,
        scheduler_type,
    )


def _resolve_dynamic_arguments(_gemm_obj=None, **cfg):
    """Resolve aliases and defaults without retaining runtime inputs."""
    gemm = _gemm_obj if _gemm_obj is not None else _make_dynamic_gemm(**cfg)
    mma_tiler_mn = (
        cfg["mma_tiler_mn"] if "mma_tiler_mn" in cfg else tuple(cfg["mma_tiler"][:2])
    )
    return {
        "gemm_obj": gemm,
        "mnkl": cfg["mnkl"],
        "a_dtype": cfg["a_dtype"],
        "b_dtype": cfg["b_dtype"],
        "sf_dtype": cfg["sf_dtype"],
        "sf_vec_size": cfg["sf_vec_size"],
        "c_dtype": cfg["c_dtype"],
        "a_major": cfg["a_major"],
        "b_major": cfg["b_major"],
        "c_major": cfg["c_major"],
        "mma_tiler_mn": mma_tiler_mn,
        "preferred_cluster_shape_mn": cfg["preferred_cluster_shape_mn"],
        "fallback_cluster_shape_mn": cfg["fallback_cluster_shape_mn"],
        "tolerance": cfg.get("tolerance", 0.1),
        "warmup_iterations": cfg.get("warmup_iterations", 0),
        "iterations": cfg.get("iterations", 1),
        "skip_ref_check": cfg.get("skip_ref_check", False),
        "use_cold_l2": cfg.get("use_cold_l2", False),
        "init_normal": cfg.get("init_normal", False),
        "normal_mean": cfg.get("normal_mean", 0.0),
        "normal_std": cfg.get("normal_std", 1.0),
        "prefetch_dist": cfg.get("prefetch_dist", 0),
        "benchmark": cfg.get("benchmark", "default"),
    }


def compile(_gemm_obj=None, **cfg):  # noqa: A001
    """Compile with dynamic M, N, K and batch dimensions without allocating inputs."""
    return _compile_kernel(
        _resolve_config(**_resolve_dynamic_arguments(_gemm_obj=_gemm_obj, **cfg))
    )


def prepare_tensors(**cfg):
    """Prepare launch arguments and keep their backing tensors alive."""
    return _create_workspace(_resolve_config(**_resolve_dynamic_arguments(**cfg)))


def run(executable, tensors, stream):
    """Launch the compiled GEMM once on the supplied stream."""
    args = list(tensors["launch_args"])
    args[-1] = stream
    return executable(*args)


def run_scaled_mm_with_emulated_dtype(
    gemm_obj: Sm107BlockScaledPersistentDenseGemmMixedClustersKernel,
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
    preferred_cluster_shape_mn: Tuple[int, int],
    fallback_cluster_shape_mn: Tuple[int, int],
    tolerance: float = 1e-01,
    warmup_iterations: int = 0,
    iterations: int = 1,
    skip_ref_check: bool = False,
    use_cold_l2: bool = False,
    init_normal: bool = False,
    normal_mean: float = 0.0,
    normal_std: float = 1.0,
    prefetch_dist: Union[int, Literal["auto"]] = 0,
    *,
    benchmark: str = "default",
    **kwargs,
):
    """Execute a persistent batched dense blockscaled GEMM operation on Rubin architecture with performance benchmarking (emulated dtypes).

    This function prepares input tensors, configures and launches the persistent GEMM kernel,
    optionally performs reference validation, and benchmarks the execution performance.

    :param gemm_obj: A gemm object which is created and passed along to be used
    :type gemm_obj: A gemm_obj of Sm107BlockScaledPersistentDenseGemmMixedClustersKernel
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
    :param preferred_cluster_shape_mn: Preferred cluster shape.
    :type preferred_cluster_shape_mn: Tuple[int, int]
    :param fallback_cluster_shape_mn: Fallback cluster shape.
    :type fallback_cluster_shape_mn: Tuple[int, int]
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
    :param benchmark: Benchmark mode: "default", "cupti", or "none"
    :type benchmark: str, optional
    :param prefetch_dist: Prefetch distance for TMA operations (default is 0=disable, "auto"=use num_ab_stage, >0=explicit).
    :type prefetch_dist: Union[int, Literal["auto"]], optional
    :raises RuntimeError: If CUDA GPU is not available
    :raises ValueError: If the configuration is invalid or unsupported by the kernel
    :return: Execution time of the GEMM kernel
    :rtype: float
    """
    cfg = locals()
    gemm_obj = cfg.pop("gemm_obj")
    cfg.update(cfg.pop("kwargs"))
    executable = compile(_gemm_obj=gemm_obj, **cfg)
    tensors = prepare_tensors(_gemm_obj=gemm_obj, **cfg)
    run(executable, tensors, tensors["launch_args"][-1])
    _verify_output(executable, tensors, tensors["metadata"])
    return _benchmark(executable, tensors, tensors["metadata"])


def run_dynamic_standalone(**cfg):
    """Run the dynamic-MNK path without the conservative concrete-shape gate."""
    return run_scaled_mm_with_emulated_dtype(**_resolve_dynamic_arguments(**cfg))


def run_standalone(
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
    preferred_cluster_shape_mn: Tuple[int, int],
    fallback_cluster_shape_mn: Tuple[int, int],
    tolerance: float = 1e-01,
    warmup_iterations: int = 0,
    iterations: int = 1,
    skip_ref_check: bool = False,
    use_cold_l2: bool = False,
    init_normal: bool = False,
    normal_mean: float = 0.0,
    normal_std: float = 1.0,
    prefetch_dist: Union[int, Literal["auto"]] = 0,
    scheduler: str = "static_persistent",
    swizzle_size: int = 1,
    raster_order: Literal["m", "n"] = "m",
    *,
    benchmark: str = "default",
    **kwargs,
):
    """Check the concrete problem shape and run the standalone GEMM."""
    gemm = _make_dynamic_gemm(
        mnkl=mnkl,
        a_dtype=a_dtype,
        b_dtype=b_dtype,
        c_dtype=c_dtype,
        sf_vec_size=sf_vec_size,
        mma_tiler=mma_tiler,
        mma_inst_shape=mma_inst_shape,
        preferred_cluster_shape_mn=preferred_cluster_shape_mn,
        fallback_cluster_shape_mn=fallback_cluster_shape_mn,
        prefetch_dist=prefetch_dist,
        scheduler=scheduler,
        swizzle_size=swizzle_size,
        raster_order=raster_order,
    )

    # Skip unsupported testcase
    if not gemm.can_implement(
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
        preferred_cluster_shape_mn,
        fallback_cluster_shape_mn,
    ):
        m, n, k, l = mnkl
        raise testing.CantImplementError(
            (
                f"Unsupported testcase a_dtype: {a_dtype}, b_dtype: {b_dtype}, sf_dtype: {sf_dtype}, "
                f"sf_vec_size: {sf_vec_size}, c_dtype: {c_dtype}, "
                f"mma_tiler: {mma_tiler}, mma_inst_shape: {mma_inst_shape}, "
                f"preferred_cluster_shape: {preferred_cluster_shape_mn}, "
                f"fallback_cluster_shape: {fallback_cluster_shape_mn}, "
                f"mnkl: ({m}, {n}, {k}, {l}), "
                f"a_major: {a_major}, b_major: {b_major}, c_major: {c_major}"
            )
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
        mma_tiler[:2],
        preferred_cluster_shape_mn,
        fallback_cluster_shape_mn,
        tolerance,
        warmup_iterations,
        iterations,
        skip_ref_check,
        use_cold_l2,
        init_normal,
        normal_mean,
        normal_std,
        prefetch_dist,
        benchmark=benchmark,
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
        "--preferred_cluster_shape_mn",
        type=parse_comma_separated_ints,
        default=(1, 1),
        help="Cluster shape (comma-separated)",
    )
    parser.add_argument(
        "--fallback_cluster_shape_mn",
        type=parse_comma_separated_ints,
        default=(1, 1),
        help="Cluster shape (comma-separated)",
    )
    parser.add_argument("--a_dtype", type=cutlass.dtype, default=cutlass.Float4E2M1FN)
    parser.add_argument("--b_dtype", type=cutlass.dtype, default=cutlass.Float4E2M1FN)
    parser.add_argument("--sf_dtype", type=cutlass.dtype, default=cutlass.Float8E8M0FNU)
    parser.add_argument("--sf_vec_size", type=int, default=16)
    parser.add_argument("--c_dtype", type=cutlass.dtype, default=cutlass.Float16)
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
        "--prefetch_dist",
        type=lambda v: "auto" if v == "auto" else int(v),
        default=0,
        help="Prefetch distance for TMA operations (default: 0=disable, 'auto'=use num_ab_stage, >0=explicit distance)",
    )
    parser.add_argument(
        "--benchmark",
        choices=["default", "cupti", "none"],
        default="default",
        help="Benchmark mode",
    )
    parser.add_argument(
        "--scheduler",
        type=str,
        choices=["static_persistent", "clc_dynamic_persistent"],
        default="static_persistent",
        help="Tile scheduler type: static_persistent (default) or clc_dynamic_persistent (CLC-based)",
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

    if len(args.preferred_cluster_shape_mn) != 2:
        parser.error("--preferred_cluster_shape_mn must contain exactly 2 values")

    if len(args.fallback_cluster_shape_mn) != 2:
        parser.error("--fallback_cluster_shape_mn must contain exactly 2 values")

    print(
        "[DSL INFO] Compiling Rubin Persistent Dense Blockscaled GEMM with mixed clusters:"
    )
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
    print(
        f"[DSL INFO] Preferred cluster Shape (M, N): {args.preferred_cluster_shape_mn}"
    )
    print(f"[DSL INFO] Fallback cluster Shape (M, N): {args.fallback_cluster_shape_mn}")
    print(f"[DSL INFO] Scheduler: {args.scheduler}")
    print(
        f"[DSL INFO] Swizzle size: {args.swizzle_size}, Raster order: {args.raster_order}"
    )

    # Execute GEMM with appropriate function based on dtype
    run_standalone(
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
        args.preferred_cluster_shape_mn,
        args.fallback_cluster_shape_mn,
        args.tolerance,
        args.warmup_iterations,
        args.iterations,
        args.skip_ref_check,
        args.use_cold_l2,
        args.init_normal,
        args.normal_mean,
        args.normal_std,
        args.prefetch_dist,
        args.scheduler,
        args.swizzle_size,
        args.raster_order,
        benchmark=args.benchmark,
    )
    print("PASS")
