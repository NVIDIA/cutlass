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

from cutlass import AddressSpace, const_expr
from typing import Optional, Type, Union

from cutlass.cutlass_dsl import dsl_user_op
from cutlass import base_dsl

from cutlass._mlir import ir
import cutlass._mlir.dialects.cute as _cute_ir
import cutlass._mlir.dialects.cute_nvgpu as _cute_nvgpu_ir

from ..core import struct
from ..typing import Pointer, Int, Int32, Numeric, NumericMeta

TMEM_MAX_ALLOC_COLUMNS_MAP = {
    "sm_120": 512,
    "sm_107": 576,
    "sm_103": 512,
    "sm_100": 512,
}

TMEM_MIN_ALLOC_COLUMNS_MAP = {
    "sm_120": 32,
    "sm_107": 32,
    "sm_103": 32,
    "sm_100": 32,
}

SM100_TMEM_CAPACITY_COLUMNS = TMEM_MAX_ALLOC_COLUMNS_MAP["sm_100"]
SM100_TMEM_MIN_ALLOC_COLUMNS = TMEM_MIN_ALLOC_COLUMNS_MAP["sm_100"]


def _tmem_capability(compute_capability: Union[str, base_dsl.Arch]) -> str:
    """Key of the TMEM tables for a target: "sm_100a" or Arch.sm_100f -> "sm_100"."""
    if (
        isinstance(compute_capability, str)
        and compute_capability in base_dsl.Arch.__members__
    ):
        compute_capability = base_dsl.Arch[compute_capability]
    if isinstance(compute_capability, base_dsl.Arch):
        return f"sm_{compute_capability.major}{compute_capability.minor}"
    return compute_capability


def get_max_tmem_alloc_cols(compute_capability: Union[str, base_dsl.Arch]) -> int:
    """Get the tensor memory capacity in columns for a given compute capability.

    Returns the maximum TMEM capacity in columns available for the specified
    GPU compute capability.

    :param compute_capability: The compute capability string (e.g. "sm_100", "sm_103"),
                               a target name (e.g. "sm_100a") or an ``Arch``
    :type compute_capability: Union[str, Arch]
    :return: The TMEM capacity in columns
    :rtype: int
    :raises ValueError: If the compute capability is not supported
    """
    key = _tmem_capability(compute_capability)
    if key not in TMEM_MAX_ALLOC_COLUMNS_MAP:
        raise ValueError(f"Unsupported compute capability: {compute_capability}")
    return TMEM_MAX_ALLOC_COLUMNS_MAP[key]


def get_min_tmem_alloc_cols(compute_capability: Union[str, base_dsl.Arch]) -> int:
    """Get the minimum TMEM allocation columns for a given compute capability.

    Returns the minimum TMEM allocation columns available for the specified
    GPU compute capability.

    :param compute_capability: The compute capability string (e.g. "sm_100", "sm_103"),
                               a target name (e.g. "sm_100a") or an ``Arch``
    :type compute_capability: Union[str, Arch]
    :return: The minimum TMEM allocation columns
    :rtype: int
    :raises ValueError: If the compute capability is not supported
    """
    key = _tmem_capability(compute_capability)
    if key not in TMEM_MIN_ALLOC_COLUMNS_MAP:
        raise ValueError(f"Unsupported compute capability: {compute_capability}")
    return TMEM_MIN_ALLOC_COLUMNS_MAP[key]


Arch = base_dsl.Arch


def get_tmem_allocation_exclusive_threshold(
    arch: Union[str, base_dsl.Arch],
) -> Optional[int]:
    """Get the largest TMEM allocation that does not need exclusive allocation.

    For certain architectures (e.g., sm_107), there are more than 512 columns
    available in TMEM (e.g., 576). The columns above the threshold can only be
    used if TMEM is exclusively allocated. :func:`alloc_tmem` and
    :func:`dealloc_tmem` apply this rule themselves; kernels that size their
    own TMEM allocation use the threshold to know when it becomes exclusive.

    :param arch: The architecture, as the compute capability string taken by
                 :func:`get_max_tmem_alloc_cols` (e.g. "sm_107") or an ``Arch``
    :type arch: Union[str, Arch]
    :return: The column count above which an allocation is exclusive, or
             ``None`` if the architecture has no exclusive allocation
    :rtype: Optional[int]
    """
    if isinstance(arch, str):
        arch = base_dsl.Arch.from_string(arch)
    # sm_107, sm_107a and sm_107f
    if (arch.major, arch.minor) == (10, 7):
        return 512
    return None


