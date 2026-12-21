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

from dataclasses import dataclass
from typing import Any, Optional, Tuple, Union
import cutlass
import cutlass.cute as cute
from cutlass.experimental import primitives as prims
from cutlass._mlir.dialects import math as math_ir
from cutlass.cutlass_dsl import Int32, Boolean, Constexpr, const_expr
import cutlass.pipeline as pipeline
from cutlass.utils.blackwell_helpers import get_tmem_load_op, get_smem_store_op
from cutlass.cute.arch.constants import WARP_SIZE
from cutlass.cute.nvgpu import cpasync, tcgen05
from cutlass.cute.nvgpu.common import CacheEvictionPriority

__all__ = [
    "epilogue_tma_store",
    "epilogue",
    "SFDOutputConfig",
    "make_sfd_output_config",
    "validate_sfd_output",
    "get_dtype_abs_max_rcp",
]


def get_dtype_abs_max_rcp(dtype: type[cutlass.Numeric]) -> float:
    """Return the reciprocal of the largest finite magnitude of ``dtype``.

    Used by the block-scaled D (SFD) epilogue to map the per-vector absolute
    maximum onto the full representable range of the quantized output type.

    Only quantization targets are accepted: a wider output type has no
    meaningful quantization range, so passing one is a caller bug rather than a
    case to fall back on. Callers that let users pick the output type must
    reject the wider types up front (e.g. in ``can_implement``).

    :raises ValueError: If ``dtype`` is not a supported quantized output type.
    """
    if dtype == cutlass.Float4E2M1FN:
        return 1.0 / 6.0
    if dtype == cutlass.Float8E4M3FN:
        return 1.0 / 448.0
    if dtype == cutlass.Float8E5M2:
        return 1.0 / 57344.0
    raise ValueError(f"Unsupported output dtype for block-scaled D: {dtype}")


# Supported block-scaled D (SFD) output combinations. Scoped to the SF
# formats the target workloads require; widening either set needs matching
# reference/rounding support in the epilogue.
SFD_SUPPORTED_SFD_DTYPES = (cutlass.Float8E8M0FNU, cutlass.Float8E4M3FN)
SFD_SUPPORTED_C_DTYPES = (cutlass.Float8E4M3FN, cutlass.Float4E2M1FN)
SFD_SUPPORTED_VEC_SIZES = (16, 32)


def validate_sfd_output(
    sfd_dtype: type[cutlass.Numeric],
    sfd_vec_size: int,
    c_dtype: type[cutlass.Numeric],
    *,
    c_is_row_major: bool,
    is_2cta_mma: bool,
    is_b_reuse: bool,
) -> None:
    """Enforce the block-scaled D (SFD) output pre-conditions.

    Single source of truth for every SFD constraint that is knowable without
    the runtime problem shape. Raises ``ValueError`` naming the first
    violated pre-condition. Callers with skip semantics (``can_implement``)
    translate the exception into their own error type; the kernel entry
    points let it propagate as a hard error.

    ``N % sfd_vec_size`` is deliberately NOT checked here: the problem shape
    is dynamic at kernel-compile time, so only shape-aware callers such as
    ``can_implement`` can enforce it.
    """
    if sfd_dtype not in SFD_SUPPORTED_SFD_DTYPES:
        raise ValueError(
            f"Unsupported SFD data type: {sfd_dtype}, expected one of "
            f"{SFD_SUPPORTED_SFD_DTYPES}"
        )
    if sfd_vec_size not in SFD_SUPPORTED_VEC_SIZES:
        raise ValueError(
            f"Unsupported sfd_vec_size: {sfd_vec_size}, expected one of "
            f"{SFD_SUPPORTED_VEC_SIZES}"
        )
    if c_dtype not in SFD_SUPPORTED_C_DTYPES:
        raise ValueError(
            f"Block-scaled D output requires c_dtype in "
            f"{SFD_SUPPORTED_C_DTYPES}, got {c_dtype}"
        )
    if not c_is_row_major:
        # Row-major C keeps each thread's TMEM-load fragment contiguous
        # along N (32dp32bit atom), which the SFD reduction relies on.
        raise ValueError("Block-scaled D output requires row-major C")
    if is_2cta_mma:
        raise ValueError("Block-scaled D output is not supported with 2-CTA MMA")
    if is_b_reuse:
        raise ValueError("Block-scaled D output is not supported with B-reuse tiling")


