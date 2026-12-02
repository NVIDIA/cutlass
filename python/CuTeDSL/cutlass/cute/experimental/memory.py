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

from cutlass import AddressSpace
from typing import Type, Optional, Union
from cutlass._mlir.dialects import cute_nvgpu as _cute_nvgpu_ir
from cutlass._mlir import ir
from cutlass.cutlass_dsl import dsl_user_op
from cutlass.base_dsl.common import _deprecated
from cutlass._mlir.dialects import (
    lir as cutlass_lir,
    cute as _cute_ir,
)
from cutlass._mlir.dialects.core import OperationTypeEnum
from cutlass import cute


def _get_tma_load_kind(
    tma_operation_type: OperationTypeEnum,
) -> _cute_ir.TiledTmaLoadEnum:
    """Convert OperationTypeEnum to TiledTmaLoadEnum."""
    if tma_operation_type == OperationTypeEnum.SM100_TMA_LOAD_2SM_MULTICAST:
        return _cute_ir.TiledTmaLoadEnum.sm_100_2sm_multicast
    if tma_operation_type == OperationTypeEnum.SM90_TMA_LOAD_MULTICAST:
        return _cute_ir.TiledTmaLoadEnum.sm_90_multicast
    if tma_operation_type == OperationTypeEnum.SM100_TMA_LOAD_2SM:
        return _cute_ir.TiledTmaLoadEnum.sm_100_2sm
    if tma_operation_type == OperationTypeEnum.SM90_TMA_LOAD:
        return _cute_ir.TiledTmaLoadEnum.sm_90
    raise ValueError(f"Unsupported TMA operation type: {tma_operation_type}")


def _is_tma_load_multicast_operation_type(
    tma_operation_type: OperationTypeEnum,
) -> bool:
    return tma_operation_type in (
        OperationTypeEnum.SM100_TMA_LOAD_2SM_MULTICAST,
        OperationTypeEnum.SM90_TMA_LOAD_MULTICAST,
    )


def _populate_tma_load_common_kwargs(
    kwargs: dict[str, object],
    cta_v_map: Optional[cute.Layout],
    internal_type: Optional[Type[cute.Numeric]],
    update_expect_tx: bool,
) -> None:
    if cta_v_map is not None:
        kwargs["cta_v_map"] = cta_v_map.type.attribute
    # Map internal_type to tma_format per updated API
    if internal_type is not None:
        internal_mlir_ty = (
            internal_type.mlir_type
            if hasattr(internal_type, "mlir_type")
            else internal_type
        )
        kwargs["tma_format"] = _cute_nvgpu_ir.TmaDataFormat(
            _cute_nvgpu_ir.get_default_tma_format(internal_mlir_ty, False)
        )

    if update_expect_tx:
        kwargs["update_expect_tx"] = True