def is_tmem_allocation_exclusive(
    num_columns: int, arch: Union[str, base_dsl.Arch]
) -> bool:
    """Determines whether exclusive allocation of TMEM is required

    For certain architectures (e.g., sm_107), there are more than 512 columns
    available in TMEM (e.g., 576). However, these extra columns can only be
    used if TMEM is exclusively allocated.

    :param num_columns: Number of columns to be allocated
    :type num_columns: int
    :param arch: The architecture, as the compute capability string taken by
                 :func:`get_max_tmem_alloc_cols` (e.g. "sm_107") or an ``Arch``
    :type arch: Union[str, Arch]

    :return: Returns True if all TMEM columns need to be exclusively allocated
    :rtype: bool
    """

    threshold = get_tmem_allocation_exclusive_threshold(arch)
    return threshold is not None and num_columns > threshold


@dsl_user_op
def retrieve_tmem_ptr(
    element_type: Type[Numeric],
    alignment: int,
    ptr_to_buffer_holding_addr: Pointer,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Pointer:
    """
    Retrieves a pointer to TMEM with the provided element type and alignment.

    :param element_type:               The pointee type of the pointer.
    :type element_type:                Type[Numeric]
    :param alignment:                  The alignment of the result pointer
    :type alignment:                   int
    :param ptr_to_buffer_holding_addr: A pointer to a SMEM buffer holding the TMEM address of the
                                       start of the allocation allocation
    :type ptr_to_buffer_holding_addr:  Pointer
    :return:                           A pointer to TMEM
    :rtype:                            Pointer
    """
    if not isinstance(element_type, NumericMeta):
        raise TypeError(
            f"element_type must be a type of Numeric, but got {element_type}"
        )

    if isinstance(ptr_to_buffer_holding_addr, struct._ScalarData):
        ptr_to_buffer_holding_addr = ptr_to_buffer_holding_addr.ptr

    res_ty = _cute_ir.PtrType.get(element_type.mlir_type, AddressSpace.tmem, alignment)
    return _cute_nvgpu_ir.arch_sm100_retrieve_tmem_ptr(
        res_ty,
        ptr_to_buffer_holding_addr.value,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def alloc_tmem(
    num_columns: Int,
    smem_ptr_to_write_address: Pointer,
    is_two_cta: Optional[bool] = None,
    *,
    arch: str = "sm_100",
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Allocates TMEM.

    This is a warp-collective operation. Every lane of exactly one uniform
    warp must execute it with the same operands. Do not place it under
    :func:`elect_one`; select the allocator with a warp-ID condition instead.
    Behavior is undefined if any participating lane has exited.

    :param num_columns: The number of TMEM columns to allocate
    :type num_columns:  Int
    :param smem_ptr_to_write_address: A pointer to a SMEM buffer where the TMEM address is written
                                      to
    :type smem_ptr_to_write_address:  Pointer
    :param is_two_cta:                Optional boolean parameter for 2-CTA MMAs
    :param arch:                      The architecture of the GPU.
    :type arch:                       str
    """
    tmem_max_alloc_cols = get_max_tmem_alloc_cols(arch)
    tmem_min_alloc_cols = get_min_tmem_alloc_cols(arch)
    # For special cases where there are more than 512 TMEM columns available
    # (e.g., sm_107 with 576 columns), TMEM allocations/deallocations need to
    # be marked as "exclusive" if more than 512 columns are requested.
    exclusive: Optional[bool] = None
    if isinstance(num_columns, int):
        exclusive = is_tmem_allocation_exclusive(
            num_columns, base_dsl.Arch.from_string(arch)
        )
        if (
            num_columns < tmem_min_alloc_cols
            or num_columns > tmem_max_alloc_cols
            or not ((num_columns & (num_columns - 1) == 0) or exclusive)
        ):
            err_msg = f"num_columns must be between {tmem_min_alloc_cols} and {tmem_max_alloc_cols}, "
            err_msg += "and must be pow of 2"
            err_msg += " except for arch-specific exceptions (e.g., exclusive allocation for sm_107)"
            err_msg += f", but got {num_columns}."
            raise ValueError(err_msg)

    if isinstance(smem_ptr_to_write_address, struct._ScalarData):
        smem_ptr_to_write_address = smem_ptr_to_write_address.ptr

    _cute_nvgpu_ir.arch_sm100_alloc_tmem(
        Int32(num_columns).ir_value(loc=loc, ip=ip),
        smem_ptr_to_write_address.value,
        is_two_cta=is_two_cta,
        exclusive=exclusive,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def relinquish_tmem_alloc_permit(
    is_two_cta: Optional[bool] = None,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Relinquishes the right to allocate TMEM so that other CTAs potentially in a different grid can
    allocate.

    This is a warp-collective operation. Every lane of an issuing warp must
    execute it. Do not place it under :func:`elect_one` or another condition
    that selects only part of a warp. The instruction's full-warp requirement
    does not by itself establish how many warps should issue it; follow the
    allocation protocol used by the kernel. Behavior is undefined if any
    participating lane has exited.

    """
    _cute_nvgpu_ir.arch_sm100_relinquish_tmem_alloc_permit(
        is_two_cta=is_two_cta, loc=loc, ip=ip
    )


@dsl_user_op
def dealloc_tmem(
    tmem_ptr: Pointer,
    num_columns: Int,
    is_two_cta: Optional[bool] = None,
    *,
    arch: str = "sm_100",
    exclusive: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Deallocates TMEM using the provided pointer and number of columns.

    This is a warp-collective operation. Every lane of exactly one uniform
    warp must execute it with the same operands. Do not place it under
    :func:`elect_one`; select the allocator with a warp-ID condition instead.
    Behavior is undefined if any participating lane has exited.

    :param tmem_ptr:    A pointer to the TMEM allocation to de-allocate
    :type tmem_ptr:     Pointer
    :param num_columns: The number of columns in the TMEM allocation
    :type num_columns:  Int
    :param is_two_cta:  Optional boolean parameter for 2-CTA MMAs
    :param arch:        The architecture of the GPU.
    :type arch:         str
    """
    tmem_min_alloc_cols = get_min_tmem_alloc_cols(arch)
    tmem_max_alloc_cols = get_max_tmem_alloc_cols(arch)
    # For special cases where there are more than 512 TMEM columns available
    # (e.g., sm_107 with 576 columns), TMEM allocations/deallocations need to
    # be marked as "exclusive" if more than 512 columns are requested.
    if exclusive is not None:
        exclusive = const_expr(exclusive)

    if isinstance(num_columns, int):
        inferred_exclusive = is_tmem_allocation_exclusive(
            num_columns, base_dsl.Arch.from_string(arch)
        )
        if inferred_exclusive and exclusive is False:
            raise ValueError(
                f"exclusive=False cannot deallocate {num_columns} columns on {arch}"
            )
        if exclusive is None:
            exclusive = inferred_exclusive

        if (
            num_columns < tmem_min_alloc_cols
            or num_columns > tmem_max_alloc_cols
            or not ((num_columns & (num_columns - 1) == 0) or inferred_exclusive)
        ):
            err_msg = f"num_columns must be between {tmem_min_alloc_cols} and {tmem_max_alloc_cols}, "
            err_msg += "and must be pow of 2"
            err_msg += " except for arch-specific exceptions (e.g., exclusive allocation for sm_107)"
            err_msg += f", but got {num_columns}."
            raise ValueError(err_msg)

    if isinstance(tmem_ptr, struct._ScalarData):
        tmem_ptr = tmem_ptr.ptr

    _cute_nvgpu_ir.arch_sm100_dealloc_tmem(
        tmem_ptr.value,
        Int32(num_columns).ir_value(loc=loc, ip=ip),
        is_two_cta=is_two_cta,
        exclusive=exclusive,
        loc=loc,
        ip=ip,
    )