@dataclass(frozen=True)
class SFDOutputConfig:
    """Block-scaled D (SFD) output configuration for ``epilogue_tma_store``.

    Bundles everything the epilogue needs to emit block-scaled D output.
    Build instances with ``make_sfd_output_config``, which enforces the SFD
    pre-conditions; the epilogue trusts a constructed config.
    """

    # SFD tensor in scale-factor atom layout, built with
    # blockscaled_layout.tile_atom_to_shape_SF(c_shape, vec_size).
    tensor: cute.Tensor
    # Number of contiguous N elements sharing one scale factor.
    vec_size: int
    # Optional 1-element f32 tensor holding the matrix-wide norm constant St;
    # treated as 1.0 when None (MX formats).
    norm_const_tensor: Optional[cute.Tensor] = None

    @property
    def sfd_dtype(self) -> type[cutlass.Numeric]:
        return self.tensor.element_type


def make_sfd_output_config(
    tensor: cute.Tensor,
    vec_size: int,
    c_dtype: type[cutlass.Numeric],
    norm_const_tensor: Optional[cute.Tensor] = None,
    *,
    c_is_row_major: bool,
    is_2cta_mma: bool,
    is_b_reuse: bool,
) -> SFDOutputConfig:
    """Validate the SFD pre-conditions and construct an ``SFDOutputConfig``.

    The validating factory for ``SFDOutputConfig`` — kernels construct the
    epilogue's config through this function so that every config that reaches
    ``epilogue_tma_store`` has passed ``validate_sfd_output``.
    """
    validate_sfd_output(
        tensor.element_type,
        vec_size,
        c_dtype,
        c_is_row_major=c_is_row_major,
        is_2cta_mma=is_2cta_mma,
        is_b_reuse=is_b_reuse,
    )
    return SFDOutputConfig(
        tensor=tensor, vec_size=vec_size, norm_const_tensor=norm_const_tensor
    )


def transform_partitioned_tensor_layout(tensor: cute.Tensor) -> cute.Tensor:
    """
    Transform MMA layout from ((MMA_ATOM_M, MMA_ATOM_N), MMA_M, MMA_N, ...rest)
    to ((MMA_ATOM_M, MMA_M), (MMA_ATOM_N, MMA_N), ...rest).

    This groups MMA_ATOM_M with MMA_M and MMA_ATOM_N with MMA_N.

    :param tensor: Input tensor with layout ((MMA_ATOM_M, MMA_ATOM_N), MMA_M, MMA_N, ...rest)
    :type tensor: cute.Tensor
    :return: Transformed tensor with layout ((MMA_ATOM_M, MMA_M), (MMA_ATOM_N, MMA_N), ...rest)
    :rtype: cute.Tensor
    """
    layout = tensor.layout
    # Save original layout in case it is a composed layout
    stored_layout = layout

    if isinstance(stored_layout, cute.ComposedLayout):
        # For composed layouts, we only modify the outer layout
        layout = layout.outer

    shape = layout.shape
    stride = layout.stride  # type: ignore[union-attr]
    assert isinstance(shape, tuple)
    assert isinstance(stride, tuple)
    shape_0 = shape[0]
    stride_0 = stride[0]
    assert isinstance(shape_0, tuple)
    assert isinstance(stride_0, tuple)

    # Build new shape: ((shape[0][0], shape[1]), (shape[0][1], shape[2]), ...rest)
    new_shape = ((shape_0[0], shape[1]), (shape_0[1], shape[2]), *shape[3:])

    # Build new stride: ((stride[0][0], stride[1]), (stride[0][1], stride[2]), ...rest)
    new_stride = ((stride_0[0], stride[1]), (stride_0[1], stride[2]), *stride[3:])

    new_layout = cute.make_layout(shape=new_shape, stride=new_stride)

    if isinstance(stored_layout, cute.ComposedLayout):
        # Recreate the composed layout
        new_layout = cute.make_composed_layout(
            stored_layout.inner, stored_layout.offset, new_layout
        )

    return cute.make_tensor(tensor.iterator, new_layout)


