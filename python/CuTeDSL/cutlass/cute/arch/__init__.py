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

from .constants import *
from .elect import *
from .features import *
from .mbar import *
from .nvvm_wrappers import *
from .smem import *
from .tmem import *
from .numeric_conversion import *
from .clc import *

import cutlass.cutlass_dsl as cutlass_dsl
from cutlass.base_dsl import Arch

# __all__ is required here for documentation generation
__all__ = [
    #
    # features.py
    #
    "supports_report_valid",
    "supports_pzo_convert",
    #
    # elect.py
    #
    "make_warp_uniform",
    "elect_one",
    #
    # mbar.py
    #
    "mbarrier_init",
    "mbarrier_init_fence",
    "mbarrier_arrive_and_expect_tx",
    "mbarrier_expect_tx",
    "mbarrier_wait",
    "mbarrier_try_wait",
    "mbarrier_conditional_try_wait",
    "mbarrier_arrive",
    "mbarrier_v1_init",
    "mbarrier_try_wait_primary",
    "mbarrier_wait_primary",
    "mbarrier_test_wait_primary",
    "mbarrier_try_wait_conditional",
    "mbarrier_wait_conditional",
    "mbarrier_test_wait",
    "cp_async_mbarrier_arrive_noinc",
    #
    # nvvm_wrappers.py
    #
    "lane_idx",
    "linear_thread_idx",
    "warp_idx",
    "physical_warp_id",
    "thread_idx",
    "block_dim",
    "block_idx",
    "grid_dim",
    "cluster_idx",
    "cluster_dim",
    "cluster_size",
    "block_in_cluster_idx",
    "block_in_cluster_dim",
    "block_idx_in_cluster",
    "dynamic_smem_size",
    "shuffle_sync",
    "shuffle_sync_up",
    "shuffle_sync_down",
    "shuffle_sync_bfly",
    "movmatrix_trans",
    "barrier",
    "barrier_arrive",
    "sync_threads",
    "sync_warp",
    "fence_acq_rel_cta",
    "fence_acq_rel_cluster",
    "fence_acq_rel_gpu",
    "fence_acq_rel_sys",
    "cp_async_commit_group",
    "cp_async_wait_group",
    "cp_async_bulk_commit_group",
    "cp_async_bulk_wait_group",
    "cluster_wait",
    "cluster_arrive",
    "cluster_arrive_relaxed",
    "vote_ballot_sync",
    "vote_any_sync",
    "vote_all_sync",
    "vote_uni_sync",
    "warp_redux_sync",
    "warp_reduction",
    "atomic_max_float32",  # Deprecated: use atomic_fmax
    "atomic_fmax",
    "atomic_fmin",
    "atomic_add",
    "atomic_and",
    "atomic_or",
    "atomic_xor",
    "atomic_max",
    "atomic_min",
    "atomic_exch",
    "atomic_cas",
    "store",
    "load",
    "red",
    "popc",
    "fence_proxy",
    "fence_view_async_tmem_load",
    "fence_view_async_tmem_store",
    "fence_view_async_shared",
    "warpgroup_reg_alloc",
    "warpgroup_reg_dealloc",
    "setmaxregister_increase",
    "setmaxregister_decrease",
    "nanosleep",
    "griddepcontrol_wait",
    "griddepcontrol_launch_dependents",
    "fma_packed_f32x2",
    "fma_f16",
    "fma_bf16",
    "fma_packed_f16x2",
    "fma_packed_bf16x2",
    "fma_packed_f32x2_f16x2_f32x2_f32x2",
    "fma_packed_f32x2_bf16x2_f32x2_f32x2",
    "mul_packed_f32x2",
    "add_packed_f32x2",
    "add_packed_f16x2",
    "add_packed_bf16x2",
    "add_packed_f16x2_f32x2_f32x2",
    "add_packed_bf16x2_f32x2_f32x2",
    "add_packed_f32x2_f16x2_f32x2",
    "add_packed_f32x2_bf16x2_f32x2",
    "sub_packed_f32x2",
    "sub_packed_f16x2",
    "sub_packed_bf16x2",
    "sub_packed_f16x2_f32x2_f32x2",
    "sub_packed_bf16x2_f32x2_f32x2",
    "sub_packed_f32x2_f16x2_f32x2",
    "sub_packed_f32x2_bf16x2_f32x2",
    "fmax",
    "fmin",
    "rcp_approx",
    "exp2",
    "exp2_packed_f16x2",
    "exp2_packed_bf16x2",
    "cvt_i8x4_to_f32x4",
    "cvt_i8x2_to_f32x2",
    "cvt_i8_bf16",
    "cvt_i8x2_to_bf16x2",
    "cvt_i8x4_to_bf16x4",
    "cvt_f32_tf32",
    "cvt_f32x2_bf16x2",
    "smid",
    "nsmid",
    "total_smem_size",
    "aggr_smem_size",
    "gridid",
    "nwarpid",
    "warpsize",
    "globaltimer",
    "globaltimer_lo",
    "clock",
    "clock64",
    "match_sync",
    "clz",
    "bfind",
    "brev",
    "bfe",
    "bfi",
    "mul_hi",
    "mul_wide",
    "mul24",
    "mad24",
    "add_cc",
    "addc",
    "sub_cc",
    "subc",
    "mad_cc",
    "madc",
    "activemask",
    "lanemask_lt",
    "lanemask_le",
    "lanemask_eq",
    "lanemask_ge",
    "lanemask_gt",
    "add_sat_int",
    "sub_sat_int",
    "lop3",
    "shf",
    "log2_of_pow2_int",
    "inline_ptx",
    #
    # constants.py
    #
    "WARP_SIZE",
    "WARPS_PER_WARPGROUP",
    "THREADS_PER_WARPGROUP",
    #
    # smem.py
    #
    "alloc_smem",
    "get_dyn_smem",
    "get_dyn_smem_size",
    "map_dsmem_ptr",
    "store_async_dsmem",
    "map_dsmem_ptr",
    #
    # tmem.py
    #
    "get_max_tmem_alloc_cols",
    "get_min_tmem_alloc_cols",
    "get_tmem_allocation_exclusive_threshold",
    "is_tmem_allocation_exclusive",
    "retrieve_tmem_ptr",
    "alloc_tmem",
    "relinquish_tmem_alloc_permit",
    "dealloc_tmem",
    #
    # numeric_conversion.py
    #
    "prmt",
    "cvt_i8_bf16_intrinsic",
    "cvt_i4_bf16_intrinsic",
    "cvt_i4_mxf8_intrinsic",
    "sext_unpacked_i4_i8_intrinsic",
    "cvt_f32x4_to_fp4x4",
    "cvt_f32x4_to_fp6x4",
    "cvt_f32x4_to_fp8x4",
    #
    # clc.py
    #
    "issue_clc_query",
    "clc_response",
]