def _emit_tma_load(
    src: cute.Tensor,
    dst: cute.Tensor,
    mbar: ir.Value,
    *,
    cta_v_map: Optional[cute.Layout],
    tma_operation_type: OperationTypeEnum,
    vmnk_layout: Optional[cute.Layout],
    multicast_mode: Optional[int],
    internal_type: Optional[Type[cute.Numeric]],
    update_expect_tx: bool,
    report_valid: bool,
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> None:
    kind = _get_tma_load_kind(tma_operation_type)
    multicast = _is_tma_load_multicast_operation_type(tma_operation_type)

    kwargs = {
        "kind": kind,
        "loc": loc,
        "ip": ip,
    }
    _populate_tma_load_common_kwargs(
        kwargs,
        cta_v_map,
        internal_type,
        update_expect_tx,
    )
    if report_valid:
        # lir.tma_load's report_valid is a concrete SentinelPattern; resolve the
        # bool to the sentinel for the load's element type.
        from cutlass.cute.nvgpu.cpasync.copy import _sentinel_pattern_from_dtype

        dtype = internal_type if internal_type is not None else src.element_type
        kwargs["report_valid"] = _sentinel_pattern_from_dtype(dtype)._to_ir()

    if multicast:
        if vmnk_layout is None:
            raise ValueError("tma_load multicast requires vmnk_layout")
        if multicast_mode is None:
            raise ValueError("tma_load multicast requires multicast_mode")
        # The op now takes a resolved `mcast_layout` value. Bundle the vmnk
        # projection into a `lir.get_mcast_layout` placeholder here so existing
        # kernels keep their semantics; `lir-get-mcast-layout-conversion` rewrites it
        # (via the multicast analysis, with the vmnk projection as fallback)
        # before any later TMA analysis. The result type is inferred.
        mcast_layout = cutlass_lir.GetMcastLayoutOp(
            vmnk_layout=vmnk_layout, multicast_mode=multicast_mode, loc=loc, ip=ip
        ).result
        cutlass_lir.TmaLoadMulticastOp(
            src.value, dst.value, mbar, mcast_layout=mcast_layout, **kwargs
        )
    else:
        cutlass_lir.TmaLoadOp(src.value, dst.value, mbar, **kwargs)


@dsl_user_op
def allocate(
    type: Type[cute.Numeric],
    address_space: AddressSpace,
    layout: Union[cute.Layout, cute.ComposedLayout],
    alignment: cute.Int32,
    is2cta: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> cute.Tensor:
    """
    Allocate a buffer of the given type and layout.

    :param type: The type of the buffer
    :type type: cute.Tensor
    :param layout: The layout of the buffer
    :type layout: cute.Layout
    :param address_space: The address space of the buffer
    :type address_space: str
    :param alignment: The alignment of the buffer
    :type alignment: cute.Int32
    :param is2cta: Whether TMEM allocation should span a CTA pair (2CTA TMEM)
    :type is2cta: bool
    """
    swizzle = None
    if isinstance(layout, cute.ComposedLayout):
        swizzle = layout.inner
        layout = layout.outer

    bit_layout = None
    # Handle SparseElemType (pass through) vs regular types (get mlir_type)
    if isinstance(type, _cute_ir.SparseElemType):
        pass
    else:
        type = type.mlir_type

    ptr_ty = _cute_ir.PtrType.get(
        type,
        address_space,
        alignment,
        swizzle.type.attribute if swizzle else None,
        None,  # sparsity
        bit_layout.type.attribute if bit_layout else None,
    )
    buffer_type = _cute_ir.MemRefType.get(ptr_ty, layout.type)

    # `is2cta` is a UnitAttr flag in the IR:
    # present => true, absent => false.
    is2cta_attr = ir.UnitAttr.get() if is2cta else None
    buffer_op = cutlass_lir.AllocateBufferOp(
        buffer_type, is2cta=is2cta_attr, loc=loc, ip=ip
    )
    return buffer_op.result


@dsl_user_op
def tma_update(
    tensor: cute.Tensor,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> cute.Tensor:
    """Publish a device-dynamic gmem tensor to subsequent TMA operations.

    Call this after constructing (or reconstructing) a tensor whose pointer,
    shape, or strides are only known on the device — e.g. per-group tensors in
    grouped GEMM — and thread the *result* into the consuming
    :func:`tma_load` / :func:`tma_store`. The result is the only association
    between the publication and its consumers; copies that consume the input
    tensor directly keep reading stale state (the compiler rejects lineages
    with no publication at all). It is required on every architecture; how it
    lowers (a device-side descriptor update, an issue-time mechanism, or no
    runtime operation at all) is the compiler's decision.

    Warp ownership: this op is the side effect and must execute on the same
    warp that issues the consuming TMA copies. Construct the view on all
    warps that need it for partitioning, but guard the publication::

        mD = cute.make_tensor(ptr, layout)     # all warps: pure
        if warp_idx == tma_store_warp_id:
            mD = cute_ext.tma_update(mD)       # issuing warp: side effect

    The compiler verifies only that some publication lies on the SSA lineage
    reaching each TMA copy; that the guard names the issuing warp remains the
    kernel author's obligation. Workspace allocation, descriptor updates,
    in-flight-copy draining, and fencing — when emitted — are not
    user-visible.

    :param tensor: gmem tensor to publish.
    :return: the tensor carrying the published state.
    """
    from cutlass.cute.tensor import _Tensor

    update_op = cutlass_lir.ViewTmaUpdateOp(
        tensor.value, results=[tensor.value.type], loc=loc, ip=ip
    )
    return _Tensor(update_op.updated_view, dtype=tensor.element_type, loc=loc, ip=ip)


@dsl_user_op
def tma_load(
    src: cute.Tensor,
    dst: cute.Tensor,
    mbar: ir.Value,
    *,
    cta_v_map: Optional[cute.Layout] = None,
    tma_operation_type: Optional[OperationTypeEnum] = None,
    vmnk_layout: Optional[cute.Layout] = None,
    multicast_mode: Optional[int] = None,
    internal_type: Optional[Type[cute.Numeric]] = None,
    update_expect_tx: bool = True,
    report_valid: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Copies a tensor pointed by a !cute.memref into a Buffer using TMA.

    update_expect_tx (bool): controls whether this operation increments the mbarrier's transaction bytes with the TMA copy size.
    When used with Cute DSL pipelines, it must be set to False as the pipeline already initializes the mbarrier's transaction bytes.
    tma_operation_type (optional): specifies the TMA operation type. If omitted, defaults to SM90_TMA_LOAD.
    Required for multicast loads and for selecting SM100_TMA_LOAD_2SM.
    vmnk_layout: layout describing the cluster configuration. Required when tma_operation_type is multicast.
    multicast_mode (optional): multicast projection mode. Required when tma_operation_type is multicast.
    report_valid (bool): enables TMA data validity reporting on v1 mbarrier pipelines.
    internal_type (optional): selects the TMA transfer element-format override.
    Does not change src/dst memref types. For structured sparsity, use base storage types:
    Float16 for 2:4 FP16 sparse element type, Uint8 for 8:1 uint8 sparse element type.

    Reconstructing a dynamic source view can update its device-side TMA
    descriptor. Once TMA operations may be in flight, only the same warp that
    issues this operation may reconstruct the view.
    """
    if tma_operation_type is None:
        if vmnk_layout is not None or multicast_mode is not None:
            raise ValueError(
                "tma_load requires tma_operation_type when multicast kwargs are provided"
            )
        tma_operation_type = OperationTypeEnum.SM90_TMA_LOAD

    _emit_tma_load(
        src,
        dst,
        mbar,
        cta_v_map=cta_v_map,
        tma_operation_type=tma_operation_type,
        vmnk_layout=vmnk_layout,
        multicast_mode=multicast_mode,
        internal_type=internal_type,
        update_expect_tx=update_expect_tx,
        report_valid=report_valid,
        loc=loc,
        ip=ip,
    )



@dsl_user_op
@_deprecated(
    "tma_load_multicast is deprecated; use tma_load with a multicast "
    "tma_operation_type, vmnk_layout and multicast_mode instead."
)
def tma_load_multicast(
    src: cute.Tensor,
    dst: cute.Tensor,
    mbar: ir.Value,
    *,
    vmnk_layout: cute.Layout,
    cta_v_map: Optional[cute.Layout] = None,
    tma_operation_type: OperationTypeEnum,
    multicast_mode: int,
    update_expect_tx: bool = True,
    report_valid: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Copies a tensor pointed by a !cute.memref into a Buffer using TMA with multicast.

    Deprecated: use tma_load with a multicast tma_operation_type plus
    vmnk_layout and multicast_mode. This wrapper is kept for existing kernels.

    :param src: Source tensor in global memory
    :param dst: Destination tensor in shared memory
    :param mbar: Memory barrier for synchronization
    :param vmnk_layout: Layout describing the cluster configuration
    :param cta_v_map: CTA V-map for the tensor
    :param tma_operation_type: TMA operation type (e.g., SM90_TMA_LOAD_MULTICAST, SM100_TMA_LOAD_2SM_MULTICAST)
    :param multicast_mode: Multicast projection mode (1=column, 2=row)
    :param update_expect_tx: Whether to update expected transaction bytes
    :param report_valid: Whether to enable TMA data validity reporting
    """
    if not _is_tma_load_multicast_operation_type(tma_operation_type):
        raise ValueError("tma_load_multicast requires a multicast tma_operation_type")

    _emit_tma_load(
        src,
        dst,
        mbar,
        cta_v_map=cta_v_map,
        tma_operation_type=tma_operation_type,
        vmnk_layout=vmnk_layout,
        multicast_mode=multicast_mode,
        internal_type=None,
        update_expect_tx=update_expect_tx,
        report_valid=report_valid,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def tma_store(
    src: cute.Tensor,
    dst: cute.Tensor,
    *,
    cta_v_map: Optional[cute.Layout] = None,
    internal_type: Optional[Type[cute.Numeric]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Copies a tensor from a Buffer to a tensor pointed to by a !cute.memref.

    internal_type (optional): selects the TMA transfer element-format override.
    Does not change src/dst memref types. For structured sparsity, use base storage types:
    Float16 for 2:4 FP16 sparse element type, Uint8 for 8:1 uint8 sparse element type.

    Reconstructing a dynamic destination view can update its device-side TMA
    descriptor. Once TMA operations may be in flight, only the same warp that
    issues this operation may reconstruct the view.
    """

    kwargs = {
        "loc": loc,
        "ip": ip,
    }
    if cta_v_map is not None:
        kwargs["cta_v_map"] = cta_v_map.type.attribute

    # Map internal_type to tma_format per updated API
    if internal_type is not None:
        internal_mlir_ty = (
            internal_type.mlir_type
            if hasattr(internal_type, "mlir_type")
            else internal_type
        )
        kwargs["tma_format"] = _cute_nvgpu_ir.TmaDataFormat(
            _cute_nvgpu_ir.get_default_tma_format(internal_mlir_ty, False)
        )

    cutlass_lir.TmaStoreOp(src.value, dst.value, **kwargs)


@dsl_user_op
def tma_reduce_store(
    src: cute.Tensor,
    dst: cute.Tensor,
    *,
    kind: cute.ReductionKind,
    cta_v_map: Optional[cute.Layout] = None,
    internal_type: Optional[Type[cute.Numeric]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Atomically reduce a tensor from an SMEM Buffer into a tensor pointed to by
    a !cute.memref via TMA. Lowers to ``lir.tma_reduce_store`` and ultimately to
    ``cp.reduce.async.bulk.tensor.<rank>d.global.shared::cta.<kind>.tile``.

    :param kind: reduction kind. Use ``cute.ReductionKind.<X>``. Supported
        kinds: ADD / MIN / MAX / INC / DEC / AND / OR / XOR.
    :param cta_v_map: optional CTA-v map layout. If omitted, the layout is
        inferred from the destination GMEM memref.
    :param internal_type: optional override for the TMA transfer element
        format; see :func:`tma_store` for semantics.

    Reconstructing a dynamic destination view can update its device-side TMA
    descriptor. Once TMA operations may be in flight, only the same warp that
    issues this operation may reconstruct the view.
    """
    if not isinstance(kind, cute.ReductionKind):
        raise TypeError(
            f"tma_reduce_store: unsupported kind {kind!r}; expected cute.ReductionKind"
        )
    kwargs = {
        "kind": ir.Attribute.parse(f"#cute_nvgpu.tma_reduce_kind<{kind.name}>"),
        "loc": loc,
        "ip": ip,
    }
    if cta_v_map is not None:
        kwargs["cta_v_map"] = cta_v_map.type.attribute

    if internal_type is not None:
        internal_mlir_ty = (
            internal_type.mlir_type
            if hasattr(internal_type, "mlir_type")
            else internal_type
        )
        kwargs["tma_format"] = _cute_nvgpu_ir.TmaDataFormat(
            _cute_nvgpu_ir.get_default_tma_format(internal_mlir_ty, False)
        )

    cutlass_lir.TmaReduceStoreOp(src.value, dst.value, **kwargs)


@dsl_user_op
def copy(
    src: cute.Tensor,
    dst: cute.Tensor,
    *,
    copy_atom: cute.CopyAtom,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Copy a tensor from src to dst using a given copy atom.
    """
    copy_atom = ir.Attribute.parse(f"{copy_atom.type}")
    cutlass_lir.CopyOp(src.value, dst.value, copy_atom=copy_atom, loc=loc, ip=ip)