def epilogue_tmem_copy_and_partition(
    gemm_kernel: Any,
    tidx: Int32,
    tAcc: cute.Tensor,
    tCgC: cute.Tensor,
    epi_tile: cute.Tile,
    use_2cta_instrs: Union[Boolean, bool],
) -> Tuple[cute.TiledCopy, cute.Tensor, cute.Tensor]:
    """
    Make tiledCopy for tensor memory load, then use it to partition tensor memory (source) and register array (destination).

    :param gemm_kernel: The kernel instance
    :type gemm_kernel: Any
    :param tidx: The thread index in epilogue warp groups
    :type tidx: Int32
    :param tAcc: The accumulator tensor to be copied and partitioned
    :type tAcc: cute.Tensor
    :param tCgC: The global tensor C to be copied and partitioned
    :type tCgC: cute.Tensor
    :param epi_tile: The epilogue tiler
    :type epi_tile: cute.Tile
    :param use_2cta_instrs: Whether use_2cta_instrs is enabled
    :type use_2cta_instrs: Union[Boolean, bool]

    :return: A tuple containing (tiled_copy_t2r, tTR_tAcc, tTR_rAcc) where:
        - tiled_copy_t2r: The tiled copy operation for tmem to register copy(t2r)
        - tTR_tAcc: The partitioned accumulator tensor
        - tTR_rAcc: The accumulated tensor in register used to hold t2r results
    :rtype: Tuple[cute.TiledCopy, cute.Tensor, cute.Tensor]
    """
    # Make tiledCopy for tensor memory load.
    # Kernels may expose `tmem_warp_shape_mn` to override the default
    # (2CTA+M64 -> (2,2), else (4,1)) rule.
    copy_atom_t2r = get_tmem_load_op(
        gemm_kernel.cta_tile_shape_mnk,
        gemm_kernel.c_layout,
        gemm_kernel.c_dtype,
        gemm_kernel.acc_dtype,
        epi_tile,
        use_2cta_instrs,
        tmem_warp_shape_mn=getattr(gemm_kernel, "tmem_warp_shape_mn", None),
    )
    # (EPI_TILE_M, EPI_TILE_N, EPI_M, EPI_N, STAGE)
    tAcc_epi = cute.flat_divide(
        tAcc,
        epi_tile,
    )
    # (EPI_TILE_M, EPI_TILE_N)
    tiled_copy_t2r = tcgen05.make_tmem_copy(
        copy_atom_t2r, tAcc_epi[(None, None, 0, 0, 0)]
    )

    thr_copy_t2r = tiled_copy_t2r.get_slice(tidx)
    # (T2R, T2R_M, T2R_N, EPI_M, EPI_M, STAGE)
    tTR_tAcc = thr_copy_t2r.partition_S(tAcc_epi)

    # (EPI_TILE_M, EPI_TILE_N, EPI_M, EPI_N, RestM, RestN, RestL)
    tCgC_epi = cute.flat_divide(tCgC, epi_tile)
    # (T2R, T2R_M, T2R_N, EPI_M, EPI_N, RestM, RestN, RestL)
    tTR_gC = thr_copy_t2r.partition_D(tCgC_epi)
    # (T2R, T2R_M, T2R_N)
    tTR_rAcc = cute.make_rmem_tensor(
        tTR_gC[(None, None, None, 0, 0, 0, 0, 0)].shape, gemm_kernel.acc_dtype
    )
    return tiled_copy_t2r, tTR_tAcc, tTR_rAcc


def epilogue_smem_copy_and_partition(
    gemm_kernel: Any,
    tiled_copy_t2r: cute.TiledCopy,
    tTR_rC: cute.Tensor,
    tidx: Int32,
    sC: cute.Tensor,
) -> Tuple[cute.TiledCopy, cute.Tensor, cute.Tensor]:
    """
    Make tiledCopy for shared memory store, then use it to partition register array (source) and shared memory (destination).

    :param tiled_copy_t2r: The tiled copy operation for tmem to register copy(t2r)
    :type tiled_copy_t2r: cute.TiledCopy
    :param tTR_rC: The partitioned accumulator tensor
    :type tTR_rC: cute.Tensor
    :param tidx: The thread index in epilogue warp groups
    :type tidx: Int32
    :param sC: The shared memory tensor to be copied and partitioned
    :type sC: cute.Tensor

    :return: A tuple containing (tiled_copy_r2s, tRS_rC, tRS_sC) where:
        - tiled_copy_r2s: The tiled copy operation for register to smem copy(r2s)
        - tRS_rC: The partitioned tensor C (register source)
        - tRS_sC: The partitioned tensor C (smem destination)
    :rtype: Tuple[cute.TiledCopy, cute.Tensor, cute.Tensor]
    """
    copy_atom_r2s = get_smem_store_op(
        gemm_kernel.c_layout, gemm_kernel.c_dtype, gemm_kernel.acc_dtype, tiled_copy_t2r
    )
    tiled_copy_r2s = cute.make_tiled_copy_D(copy_atom_r2s, tiled_copy_t2r)
    # (R2S, R2S_M, R2S_N, PIPE_D)
    thr_copy_r2s = tiled_copy_r2s.get_slice(tidx)
    tRS_sC = thr_copy_r2s.partition_D(sC)
    # (R2S, R2S_M, R2S_N)
    tRS_rC = tiled_copy_r2s.retile(tTR_rC)
    return tiled_copy_r2s, tRS_rC, tRS_sC


@cute.jit
def epilogue_tma_store(
    gemm_kernel: Any,
    epi_tidx: Int32,
    warp_idx: Int32,
    tma_atom_c: cute.CopyAtom,
    # Input of epilogue
    tCtAcc_base: cute.Tensor,
    # Staging of epilogue
    sC: cute.Tensor,
    # Output of epilogue
    tCgC_base: cute.Tensor,
    epi_tile: cute.Tile,
    num_tiles_executed: Int32,
    epilogue_op: Constexpr,
    mma_tile_coord_mnl: Tuple[Int32, Int32, Int32],
    acc_consumer_state: pipeline.PipelineState,
    acc_pipeline: pipeline.PipelineAsync,
    c_pipeline: pipeline.PipelineTmaStore,
    pzo_convert: Constexpr = False,
    sfd_config: Optional[SFDOutputConfig] = None,
) -> pipeline.PipelineState:
    """TMA-based epilogue store.

    When ``sfd_config`` is provided, the epilogue additionally generates
    block-scaled D output (SFD): for every ``sfd_config.vec_size``
    contiguous elements along N of a row, it computes the absolute maximum,
    derives a per-vector scale factor
    ``SFD = amax * norm_const / max(c_dtype)`` (round-toward-+inf for
    ``Float8E8M0FNU`` SFD, round-to-nearest otherwise), stores SFD to global
    memory in the scale-factor atom layout, and rescales the accumulator by
    ``norm_const / SFD`` before quantizing to ``c_dtype``. ``epilogue_op`` is
    applied on the f32 accumulator before SFD generation in this mode.

    Requirements for SFD mode (enforced by ``make_sfd_output_config``, which
    is how configs must be built): row-major C, narrow ``c_dtype`` so the
    TMEM load atom is 32dp32bit (each thread owns contiguous N elements of a
    single row), and 1-CTA MMA. Additionally the per-thread fragment size
    must be divisible by ``sfd_config.vec_size`` (asserted below).

    :param sfd_config: Block-scaled D output configuration built with
        ``make_sfd_output_config``, or None to disable SFD generation.
    """
    # Layout transformation for tCgC_base
    # ((MMA_ATOM_M, MMA_ATOM_N), MMA_M, MMA_N, TILE_M, TILE_N, TILE_K)
    # -> ((MMA_ATOM_M, MMA_M), (MMA_ATOM_N, MMA_N), TILE_M, TILE_N, TILE_K)
    tCgC = transform_partitioned_tensor_layout(tCgC_base)

    # Layout transformation for tCtAcc_base
    # ((MMA_ATOM_M, MMA_ATOM_N), MMA_M, MMA_N, STAGE)
    # -> ((MMA_ATOM_M, MMA_M), (MMA_ATOM_N, MMA_N), STAGE)
    tCtAcc = transform_partitioned_tensor_layout(tCtAcc_base)

    tiled_copy_t2r, tTR_tAcc_base, tTR_rAcc = epilogue_tmem_copy_and_partition(
        gemm_kernel, epi_tidx, tCtAcc, tCgC, epi_tile, gemm_kernel.use_2cta_instrs
    )

    tTR_rC = cute.make_rmem_tensor(tTR_rAcc.shape, gemm_kernel.c_dtype)
    tiled_copy_r2s, tRS_rC, tRS_sC = epilogue_smem_copy_and_partition(
        gemm_kernel, tiled_copy_t2r, tTR_rC, epi_tidx, sC
    )

    # (EPI_TILE_M, EPI_TILE_N, EPI_M, EPI_N, RestM, RestN, RestL)
    tCgC_epi = cute.flat_divide(tCgC, epi_tile)
    # ((ATOM_V, REST_V), EPI_M, EPI_N)
    # ((ATOM_V, REST_V), EPI_M, EPI_N, RestM, RestN, RestL)
    bSG_sC, bSG_gC_partitioned = cpasync.tma_partition(
        tma_atom_c,
        0,
        cute.make_layout(1),
        cute.group_modes(sC, 0, 2),
        cute.group_modes(tCgC_epi, 0, 2),
    )

    epilog_sync_barrier = pipeline.NamedBarrier(
        barrier_id=gemm_kernel.epilog_sync_bar_id,
        num_threads=WARP_SIZE * len(gemm_kernel.epilogue_warp_id),
    )

    generate_sfd = const_expr(sfd_config is not None)
    if const_expr(generate_sfd):
        sfd_dtype = sfd_config.sfd_dtype  # type: ignore[union-attr]
        sfd_vec_size = sfd_config.vec_size  # type: ignore[union-attr]
        assert cute.size(tTR_rAcc) % sfd_vec_size == 0, (
            f"Per-thread fragment size {cute.size(tTR_rAcc)} must be divisible "
            f"by sfd_vec_size {sfd_vec_size}"
        )
        # (EPI_TILE_M, EPI_TILE_N, RestM, RestN, RestL)
        gSFD_epi = cute.local_tile(
            sfd_config.tensor,  # type: ignore[union-attr]
            epi_tile,
            (None, None, None),
        )
        thr_copy_t2r = tiled_copy_t2r.get_slice(epi_tidx)
        # (T2R, T2R_M, T2R_N, RestM, RestN, RestL) with broadcast modes removed
        tTR_gSFD = cute.filter_zeros(thr_copy_t2r.partition_D(gSFD_epi))
        # rmem staging holding this thread's SFDs for one epilogue subtile
        tTR_rSFD = cute.make_rmem_tensor(
            tTR_gSFD[(None, None, None, 0, 0, 0)].layout, sfd_dtype
        )
        tTR_rSFD_pvscale = cute.make_rmem_tensor_like(tTR_rSFD, cutlass.Float32)
        norm_const = cutlass.Float32(1.0)
        if const_expr(sfd_config.norm_const_tensor is not None):  # type: ignore[union-attr]
            norm_const = sfd_config.norm_const_tensor[0]  # type: ignore[union-attr, index, assignment]
        c_dtype_abs_max_rcp = get_dtype_abs_max_rcp(gemm_kernel.c_dtype)
        # Epilogue subtile counts along M/N inside one output tile, used to map
        # the flattened subtile index back to (epi_m, epi_n) coordinates.
        epi_m_cnt = cute.size(tTR_tAcc_base.shape, mode=[3])  # type: ignore[union-attr]

    #
    # Slice to per mma tile index
    #
    # ((ATOM_V, REST_V), EPI_M, EPI_N)
    bSG_gC = bSG_gC_partitioned[(None, None, None, *mma_tile_coord_mnl)]

    # Set tensor memory buffer for current tile
    # (T2R, T2R_M, T2R_N, EPI_M, EPI_M)
    tTR_tAcc = tTR_tAcc_base[(None, None, None, None, None, acc_consumer_state.index)]

    #
    # Wait for accumulator buffer full
    #
    acc_pipeline.consumer_wait(acc_consumer_state)
    prims.tcgen05_fence(prims.Tcgen05Fence.AFTER_THREAD_SYNC)

    tTR_tAcc = cute.group_modes(tTR_tAcc, 3, cute.rank(tTR_tAcc))
    bSG_gC = cute.group_modes(bSG_gC, 1, cute.rank(bSG_gC))

    #
    # Store accumulator to global memory in subtiles
    #
    subtile_cnt = cute.size(tTR_tAcc.shape, mode=[3])  # type: ignore[union-attr]
    num_prev_subtiles = num_tiles_executed * subtile_cnt
    for subtile_idx in range(subtile_cnt):
        #
        # Load accumulator from tensor memory buffer to register
        #
        tTR_tAcc_mn = tTR_tAcc[(None, None, None, subtile_idx)]  # type: ignore[call-overload]
        cute.copy(tiled_copy_t2r, tTR_tAcc_mn, tTR_rAcc)

        if const_expr(generate_sfd):
            #
            # Block-scaled D: per-vector amax -> SFD -> store SFD -> rescale
            #
            # epilogue_op is applied on the f32 accumulator in SFD mode so the
            # scale factors are computed on the final output values.
            tTR_rAcc.store(epilogue_op(tTR_rAcc.load()))
            # Group the fragment into SFD vectors: ((SFD_VEC), REST_V)
            tTR_rAcc_frg = cute.logical_divide(tTR_rAcc, cute.make_layout(sfd_vec_size))
            acc_frg = tTR_rAcc_frg.load()
            abs_acc_frg = type(acc_frg)(
                math_ir.absf(acc_frg.ir_value()), acc_frg.shape, acc_frg.dtype
            )
            for vi in cutlass.range_constexpr(
                cute.size(abs_acc_frg.shape, mode=[1])  # type: ignore[arg-type]
            ):
                amax = abs_acc_frg[(None, vi)].reduce(
                    cute.ReductionOp.MAX, cutlass.Float32(0.0), 0
                )
                tTR_rSFD_pvscale[vi] = amax * c_dtype_abs_max_rcp * norm_const
            # f32 -> SFD dtype; Float8E8M0FNU converts with round-toward-+inf
            tTR_rSFD.store(tTR_rSFD_pvscale.load().to(sfd_dtype))

            # Store SFD of this subtile to global memory
            epi_m_idx = mma_tile_coord_mnl[0] * epi_m_cnt + subtile_idx % epi_m_cnt
            epi_n_idx = (
                mma_tile_coord_mnl[1] * (subtile_cnt // epi_m_cnt)
                + subtile_idx // epi_m_cnt
            )
            tTR_gSFD_mn = tTR_gSFD[
                (None, None, None, epi_m_idx, epi_n_idx, mma_tile_coord_mnl[2])
            ]
            cute.autovec_copy(tTR_rSFD, tTR_gSFD_mn)

            # Rescale the accumulator by norm_const / SFD before quantization.
            # INF (SFD == 0) is mapped to fp32 max.
            fp32_max = cutlass.Float32(3.40282346638528859812e38)
            if const_expr(sfd_dtype is cutlass.Float8E8M0FNU):
                # UE8M0 is a pure power of two, so its reciprocal is exact:
                # flip the exponent in the 8-bit domain (bits' = 254 - bits;
                # NaN 0xFF wraps back to 0xFF and is caught by fmin below).
                # Taking the reciprocal before widening also avoids
                # rcp_approx flushing the f32-subnormal 1/2^127 to zero.
                tTR_rSFD_rcp = (
                    (cutlass.Uint8(254) - tTR_rSFD.load().bitcast(cutlass.Uint8))
                    .bitcast(sfd_dtype)
                    .to(cutlass.Float32)
                )
            else:
                tTR_rSFD_up = tTR_rSFD.load().to(cutlass.Float32)
            for vi in cutlass.range_constexpr(cute.size(tTR_rSFD)):
                if const_expr(sfd_dtype is cutlass.Float8E8M0FNU):
                    sfd_rcp = tTR_rSFD_rcp[vi]
                else:
                    sfd_rcp = cute.arch.rcp_approx(tTR_rSFD_up[vi])
                acc_scale = cute.arch.fmin(
                    norm_const * sfd_rcp,
                    fp32_max,
                    nan=True,
                )
                acc_vec_slice = tTR_rAcc_frg[(None, vi)]
                for ei in cutlass.range_constexpr(sfd_vec_size):
                    acc_vec_slice[ei] = acc_vec_slice[ei] * acc_scale  # type: ignore[index]

            #
            # Convert to C type (epilogue_op already applied above)
            #
            acc_vec = tiled_copy_r2s.retile(tTR_rAcc).load()
            acc_vec = acc_vec.to(gemm_kernel.c_dtype, pzo=pzo_convert)
            tRS_rC.store(acc_vec)
        else:
            #
            # Convert to C type
            #
            acc_vec = tiled_copy_r2s.retile(tTR_rAcc).load()
            # pzo_convert applied before epilogue_op, so no -0.0 in the store only if
            # epilogue_op itself cannot produce -0.0 (see epilogue() docstring).
            acc_vec = acc_vec.to(gemm_kernel.c_dtype, pzo=pzo_convert)
            acc_vec = epilogue_op(acc_vec)
            tRS_rC.store(acc_vec)

        #
        # Store C to shared memory
        #
        c_buffer = (num_prev_subtiles + subtile_idx) % gemm_kernel.num_c_stage
        cute.copy(tiled_copy_r2s, tRS_rC, tRS_sC[(None, None, None, c_buffer)])
        # Fence and barrier to make sure shared memory store is visible to TMA store
        cute.arch.fence_proxy(
            "async.shared",
            space="cta",
        )
        epilog_sync_barrier.wait_unaligned()

        #
        # TMA store C to global memory
        #
        if warp_idx == gemm_kernel.epilogue_warp_id[0]:
            cute.copy(
                tma_atom_c,
                bSG_sC[(None, c_buffer)],
                bSG_gC[(None, subtile_idx)],
            )
            # Fence and barrier to make sure shared memory store is visible to TMA store
            c_pipeline.producer_commit()
            c_pipeline.producer_acquire()
        epilog_sync_barrier.wait_unaligned()

    # Complete every warp's reads before the elected lanes return the stage.
    cute.arch.fence_view_async_tmem_load()
    prims.tcgen05_fence(prims.Tcgen05Fence.BEFORE_THREAD_SYNC)
    epilog_sync_barrier.wait_unaligned()

    #
    # Async arrive accumulator buffer empty
    #
    with cute.arch.elect_one():
        acc_pipeline.consumer_release(acc_consumer_state)
    acc_consumer_state.advance()
    return acc_consumer_state


@cute.jit
def epilogue(
    gemm_kernel: Any,
    epi_tidx: Int32,
    tCtAcc_base: cute.Tensor,
    tCgC_base: cute.Tensor,
    epi_tile: cute.Tile,
    epilogue_op: Constexpr,
    mma_tile_coord_mnl: Tuple[Int32, Int32, Int32],
    acc_consumer_state: pipeline.PipelineState,
    acc_pipeline: pipeline.PipelineAsync,
    tCcC_base: Optional[cute.Tensor] = None,
    mC_mnl: Optional[cute.Tensor] = None,
    overlapping_accum: Constexpr = False,
    pzo_convert: Constexpr = False,
) -> pipeline.PipelineState:
    """
    Epilogue function that stores accumulator results directly to global memory.
    Used when TMA store is not enabled.

    :param gemm_kernel: The kernel instance
    :type gemm_kernel: Any
    :param epi_tidx: Thread index in epilogue warp groups
    :type epi_tidx: Int32
    :param tCtAcc_base: Base accumulator tensor in tensor memory
    :type tCtAcc_base: cute.Tensor
    :param tCgC_base: The global memory tensor C to be copied and partitioned
    :type tCgC_base: cute.Tensor
    :param epi_tile: Epilogue tile configuration
    :type epi_tile: cute.Tile
    :param epilogue_op: Optional elementwise operation to apply
    :type epilogue_op: Constexpr
    :param mma_tile_coord_mnl: MMA tile coordinates (M, N, L)
    :type mma_tile_coord_mnl: Tuple[Int32, Int32, Int32]
    :param acc_consumer_state: Accumulator consumer pipeline state
    :type acc_consumer_state: pipeline.PipelineState
    :param acc_pipeline: Accumulator pipeline for async operations
    :type acc_pipeline: pipeline.PipelineAsync
    :param tCcC_base: Identity/coordinate tensor C
    :type tCcC_base: cute.Tensor
    :param mC_mnl: Global memory tensor C (full tensor for predicate computation)
    :type mC_mnl: cute.Tensor
    :param overlapping_accum: Whether to use overlapping accumulator
    :type overlapping_accum: Constexpr
    :param pzo_convert: Use the .pzo convert to force -0.0 -> +0.0 (sm_107a-only).
        Applied before ``epilogue_op``, so the store is -0.0-free only if
        ``epilogue_op`` cannot reintroduce -0.0.
    :type pzo_convert: Constexpr
    """

    # Layout transformation for tCgC_base
    # ((MMA_ATOM_M, MMA_ATOM_N), MMA_M, MMA_N, TILE_M, TILE_N, TILE_K)
    # -> ((MMA_ATOM_M, MMA_M), (MMA_ATOM_N, MMA_N), TILE_M, TILE_N, TILE_K)
    tCgC = transform_partitioned_tensor_layout(tCgC_base)

    # Layout transformation for tCtAcc_base
    # ((MMA_ATOM_M, MMA_ATOM_N), MMA_M, MMA_N, STAGE)
    # -> ((MMA_ATOM_M, MMA_M), (MMA_ATOM_N, MMA_N), STAGE)
    tCtAcc = transform_partitioned_tensor_layout(tCtAcc_base)

    #
    # Partition for epilogue
    #
    (
        tiled_copy_t2r,
        tTR_tAcc_base,
        tTR_rAcc,
    ) = epilogue_tmem_copy_and_partition(
        gemm_kernel, epi_tidx, tCtAcc, tCgC, epi_tile, gemm_kernel.use_2cta_instrs
    )

    gC_epi = cute.flat_divide(tCgC, epi_tile)
    # (T2R, T2R_M, T2R_N, EPI_M, EPI_N, RestM, RestN, RestL)
    thr_copy_t2r = tiled_copy_t2r.get_slice(epi_tidx)
    tTR_gC_partitioned = thr_copy_t2r.partition_D(gC_epi)
    # (T2R, T2R_M, T2R_N)
    tTR_rC = cute.make_rmem_tensor(
        tTR_gC_partitioned[(None, None, None, 0, 0, 0, 0, 0)].shape, gemm_kernel.c_dtype
    )

    mclD = cute.max_common_layout(
        tTR_rC.layout, tTR_gC_partitioned[(None, None, None, 0, 0, 0, 0, 0)].layout
    )
    num_bits_per_copy = min(
        tTR_gC_partitioned.iterator.alignment * 8,
        cute.size(mclD) * gemm_kernel.c_dtype.width,
        256,
    )

    simt_atom = cute.make_copy_atom(
        cute.nvgpu.CopyR2GOp(),
        gemm_kernel.c_dtype,
        num_bits_per_copy=num_bits_per_copy,
        l1c_evict_priority=CacheEvictionPriority.NO_ALLOCATE,
    )
    use_predication = tCcC_base is not None and mC_mnl is not None

    if const_expr(use_predication):
        # Layout transformation for tCcC_base
        # ((MMA_ATOM_M, MMA_ATOM_N), MMA_M, MMA_N, TILE_M, TILE_N, TILE_K)
        # -> ((MMA_ATOM_M, MMA_M), (MMA_ATOM_N, MMA_N), TILE_M, TILE_N, TILE_K)
        tCcC = transform_partitioned_tensor_layout(tCcC_base)  # type: ignore[arg-type]
        cC_epi = cute.flat_divide(tCcC, epi_tile)
        tTR_cC_partitioned = thr_copy_t2r.partition_D(cC_epi)

    # (T2R, T2R_M, T2R_N, EPI_M, EPI_N)
    tTR_gC = tTR_gC_partitioned[
        (
            None,
            None,
            None,
            None,
            None,
            *mma_tile_coord_mnl,
        )
    ]

    if const_expr(use_predication):
        # (T2R, T2R_M, T2R_N, EPI_M, EPI_N)
        tTR_cC = tTR_cC_partitioned[
            (
                None,
                None,
                None,
                None,
                None,
                *mma_tile_coord_mnl,
            )
        ]
        tTR_cC = cute.group_modes(tTR_cC, 3, cute.rank(tTR_cC))

    # Get accumulator stage index
    if const_expr(overlapping_accum):
        acc_stage_index = acc_consumer_state.phase
        reverse_subtile = acc_stage_index == 0
    else:
        acc_stage_index = acc_consumer_state.index

    # Set tensor memory buffer for current tile
    # (T2R, T2R_M, T2R_N, EPI_M, EPI_M)
    tTR_tAcc = tTR_tAcc_base[(None, None, None, None, None, acc_stage_index)]

    #
    # Wait for accumulator buffer full
    #
    acc_pipeline.consumer_wait(acc_consumer_state)
    prims.tcgen05_fence(prims.Tcgen05Fence.AFTER_THREAD_SYNC)

    tTR_tAcc = cute.group_modes(tTR_tAcc, 3, cute.rank(tTR_tAcc))
    tTR_gC = cute.group_modes(tTR_gC, 3, cute.rank(tTR_gC))
    #
    # Store accumulator to global memory in subtiles
    #
    subtile_cnt = cute.size(tTR_tAcc.shape, mode=[3])  # type: ignore[union-attr]
    for subtile_idx in range(subtile_cnt):
        # Compute the actual subtile index
        real_subtile_idx = subtile_idx
        if const_expr(overlapping_accum):
            if reverse_subtile:
                real_subtile_idx = subtile_cnt - 1 - subtile_idx
        #
        # Get the destination and coordinate slices for this subtile
        #
        tTR_gC_subtile = tTR_gC[(None, None, None, real_subtile_idx)]
        #
        # Load accumulator from tensor memory buffer to register
        #
        tTR_tAcc_mn = tTR_tAcc[(None, None, None, real_subtile_idx)]  # type: ignore[call-overload]
        cute.copy(tiled_copy_t2r, tTR_tAcc_mn, tTR_rAcc)

        #
        # Async arrive accumulator buffer empty
        #
        if const_expr(overlapping_accum):
            # Early release when overlapping: release after processing the
            # overlapping region (SF columns) so they can be reused
            if subtile_idx == gemm_kernel.iter_acc_early_release_in_epilogue:
                cute.arch.fence_view_async_tmem_load()
                prims.tcgen05_fence(prims.Tcgen05Fence.BEFORE_THREAD_SYNC)
                cute.arch.sync_warp()
                with cute.arch.elect_one():
                    acc_pipeline.consumer_release(acc_consumer_state)
                acc_consumer_state.advance()
        else:
            # Release early for perf at the last subtile
            if subtile_idx == subtile_cnt - 1:
                cute.arch.fence_view_async_tmem_load()
                prims.tcgen05_fence(prims.Tcgen05Fence.BEFORE_THREAD_SYNC)
                cute.arch.sync_warp()
                with cute.arch.elect_one():
                    acc_pipeline.consumer_release(acc_consumer_state)
                acc_consumer_state.advance()

        #
        # Convert to C type
        #
        acc_vec = tTR_rAcc.load()
        # pzo_convert: see this function's docstring (applied before epilogue_op).
        acc_vec = acc_vec.to(gemm_kernel.c_dtype, pzo=pzo_convert)
        acc_vec = epilogue_op(acc_vec)
        tTR_rC.store(acc_vec)

        if const_expr(use_predication):
            # compute predicate
            tTR_cC_subtile = tTR_cC[(None, None, None, real_subtile_idx)]
            pred_C_shape = (1, *tTR_cC_subtile.shape[1:])
            pred_C = cute.make_rmem_tensor(pred_C_shape, Boolean)
            for m_idx in range(tTR_cC_subtile.shape[1]):
                for n_idx in range(tTR_cC_subtile.shape[2]):
                    vector_first_coord = tTR_cC_subtile[(0, m_idx, n_idx)]
                    pred_C[(0, m_idx, n_idx)] = cute.elem_less(
                        vector_first_coord,
                        mC_mnl.shape,  # type: ignore[union-attr]
                    )
            # Store C to global memory with predication
            cute.copy(simt_atom, tTR_rC, tTR_gC_subtile, pred=pred_C)
        else:
            # Store C directly to global memory
            cute.copy(simt_atom, tTR_rC, tTR_gC_subtile)

    return acc_consumer_state
