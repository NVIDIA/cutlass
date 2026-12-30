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

import enum
import re
import types
from functools import partial
from typing import (
    TYPE_CHECKING,
    Any,
    Optional,
    Tuple,
    Union,
    Callable,
    Literal,
    Type,
    TypeVar,
    overload,
)
from cutlass.base_dsl.common import _deprecated

from cutlass import base_dsl
from cutlass.base_dsl.common import DSLRuntimeError, DSLUserCodeError
from cutlass.base_dsl.diagnostics import DiagId
from cutlass.cutlass_dsl import T, dsl_user_op

import cutlass.cutlass_dsl as cutlass_dsl

from cutlass._mlir import ir
from cutlass._mlir.dialects import arith, builtin, llvm, math, nvvm as _nvvm_raw, vector
from cutlass._mlir_helpers.arith import ArithValue
from cutlass._mlir_helpers.vector import Vector

from .constants import WARP_SIZE
from .elect import make_warp_uniform

from ..core import size

from ..typing import (
    Int,
    Boolean,
    Integer,
    Int8,
    Int16,
    Uint16,
    Int32,
    Uint32,
    Int64,
    FloatNV8E5M3FNU,
    Float16,
    Float32,
    BFloat16,
    Numeric,
    Uint64,
    Pointer,
    Array,
    Tensor,
    as_numeric,
)

if TYPE_CHECKING:
    from ..tensor import TensorSSA


FULL_MASK = 0xFFFFFFFF


# ============================================================================
# NVVM Auto-Convert Proxy
# ============================================================================


class _NvvmAutoConvertProxy:
    """
    Proxy that wraps the raw MLIR nvvm dialect module.
    Automatically converts Numeric arguments to ir.Value when calling any nvvm operation.

    This enables users to write cleaner code without explicit .ir_value() calls:

    Before:
        nvvm.tcgen05_mma_smem_desc(
            Int32(x).ir_value(),
            Int32(y).ir_value(),
            ...
        )

    After:
        nvvm.tcgen05_mma_smem_desc(
            Int32(x),
            Int32(y),
            ...
        )
    """

    def __init__(self, nvvm_module: types.ModuleType) -> None:
        self._module = nvvm_module
        self._wrapped_cache: dict[str, Callable[..., Any]] = {}

    @staticmethod
    def _convert_arg(
        arg: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]
    ) -> Any:
        """Convert DSL objects to ir.Value while preserving Python immediates."""
        # Python primitive subclasses can expose ir_value(), but NVVM attribute
        # slots must receive them as compile-time immediates.
        if isinstance(arg, (bool, int, float)):
            return arg
        # Check for ir_value method (covers Numeric and other DSL types)
        if hasattr(arg, "ir_value") and callable(arg.ir_value):
            return arg.ir_value(loc=loc, ip=ip)
        if isinstance(arg, (list, tuple)):
            converted = [
                _NvvmAutoConvertProxy._convert_arg(item, loc, ip) for item in arg
            ]
            return type(arg)(converted)
        return arg

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self._module, name)

        # Non-callable attributes and enum classes pass through unchanged
        # Enum classes need attribute access (e.g., ShflKind.idx), but MLIR operation
        # classes should be wrapped for argument conversion when instantiated
        if (
            not callable(attr)
            or isinstance(attr, enum.EnumMeta)
            or hasattr(attr, "_mock_name")
        ):
            return attr

        # Use cache for wrapped callables
        if name not in self._wrapped_cache:

            def _make_wrapper(func: Callable[..., Any]) -> Callable[..., Any]:
                def wrapped(
                    *args: Any,
                    loc: Optional[ir.Location] = None,
                    ip: Optional[ir.InsertionPoint] = None,
                    **kwargs: Any,
                ) -> Any:
                    # Convert Numeric args to ir.Value (recursively handles lists/tuples)
                    converted_args = tuple(
                        _NvvmAutoConvertProxy._convert_arg(arg, loc, ip) for arg in args
                    )
                    converted_kwargs = {
                        k: _NvvmAutoConvertProxy._convert_arg(v, loc, ip)
                        for k, v in kwargs.items()
                    }
                    return func(*converted_args, loc=loc, ip=ip, **converted_kwargs)

                return wrapped

            self._wrapped_cache[name] = _make_wrapper(attr)

        return self._wrapped_cache[name]

    def __dir__(self) -> list[str]:
        return dir(self._module)

# Create the proxy instance to replace the raw nvvm module
nvvm = _NvvmAutoConvertProxy(_nvvm_raw)

_RESULT_TYPE_INFERRED_PACKED_F32X2_OPS = (
    nvvm.add_packed_f32x2,
    nvvm.sub_packed_f32x2,
    nvvm.mul_packed_f32x2,
    nvvm.fma_packed_f32x2,
    _nvvm_raw.add_packed_f32x2,
    _nvvm_raw.sub_packed_f32x2,
    _nvvm_raw.mul_packed_f32x2,
    _nvvm_raw.fma_packed_f32x2,
)


# ============================================================================
# Helper
# ============================================================================


def _enhance_enum_with_str_mapping(enum_class: Any) -> Any:
    """
    Enhance an IntEnum class with automatic string-to-enum conversion.

    Builds a reverse mapping from __str__() output to enum members and adds
    a from_str() class method for conversion. Safe to call multiple times
    (idempotent - won't re-enhance if already enhanced).

    :param enum_class: The enum class to enhance
    :return: The enhanced enum class (for chaining)
    """
    # Skip if already enhanced
    if hasattr(enum_class, "from_str"):
        return enum_class

    # Build reverse mapping from string representation to enum member
    str_to_enum_map = {}
    for member in enum_class:
        str_repr = str(member)
        if str_repr in str_to_enum_map:
            raise ValueError(
                f"Duplicate string representation '{str_repr}' in {enum_class.__name__}"
            )
        str_to_enum_map[str_repr] = member

    # Add from_str class method
    def from_str(cls: Any, s: Any) -> Any:
        """
        Convert a string literal to the corresponding enum member.

        :param s: String representation of the enum member
        :return: The enum member (or None if s is None)
        :raises ValueError: If the string is not a valid enum member
        :raises TypeError: If an enum is passed instead of a string
        """

        if s is None:
            return None

        # Check if user passed an enum (should be a string literal instead)
        # This catches cases where user passes e.g., FPRoundingMode.RN instead of "rn"
        from enum import Enum

        if isinstance(s, Enum):
            raise TypeError(
                f"Expected a string literal for {cls.__name__}, but got enum '{type(s).__name__}.{s.name}'. "
                f"Please pass a string instead (e.g., '{str(s)}' instead of {type(s).__name__}.{s.name}). "
                f"Valid string options are: {sorted(str_to_enum_map.keys())}"
            )

        if s not in str_to_enum_map:
            valid_options = sorted(str_to_enum_map.keys())
            raise ValueError(
                f"Invalid {cls.__name__} string: '{s}'. "
                f"Valid options are: {valid_options}"
            )
        return str_to_enum_map[s]

    enum_class.from_str = classmethod(from_str)
    return enum_class


def _cutlass_dtype_to_reduction_type_str(cutlass_dtype: type[Numeric]) -> str:
    """
    Convert cutlass data type to ReductionType string literal.

    :param cutlass_dtype: Cutlass data type (e.g., cutlass.Uint32, cutlass.Float32)
    :type cutlass_dtype: type[Numeric]
    :return: ReductionType string literal (e.g., "u32", "f32")
    :rtype: str
    :raises ValueError: If cutlass_dtype is not supported for reduction operations

    Supported conversions:
        cutlass.Uint32 -> "u32"
        cutlass.Uint64 -> "u64"
        cutlass.Int32 -> "s32"
        cutlass.Int64 -> "s64"
        cutlass.Float32 -> "f32"
        cutlass.Float64 -> "f64"
        cutlass.Float16 -> "f16"
        cutlass.BFloat16 -> "bf16"
    """
    import cutlass

    # Mapping from cutlass types to ReductionType string literals
    dtype_map = {
        cutlass.Uint32: "u32",
        cutlass.Uint64: "u64",
        cutlass.Int32: "s32",
        cutlass.Int64: "s64",
        cutlass.Float32: "f32",
        cutlass.Float64: "f64",
        cutlass.Float16: "f16",
        cutlass.BFloat16: "bf16",
    }

    if cutlass_dtype not in dtype_map:
        valid_types = ", ".join([t.__name__ for t in dtype_map.keys()])
        raise ValueError(
            f"Invalid cutlass dtype for reduction: '{cutlass_dtype.__name__}'. "
            f"Valid types are: {valid_types}"
        )

    return dtype_map[cutlass_dtype]


def _reduction_type_str_to_cutlass_dtype(dtype_str: str) -> type[Numeric]:
    """
    Convert ReductionType string literal to cutlass data type.

    :param dtype_str: ReductionType string literal (e.g., "u32", "f32")
    :type dtype_str: str
    :return: Cutlass data type (e.g., cutlass.Uint32, cutlass.Float32)
    :rtype: type[Numeric]
    :raises ValueError: If dtype_str is not supported for reduction operations

    Supported conversions:
        "b32" -> cutlass.Uint32 (bitwise operations use unsigned)
        "b64" -> cutlass.Uint64 (bitwise operations use unsigned)
        "u32" -> cutlass.Uint32
        "u64" -> cutlass.Uint64
        "s32" -> cutlass.Int32
        "s64" -> cutlass.Int64
        "f32" -> cutlass.Float32
        "f64" -> cutlass.Float64
        "f16" -> cutlass.Float16
        "bf16" -> cutlass.BFloat16
    """
    import cutlass

    # Mapping from ReductionType string literals to cutlass types
    str_to_dtype_map = {
        "b32": cutlass.Uint32,  # Bitwise operations use unsigned
        "b64": cutlass.Uint64,
        "u32": cutlass.Uint32,
        "u64": cutlass.Uint64,
        "s32": cutlass.Int32,
        "s64": cutlass.Int64,
        "f32": cutlass.Float32,
        "f64": cutlass.Float64,
        "f16": cutlass.Float16,
        "bf16": cutlass.BFloat16,
        # Vector types - map to base scalar type
        "f16x2": cutlass.Float16,
        "bf16x2": cutlass.BFloat16,
    }

    if dtype_str not in str_to_dtype_map:
        valid_options = sorted(str_to_dtype_map.keys())
        raise ValueError(
            f"Invalid ReductionType string: '{dtype_str}'. "
            f"Valid options are: {valid_options}"
        )

    return str_to_dtype_map[dtype_str]


# ============================================================================
# Function
# ============================================================================


@dsl_user_op
def lane_idx(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the lane index of the current thread within the warp.
    """
    return Int32(nvvm.read_ptx_sreg_laneid(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def linear_thread_idx(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the linear thread index within the CTA.
    """
    tid_x = Int32(nvvm.read_ptx_sreg_tid_x(T.i32(), loc=loc, ip=ip))
    tid_y = Int32(nvvm.read_ptx_sreg_tid_y(T.i32(), loc=loc, ip=ip))
    tid_z = Int32(nvvm.read_ptx_sreg_tid_z(T.i32(), loc=loc, ip=ip))
    ntid_x = Int32(nvvm.read_ptx_sreg_ntid_x(T.i32(), loc=loc, ip=ip))
    ntid_y = Int32(nvvm.read_ptx_sreg_ntid_y(T.i32(), loc=loc, ip=ip))
    return tid_x + tid_y * ntid_x + tid_z * ntid_x * ntid_y


@dsl_user_op
def warp_idx(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the logical warp index within a CTA, computed from the CTA thread
    index registers.
    """
    tid = linear_thread_idx(loc=loc, ip=ip)
    return make_warp_uniform(tid // WARP_SIZE, loc=loc, ip=ip)


@dsl_user_op
def physical_warp_id(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the physical warp slot identifier from the PTX ``%warpid`` special
    register.

    PTX documents ``%warpid`` as a diagnostic register whose value may change
    during execution, for example after rescheduling. Use :func:`warp_idx` when
    kernel code needs a stable logical warp index within a CTA.

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-warpid>`__.
    """
    return Int32(nvvm.read_ptx_sreg_warpid(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def thread_idx(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Tuple[Int32, Int32, Int32]:
    """
    Returns the thread index within a CTA.
    """
    return (
        Int32(nvvm.read_ptx_sreg_tid_x(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_tid_y(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_tid_z(T.i32(), loc=loc, ip=ip)),
    )


@dsl_user_op
def block_dim(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Tuple[Int32, Int32, Int32]:
    """
    Returns the number of threads in each dimension of the CTA.
    """
    return (
        Int32(nvvm.read_ptx_sreg_ntid_x(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_ntid_y(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_ntid_z(T.i32(), loc=loc, ip=ip)),
    )


@dsl_user_op
def block_idx(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Tuple[Int32, Int32, Int32]:
    """
    Returns the CTA identifier within a grid.
    """
    return (
        Int32(nvvm.read_ptx_sreg_ctaid_x(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_ctaid_y(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_ctaid_z(T.i32(), loc=loc, ip=ip)),
    )


@dsl_user_op
def grid_dim(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Tuple[Int32, Int32, Int32]:
    """
    Returns the number of CTAs in each dimension of the grid.
    """
    return (
        Int32(nvvm.read_ptx_sreg_nctaid_x(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_nctaid_y(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_nctaid_z(T.i32(), loc=loc, ip=ip)),
    )


@dsl_user_op
def cluster_idx(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Tuple[Int32, Int32, Int32]:
    """
    Returns the cluster identifier within a grid.
    """
    return (
        Int32(nvvm.read_ptx_sreg_clusterid_x(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_clusterid_y(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_clusterid_z(T.i32(), loc=loc, ip=ip)),
    )


@dsl_user_op
def cluster_dim(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Tuple[Int32, Int32, Int32]:
    """
    Returns the number of clusters in each dimension of the grid.
    """
    return (
        Int32(nvvm.read_ptx_sreg_nclusterid_x(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_nclusterid_y(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_nclusterid_z(T.i32(), loc=loc, ip=ip)),
    )


@dsl_user_op
def block_in_cluster_idx(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Tuple[Int32, Int32, Int32]:
    """
    Returns the CTA index within a cluster across all dimensions.
    """
    return (
        Int32(nvvm.read_ptx_sreg_cluster_ctaid_x(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_cluster_ctaid_y(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_cluster_ctaid_z(T.i32(), loc=loc, ip=ip)),
    )


@dsl_user_op
def block_in_cluster_dim(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Tuple[Int32, Int32, Int32]:
    """
    Returns the dimensions of the cluster.
    """
    return (
        Int32(nvvm.read_ptx_sreg_cluster_nctaid_x(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_cluster_nctaid_y(T.i32(), loc=loc, ip=ip)),
        Int32(nvvm.read_ptx_sreg_cluster_nctaid_z(T.i32(), loc=loc, ip=ip)),
    )


@dsl_user_op
def cluster_size(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the number of CTA within the cluster.
    """
    return Int32(nvvm.read_ptx_sreg_cluster_nctarank(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def block_idx_in_cluster(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the linearized identifier of the CTA within the cluster.
    """
    return Int32(nvvm.read_ptx_sreg_cluster_ctarank(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def dynamic_smem_size(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the dynamic shared-memory size requested at launch.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-dynamic-smem-size
    """
    return Int32(nvvm.read_ptx_sreg_dynamic_smem_size(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def total_smem_size(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the ``%total_smem_size`` special-register value for the CTA.

    PTX defines this as the total statically and dynamically allocated CTA
    shared memory, excluding the reserved system region, reported in multiples
    of the target architecture's shared-memory allocation unit.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-total-smem-size

    :return: Total CTA shared-memory size in target allocation units
    :rtype: Int32
    """
    return Int32(nvvm.read_ptx_sreg_total_smem_size(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def aggr_smem_size(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the ``%aggr_smem_size`` special-register value for the CTA (sm_90+).

    PTX defines this as user shared memory plus the reserved system shared-memory
    region for the CTA.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-aggr-smem-size

    :return: Aggregate CTA shared-memory size
    :rtype: Int32
    """
    return Int32(nvvm.read_ptx_sreg_aggr_smem_size(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def gridid(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns a unique identifier for the current grid launch.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-gridid

    :return: Grid launch identifier
    :rtype: Int32
    """
    return Int32(nvvm.read_ptx_sreg_gridid(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def nwarpid(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the maximum number of warp slots (warp IDs) per SM.

    Defines the valid range for physical_warp_id() as [0, nwarpid() - 1].

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-nwarpid

    :return: Number of warp slots per SM
    :rtype: Int32
    """
    return Int32(nvvm.read_ptx_sreg_nwarpid(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def warpsize(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the warp size in threads as a runtime register read (``%WARP_SZ``).

    Prefer the compile-time ``WARP_SIZE`` constant unless a runtime read is
    specifically required; both are 32 on current hardware.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-warpid-nwarpid-warpsize

    :return: Warp size in threads
    :rtype: Int32
    """
    return Int32(nvvm.read_ptx_sreg_warpsize(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def globaltimer(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int64:
    """
    Returns the 64-bit global nanosecond timer (``%globaltimer``).

    Intended for use by NVIDIA tools: the behavior is target-specific and may
    change or be removed on future architectures.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-globaltimer-globaltimer-lo-globaltimer-hi

    :return: Global timer value in nanoseconds
    :rtype: Int64
    """
    return Int64(nvvm.read_ptx_sreg_globaltimer(T.i64(), loc=loc, ip=ip))


@dsl_user_op
def globaltimer_lo(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the low 32 bits of the global nanosecond timer (``%globaltimer_lo``).

    :return: Low 32 bits of the global timer
    :rtype: Int32
    """
    return Int32(nvvm.read_ptx_sreg_globaltimer_lo(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def shuffle_sync_op(
    value: Union[Numeric, "TensorSSA"],  # type: ignore[name-defined]  # noqa: F821
    offset: Int,
    mask: Int = FULL_MASK,
    mask_and_clamp: Int = WARP_SIZE - 1,
    kind: nvvm.ShflKind = nvvm.ShflKind.idx,  # type: ignore[name-defined]
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Numeric, "TensorSSA"]:  # type: ignore[name-defined]  # noqa: F821
    """
    Shuffles a value within the threads of a warp.

    :param value:          The value to shuffle
    :type value:           Numeric or TensorSSA
    :param mask:           A mask describing the threads participating in this operation
    :type mask:            Int
    :param offset:         A source lane or a source lane offset depending on kind
    :type offset:          Int
    :param mask_and_clamp: An integer containing two packed values specifying a mask for logically
                           splitting warps into sub-segments and an upper bound for clamping the
                           source lane index.
    :type mask_and_clamp:  Int
    :param kind:           The kind of shuffle, can be idx, up, down, or bfly
    :type kind:            ShflKind
    :return:               The shuffled value
    :rtype:                Numeric
    """
    from ..tensor import TensorSSA

    if isinstance(value, TensorSSA):
        bit_width = value.dtype.width * size(value.shape)
        if bit_width == 32:
            i32_val = llvm.bitcast(
                T.i32(), value.ir_value(loc=loc, ip=ip), loc=loc, ip=ip
            )
            i32_res = nvvm.shfl_sync(
                Int32(mask).ir_value(loc=loc, ip=ip),
                i32_val,
                Int32(offset).ir_value(loc=loc, ip=ip),
                Int32(mask_and_clamp).ir_value(loc=loc, ip=ip),
                kind,
                loc=loc,
                ip=ip,
            )
            result_vec = llvm.bitcast(value.type, i32_res, loc=loc, ip=ip)
            return TensorSSA(result_vec, value.shape, value.dtype)
        else:
            raise ValueError(f"shuffle_sync only supports 32 bit, but got {value.type}")

    if not isinstance(value, Numeric):
        value = as_numeric(value)

    if value.width > 64:
        raise ValueError("shuffle_sync only supports values up to 64 bits")

    orig_type = type(value)

    if value.width < 32:
        if value.dtype.is_float:
            value = value.to(Float32)
        else:
            assert isinstance(value, Integer)
            if value.signed:
                value = value.to(Int32)
            else:
                value = value.to(Uint32)
        return orig_type(
            nvvm.shfl_sync(
                Int32(mask).ir_value(loc=loc, ip=ip),
                value.ir_value(loc=loc, ip=ip),
                Int32(offset).ir_value(loc=loc, ip=ip),
                Int32(mask_and_clamp).ir_value(loc=loc, ip=ip),
                kind,
                loc=loc,
                ip=ip,
            )
        )
    elif value.width == 32:
        return orig_type(
            nvvm.shfl_sync(
                Int32(mask).ir_value(loc=loc, ip=ip),
                value.ir_value(loc=loc, ip=ip),
                Int32(offset).ir_value(loc=loc, ip=ip),
                Int32(mask_and_clamp).ir_value(loc=loc, ip=ip),
                kind,
                loc=loc,
                ip=ip,
            )
        )
    else:
        if value.width != 64:
            raise ValueError(
                "shuffle_sync only supports 64 bits values when the bit width is larger than 32"
            )
        value = llvm.bitcast(
            T.i64(), value.to(ir.Value, loc=loc, ip=ip), loc=loc, ip=ip
        )
        # extract low 32 bits
        low_32_bits = arith.trunci(T.i32(), value, loc=loc, ip=ip)
        # extract high 32 bits
        high_32_bits = arith.shrui(
            value, Int64(32).ir_value(loc=loc, ip=ip), loc=loc, ip=ip
        )
        high_32_bits = arith.trunci(T.i32(), high_32_bits, loc=loc, ip=ip)

        low_32_bits_shfl = nvvm.shfl_sync(
            Int32(mask).ir_value(loc=loc, ip=ip),
            low_32_bits,
            Int32(offset).ir_value(loc=loc, ip=ip),
            Int32(mask_and_clamp).ir_value(loc=loc, ip=ip),
            kind,
            loc=loc,
            ip=ip,
        )
        high_32_bits_shfl = nvvm.shfl_sync(
            Int32(mask).ir_value(loc=loc, ip=ip),
            high_32_bits,
            Int32(offset).ir_value(loc=loc, ip=ip),
            Int32(mask_and_clamp).ir_value(loc=loc, ip=ip),
            kind,
            loc=loc,
            ip=ip,
        )

        # combine low and high 32 bits
        low_64_bit = arith.extui(T.i64(), low_32_bits_shfl, loc=loc, ip=ip)
        high_64_bit = arith.extui(T.i64(), high_32_bits_shfl, loc=loc, ip=ip)
        shlf_res = arith.shli(
            high_64_bit, Int64(32).ir_value(loc=loc, ip=ip), loc=loc, ip=ip
        )
        shlf_res = arith.ori(shlf_res, low_64_bit, loc=loc, ip=ip)
        shlf_res = llvm.bitcast(orig_type.mlir_type, shlf_res, loc=loc, ip=ip)
        return orig_type(shlf_res)


shuffle_sync = partial(shuffle_sync_op, kind=nvvm.ShflKind.idx)
# shfl.up clamps at the *lower* segment boundary, so the packed clamp must be 0
# (not WARP_SIZE-1). With the generic 31 default every lane's source falls below
# the bound and keeps its own value (identity). Callers can still override
# mask_and_clamp for segmented shuffles.
shuffle_sync_up = partial(shuffle_sync_op, kind=nvvm.ShflKind.up, mask_and_clamp=0)
shuffle_sync_down = partial(shuffle_sync_op, kind=nvvm.ShflKind.down)
shuffle_sync_bfly = partial(shuffle_sync_op, kind=nvvm.ShflKind.bfly)


@dsl_user_op
def movmatrix_trans(
    src: Int32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32:
    """Transposes an 8x8 matrix of 16-bit elements held across a warp.

    Alias of `cutlass.experimental.primitives.movmatrix_trans`, which holds the
    full documentation. The import is deferred because
    `cutlass.experimental.primitives` imports from `cutlass.cute.arch` at module
    load time; importing it back at module scope here would be circular.
    """
    from cutlass.experimental.primitives import movmatrix_trans as _movmatrix_trans

    return _movmatrix_trans(src, loc=loc, ip=ip)


@dsl_user_op
def warp_reduction(
    val: Numeric,
    op: Callable,
    *,
    threads_in_group: int = WARP_SIZE,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """warp reduction of a Numeric value(e.g.Float32) by shuffle_sync_bfly, accepts custom binary operator.
    The threads_in_group is the number of threads reduction group in a warp.
    E.g. WARP_SIZE (32) means the whole warp reduced in one group. 8 means the warp is divided into 4 thread groups, each group has 8 threads in reduction.


    :param val: register value
    :type val: cutlass.Numeric
    :param op: binary operator
    :type op: Callable
    :param threads_in_group: the number of threads reduction group in a warp
    :type threads_in_group: int
    :return: reduced value
    :rtype: cutlass.Numeric
    """
    offset = threads_in_group // 2

    while offset > 0:
        val = op(
            val,
            shuffle_sync_bfly(
                val, offset=offset, mask=-1, mask_and_clamp=31, loc=loc, ip=ip
            ),
        )
        offset = offset // 2
    return val


warp_reduction_max = partial(
    warp_reduction,
    op=lambda x, y: fmax(x, y) if isinstance(x, Float32) else cutlass_dsl.max(x, y),
)
warp_reduction_sum = partial(warp_reduction, op=lambda x, y: x + y)


@dsl_user_op
def barrier(
    *,
    barrier_id: Optional[Int] = None,
    number_of_threads: Optional[Int] = None,
    aligned: bool = True,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Arrive at and wait on a barrier, optionally named.

    ``aligned=True`` preserves the legacy ``bar.sync`` form, which requires
    threads in the CTA to execute the same instruction. Use ``aligned=False``
    when specialized warps rendezvous through separate control-flow paths.
    """
    if barrier_id is not None:
        barrier_id = Int32(barrier_id).ir_value(loc=loc, ip=ip)

    if number_of_threads is not None:
        number_of_threads = Int32(number_of_threads).ir_value(loc=loc, ip=ip)

    # TODO: support barrier with reduction result
    if aligned:
        nvvm.barrier(
            barrier_id=barrier_id,
            number_of_threads=number_of_threads,
            loc=loc,
            ip=ip,
        )
    else:
        if barrier_id is None:
            barrier_id = Int32(0).ir_value(loc=loc, ip=ip)
        nvvm.barrier_cta_sync(
            barrier_id=barrier_id,
            thread_count=number_of_threads,
            aligned=False,
            loc=loc,
            ip=ip,
        )


@dsl_user_op
def barrier_arrive(
    *,
    barrier_id: Optional[Int] = None,
    number_of_threads: Optional[Int] = None,
    aligned: bool = True,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """Issue a non-blocking arrive on a CTA-scoped named barrier.

    The PTX ISA distinguishes two flavors of the arrive instruction:

    - ``aligned=True`` (default) emits ``bar.arrive`` (legacy syntax with
      implicit ``.aligned``). All threads in the CTA must reach this
      instruction (i.e. it must lie outside divergent control flow).
    - ``aligned=False`` emits ``barrier.cta.arrive`` (no ``.aligned``
      modifier), which is required when the participating threads do not
      necessarily execute the same instruction (e.g. when only a subset of
      threads or warps in the CTA issue the arrive).

    See the `PTX documentation
    <https://docs.nvidia.com/cuda/parallel-thread-execution/index.html#parallel-synchronization-and-communication-instructions-bar-barrier>`__
    for details on the aligned vs. unaligned variants.
    """
    if barrier_id is not None:
        barrier_id = Int32(barrier_id).ir_value(loc=loc, ip=ip)
    else:
        barrier_id = Int32(0).ir_value(loc=loc, ip=ip)

    if number_of_threads is None:
        raise ValueError(
            "barrier_arrive needs pass number_of_threads to arrive the barrier",
        )
    number_of_threads = Int32(number_of_threads).ir_value(loc=loc, ip=ip)

    if aligned:
        nvvm.barrier_arrive(
            barrier_id=barrier_id,
            number_of_threads=number_of_threads,
            loc=loc,
            ip=ip,
        )
    else:
        # The unaligned variant uses `barrier.cta.arrive` (without the
        # `.aligned` modifier). The legacy `bar.arrive` instruction is
        # implicitly aligned and cannot express this case.
        nvvm.barrier_cta_arrive(
            barrier_id=barrier_id,
            thread_count=number_of_threads,
            aligned=False,
            loc=loc,
            ip=ip,
        )


@dsl_user_op
def sync_threads(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    Synchronizes all threads within a CTA.
    """
    nvvm.barrier(loc=loc, ip=ip)


@dsl_user_op
def sync_warp(
    mask: Int = FULL_MASK,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Performs a warp-wide sync with an optional mask.
    """
    nvvm.bar_warp_sync(Int32(mask).ir_value(loc=loc, ip=ip), loc=loc, ip=ip)


@dsl_user_op
def fence_acq_rel_cta(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    Fence operation with acquire-release semantics at CTA (block) scope.

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#parallel-synchronization-and-communication-instructions-membar>`__.
    """
    llvm.fence(llvm.AtomicOrdering.acq_rel, syncscope="block", loc=loc, ip=ip)


@dsl_user_op
def fence_acq_rel_cluster(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    Fence operation with acquire-release semantics at cluster scope.

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#parallel-synchronization-and-communication-instructions-membar>`__.
    """
    llvm.fence(llvm.AtomicOrdering.acq_rel, syncscope="cluster", loc=loc, ip=ip)


@dsl_user_op
def fence_acq_rel_gpu(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    Fence operation with acquire-release semantics at GPU (device) scope.

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#parallel-synchronization-and-communication-instructions-membar>`__.
    """
    llvm.fence(llvm.AtomicOrdering.acq_rel, syncscope="device", loc=loc, ip=ip)


@dsl_user_op
def fence_acq_rel_sys(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    Fence operation with acquire-release semantics at system scope.

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#parallel-synchronization-and-communication-instructions-membar>`__.
    """
    llvm.fence(llvm.AtomicOrdering.acq_rel, loc=loc, ip=ip)


@dsl_user_op
def cp_async_commit_group(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    Commits all prior initiated but uncommitted cp.async instructions.

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#data-movement-and-conversion-instructions-cp-async-commit-group>`__.
    """
    nvvm.cp_async_commit_group(loc=loc, ip=ip)


@dsl_user_op
def cp_async_wait_group(
    n: Int, *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    Waits till only a specified numbers of cp.async groups are pending.

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#data-movement-and-conversion-instructions-cp-async-wait-group-cp-async-wait-all>`__.
    """
    nvvm.cp_async_wait_group(n, loc=loc, ip=ip)


@dsl_user_op
def cp_async_bulk_commit_group(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    Commits all prior initiated but uncommitted cp.async.bulk instructions.

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#data-movement-and-conversion-instructions-cp-async-bulk-commit-group>`__.
    """
    nvvm.cp_async_bulk_commit_group(loc=loc, ip=ip)


@dsl_user_op
def cp_async_bulk_wait_group(
    group: Int,
    *,
    read: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Waits till only a specified numbers of cp.async.bulk groups are pending.

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#data-movement-and-conversion-instructions-cp-async-bulk-wait-group>`__.
    """
    nvvm.cp_async_bulk_wait_group(group, read=read, loc=loc, ip=ip)


@dsl_user_op
def cluster_wait(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    A cluster-wide wait operation.
    """
    nvvm.cluster_wait(loc=loc, ip=ip)


@dsl_user_op
def cluster_arrive(
    *,
    aligned: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    A cluster-wide arrive operation.
    """
    nvvm.cluster_arrive(aligned=aligned, loc=loc, ip=ip)


@dsl_user_op
def cluster_arrive_relaxed(
    *,
    aligned: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    A cluster-wide arrive operation with relaxed semantics.
    """
    nvvm.cluster_arrive_relaxed(aligned=aligned, loc=loc, ip=ip)


@dsl_user_op
def fence_proxy(
    kind: Literal[
        "alias", "async", "async.global", "async.shared", "tensormap", "generic"
    ],
    *,
    space: Optional[Literal["cta", "cluster"]] = None,
    use_intrinsic: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Fence operation to ensure memory consistency between proxies.

    :param kind: Proxy kind string literal:
        - "alias" : Alias proxy
        - "async" : Async proxy
        - "async.global" : Async global proxy
        - "async.shared" : Async shared proxy
        - "tensormap" : Tensormap proxy
        - "generic" : Generic proxy
    :type kind: Literal["alias", "async", "async.global", "async.shared", "tensormap", "generic"]
    :param space: Shared memory space scope string literal (optional):
        - "cta" : CTA (Cooperative Thread Array) scope
        - "cluster" : Cluster scope
    :type space: Optional[Literal["cta", "cluster"]]
    :param use_intrinsic: Whether to use intrinsic version
    """
    from cutlass._mlir.dialects.nvvm import (
        SharedSpace,
        ProxyKind,
    )

    # Enhance enum with str mapping
    SharedSpace = _enhance_enum_with_str_mapping(SharedSpace)
    ProxyKind = _enhance_enum_with_str_mapping(ProxyKind)

    kind = ProxyKind.from_str(kind)
    space = SharedSpace.from_str(space)

    nvvm.fence_proxy(
        kind=kind,
        space=space,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def _vote_sync_op(
    pred: Boolean,
    kind: Literal["any", "all", "uni", "ballot"],
    mask: Int = FULL_MASK,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Boolean]:
    """
    Performs a vote operation across the warp.
    """
    return_type = Int32 if kind == "ballot" else Boolean

    from cutlass._mlir.dialects.nvvm import VoteSyncKind

    VoteSyncKind = _enhance_enum_with_str_mapping(VoteSyncKind)

    return return_type(
        nvvm.vote_sync(
            Int32(mask).ir_value(loc=loc, ip=ip),
            Boolean(pred).ir_value(loc=loc, ip=ip),
            VoteSyncKind.from_str(kind),
            loc=loc,
            ip=ip,
        )
    )


def vote_ballot_sync(
    pred: Boolean,
    mask: Int = FULL_MASK,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32:
    """Performs a ballot operation across the warp.

    It copies the predicate from each thread in mask into the corresponding bit position of
    destination register d, where the bit position corresponds to the thread's lane id.

    :param pred: The predicate value for the current thread
    :type pred: Boolean
    :param mask: A 32-bit integer mask specifying which threads participate, defaults to all threads (0xFFFFFFFF)
    :type mask: Int, optional
    :return: A 32-bit integer where each bit represents a thread's predicate value
    :rtype: Int32

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#parallel-synchronization-and-communication-instructions-vote-sync>`__.
    """
    return _vote_sync_op(pred, "ballot", mask, loc=loc, ip=ip)


@dsl_user_op
def vote_any_sync(
    pred: Boolean,
    mask: Int = FULL_MASK,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Boolean:
    """True if source predicate is True for any non-exited threads in mask. Negate the source
    predicate to compute .none.

    :param pred: The predicate value for the current thread
    :type pred: Boolean
    :param mask: A 32-bit integer mask specifying which threads participate, defaults to all
                threads (0xFFFFFFFF)
    :type mask: Int, optional
    :return: A boolean value indicating if the source predicate is True for all non-exited
            threads in mask
    :rtype: Boolean

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#parallel-synchronization-and-communication-instructions-vote-sync>`__.
    """
    return _vote_sync_op(pred, "any", mask, loc=loc, ip=ip)


@dsl_user_op
def vote_all_sync(
    pred: Boolean,
    mask: Int = FULL_MASK,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Boolean:
    """True if source predicate is True for all non-exited threads in mask. Negate the source
    predicate to compute .none.

    :param pred: The predicate value for the current thread
    :type pred: Boolean
    :param mask: A 32-bit integer mask specifying which threads participate, defaults to all
                threads (0xFFFFFFFF)
    :type mask: Int, optional
    :return: A boolean value indicating if the source predicate is True for all non-exited
            threads in mask
    :rtype: Boolean

    See the `PTX documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/#parallel-synchronization-and-communication-instructions-vote-sync>`__.
    """
    return _vote_sync_op(pred, "all", mask, loc=loc, ip=ip)


@dsl_user_op
def vote_uni_sync(
    pred: Boolean,
    mask: Int = FULL_MASK,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Boolean:
    """True f source predicate has the same value in all non-exited threads in mask. Negating
    the source predicate also computes .uni

    :param pred: The predicate value for the current thread
    :type pred: Boolean
    :param mask: A 32-bit integer mask specifying which threads participate, defaults to all
                threads (0xFFFFFFFF)
    :type mask: Int, optional
    :return: A boolean value indicating if the source predicate is True for all non-exited
            threads in mask
    :rtype: Boolean
    """
    return _vote_sync_op(pred, "uni", mask, loc=loc, ip=ip)


@dsl_user_op
def popc(
    value: Numeric,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """
    Performs a population count operation.
    """
    if not isinstance(value, Numeric):
        value = as_numeric(value)
    return type(value)(math.ctpop(value.ir_value(loc=loc, ip=ip), loc=loc, ip=ip))


@dsl_user_op
def fence_view_async_tmem_op(
    kind: Literal["load", "store"],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Perform a fence operation on the async TMEM load or store.

    .. note::
        This function is only available on sm_100a and above.
        The fence is required to synchronize the TMEM load/store
        and let the pipeline release or commit the buffer.

        Take a mma2acc pipeline as an example of LOAD fence, the ACC tensor is from TMEM.
        ```
        # Start to copy ACC from TMEM to register
        cute.copy(tmem_load, tACC, rACC)
        fence_view_async_tmem_load()
        # After fence, we can ensure the TMEM buffer is consumed totally.
        # Release the buffer to let the MMA know it can overwrite the buffer.
        mma2accum_pipeline.consumer_release(curr_consumer_state)
        ```
        Take a TS GEMM kernel as an example of STORE fence, the A tensor is from TMEM.
        ```
        # Start to copy A from register to TMEM
        cute.copy(tmem_store, rA, tA)
        fence_view_async_tmem_store()
        # After fence, we can ensure the TMEM buffer is ready.
        # Commit the buffer to let the MMA know it can start to load A.
        tmem_mma_pipeline.producer_commit(curr_producer_state)
        ```


    :param kind: The kind of fence operation to perform ("load", "store").
    :type kind: Literal["load", "store"]
    """
    from cutlass._mlir.dialects.nvvm import Tcgen05WaitKind

    # Enhance enum and convert string literal to enum type
    Tcgen05WaitKind = _enhance_enum_with_str_mapping(Tcgen05WaitKind)
    kind = Tcgen05WaitKind.from_str(kind)

    nvvm.tcgen05_wait(kind=kind, loc=loc, ip=ip)


fence_view_async_tmem_load = partial(fence_view_async_tmem_op, kind="load")
fence_view_async_tmem_store = partial(fence_view_async_tmem_op, kind="store")


@dsl_user_op
def fence_view_async_shared(
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Perform a fence operation on the async shared memory load or store.

    .. note::
        This function is only available on sm_90 or higher.
        The fence is required to synchronize the shared memory load/store
        and let the pipeline release or commit the buffer.

        This function is usually used for async execution unit (like TMA, UMMA) after the load/store operations.
    """
    # Use the fence_proxy wrapper function with string literals
    fence_proxy(kind="async.shared", space="cta", loc=loc, ip=ip)


@dsl_user_op
def setmaxregister_increase(
    reg_count: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    from cutlass._mlir.dialects.nvvm import SetMaxRegisterAction

    return nvvm.setmaxregister(reg_count, SetMaxRegisterAction.increase, loc=loc, ip=ip)


@dsl_user_op
def setmaxregister_decrease(
    reg_count: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    from cutlass._mlir.dialects.nvvm import SetMaxRegisterAction

    return nvvm.setmaxregister(reg_count, SetMaxRegisterAction.decrease, loc=loc, ip=ip)


@dsl_user_op
@_deprecated("API is deprecated, use setmaxregister_increase instead")
def warpgroup_reg_alloc(
    reg_count: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    from cutlass._mlir.dialects.nvvm import SetMaxRegisterAction

    nvvm.setmaxregister(reg_count, SetMaxRegisterAction.increase, loc=loc, ip=ip)


@dsl_user_op
@_deprecated("API is deprecated, use setmaxregister_decrease instead")
def warpgroup_reg_dealloc(
    reg_count: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    from cutlass._mlir.dialects.nvvm import SetMaxRegisterAction

    nvvm.setmaxregister(reg_count, SetMaxRegisterAction.decrease, loc=loc, ip=ip)


def _packed_f32x2_operand_to_vec(
    x: Any,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Any:
    """Pack a sequence of f32 scalars into a vector; pass a vector through as-is.

    The NVVM ops take ``<N x f32>`` for any N, not just 2 -- the hardware
    instruction is 2-wide and the backend splits wider vectors into one
    ``fma.rn.f32x2`` per pair. Accepting a vector directly lets a caller keep
    an accumulator in vector form across iterations instead of packing and
    unpacking it on every call.

    Both tuples and lists are accepted: existing callers pass either.

    A higher-rank vector is flattened to rank 1. The op's ODS type is
    ``VectorOfNonZeroRankOf<[F32]>`` so a ``vector<2x4xf32>`` passes its
    verifier, but the LLVM dialect has no multi-dim vector type and such an
    operand cannot be translated. Flattening keeps the op at the only rank it
    can carry; :func:`_packed_f32x2_restore_shape` puts the result back.
    """
    if not isinstance(x, (tuple, list)):
        value = x if isinstance(x, ir.Value) else x.ir_value(loc=loc)
        vec_ty = ir.VectorType(value.type)
        if len(vec_ty.shape) == 1:
            return x
        flat_ty = ir.VectorType.get(
            [_packed_f32x2_numel(vec_ty)], vec_ty.element_type, loc=loc
        )
        return vector.shape_cast(flat_ty, value, loc=loc, ip=ip)
    vec_type = ir.VectorType.get([len(x)], Float32.mlir_type, loc=loc)
    return vector.from_elements(
        vec_type,
        tuple(as_numeric(e).ir_value(loc=loc, ip=ip) for e in x),
        loc=loc,
        ip=ip,
    )


def _packed_f32x2_numel(vec_ty: ir.VectorType) -> int:
    """Total lane count of a vector type, across all dimensions."""
    count = 1
    for dim in vec_ty.shape:
        count *= dim
    return count


def _packed_f32x2_restore_shape(
    res: Any,
    original_type: Optional[ir.Type],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Any:
    """Reshape a rank-1 result back to the operand's original shape."""
    vec_ty = ir.VectorType(original_type)
    if len(vec_ty.shape) == 1:
        return res
    return vector.shape_cast(vec_ty, res, loc=loc, ip=ip)


def _packed_f32x2_vec_type(v: Any, *, loc: Optional[ir.Location] = None) -> ir.Type:
    """MLIR vector type of an operand accepted by the packed-f32x2 ops."""
    value = v if isinstance(v, ir.Value) else v.ir_value(loc=loc)
    return value.type


@dsl_user_op
def calc_packed_f32x2_op(
    src_a: Union[Tuple[Float32, ...], "TensorSSA"],
    src_b: Union[Tuple[Float32, ...], "TensorSSA"],
    src_c: Optional[Union[Tuple[Float32, ...], "TensorSSA"]],
    calc_func: Callable,
    *,
    result_type_inferred: bool = False,
    rnd: Optional[Literal["rn", "rz", "rm", "rp", "none"]] = "rn",
    ftz: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Tuple[Float32, ...], "TensorSSA"]:
    """Apply a packed-f32x2 NVVM op to scalar tuples or to vectors.

    Operands may be tuples of ``Float32`` -- in which case a tuple of the same
    width comes back -- or ``Float32`` ``TensorSSA`` fragments, in which case a
    ``TensorSSA`` of the same shape comes back and no pack/unpack is emitted.
    All operands must agree in width; the op carries
    ``SameOperandsAndResultType``.
    """
    from cutlass._mlir.dialects.nvvm import FPRoundingMode

    # Enhance enum and convert string literal to enum type
    FPRoundingMode = _enhance_enum_with_str_mapping(FPRoundingMode)
    rnd = FPRoundingMode.from_str(rnd)
    if calc_func in _RESULT_TYPE_INFERRED_PACKED_F32X2_OPS:
        result_type_inferred = True

    returns_sequence = isinstance(src_a, (tuple, list))
    original_type = None if returns_sequence else _packed_f32x2_vec_type(src_a, loc=loc)
    vec_src_a = _packed_f32x2_operand_to_vec(src_a, loc=loc, ip=ip)
    vec_src_b = _packed_f32x2_operand_to_vec(src_b, loc=loc, ip=ip)
    vec_type = _packed_f32x2_vec_type(vec_src_a, loc=loc)
    if src_c is not None:
        vec_src_c = _packed_f32x2_operand_to_vec(src_c, loc=loc, ip=ip)
        if result_type_inferred:
            vec_res = calc_func(
                vec_src_a, vec_src_b, vec_src_c, rnd=rnd, ftz=ftz, loc=loc, ip=ip
            )
        else:
            vec_res = calc_func(
                vec_type,
                vec_src_a,
                vec_src_b,
                vec_src_c,
                rnd=rnd,
                ftz=ftz,
                loc=loc,
                ip=ip,
            )
    elif result_type_inferred:
        vec_res = calc_func(vec_src_a, vec_src_b, rnd=rnd, ftz=ftz, loc=loc, ip=ip)
    else:
        vec_res = calc_func(
            vec_type, vec_src_a, vec_src_b, rnd=rnd, ftz=ftz, loc=loc, ip=ip
        )

    if not returns_sequence:
        result = _packed_f32x2_restore_shape(vec_res, original_type, loc=loc, ip=ip)
        # Preserve the operand's Python type. A TensorSSA carries a CuTe shape
        # that a bare vector does not, so returning the raw value would quietly
        # downgrade it and give callers a different API than cute.fma hands
        # back for the same operand.
        from ..tensor import TensorSSA

        if isinstance(src_a, TensorSSA) and not isinstance(result, TensorSSA):
            return TensorSSA(result, src_a.shape, src_a.dtype, loc=loc, ip=ip)
        return result

    # Unpack by the operand's actual width, not a hardcoded 2 -- a caller that
    # passes a 4-tuple must get four results back, not the first two. The
    # sequence path is always rank-1, having just been built by from_elements.
    width = ir.VectorType(vec_type).shape[0]
    return tuple(
        Float32(
            vector.extract(
                vec_res, dynamic_position=[], static_position=[i], loc=loc, ip=ip
            )
        )
        for i in range(width)
    )


fma_packed_f32x2 = partial(
    calc_packed_f32x2_op,
    calc_func=nvvm.fma_packed_f32x2,
    result_type_inferred=True,
)
mul_packed_f32x2 = partial(
    calc_packed_f32x2_op,
    src_c=None,
    calc_func=nvvm.mul_packed_f32x2,
    result_type_inferred=True,
)
add_packed_f32x2 = partial(
    calc_packed_f32x2_op,
    src_c=None,
    calc_func=nvvm.add_packed_f32x2,
    result_type_inferred=True,
)
sub_packed_f32x2 = partial(
    calc_packed_f32x2_op,
    src_c=None,
    calc_func=nvvm.sub_packed_f32x2,
    result_type_inferred=True,
)


PackedAddRounding = Optional[Literal["rn", "rz", "rm", "rp", "none"]]
PackedSubRounding = Optional[Literal["rn", "rz", "rm", "rp", "none"]]
HalfFmaRounding = Optional[Literal["rn"]]
_NumericT = TypeVar("_NumericT", bound=Numeric)


def _validate_half_add_dtype(dtype: Type[_NumericT]) -> Type[_NumericT]:
    if dtype not in (Float16, BFloat16):
        raise TypeError("dtype must be cutlass.Float16 or cutlass.BFloat16")
    return dtype


def _validate_half_sub_dtype(dtype: Type[_NumericT]) -> Type[_NumericT]:
    if dtype not in (Float16, BFloat16):
        raise TypeError("dtype must be cutlass.Float16 or cutlass.BFloat16")
    return dtype


def _fp_rounding_mode(rnd: PackedAddRounding) -> Any:
    from cutlass._mlir.dialects.nvvm import FPRoundingMode

    FPRoundingMode = _enhance_enum_with_str_mapping(FPRoundingMode)
    return FPRoundingMode.from_str(rnd)


def _fp_arith_rounding_mode(rnd: HalfFmaRounding) -> Any:
    if rnd not in (None, "rn"):
        raise ValueError("rnd must be one of None or 'rn'")
    rnd = "rn" if rnd is None else rnd

    try:
        from cutlass._mlir.dialects.nvvm import FPArithRoundingMode
    except ImportError:
        FPArithRoundingMode = None

    if FPArithRoundingMode is not None:
        FPArithRoundingMode = _enhance_enum_with_str_mapping(FPArithRoundingMode)
        return FPArithRoundingMode.from_str(rnd)

    # For nvvm.fma, pass an explicit attribute to avoid relying on missing
    return ir.Attribute.parse(f"#nvvm.fp_rnd_mode<{rnd}>")


def _saturation_mode(sat: Optional[bool]) -> Any:
    if not sat:
        return None

    try:
        from cutlass._mlir.dialects.nvvm import SaturationMode
    except ImportError:
        return "sat"

    SaturationMode = _enhance_enum_with_str_mapping(SaturationMode)
    return SaturationMode.from_str("sat")


def _validate_half_fma_dtype(dtype: Type[_NumericT]) -> Type[_NumericT]:
    if dtype not in (Float16, BFloat16):
        raise TypeError("dtype must be cutlass.Float16 or cutlass.BFloat16")
    return dtype


def _validate_half_fma_modifiers(
    dtype: Type[Numeric],
    rnd: HalfFmaRounding,
    ftz: Optional[bool],
    sat: Optional[bool],
    relu: Optional[bool],
    oob: Optional[bool],
) -> None:
    if rnd not in (None, "rn"):
        raise ValueError("rnd must be one of None or 'rn'")
    if sat and relu:
        raise ValueError("sat and relu cannot be used together for half fma")
    if dtype is BFloat16:
        if ftz:
            raise ValueError("ftz is only supported for f16/f16x2 fma")
        if sat:
            raise ValueError("sat is only supported for f16/f16x2 fma")
    elif dtype is not Float16:
        raise TypeError("dtype must be cutlass.Float16 or cutlass.BFloat16")
    if oob and (ftz or sat):
        raise ValueError("oob fma does not support ftz or sat modifiers")


def _half_add_ptx_suffix(
    dtype: Type[Numeric],
    rnd: Optional[Literal["rn"]],
    ftz: Optional[bool],
    sat: Optional[bool],
) -> str:
    if rnd not in (None, "rn"):
        raise ValueError("rnd must be one of None or 'rn'")
    suffix = ".rn" if rnd == "rn" else ""
    if dtype is Float16:
        suffix += ".ftz" if ftz else ""
        suffix += ".sat" if sat else ""
    elif dtype is BFloat16:
        if ftz:
            raise ValueError("ftz is only supported for f16/f16x2 add")
        if sat:
            raise ValueError("sat is only supported for f16/f16x2 add")
    else:
        raise TypeError("dtype must be cutlass.Float16 or cutlass.BFloat16")
    return suffix


def _half_sub_ptx_suffix(
    dtype: Type[Numeric],
    rnd: Optional[Literal["rn"]],
    ftz: Optional[bool],
    sat: Optional[bool],
) -> str:
    if rnd not in (None, "rn"):
        raise ValueError("rnd must be one of None or 'rn'")
    suffix = ".rn" if rnd == "rn" else ""
    if dtype is Float16:
        suffix += ".ftz" if ftz else ""
        suffix += ".sat" if sat else ""
    elif dtype is BFloat16:
        if ftz:
            raise ValueError("ftz is only supported for f16/f16x2 sub")
        if sat:
            raise ValueError("sat is only supported for f16/f16x2 sub")
    else:
        raise TypeError("dtype must be cutlass.Float16 or cutlass.BFloat16")
    return suffix


def _add_packed_half2_ptx(
    a: Int32,
    b: Int32,
    *,
    dtype: Type[Numeric],
    rnd: Optional[Literal["rn"]],
    ftz: Optional[bool],
    sat: Optional[bool],
    predicate: Optional[Boolean],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Int32:
    dtype = _validate_half_add_dtype(dtype)
    ptx_type = "f16x2" if dtype is Float16 else "bf16x2"
    suffix = _half_add_ptx_suffix(dtype, rnd, ftz, sat)
    return inline_ptx(
        f"add{suffix}.{ptx_type} {{$w0}}, {{$r0}}, {{$r1}};",
        write_only_types=[Int32],
        read_only_args=[a, b],
        predicate=predicate,
        has_side_effects=predicate is not None,
        loc=loc,
        ip=ip,
    )


def _exp2_packed_half2_ptx(
    a: Int32,
    *,
    dtype: Type[Numeric],
    predicate: Optional[Boolean],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Int32:
    if dtype is Float16:
        ptx = "ex2.approx.f16x2 {$w0}, {$r0};"
    elif dtype is BFloat16:
        ptx = "ex2.approx.ftz.bf16x2 {$w0}, {$r0};"
    else:
        raise TypeError("dtype must be cutlass.Float16 or cutlass.BFloat16")
    return inline_ptx(
        ptx,
        write_only_types=[Int32],
        read_only_args=[a],
        predicate=predicate,
        has_side_effects=predicate is not None,
        loc=loc,
        ip=ip,
    )


def _ensure_tuple2(src: Any, name: str) -> Tuple[Any, Any]:
    if not isinstance(src, tuple) or len(src) != 2:
        raise TypeError(f"{name} must be a 2-tuple")
    return src


def _packed_half2_to_vector(
    packed: Int32,
    dtype: Type[Numeric],
    *,
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> ir.Value:
    vec_type = ir.VectorType.get([2], dtype.mlir_type, loc=loc)
    return llvm.bitcast(
        vec_type, Int32(packed).ir_value(loc=loc, ip=ip), loc=loc, ip=ip
    )


def _vector_to_packed_half2(
    vec: ir.Value,
    *,
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Int32:
    return Int32(llvm.bitcast(Int32.mlir_type, vec, loc=loc, ip=ip))


def _tuple_to_vec(
    src: Tuple[Numeric, Numeric],
    dtype: Type[_NumericT],
    *,
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> ir.Value:
    vec_type = ir.VectorType.get([2], dtype.mlir_type, loc=loc)
    return vector.from_elements(
        vec_type,
        tuple(
            dtype(as_numeric(elem).ir_value(loc=loc, ip=ip)).ir_value(loc=loc, ip=ip)
            for elem in src
        ),
        loc=loc,
        ip=ip,
    )


def _unpack_vec2(
    vec: ir.Value,
    dtype: Type[_NumericT],
    *,
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Tuple[_NumericT, _NumericT]:
    return (
        dtype(
            vector.extract(
                vec, dynamic_position=[], static_position=[0], loc=loc, ip=ip
            )
        ),
        dtype(
            vector.extract(
                vec, dynamic_position=[], static_position=[1], loc=loc, ip=ip
            )
        ),
    )


def _sub_packed_half2_ptx(
    a: Int32,
    b: Int32,
    *,
    dtype: Type[Numeric],
    rnd: Optional[Literal["rn"]],
    ftz: Optional[bool],
    sat: Optional[bool],
    predicate: Optional[Boolean],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Int32:
    dtype = _validate_half_sub_dtype(dtype)
    ptx_type = "f16x2" if dtype is Float16 else "bf16x2"
    suffix = _half_sub_ptx_suffix(dtype, rnd, ftz, sat)
    return inline_ptx(
        f"sub{suffix}.{ptx_type} {{$w0}}, {{$r0}}, {{$r1}};",
        write_only_types=[Int32],
        read_only_args=[a, b],
        predicate=predicate,
        has_side_effects=predicate is not None,
        loc=loc,
        ip=ip,
    )


def _add_half2_tuple_ptx(
    src_a: Tuple[Numeric, Numeric],
    src_b: Tuple[Numeric, Numeric],
    *,
    dtype: Type[Numeric],
    rnd: Optional[Literal["rn"]],
    ftz: Optional[bool],
    sat: Optional[bool],
    predicate: Optional[Boolean],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Tuple[Numeric, Numeric]:
    dtype = _validate_half_add_dtype(dtype)
    vec_a = _tuple_to_vec(src_a, dtype, loc=loc, ip=ip)
    vec_b = _tuple_to_vec(src_b, dtype, loc=loc, ip=ip)
    packed_a = _vector_to_packed_half2(vec_a, loc=loc, ip=ip)
    packed_b = _vector_to_packed_half2(vec_b, loc=loc, ip=ip)
    packed_res = _add_packed_half2_ptx(
        packed_a,
        packed_b,
        dtype=dtype,
        rnd=rnd,
        ftz=ftz,
        sat=sat,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )
    return _unpack_vec2(
        _packed_half2_to_vector(packed_res, dtype, loc=loc, ip=ip),
        dtype,
        loc=loc,
        ip=ip,
    )


def _sub_half2_tuple_ptx(
    src_a: Tuple[Numeric, Numeric],
    src_b: Tuple[Numeric, Numeric],
    *,
    dtype: Type[Numeric],
    rnd: Optional[Literal["rn"]],
    ftz: Optional[bool],
    sat: Optional[bool],
    predicate: Optional[Boolean],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Tuple[Numeric, Numeric]:
    dtype = _validate_half_sub_dtype(dtype)
    vec_a = _tuple_to_vec(src_a, dtype, loc=loc, ip=ip)
    vec_b = _tuple_to_vec(src_b, dtype, loc=loc, ip=ip)
    packed_a = _vector_to_packed_half2(vec_a, loc=loc, ip=ip)
    packed_b = _vector_to_packed_half2(vec_b, loc=loc, ip=ip)
    packed_res = _sub_packed_half2_ptx(
        packed_a,
        packed_b,
        dtype=dtype,
        rnd=rnd,
        ftz=ftz,
        sat=sat,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )
    return _unpack_vec2(
        _packed_half2_to_vector(packed_res, dtype, loc=loc, ip=ip),
        dtype,
        loc=loc,
        ip=ip,
    )


def _fma_scalar_half(
    a: Numeric,
    b: Numeric,
    c: Numeric,
    *,
    dtype: Type[_NumericT],
    rnd: HalfFmaRounding,
    ftz: Optional[bool],
    sat: Optional[bool],
    relu: Optional[bool],
    oob: Optional[bool],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> _NumericT:
    dtype = _validate_half_fma_dtype(dtype)
    _validate_half_fma_modifiers(dtype, rnd, ftz, sat, relu, oob)
    return dtype(
        nvvm.fma(
            dtype(as_numeric(a).ir_value(loc=loc, ip=ip)).ir_value(loc=loc, ip=ip),
            dtype(as_numeric(b).ir_value(loc=loc, ip=ip)).ir_value(loc=loc, ip=ip),
            dtype(as_numeric(c).ir_value(loc=loc, ip=ip)).ir_value(loc=loc, ip=ip),
            _fp_arith_rounding_mode(rnd),
            sat=_saturation_mode(sat),
            ftz=ftz,
            relu=relu,
            oob=oob,
            loc=loc,
            ip=ip,
        )
    )


def _fma_packed_half2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    b: Union[Int32, Tuple[Numeric, Numeric]],
    c: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    dtype: Type[_NumericT],
    rnd: HalfFmaRounding,
    ftz: Optional[bool],
    sat: Optional[bool],
    relu: Optional[bool],
    oob: Optional[bool],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Union[Int32, Tuple[_NumericT, _NumericT]]:
    dtype = _validate_half_fma_dtype(dtype)
    _validate_half_fma_modifiers(dtype, rnd, ftz, sat, relu, oob)
    if isinstance(a, tuple) or isinstance(b, tuple) or isinstance(c, tuple):
        src_a = _ensure_tuple2(a, "a")
        src_b = _ensure_tuple2(b, "b")
        src_c = _ensure_tuple2(c, "c")
        vec_a = _tuple_to_vec(src_a, dtype, loc=loc, ip=ip)
        vec_b = _tuple_to_vec(src_b, dtype, loc=loc, ip=ip)
        vec_c = _tuple_to_vec(src_c, dtype, loc=loc, ip=ip)
        vec_res = nvvm.fma(
            vec_a,
            vec_b,
            vec_c,
            _fp_arith_rounding_mode(rnd),
            sat=_saturation_mode(sat),
            ftz=ftz,
            relu=relu,
            oob=oob,
            loc=loc,
            ip=ip,
        )
        return _unpack_vec2(vec_res, dtype, loc=loc, ip=ip)

    vec_res = nvvm.fma(
        _packed_half2_to_vector(a, dtype, loc=loc, ip=ip),
        _packed_half2_to_vector(b, dtype, loc=loc, ip=ip),
        _packed_half2_to_vector(c, dtype, loc=loc, ip=ip),
        _fp_arith_rounding_mode(rnd),
        sat=_saturation_mode(sat),
        ftz=ftz,
        relu=relu,
        oob=oob,
        loc=loc,
        ip=ip,
    )
    return _vector_to_packed_half2(vec_res, loc=loc, ip=ip)


def _add_packed_half2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    b: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    dtype: Type[Numeric],
    rnd: Optional[Literal["rn"]],
    ftz: Optional[bool],
    sat: Optional[bool],
    predicate: Optional[Boolean],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Union[Int32, Tuple[Numeric, Numeric]]:
    if isinstance(a, tuple) or isinstance(b, tuple):
        src_a = _ensure_tuple2(a, "a")
        src_b = _ensure_tuple2(b, "b")
        return _add_half2_tuple_ptx(
            src_a,
            src_b,
            dtype=dtype,
            rnd=rnd,
            ftz=ftz,
            sat=sat,
            predicate=predicate,
            loc=loc,
            ip=ip,
        )
    return _add_packed_half2_ptx(
        a,
        b,
        dtype=dtype,
        rnd=rnd,
        ftz=ftz,
        sat=sat,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )


def _exp2_packed_half2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    dtype: Type[_NumericT],
    predicate: Optional[Boolean],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Union[Int32, Tuple[_NumericT, _NumericT]]:
    if dtype not in (Float16, BFloat16):
        raise TypeError("dtype must be cutlass.Float16 or cutlass.BFloat16")
    if isinstance(a, tuple):
        src_a = _ensure_tuple2(a, "a")
        vec_a = _tuple_to_vec(src_a, dtype, loc=loc, ip=ip)
        packed_a = _vector_to_packed_half2(vec_a, loc=loc, ip=ip)
        packed_res = _exp2_packed_half2_ptx(
            packed_a,
            dtype=dtype,
            predicate=predicate,
            loc=loc,
            ip=ip,
        )
        return _unpack_vec2(
            _packed_half2_to_vector(packed_res, dtype, loc=loc, ip=ip),
            dtype,
            loc=loc,
            ip=ip,
        )
    return _exp2_packed_half2_ptx(
        a,
        dtype=dtype,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )


def _sub_packed_half2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    b: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    dtype: Type[Numeric],
    rnd: Optional[Literal["rn"]],
    ftz: Optional[bool],
    sat: Optional[bool],
    predicate: Optional[Boolean],
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Union[Int32, Tuple[Numeric, Numeric]]:
    if isinstance(a, tuple) or isinstance(b, tuple):
        src_a = _ensure_tuple2(a, "a")
        src_b = _ensure_tuple2(b, "b")
        return _sub_half2_tuple_ptx(
            src_a,
            src_b,
            dtype=dtype,
            rnd=rnd,
            ftz=ftz,
            sat=sat,
            predicate=predicate,
            loc=loc,
            ip=ip,
        )
    return _sub_packed_half2_ptx(
        a,
        b,
        dtype=dtype,
        rnd=rnd,
        ftz=ftz,
        sat=sat,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def _add_f32x2_to_half2(
    src_a: Tuple[Float32, Float32],
    src_b: Tuple[Float32, Float32],
    calc_func: Callable,
    *,
    dtype: Type[_NumericT],
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Tuple[_NumericT, _NumericT]:
    src_a = _ensure_tuple2(src_a, "src_a")
    src_b = _ensure_tuple2(src_b, "src_b")
    dtype = _validate_half_add_dtype(dtype)
    vec_src_a = _tuple_to_vec(src_a, Float32, loc=loc, ip=ip)
    vec_src_b = _tuple_to_vec(src_b, Float32, loc=loc, ip=ip)
    vec_res_type = ir.VectorType.get([2], dtype.mlir_type, loc=loc)
    vec_res = calc_func(vec_res_type, vec_src_a, vec_src_b, loc=loc, ip=ip)
    return _unpack_vec2(vec_res, dtype, loc=loc, ip=ip)


add_packed_f16x2_f32x2_f32x2 = partial(
    _add_f32x2_to_half2,
    calc_func=nvvm.add_packed_f16x2_f32x2_f32x2,
    dtype=Float16,
)
add_packed_bf16x2_f32x2_f32x2 = partial(
    _add_f32x2_to_half2,
    calc_func=nvvm.add_packed_bf16x2_f32x2_f32x2,
    dtype=BFloat16,
)


@dsl_user_op
def _sub_f32x2_to_half2(
    src_a: Tuple[Float32, Float32],
    src_b: Tuple[Float32, Float32],
    calc_func: Callable,
    *,
    dtype: Type[_NumericT],
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Tuple[_NumericT, _NumericT]:
    src_a = _ensure_tuple2(src_a, "src_a")
    src_b = _ensure_tuple2(src_b, "src_b")
    dtype = _validate_half_sub_dtype(dtype)
    vec_src_a = _tuple_to_vec(src_a, Float32, loc=loc, ip=ip)
    vec_src_b = _tuple_to_vec(src_b, Float32, loc=loc, ip=ip)
    vec_res_type = ir.VectorType.get([2], dtype.mlir_type, loc=loc)
    vec_res = calc_func(vec_res_type, vec_src_a, vec_src_b, loc=loc, ip=ip)
    return _unpack_vec2(vec_res, dtype, loc=loc, ip=ip)


sub_packed_f16x2_f32x2_f32x2 = partial(
    _sub_f32x2_to_half2,
    calc_func=nvvm.sub_packed_f16x2_f32x2_f32x2,
    dtype=Float16,
)
sub_packed_bf16x2_f32x2_f32x2 = partial(
    _sub_f32x2_to_half2,
    calc_func=nvvm.sub_packed_bf16x2_f32x2_f32x2,
    dtype=BFloat16,
)


@dsl_user_op
def _fma_half2_f32x2_f32x2_to_f32x2(
    src_a: Tuple[Numeric, Numeric],
    src_b: Tuple[Float32, Float32],
    src_c: Tuple[Float32, Float32],
    calc_func: Callable,
    *,
    dtype: Type[Numeric],
    rnd: PackedAddRounding = "rn",
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Tuple[Float32, Float32]:
    src_a = _ensure_tuple2(src_a, "src_a")
    src_b = _ensure_tuple2(src_b, "src_b")
    src_c = _ensure_tuple2(src_c, "src_c")
    vec_src_a = _tuple_to_vec(src_a, dtype, loc=loc, ip=ip)
    vec_src_b = _tuple_to_vec(src_b, Float32, loc=loc, ip=ip)
    vec_src_c = _tuple_to_vec(src_c, Float32, loc=loc, ip=ip)
    vec_res_type = ir.VectorType.get([2], Float32.mlir_type, loc=loc)
    vec_res = calc_func(
        vec_res_type,
        vec_src_a,
        vec_src_b,
        vec_src_c,
        rnd=_fp_rounding_mode(rnd),
        loc=loc,
        ip=ip,
    )
    return _unpack_vec2(vec_res, Float32, loc=loc, ip=ip)


fma_packed_f32x2_f16x2_f32x2_f32x2 = partial(
    _fma_half2_f32x2_f32x2_to_f32x2,
    calc_func=nvvm.fma_packed_f32x2_f16x2_f32x2_f32x2,
    dtype=Float16,
)
fma_packed_f32x2_bf16x2_f32x2_f32x2 = partial(
    _fma_half2_f32x2_f32x2_to_f32x2,
    calc_func=nvvm.fma_packed_f32x2_bf16x2_f32x2_f32x2,
    dtype=BFloat16,
)


@dsl_user_op
def _add_half2_f32x2_to_f32x2(
    src_a: Tuple[Numeric, Numeric],
    src_b: Tuple[Float32, Float32],
    calc_func: Callable,
    *,
    dtype: Type[Numeric],
    rnd: PackedAddRounding = "rn",
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Tuple[Float32, Float32]:
    src_a = _ensure_tuple2(src_a, "src_a")
    src_b = _ensure_tuple2(src_b, "src_b")
    vec_src_a = _tuple_to_vec(src_a, dtype, loc=loc, ip=ip)
    vec_src_b = _tuple_to_vec(src_b, Float32, loc=loc, ip=ip)
    vec_res_type = ir.VectorType.get([2], Float32.mlir_type, loc=loc)
    vec_res = calc_func(
        vec_res_type, vec_src_a, vec_src_b, rnd=_fp_rounding_mode(rnd), loc=loc, ip=ip
    )
    return _unpack_vec2(vec_res, Float32, loc=loc, ip=ip)


add_packed_f32x2_f16x2_f32x2 = partial(
    _add_half2_f32x2_to_f32x2,
    calc_func=nvvm.add_packed_f32x2_f16x2_f32x2,
    dtype=Float16,
)
add_packed_f32x2_bf16x2_f32x2 = partial(
    _add_half2_f32x2_to_f32x2,
    calc_func=nvvm.add_packed_f32x2_bf16x2_f32x2,
    dtype=BFloat16,
)


@dsl_user_op
def _sub_half2_f32x2_to_f32x2(
    src_a: Tuple[Numeric, Numeric],
    src_b: Tuple[Float32, Float32],
    calc_func: Callable,
    *,
    dtype: Type[Numeric],
    rnd: PackedSubRounding = "rn",
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Tuple[Float32, Float32]:
    src_a = _ensure_tuple2(src_a, "src_a")
    src_b = _ensure_tuple2(src_b, "src_b")
    vec_src_a = _tuple_to_vec(src_a, dtype, loc=loc, ip=ip)
    vec_src_b = _tuple_to_vec(src_b, Float32, loc=loc, ip=ip)
    vec_res_type = ir.VectorType.get([2], Float32.mlir_type, loc=loc)
    vec_res = calc_func(
        vec_res_type, vec_src_a, vec_src_b, rnd=_fp_rounding_mode(rnd), loc=loc, ip=ip
    )
    return _unpack_vec2(vec_res, Float32, loc=loc, ip=ip)


sub_packed_f32x2_f16x2_f32x2 = partial(
    _sub_half2_f32x2_to_f32x2,
    calc_func=nvvm.sub_packed_f32x2_f16x2_f32x2,
    dtype=Float16,
)
sub_packed_f32x2_bf16x2_f32x2 = partial(
    _sub_half2_f32x2_to_f32x2,
    calc_func=nvvm.sub_packed_f32x2_bf16x2_f32x2,
    dtype=BFloat16,
)


@dsl_user_op
def add_packed_f16x2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    b: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    rnd: Optional[Literal["rn"]] = None,
    ftz: Optional[bool] = None,
    sat: Optional[bool] = None,
    predicate: Optional[Boolean] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Tuple[Numeric, Numeric]]:
    """Add packed f16x2 values with PTX ``add{.rnd}{.ftz}{.sat}.f16x2``."""
    return _add_packed_half2(
        a,
        b,
        dtype=Float16,
        rnd=rnd,
        ftz=ftz,
        sat=sat,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def add_packed_bf16x2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    b: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    rnd: Optional[Literal["rn"]] = None,
    predicate: Optional[Boolean] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Tuple[Numeric, Numeric]]:
    """Add packed bf16x2 values with PTX ``add{.rnd}.bf16x2``."""
    return _add_packed_half2(
        a,
        b,
        dtype=BFloat16,
        rnd=rnd,
        ftz=None,
        sat=None,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def exp2_packed_f16x2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    predicate: Optional[Boolean] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Tuple[Float16, Float16]]:
    """Approximate base-2 exponential for packed f16x2 values.

    Lowers to PTX ``ex2.approx.f16x2``.
    """
    return _exp2_packed_half2(
        a,
        dtype=Float16,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def exp2_packed_bf16x2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    predicate: Optional[Boolean] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Tuple[BFloat16, BFloat16]]:
    """Approximate base-2 exponential for packed bf16x2 values.

    Lowers to PTX ``ex2.approx.ftz.bf16x2``.
    """
    return _exp2_packed_half2(
        a,
        dtype=BFloat16,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def fma_f16(
    a: Numeric,
    b: Numeric,
    c: Numeric,
    *,
    rnd: HalfFmaRounding = "rn",
    ftz: Optional[bool] = None,
    sat: Optional[bool] = None,
    relu: Optional[bool] = None,
    oob: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float16:
    """Fused multiply-add for f16 values via ``nvvm.fma``."""
    return _fma_scalar_half(
        a,
        b,
        c,
        dtype=Float16,
        rnd=rnd,
        ftz=ftz,
        sat=sat,
        relu=relu,
        oob=oob,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def fma_bf16(
    a: Numeric,
    b: Numeric,
    c: Numeric,
    *,
    rnd: HalfFmaRounding = "rn",
    relu: Optional[bool] = None,
    oob: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> BFloat16:
    """Fused multiply-add for bf16 values via ``nvvm.fma``."""
    return _fma_scalar_half(
        a,
        b,
        c,
        dtype=BFloat16,
        rnd=rnd,
        ftz=None,
        sat=None,
        relu=relu,
        oob=oob,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def fma_packed_f16x2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    b: Union[Int32, Tuple[Numeric, Numeric]],
    c: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    rnd: HalfFmaRounding = "rn",
    ftz: Optional[bool] = None,
    sat: Optional[bool] = None,
    relu: Optional[bool] = None,
    oob: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Tuple[Float16, Float16]]:
    """Fused multiply-add for packed f16x2 values via ``nvvm.fma``."""
    return _fma_packed_half2(
        a,
        b,
        c,
        dtype=Float16,
        rnd=rnd,
        ftz=ftz,
        sat=sat,
        relu=relu,
        oob=oob,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def fma_packed_bf16x2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    b: Union[Int32, Tuple[Numeric, Numeric]],
    c: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    rnd: HalfFmaRounding = "rn",
    relu: Optional[bool] = None,
    oob: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Tuple[BFloat16, BFloat16]]:
    """Fused multiply-add for packed bf16x2 values via ``nvvm.fma``."""
    return _fma_packed_half2(
        a,
        b,
        c,
        dtype=BFloat16,
        rnd=rnd,
        ftz=None,
        sat=None,
        relu=relu,
        oob=oob,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def sub_packed_f16x2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    b: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    rnd: Optional[Literal["rn"]] = None,
    ftz: Optional[bool] = None,
    sat: Optional[bool] = None,
    predicate: Optional[Boolean] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Tuple[Numeric, Numeric]]:
    """Subtract packed f16x2 values with PTX `sub{.rn}{.ftz}{.sat}.f16x2`."""

    return _sub_packed_half2(
        a,
        b,
        dtype=Float16,
        rnd=rnd,
        ftz=ftz,
        sat=sat,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def sub_packed_bf16x2(
    a: Union[Int32, Tuple[Numeric, Numeric]],
    b: Union[Int32, Tuple[Numeric, Numeric]],
    *,
    rnd: Optional[Literal["rn"]] = None,
    ftz: Optional[bool] = None,
    sat: Optional[bool] = None,
    predicate: Optional[Boolean] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Tuple[Numeric, Numeric]]:
    """Subtract packed bf16x2 values with PTX `sub{.rn}.bf16x2`."""

    return _sub_packed_half2(
        a,
        b,
        dtype=BFloat16,
        rnd=rnd,
        ftz=ftz,
        sat=sat,
        predicate=predicate,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def fmax(
    a: Union[float, Float32],
    b: Union[float, Float32],
    c: Optional[Union[float, Float32]] = None,
    *,
    abs: bool = False,
    nan: bool = False,
    ftz: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float32:
    """Floating-point max via ``nvvm.fmax`` (FMNMX, not ``arith.max``/SEL).

    :param c: Optional third input to the maximum operation.
    :param abs: When True, lower to the xorsign-abs form
        ``sign(a ^ b) * max(|a|, |b|)`` (FMNMX.XORSIGN.ABS); default False is a
        plain max.
    :param nan: When True, propagate NaN following IEEE 754 ``maximum``
        (FMNMX.NaN); default False keeps the NaN-quiet ``maximumNumber``
        behavior of the underlying NVVM op.
    :param ftz: When True, flush denormal inputs and outputs to zero
        (FMNMX.FTZ); default False preserves denormals.
    """
    return Float32(
        nvvm.fmax(
            Float32(a).ir_value(loc=loc, ip=ip),
            Float32(b).ir_value(loc=loc, ip=ip),
            c=Float32(c).ir_value(loc=loc, ip=ip) if c is not None else None,
            abs=abs,
            nan=nan,
            ftz=ftz,
            loc=loc,
            ip=ip,
        )
    )


@dsl_user_op
def fmin(
    a: Union[float, Float32],
    b: Union[float, Float32],
    *,
    abs: bool = False,
    nan: bool = False,
    ftz: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float32:
    """Floating-point min via ``nvvm.fmin`` (FMNMX, not ``arith.min``/SEL).

    :param abs: When True, lower to the xorsign-abs form
        ``sign(a ^ b) * min(|a|, |b|)`` (FMNMX.XORSIGN.ABS); default False is a
        plain min.
    :param nan: When True, propagate NaN following IEEE 754 ``minimum``
        (FMNMX.NaN); default False keeps the NaN-quiet ``minimumNumber``
        behavior of the underlying NVVM op.
    :param ftz: When True, flush denormal inputs and outputs to zero
        (FMNMX.FTZ); default False preserves denormals.
    """
    return Float32(
        nvvm.fmin(
            Float32(a).ir_value(loc=loc, ip=ip),
            Float32(b).ir_value(loc=loc, ip=ip),
            abs=abs,
            nan=nan,
            ftz=ftz,
            loc=loc,
            ip=ip,
        )
    )


@dsl_user_op
def rcp_approx(
    a: Union[float, Float32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float32:
    return Float32(
        nvvm.rcp_approx_ftz_f(Float32(a).ir_value(loc=loc, ip=ip), loc=loc, ip=ip)
    )


def _ex2_approx_ftz_f32(
    a: Union[float, Float32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float32:
    """Emit ``ex2.approx.ftz.f32``, the body of the deprecated ``exp2``.

    The deprecated ``exp`` and ``exp_packed_f32x2`` emit the same instruction
    through this helper rather than by calling ``exp2``, so using them does
    not also report ``exp2``.
    """
    return Float32(
        llvm.inline_asm(
            T.f32(),
            [Float32(a).ir_value(loc=loc, ip=ip)],
            "ex2.approx.ftz.f32 $0, $1;",
            "=f,f",
            has_side_effects=False,
            is_align_stack=False,
            asm_dialect=llvm.AsmDialect.AD_ATT,
        )
    )


@dsl_user_op
@_deprecated(
    "cute.arch.exp2 is deprecated, use cute.math.exp2 with `fastmath=True` instead"
)
def exp2(
    a: Union[float, Float32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float32:
    return _ex2_approx_ftz_f32(a, loc=loc, ip=ip)


# Convert 1 int8 value to 1 bfloat16 value
@dsl_user_op
def cvt_i8_bf16(
    src_i8: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ArithValue:
    src_i16 = arith.extui(Int16.mlir_type, src_i8, loc=loc, ip=ip)
    val_i16 = llvm.inline_asm(
        Uint16.mlir_type,
        [
            src_i16,
        ],
        """{\n\t
            .reg .b16 r;\n\t
            .reg .b8 s;\n\t
            mov.b16 {s,_}, $1;\n\t
            cvt.rn.bf16.s8 r, s;\n\t
            mov.b16 $0, r;\n\t
        }""",
        "=h,h",
    )
    val_bf16 = llvm.bitcast(BFloat16.mlir_type, val_i16, loc=loc, ip=ip)
    return val_bf16


@dsl_user_op
def cvt_i8x2_to_bf16x2(
    src_vec2: Vector,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    if not cutlass_dsl.target_version(min_version="13.1"):
        raise cutlass_dsl.DSLCudaVerNotImplemented(
            feature="cvt_i8x2_to_bf16x2", required_version="13.1"
        )
    # pack 2 int8 into 1 int16 value
    src_i16 = llvm.bitcast(Int16.mlir_type, src_vec2, loc=loc, ip=ip)
    val_i32 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i16,
        ],
        """{\n\t
            .reg .b16 scale;\n\t
            mov.b16 scale, 0x8585;\n\t
            cvt.rn.satfinite.scaled::n2::ue8m0.bf16x2.s2f6x2 $0, $1, scale;\n\t
        }""",
        "=r,h",
    )

    vec_bf16x2_type = ir.VectorType.get([2], BFloat16.mlir_type, loc=loc)
    vec_bf16x2 = llvm.bitcast(vec_bf16x2_type, val_i32, loc=loc, ip=ip)
    return vec_bf16x2


@dsl_user_op
def cvt_i8x4_to_bf16x4(
    src_vec4: Vector,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    if not cutlass_dsl.target_version(min_version="13.1"):
        raise cutlass_dsl.DSLCudaVerNotImplemented(
            feature="cvt_i8x4_to_bf16x4", required_version="13.1"
        )
    # pack 4 int8 into 1 int32 value
    src_i32 = llvm.bitcast(Int32.mlir_type, src_vec4, loc=loc, ip=ip)
    rst01 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i32,
        ],
        """{\n\t
            .reg .b16 pair<2>;\n\t
            .reg .b16 scale;\n\t
            mov.b32 {pair0, pair1}, $1;\n\t
            mov.b16 scale, 0x8585;\n\t
            cvt.rn.satfinite.scaled::n2::ue8m0.bf16x2.s2f6x2 $0, pair0, scale;\n\t
        }""",
        "=r,r",
    )

    rst23 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i32,
        ],
        """{\n\t
            .reg .b16 pair<2>;\n\t
            .reg .b16 scale;\n\t
            mov.b32 {pair0, pair1}, $1;\n\t
            mov.b16 scale, 0x8585;\n\t
            cvt.rn.satfinite.scaled::n2::ue8m0.bf16x2.s2f6x2 $0, pair1, scale;\n\t
        }""",
        "=r,r",
    )
    vec_type = ir.VectorType.get([2], Int32.mlir_type, loc=loc)
    rst_i32 = vector.from_elements(vec_type, [rst01, rst23], loc=loc, ip=ip)
    vec_bf16x4_type = ir.VectorType.get([4], BFloat16.mlir_type, loc=loc)
    vec_bf16x4 = llvm.bitcast(vec_bf16x4_type, rst_i32, loc=loc, ip=ip)
    return vec_bf16x4


# Convert vector of 2 float values to vector of 2 bfloat16 values with satfinite rounding
@dsl_user_op
def cvt_f32x2_bf16x2(
    src_vec2: Vector,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    src0 = vector.extract(src_vec2, [], [0])
    src1 = vector.extract(src_vec2, [], [1])
    rst = llvm.inline_asm(
        T.i32(),
        [
            Float32(src1).ir_value(loc=loc, ip=ip),
            Float32(src0).ir_value(loc=loc, ip=ip),
        ],
        "cvt.rn.satfinite.bf16x2.f32 $0, $1, $2;",
        "=r,f,f",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    vec_type = ir.VectorType.get([2], BFloat16.mlir_type, loc=loc)
    vec_bf16x2 = llvm.bitcast(vec_type, rst, loc=loc, ip=ip)
    return vec_bf16x2


# Convert 1 float32 value to 1 bfloat16 value
@dsl_user_op
def cvt_f32_bf16(
    src_f32: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    bf16_val = llvm.inline_asm(
        BFloat16.mlir_type,
        [
            src_f32,
        ],
        "cvt.rn.bf16.f32 $0, $1;",
        "=h,f",
    )
    return bf16_val


@dsl_user_op
def cvt_f32_tf32(
    src_f32: Union[float, Float32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32:
    """Convert one f32 value to a TF32 MMA operand register.

    :return: The TF32 bit pattern as an ``Int32`` register value
    """
    src_val = (
        src_f32
        if isinstance(src_f32, ir.Value)
        else Float32(src_f32).ir_value(loc=loc, ip=ip)
    )
    return Int32(
        llvm.inline_asm(
            Int32.mlir_type,
            [src_val],
            "cvt.rna.tf32.f32 $0, $1;",
            "=r,f",
            has_side_effects=False,
            is_align_stack=False,
            asm_dialect=llvm.AsmDialect.AD_ATT,
        )
    )


# Convert vector of 4 int8 values to vector of 4 float32 values
@dsl_user_op
def cvt_i8x4_to_f32x4(
    src_vec4: Vector,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    zero = arith.constant(Int32.mlir_type, 0, loc=loc, ip=ip)
    mask4 = (
        arith.constant(Int32.mlir_type, 0x00000001, loc=loc, ip=ip),
        arith.constant(Int32.mlir_type, 0x00000100, loc=loc, ip=ip),
        arith.constant(Int32.mlir_type, 0x00010000, loc=loc, ip=ip),
        arith.constant(Int32.mlir_type, 0x01000000, loc=loc, ip=ip),
    )
    src_i32 = llvm.bitcast(Int32.mlir_type, src_vec4, loc=loc, ip=ip)
    rst0 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i32,
            mask4[0],
            zero,
        ],
        "dp4a.s32.s32 $0, $1, $2, $3;",
        "=r,r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    rst1 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i32,
            mask4[1],
            zero,
        ],
        "dp4a.s32.s32 $0, $1, $2, $3;",
        "=r,r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    rst2 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i32,
            mask4[2],
            zero,
        ],
        "dp4a.s32.s32 $0, $1, $2, $3;",
        "=r,r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    rst3 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i32,
            mask4[3],
            zero,
        ],
        "dp4a.s32.s32 $0, $1, $2, $3;",
        "=r,r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    res0 = llvm.inline_asm(
        Float32.mlir_type,
        [
            rst0,
        ],
        "cvt.rn.f32.s32 $0, $1;",
        "=f,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    res1 = llvm.inline_asm(
        Float32.mlir_type,
        [
            rst1,
        ],
        "cvt.rn.f32.s32 $0, $1;",
        "=f,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    res2 = llvm.inline_asm(
        Float32.mlir_type,
        [
            rst2,
        ],
        "cvt.rn.f32.s32 $0, $1;",
        "=f,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    res3 = llvm.inline_asm(
        Float32.mlir_type,
        [
            rst3,
        ],
        "cvt.rn.f32.s32 $0, $1;",
        "=f,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    vec_f32x4_type = ir.VectorType.get([4], Float32.mlir_type, loc=loc)
    vec_f32x4 = vector.from_elements(
        vec_f32x4_type, [res0, res1, res2, res3], loc=loc, ip=ip
    )
    return vec_f32x4


# Convert vector of 2 int8 values to vector of 2 float32 values
@dsl_user_op
def cvt_i8x2_to_f32x2(
    src_vec2: Vector,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    zero = arith.constant(Int32.mlir_type, 0, loc=loc, ip=ip)
    mask2 = (
        arith.constant(Int32.mlir_type, 0x00000001, loc=loc, ip=ip),
        arith.constant(Int32.mlir_type, 0x00000100, loc=loc, ip=ip),
    )
    src_i16 = llvm.bitcast(Int16.mlir_type, src_vec2, loc=loc, ip=ip)
    src_i32_pad16b = arith.extui(Int32.mlir_type, src_i16, loc=loc, ip=ip)
    rst0 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i32_pad16b,
            mask2[0],
            zero,
        ],
        "dp4a.s32.s32 $0, $1, $2, $3;",
        "=r,r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    rst1 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i32_pad16b,
            mask2[1],
            zero,
        ],
        "dp4a.s32.s32 $0, $1, $2, $3;",
        "=r,r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    res0 = llvm.inline_asm(
        Float32.mlir_type,
        [
            rst0,
        ],
        "cvt.rn.f32.s32 $0, $1;",
        "=f,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    res1 = llvm.inline_asm(
        Float32.mlir_type,
        [
            rst1,
        ],
        "cvt.rn.f32.s32 $0, $1;",
        "=f,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    vec_f32x2_type = ir.VectorType.get([2], Float32.mlir_type, loc=loc)
    vec_f32x2 = vector.from_elements(vec_f32x2_type, [res0, res1], loc=loc, ip=ip)
    return vec_f32x2


# Permute bytes from register pair.
@dsl_user_op
def prmt(
    src: Int,
    src_reg_shifted: Int,
    prmt_indices: Int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32]:
    """Permute the bytes of two 32-bit registers with ``prmt.b32``.

    :return: The permuted word: ``Uint32`` when ``src`` is ``Uint32``, else ``Int32``
    """
    result_type = Uint32 if isinstance(src, Uint32) else Int32
    return result_type(
        llvm.inline_asm(
            T.i32(),
            [
                Int32(src).ir_value(loc=loc, ip=ip),
                Int32(src_reg_shifted).ir_value(loc=loc, ip=ip),
                Int32(prmt_indices).ir_value(loc=loc, ip=ip),
            ],
            "prmt.b32 $0, $1, $2, $3;",
            "=r,r,r,r",
            has_side_effects=True,
            is_align_stack=False,
            asm_dialect=llvm.AsmDialect.AD_ATT,
        )
    )


# Convert 1 int4 value to 1 bfloat16 value
@dsl_user_op
def cvt_i4_bf16(
    src_i4: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    # i4 -> i32 -> f32 -> bf
    src_i32 = arith.extsi(Int32.mlir_type, src_i4, loc=loc, ip=ip)
    src_f32 = arith.sitofp(Float32.mlir_type, src_i32, loc=loc, ip=ip)
    bf16_val = cvt_f32_bf16(src_f32, loc=loc, ip=ip)
    return bf16_val


# Convert multiple shuffled int4 values to bfloat16 values.
# The input elements are assumed to be already shuffled following a specific shuffle pattern.
# Specifically, for consecutive 8 int4 values with indices of (0, 1, 2, 3, 4, 5, 6, 7),
# they are shuffled to (0, 2, 1, 3, 4, 6, 5, 7).  For tailing elements less than 8, the
# shuffle pattern is (0, 2, 1, 3) for 4 elements. No shuffle is needed for less than 4 elements.
# Shuffle could help to produce converted bf16 values in the natural order of (0, 1, 2 ,3 ,4 ,5 ,6 ,7)
# without extra prmt instructions and thus better performance.
# The number of elements to be converted must be be even as specified by num_elts.
# Int4 values are packed into int32 values with upper bits filled with 0 if there are less than 4 int4 values.
# Results bfloat16 values are also packed into int32 values.
@dsl_user_op
def cvt_i4_to_bf16_with_shuffle_impl(
    src_i32: ir.Value,
    num_elts: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    if not cutlass_dsl.target_version(min_version="13.1"):
        raise cutlass_dsl.DSLCudaVerNotImplemented(
            feature="cvt_i4_to_bf16_with_shuffle_impl", required_version="13.1"
        )

    num_i32_elts = num_elts // 2
    mask_odd = arith.constant(Int32.mlir_type, 0xF0F0F0F0, loc=loc, ip=ip)
    mask_even = arith.constant(Int32.mlir_type, 0x0F0F0F0F, loc=loc, ip=ip)
    src_odd = arith.andi(src_i32, mask_odd, loc=loc, ip=ip)
    src_even = arith.andi(src_i32, mask_even, loc=loc, ip=ip)
    c4 = arith.constant(Int32.mlir_type, 4, loc=loc, ip=ip)
    src_even = arith.shli(src_even, c4, loc=loc, ip=ip)
    rst13 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_odd,
        ],
        """{\n\t
            .reg .b16 pair<2>;\n\t
            .reg .b16 scale;\n\t
            mov.b32 {pair0, pair1}, $1;\n\t
            mov.b16 scale, 0x8181;\n\t
            cvt.rn.satfinite.scaled::n2::ue8m0.bf16x2.s2f6x2 $0, pair0, scale;\n\t
        }""",
        "=r,r",
    )
    rst57 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_odd,
        ],
        """{\n\t
            .reg .b16 pair<2>;\n\t
            .reg .b16 scale;\n\t
            mov.b32 {pair0, pair1}, $1;\n\t
            mov.b16 scale, 0x8181;\n\t
            cvt.rn.satfinite.scaled::n2::ue8m0.bf16x2.s2f6x2 $0, pair1, scale;\n\t
        }""",
        "=r,r",
    )
    rst02 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_even,
        ],
        """{\n\t
            .reg .b16 pair<2>;\n\t
            .reg .b16 scale;\n\t
            mov.b16 scale, 0x8181;\n\t
            mov.b32 {pair0, pair1}, $1;\n\t
            cvt.rn.satfinite.scaled::n2::ue8m0.bf16x2.s2f6x2 $0, pair0, scale;\n\t
        }""",
        "=r,r",
    )
    rst46 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_even,
        ],
        """{\n\t
            .reg .b16 pair<2>;\n\t
            .reg .b16 scale;\n\t
            mov.b16 scale, 0x8181;\n\t
            mov.b32 {pair0, pair1}, $1;\n\t
            cvt.rn.satfinite.scaled::n2::ue8m0.bf16x2.s2f6x2 $0, pair1, scale;\n\t
        }""",
        "=r,r",
    )
    vec_type = ir.VectorType.get([num_i32_elts], Int32.mlir_type, loc=loc)
    if num_elts == 2:
        prmt_index = arith.constant(Int32.mlir_type, 0x00005410, loc=loc, ip=ip)
        rst = llvm.inline_asm(
            Int32.mlir_type,
            [
                rst02,
                rst13,
                prmt_index,
            ],
            "prmt.b32 $0, $1, $2, $3;",
            "=r,r,r,r",
        )
        vec_rsts = vector.from_elements(vec_type, [rst], loc=loc, ip=ip)
    elif num_elts == 4:
        vec_rsts = vector.from_elements(vec_type, [rst02, rst13], loc=loc, ip=ip)
    else:
        vec_rsts = vector.from_elements(
            vec_type, [rst02, rst13, rst46, rst57], loc=loc, ip=ip
        )
    return vec_rsts


# Convert multiple int4 values to bfloat16 values.
# The number of elements to be converted must be be even as specified by num_elts.
# Int4 values are packed into int32 values with upper bits filled with 0 if there are less than 4 int4 values.
# Results bfloat16 values are also packed into int32 values.
@dsl_user_op
def cvt_i4_to_bf16_impl(
    src_i32: ir.Value,
    num_elts: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    c4 = arith.constant(Int32.mlir_type, 4, loc=loc, ip=ip)
    src_shr4 = arith.shrui(src_i32, c4, loc=loc, ip=ip)
    xor_mask0 = arith.constant(Int32.mlir_type, 0x08080808, loc=loc, ip=ip)
    and_mask = arith.constant(Int32.mlir_type, 0x0F0F0F0F, loc=loc, ip=ip)
    imm_lut = arith.constant(Int32.mlir_type, 0x0000006A, loc=loc, ip=ip)
    src_i32 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_i32,
            and_mask,
            xor_mask0,
            imm_lut,
        ],
        "lop3.b32 $0, $1, $2, $3, $4;",
        "=r,r,n,n,n",
    )
    xor_mask1 = arith.constant(Int32.mlir_type, 0x88080808, loc=loc, ip=ip)
    src_shr4 = llvm.inline_asm(
        Int32.mlir_type,
        [
            src_shr4,
            and_mask,
            xor_mask1,
            imm_lut,
        ],
        "lop3.b32 $0, $1, $2, $3, $4;",
        "=r,r,n,n,n",
    )
    prmt_indices = [
        arith.constant(Int32.mlir_type, imme, loc=loc, ip=ip)
        for imme in [
            0x0000F4F0,
            0x0000F5F1,
            0x0000F6F2,
            0x0000F7F3,
        ]
    ]
    num_i32_elts = num_elts // 2
    rsts = []
    for i in range(num_i32_elts):
        rst = llvm.inline_asm(
            Int32.mlir_type,
            [
                src_i32,
                src_shr4,
                prmt_indices[i],
            ],
            "prmt.b32 $0, $1, $2, $3;",
            "=r,r,r,r",
        )
        rsts.append(rst)
    mask_clear_top_bit = arith.constant(Int32.mlir_type, 0xFF7FFFFF, loc=loc, ip=ip)
    rsts[-1] = llvm.inline_asm(
        Int32.mlir_type,
        [
            rsts[-1],
            mask_clear_top_bit,
        ],
        "and.b32 $0, $1, $2;",
        "=r,r,r",
    )
    mul = arith.constant(Int32.mlir_type, 0x83808380, loc=loc, ip=ip)
    bias = arith.constant(Int32.mlir_type, 0xC308C308, loc=loc, ip=ip)
    for i in range(num_i32_elts):
        rsts[i] = llvm.inline_asm(
            Int32.mlir_type,
            [
                rsts[i],
                mul,
                bias,
            ],
            "fma.rn.bf16x2 $0, $1, $2, $3;",
            "=r,r,r,r",
        )
    # pack rsts into a vector
    vec_type = ir.VectorType.get([num_i32_elts], Int32.mlir_type, loc=loc)
    vec_rsts = vector.from_elements(vec_type, rsts, loc=loc, ip=ip)
    return vec_rsts


# Convert 2 int4 values to 2 bfloat16 values
@dsl_user_op
def cvt_i4x2_to_bf16x2(
    src_vec2: ir.Value,
    *,
    with_shuffle: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    cvt_func = cvt_i4_to_bf16_with_shuffle_impl if with_shuffle else cvt_i4_to_bf16_impl
    # pack 2 int4 into 1 int32 value and fill upper bits with 0
    src_i8 = llvm.bitcast(Int8.mlir_type, src_vec2, loc=loc, ip=ip)
    src_i32 = arith.extui(Int32.mlir_type, src_i8, loc=loc, ip=ip)
    rst_i32 = cvt_func(src_i32, 2, loc=loc, ip=ip)
    vec_bf16x2_type = ir.VectorType.get([2], BFloat16.mlir_type, loc=loc)
    vec_bf16x2 = llvm.bitcast(vec_bf16x2_type, rst_i32, loc=loc, ip=ip)
    return vec_bf16x2


# Convert 4 int4 values to 4 bfloat16 values
@dsl_user_op
def cvt_i4x4_to_bf16x4(
    src_vec4: ir.Value,
    *,
    with_shuffle: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    cvt_func = cvt_i4_to_bf16_with_shuffle_impl if with_shuffle else cvt_i4_to_bf16_impl
    # pack 4 int4 into 1 int32 value and fill upper bits with 0
    src_i16 = llvm.bitcast(Int16.mlir_type, src_vec4, loc=loc, ip=ip)
    src_i32 = arith.extui(Int32.mlir_type, src_i16, loc=loc, ip=ip)
    rst_i32 = cvt_func(src_i32, 4, loc=loc, ip=ip)
    vec_bf16x4_type = ir.VectorType.get([4], BFloat16.mlir_type, loc=loc)
    vec_bf16x4 = llvm.bitcast(vec_bf16x4_type, rst_i32, loc=loc, ip=ip)
    return vec_bf16x4


# Convert 8 int4 values to 8 bfloat16 values
@dsl_user_op
def cvt_i4x8_to_bf16x8(
    src_vec8: ir.Value,
    *,
    with_shuffle: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    cvt_func = cvt_i4_to_bf16_with_shuffle_impl if with_shuffle else cvt_i4_to_bf16_impl
    # pack 8 int4 into 1 int32 value and fill upper bits with 0
    src_i32 = llvm.bitcast(Int32.mlir_type, src_vec8, loc=loc, ip=ip)
    rst_i32 = cvt_func(src_i32, 8, loc=loc, ip=ip)
    vec_bf16x8_type = ir.VectorType.get([8], BFloat16.mlir_type, loc=loc)
    vec_bf16x8 = llvm.bitcast(vec_bf16x8_type, rst_i32, loc=loc, ip=ip)
    return vec_bf16x8


@dsl_user_op
def cvt_i4x8_to_mxf8x8_impl(
    src_i32: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    """Convert eight packed int4 values to two int32 words of FP8 bytes.

    ``src_i32`` holds eight signed int4 values, one nibble per element. The
    inline PTX uses ``prmt.b32`` with positive and negative E4M3 lookup tables
    to produce the raw FP8 byte encodings in two 32-bit words.

    :param src_i32: Packed int4 source value containing eight 4-bit elements.
    :type src_i32: i32
    :return: Vector of two i32 values, each containing four packed FP8 bytes.
    :rtype: vector<2xi32>
    """
    sign_mask = arith.constant(Int32.mlir_type, 0x88888888, loc=loc, ip=ip)
    lut_idx_mask = arith.constant(Int32.mlir_type, 0x77777777, loc=loc, ip=ip)
    final_prmt_base = arith.constant(Int32.mlir_type, 0x32103210, loc=loc, ip=ip)
    one = arith.constant(Int32.mlir_type, 1, loc=loc, ip=ip)
    sixteen = arith.constant(Int32.mlir_type, 16, loc=loc, ip=ip)

    POS_E4M3s_REG1 = arith.constant(Int32.mlir_type, 0x44403800, loc=loc, ip=ip)
    POS_E4M3s_REG2 = arith.constant(Int32.mlir_type, 0x4E4C4A48, loc=loc, ip=ip)
    NEG_E4M3s_REG1 = arith.constant(Int32.mlir_type, 0xCACCCED0, loc=loc, ip=ip)
    NEG_E4M3s_REG2 = arith.constant(Int32.mlir_type, 0xB8C0C4C8, loc=loc, ip=ip)

    sign = arith.andi(src_i32, sign_mask, loc=loc, ip=ip)
    sign = arith.shrui(sign, one, loc=loc, ip=ip)

    lut_idx = arith.andi(src_i32, lut_idx_mask, loc=loc, ip=ip)

    rsts = []
    for i in range(2):
        final_prmt_idx = arith.ori(sign, final_prmt_base, loc=loc, ip=ip)
        rst = llvm.inline_asm(
            Int32.mlir_type,
            [
                POS_E4M3s_REG1,
                POS_E4M3s_REG2,
                NEG_E4M3s_REG1,
                NEG_E4M3s_REG2,
                lut_idx,
                final_prmt_idx,
            ],
            """{\n\t
            .reg .b32 pos_f8s, neg_f8s;\n\t
            prmt.b32 pos_f8s, $1, $2, $5;\n\t
            prmt.b32 neg_f8s, $3, $4, $5;\n\t
            prmt.b32 $0, pos_f8s, neg_f8s, $6;\n\t
            }""",
            "=r,n,n,n,n,r,r",
        )
        rsts.append(rst)

        sign = arith.shrui(sign, sixteen, loc=loc, ip=ip)
        lut_idx = arith.shrui(lut_idx, sixteen, loc=loc, ip=ip)

    vec_type = ir.VectorType.get([2], Int32.mlir_type, loc=loc)
    return vector.from_elements(vec_type, rsts, loc=loc, ip=ip)


@dsl_user_op
def cvt_i4x8_to_mxf8x8(
    src_vec8: ir.Value,
    *,
    dst_type: ir.Type,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    """Convert eight int4 values to FP8 operand bytes for MXF8 MMA.

    The output values are generated as raw bytes by
    :func:`cvt_i4x8_to_mxf8x8_impl`, then bitcast to ``vector<8 x dst_type>``.
    Callers normally pass ``Int8.mlir_type`` and treat the result as raw bytes;
    higher-level helpers may bitcast those bytes to an FP8 vector afterward.
    This keeps the conversion instruction sequence small and avoids building
    intermediate FP8 constants directly.

    :param src_vec8: Source vector with eight int4 elements.
    :type src_vec8: vector<8xi4>
    :param dst_type: MLIR element type for the output bytes, usually ``Int8.mlir_type``.
    :type dst_type: ir.Type
    :return: Vector with eight FP8 elements.
    :rtype: vector<8 x dst_type>
    """
    # Pack 8 int4 values into 1 int32 value and fill upper bits with 0.
    src_i32 = llvm.bitcast(Int32.mlir_type, src_vec8, loc=loc, ip=ip)
    rst_i32x2 = cvt_i4x8_to_mxf8x8_impl(src_i32, loc=loc, ip=ip)
    vec_mxf8x8_type = ir.VectorType.get([8], dst_type, loc=loc)
    return llvm.bitcast(vec_mxf8x8_type, rst_i32x2, loc=loc, ip=ip)


# Sign extend 4 int4 unpacked in 8b containers
@dsl_user_op
def sext_unpacked_i4x4_to_i8x4(
    src_vec4: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    imm_u32 = arith.constant(Uint32.mlir_type, 0x78787878, loc=loc, ip=ip)
    src_u32 = llvm.bitcast(Uint32.mlir_type, src_vec4, loc=loc, ip=ip)
    dst_u32 = arith.addi(src_u32, imm_u32, loc=loc, ip=ip)
    dst_u32 = arith.xori(dst_u32, imm_u32, loc=loc, ip=ip)
    return llvm.bitcast(src_vec4.type, dst_u32, loc=loc, ip=ip)


@dsl_user_op
def log2_of_pow2_int(
    a: Int32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32:
    """Return ``log2(a)`` for a power-of-two integer ``a``.

    Emits ``brev.b32`` followed by ``bfind.shiftamt.u32``, which yields the
    index of the lowest set bit of ``a``. That index is ``log2(a)`` when ``a``
    is a power of two; for ``a == 0`` the result is ``-1``.

    :param a: A power of two.
    :type a: Int32
    :return: The base-2 logarithm of ``a``.
    :rtype: Int32
    """
    tmp = llvm.inline_asm(
        Int32.mlir_type,
        [a.ir_value(loc=loc, ip=ip)],
        "brev.b32 $0, $1;",
        "=r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    return Int32(
        llvm.inline_asm(
            Int32.mlir_type,
            [tmp],
            "bfind.shiftamt.u32 $0, $1;",
            "=r,r",
            has_side_effects=False,
            is_align_stack=False,
            asm_dialect=llvm.AsmDialect.AD_ATT,
        )
    )


@dsl_user_op
@_deprecated(
    "cute.arch.exp is deprecated, use cute.math.exp with `fastmath=True` instead"
)
def exp(
    a: Union[float, Float32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float32:
    LOG2_E = 1.4426950408889634
    return _ex2_approx_ftz_f32(a * LOG2_E, loc=loc, ip=ip)


@dsl_user_op
@_deprecated(
    "cute.arch.exp_packed_f32x2 is deprecated, use cute.arch.mul_packed_f32x2 and cute.math.exp2 with `fastmath=True` instead"
)
def exp_packed_f32x2(
    a: Tuple[Float32, Float32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Tuple[Float32, Float32]:
    LOG2_E = Float32(1.4426950408889634)
    b = mul_packed_f32x2(a, (LOG2_E, LOG2_E), loc=loc, ip=ip)
    return (
        _ex2_approx_ftz_f32(b[0], loc=loc, ip=ip),
        _ex2_approx_ftz_f32(b[1], loc=loc, ip=ip),
    )


@dsl_user_op
def griddepcontrol_wait(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    This instruction is used to wait for the previous kernel's grid ending
    (all blocks of the previous kernel have finished and memflushed), i.e.,
    the instruction after this instruction will not be issued until the previous
    grid has finished.
    """
    llvm.inline_asm(
        res=None,
        operands_=[],
        asm_string="griddepcontrol.wait;",
        constraints="~{memory}",
        has_side_effects=True,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def griddepcontrol_launch_dependents(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> None:
    """
    Issuing the launch_dependents instruction hints a dependent kernel to launch earlier.
    launch_dependents doesn't impact the functionality but the performance:
    Launching a dependent kernel too early can compete with current kernels,
    while launching too late can lead to a long latency.
    """
    llvm.inline_asm(
        res=None,
        operands_=[],
        asm_string="griddepcontrol.launch_dependents;",
        constraints="~{memory}",
        has_side_effects=True,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def nanosleep(
    *,
    sleep_time: int = 1000,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """Suspend the thread for approximately ``sleep_time`` nanoseconds.

    Requires sm_70 or later. The sleep duration is approximate, but guaranteed
    to be in the interval [0, 2*t]. The maximum duration is 1 millisecond.
    """
    return llvm.inline_asm(
        res=None,
        operands_=[Int32(sleep_time).ir_value(loc=loc, ip=ip)],
        asm_string="nanosleep.u32 $0;",
        constraints="r",
        has_side_effects=True,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )


def _redux_sync_f32_const_partial_mask(
    value_ir: ir.Value,
    op: Literal["max", "min"],
    mask: int,
    abs: Optional[bool],
    nan: Optional[bool],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    """Emit an f32 ``redux.sync`` whose compile-time partial membermask is a PTX immediate.

    Partial-warp reductions are written as calls with different constant masks in the
    arms of a lane-dependent branch, e.g. ``0x0000FFFF`` / ``0xFFFF0000`` for a half-warp
    amax. As an SSA operand (the NVVM redux op) the mask lets MLIR block merging fold
    both arms into one reduction whose mask is a per-lane select. ptxas compiles such a
    warp-divergent mask with a uniformity test guarding a whole-warp fast path, and can
    schedule that test into the collective region of a preceding reduction, where only
    the lanes sharing one mask value are active. The test then sees a uniform mask and
    the reductions after it combine all 32 lanes.

    The mask is spelled in the instruction text, not passed as an operand, so the
    branch arms stay distinct, never merge, and every reduction reaches ptxas with a
    warp-uniform immediate mask. The asm is side-effecting so it is not hoisted out of
    its branch. An "i" or "n" operand constraint is not an option: once the arms
    merge, the operand becomes a phi that no immediate constraint accepts.
    """
    modifiers = ("abs." if abs else "") + ("NaN." if nan else "")
    return llvm.inline_asm(
        T.f32(),
        [value_ir],
        f"redux.sync.{op}.{modifiers}f32 $0, $1, {mask:#010x};",
        "=f,f",
        has_side_effects=True,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def _warp_redux_sync_nvvm(
    value: Numeric,
    kind: Literal[
        "fmax",
        "fmin",
        "max",
        "min",
        "umax",
        "umin",
        "add",
        "xor",
        "or",
        "and",
    ],
    mask_and_clamp: Int = FULL_MASK,
    abs: Optional[bool] = None,
    nan: Optional[bool] = None,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    from cutlass._mlir.dialects.nvvm import ReductionKind

    # Enhance enum and convert string literal to enum type
    ReductionKind = _enhance_enum_with_str_mapping(ReductionKind)

    value_type = type(value)
    is_float = value_type.mlir_type == T.f32()
    if is_float:
        # "max" / "min" on a float operand spell the floating-point reduction.
        if kind == "max":
            kind = "fmax"
        elif kind == "min":
            kind = "fmin"
        if kind not in ("fmax", "fmin"):
            raise ValueError(
                f"warp_redux_sync: kind {kind!r} is not defined for {value_type.__name__}; "
                "float reductions are 'fmax' / 'fmin' (or 'max' / 'min')"
            )
    elif kind in ("fmax", "fmin"):
        raise ValueError(
            f"warp_redux_sync: kind {kind!r} needs a Float32 operand, got {value_type.__name__}"
        )
    kind = ReductionKind.from_str(kind)

    if issubclass(value_type, Integer) and not value_type.signed:
        if kind == ReductionKind.MAX:
            kind = ReductionKind.UMAX
        elif kind == ReductionKind.MIN:
            kind = ReductionKind.UMIN

    value_ir = value.ir_value(loc=loc, ip=ip)

    if (
        value_type.mlir_type == T.f32()
        and isinstance(mask_and_clamp, int)
        and (mask_and_clamp & FULL_MASK) != FULL_MASK
    ):
        return value_type(
            _redux_sync_f32_const_partial_mask(
                value_ir,
                "max" if kind == ReductionKind.FMAX else "min",
                mask_and_clamp & FULL_MASK,
                abs,
                nan,
                loc=loc,
                ip=ip,
            )
        )

    return value_type(
        nvvm.redux_sync(
            value_ir,
            kind,
            Int32(mask_and_clamp).ir_value(loc=loc, ip=ip),
            abs=abs,
            nan=nan,
            loc=loc,
            ip=ip,
        )
    )


@dsl_user_op
def warp_redux_sync(
    value: Numeric,
    kind: Literal[
        "fmax",
        "fmin",
        "max",
        "min",
        "umax",
        "umin",
        "add",
        "xor",
        "or",
        "and",
    ],
    mask_and_clamp: Int = FULL_MASK,
    *,
    abs: Optional[bool] = None,
    nan: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """
    Perform warp-level reduction operation across threads.

    Reduces values from participating threads in a warp according to the specified operation.
    All threads in the mask receive the same result.

    :param value: Input value to reduce
    :type value: Numeric
    :param kind: Reduction operation. Supported operations:

        - Integer types (Int32/Uint32): "add", "and", "max", "min", "umax", "umin", "or", "xor"
          "max"/"min" auto-promote to "umax"/"umin" for unsigned types (Uint32/Uint64).
        - Float types (Float32): "fmax", "fmin" (or "max"/"min" which auto-convert to "fmax"/"fmin")
    :type kind: Literal["add", "and", "max", "min", "umax", "umin", "or", "xor", "fmin", "fmax"]
    :param mask_and_clamp: Warp participation mask (default: FULL_MASK = 0xFFFFFFFF)
    :type mask_and_clamp: Int
    :param abs: Apply absolute value before reduction (float types only)
    :type abs: bool
    :param nan: Enable NaN propagation for fmax/fmin operations (float types only)
    :type nan: Optional[bool]
    :return: Reduced value (same for all participating threads)
    :rtype: Numeric
    """
    # Convert value to Numeric type if needed
    if not isinstance(value, Numeric):
        value = as_numeric(value)

    # Every other type, Float32 included, is the NVVM redux op (the same op
    # `primitives.redux_sync` emits); it lowers to the llvm.nvvm.redux.sync.*
    # intrinsic with the membermask as a register operand.
    return _warp_redux_sync_nvvm(value, kind, mask_and_clamp, abs, nan, loc=loc, ip=ip)


def _is_llvm_ptr_type(ty: ir.Type) -> bool:
    """True for `!llvm.ptr` in any address space.

    Probes with the type constructor rather than ``llvm.PointerType.isinstance``:
    when the bindings do not expose a native ``isinstance`` for a dialect type
    the compatibility shim installed on ``ir.Type`` answers True for any type.
    """
    try:
        llvm.PointerType(ty)
    except ValueError:
        return False
    return True


def _normalize_ptr(
    addr: Union[ir.Value, Pointer],
    *,
    op: str,
    param: str = "ptr",
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    """
    Helper function to normalize pointer types to MLIR ir.Value.

    Supports:
    - ir.Value of `!llvm.ptr` type (any address space): returned as-is
    - cute.ptr (_Pointer instance): converted via to_llvm_ptr()

    Anything else is an author mistake and is rejected up front with
    ``ARG_POINTER_REQUIRED``: a cute.Tensor (whose ``ir_value()`` is the backing
    `!cute.memref`, which the NVVM op would otherwise only reject in the IR
    verifier), a cute.TensorSSA (a loaded value), a Numeric, a non-pointer
    ir.Value, ...  The address space is not checked here; the op verifier still
    rejects an address space the op does not accept.

    :param addr: Address in various pointer formats
    :param op: Name of the public ``cute.arch`` entry point, for the diagnostic
    :param param: Name of that entry point's pointer parameter
    :return: Normalized MLIR pointer value
    :rtype: ir.Value
    """
    if isinstance(addr, ir.Value):
        if _is_llvm_ptr_type(addr.type):
            return addr
        from ..tensor import TensorSSA

        if isinstance(addr, TensorSSA):
            got = "a cute.TensorSSA (the loaded value, not the tensor's address)"
        else:
            got = f"an MLIR value of type `{addr.type}`"
    elif hasattr(addr, "to_llvm_ptr") and callable(addr.to_llvm_ptr):
        return addr.to_llvm_ptr(loc=loc, ip=ip)
    elif isinstance(addr, Tensor):
        got = "a cute.Tensor"
    else:
        got = f"`{type(addr).__name__}`"
    raise DSLUserCodeError(DiagId.ARG_POINTER_REQUIRED, op=op, param=param, got=got)


def _ext_mem_op_storage_type(ty: ir.Type) -> ir.Type:
    """
    Return the type used to carry ``ty`` through ``nvvm.load.ext`` / ``nvvm.store.ext``.

    The ext load/store ops (and the LLVM translation behind them) only accept integer,
    f32 and f64 values, vectors of those and f16/bf16 vectors. Every other float type,
    i.e. f16/bf16 scalars and all f8/f6/f4 types, is moved through memory as a signless
    integer of the same bit width; a vector becomes a vector of i8 covering the same
    number of bits. Callers bitcast on either side of the memory operation.
    """
    is_vector = ir.VectorType.isinstance(ty)
    elem_ty = ir.VectorType(ty).element_type if is_vector else ty
    if not ir.FloatType.isinstance(elem_ty):
        return ty
    if ir.F32Type.isinstance(elem_ty) or ir.F64Type.isinstance(elem_ty):
        return ty
    # tf32 reports its 19-bit precision as its width but occupies 32 bits in memory.
    width = 32 if ir.FloatTF32Type.isinstance(elem_ty) else ir.FloatType(elem_ty).width
    if is_vector:
        if ir.F16Type.isinstance(elem_ty) or ir.BF16Type.isinstance(elem_ty):
            return ty
        num_elems = 1
        for d in ir.VectorType(ty).shape:
            num_elems *= d
        num_bits = num_elems * width
        if num_bits % 8 != 0:
            raise ValueError(
                f"cannot load/store a {ty} vector: {num_bits} bits is not a whole number of bytes"
            )
        return ir.VectorType.get([num_bits // 8], ir.IntegerType.get_signless(8))
    if width % 8 != 0:
        raise ValueError(
            f"cannot load/store a scalar of type {ty}: sub-byte types must be loaded/stored as vectors"
        )
    return ir.IntegerType.get_signless(width)


def _bitcast_for_ext_mem_op(
    val: ir.Value,
    target_ty: ir.Type,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    """Bitcast ``val`` to ``target_ty`` (vector or scalar); no-op if the types already match."""
    if val.type == target_ty:
        return val
    src_elem, dst_elem = (
        ir.VectorType(t).element_type if ir.VectorType.isinstance(t) else t
        for t in (val.type, target_ty)
    )
    if ir.FloatTF32Type.isinstance(src_elem) or ir.FloatTF32Type.isinstance(dst_elem):
        # arith/vector.bitcast compare the reported (19-bit) width of tf32, and
        # llvm.bitcast only takes tf32 inside a vector.
        if ir.VectorType.isinstance(target_ty):
            return llvm.bitcast(target_ty, val, loc=loc, ip=ip)
        vec = vector.from_elements(ir.VectorType.get([1], val.type), [val], loc=loc, ip=ip)
        vec = llvm.bitcast(ir.VectorType.get([1], target_ty), vec, loc=loc, ip=ip)
        return vector.extract(vec, dynamic_position=[], static_position=[0], loc=loc, ip=ip)
    if ir.VectorType.isinstance(target_ty):
        return vector.bitcast(target_ty, val, loc=loc, ip=ip)
    return arith.bitcast(target_ty, val, loc=loc, ip=ip)


def _atomic(
    ptr: Union[ir.Value, Pointer],
    val: Union[Numeric, ir.Value],
    *,
    op: Literal[
        "add",
        "fadd",
        "max",
        "min",
        "umax",
        "umin",
        "and",
        "or",
        "xor",
        "exch",
    ],
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Numeric, ir.Value]:
    """
    General atomic operation function.

    Atomically adds `val` to the value at memory location `ptr` and returns the old value.

    :param ptr: Pointer to memory location. Supports:
        - ir.Value (LLVM pointer)
        - cute.ptr (_Pointer instance)
        Anything else (e.g. a cute.Tensor) is rejected with ``ARG_POINTER_REQUIRED``.
    :param val: Value to add (scalar Numeric or vector ir.Value)
    :type val: Union[Numeric, ir.Value]
    :param sem: Memory semantic ("relaxed", "release", "acquire", "acq_rel")
    :param op: Atomic operation ("add", "fadd", "max", "min", "umax", "umin", "and", "or", "xor", "exch").
        "max"/"min" auto-promote to "umax"/"umin" for unsigned types (Uint32/Uint64).
    :type op: Literal["add", "fadd", "max", "min", "umax", "umin", "and", "or", "xor", "exch"]
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]]
    :param scope: Memory scope ("gpu", "cta", "cluster", "sys")
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: Old value at memory location
    :rtype: Union[Numeric, ir.Value]
    """
    from cutlass._mlir.dialects.nvvm import AtomicOpKind, MemOrderKind, MemScopeKind

    # Enhance enums and convert string literals to enum types
    AtomicOpKind = _enhance_enum_with_str_mapping(AtomicOpKind)
    MemOrderKind = _enhance_enum_with_str_mapping(MemOrderKind)
    MemScopeKind = _enhance_enum_with_str_mapping(MemScopeKind)

    op_name = f"atomic_{op}"
    op = AtomicOpKind.from_str(op)
    sem = MemOrderKind.from_str(sem)
    scope = MemScopeKind.from_str(scope)

    # Normalize pointer type to MLIR ir.Value
    ptr = _normalize_ptr(ptr, op=op_name, loc=loc, ip=ip)

    # * Handle `val` Type - scalar Numeric or vector ir.Value
    is_vector = isinstance(val, ir.Value) and isinstance(val.type, ir.VectorType)

    if is_vector:
        # Vector type atomic - val is already an ir.Value
        val_ir = val
        val_type = val.type  # type: ignore[union-attr]
        # Check if it's a floating-point vector type
        elem_type = val.type.element_type  # type: ignore[union-attr]
        is_float_vector = (
            elem_type == Float16.mlir_type
            or elem_type == BFloat16.mlir_type
            or elem_type == Float32.mlir_type
        )

        # Vector atomics for f16/bf16/f32 only support ADD (FADD)
        if is_float_vector and op == AtomicOpKind.ADD:
            op = AtomicOpKind.FADD
    else:
        # Scalar type atomic - convert to Numeric
        if not isinstance(val, Numeric):
            val = as_numeric(val)
        val_type = type(val)
        val_ir = val.ir_value(loc=loc, ip=ip)

        # * Float
        # For .f32, .f64, .f16, .bf16, .f16x2, .bf16x2, only .add (FADD) is supported
        # For .u32 .u64, .s32, .s64, .add .and .or .xor .cas .exch .min .max are supported
        if val_type.is_float:
            if op == AtomicOpKind.ADD:
                op = AtomicOpKind.FADD
        elif issubclass(val_type, Integer) and not val_type.signed:
            if op == AtomicOpKind.MAX:
                op = AtomicOpKind.UMAX
            elif op == AtomicOpKind.MIN:
                op = AtomicOpKind.UMIN

    result = nvvm.atomicrmw(
        op=op,
        ptr=ptr,
        a=val_ir,
        mem_order=sem,
        syncscope=scope,
        loc=loc,
        ip=ip,
    )

    if isinstance(val, Vector):
        return val._wrap_like(result)
    return result if is_vector else val_type(result)


def atomic_add(
    ptr: Pointer,
    val: Union[Numeric, Vector],
    *,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Numeric, Vector]:
    """
    Performs an atomic addition operation.

    Atomically adds `val` to the value at memory location `ptr` and returns the old value.

    :param ptr: Pointer to memory location
    :param val: Value to add (scalar Numeric or cutlass.Vector)
    :type val: Union[Numeric, Vector]
    :param sem: Memory semantic ("relaxed", "release", "acquire", "acq_rel")
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]]
    :param scope: Memory scope ("gpu", "cta", "cluster", "sys")
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: Old value at memory location. A ``TensorSSA`` operand returns a
        ``TensorSSA`` with the same nested shape and dtype; a flat ``Vector``
        operand returns a ``Vector`` with the same dtype.
    :rtype: Union[Numeric, Vector]
    """
    return _atomic(ptr, val, op="add", sem=sem, scope=scope, loc=loc, ip=ip)


def atomic_and(
    ptr: Pointer,
    val: Numeric,
    *,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """
    Performs an atomic bitwise AND operation.

    Atomically computes bitwise AND of `val` with the value at memory location `ptr` and returns the old value.

    :param ptr: Pointer to memory location
    :param val: Value for AND operation
    :type val: Numeric
    :param sem: Memory semantic ("relaxed", "release", "acquire", "acq_rel")
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]]
    :param scope: Memory scope ("gpu", "cta", "cluster", "sys")
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: Old value at memory location
    :rtype: Numeric
    """
    return _atomic(ptr, val, op="and", sem=sem, scope=scope, loc=loc, ip=ip)


def atomic_or(
    ptr: Pointer,
    val: Numeric,
    *,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """
    Performs an atomic bitwise OR operation.

    Atomically computes bitwise OR of `val` with the value at memory location `ptr` and returns the old value.

    :param ptr: Pointer to memory location
    :param val: Value for OR operation
    :type val: Numeric
    :param sem: Memory semantic ("relaxed", "release", "acquire", "acq_rel")
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]]
    :param scope: Memory scope ("gpu", "cta", "cluster", "sys")
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: Old value at memory location
    :rtype: Numeric
    """
    return _atomic(ptr, val, op="or", sem=sem, scope=scope, loc=loc, ip=ip)


def atomic_xor(
    ptr: Pointer,
    val: Numeric,
    *,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """
    Performs an atomic bitwise XOR operation.

    Atomically computes bitwise XOR of `val` with the value at memory location `ptr` and returns the old value.

    :param ptr: Pointer to memory location
    :param val: Value for XOR operation
    :type val: Numeric
    :param sem: Memory semantic ("relaxed", "release", "acquire", "acq_rel")
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]]
    :param scope: Memory scope ("gpu", "cta", "cluster", "sys")
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: Old value at memory location
    :rtype: Numeric
    """
    return _atomic(ptr, val, op="xor", sem=sem, scope=scope, loc=loc, ip=ip)


def atomic_max(
    ptr: Pointer,
    val: Numeric,
    *,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """
    Performs an atomic maximum operation.

    Atomically computes maximum of `val` and the value at memory location `ptr` and returns the old value.

    :param ptr: Pointer to memory location
    :param val: Value for MAX operation
    :type val: Numeric
    :param sem: Memory semantic ("relaxed", "release", "acquire", "acq_rel")
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]]
    :param scope: Memory scope ("gpu", "cta", "cluster", "sys")
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: Old value at memory location
    :rtype: Numeric
    """
    return _atomic(ptr, val, op="max", sem=sem, scope=scope, loc=loc, ip=ip)


def atomic_min(
    ptr: Pointer,
    val: Numeric,
    *,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """
    Performs an atomic minimum operation.

    Atomically computes minimum of `val` and the value at memory location `ptr` and returns the old value.

    :param ptr: Pointer to memory location
    :param val: Value for MIN operation
    :type val: Numeric
    :param sem: Memory semantic ("relaxed", "release", "acquire", "acq_rel")
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]]
    :param scope: Memory scope ("gpu", "cta", "cluster", "sys")
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: Old value at memory location
    :rtype: Numeric
    """
    return _atomic(ptr, val, op="min", sem=sem, scope=scope, loc=loc, ip=ip)


def atomic_exch(
    ptr: Pointer,
    val: Numeric,
    *,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """
    Performs an atomic exchange operation.

    Atomically exchanges `val` with the value at memory location `ptr` and returns the old value.

    :param ptr: Pointer to memory location
    :param val: Value to exchange
    :type val: Numeric
    :param sem: Memory semantic ("relaxed", "release", "acquire", "acq_rel")
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]]
    :param scope: Memory scope ("gpu", "cta", "cluster", "sys")
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: Old value at memory location
    :rtype: Numeric
    """
    return _atomic(ptr, val, op="exch", sem=sem, scope=scope, loc=loc, ip=ip)


@dsl_user_op
def atomic_fmax(
    ptr: Pointer,
    val: Float32,
    *,
    sign_bit: Optional[bool] = None,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float32:
    """Atomically apply fmax through integer-bitcast atomics.

    This wrapper handles ``+inf``, ``-inf``, and sign-bit-zero NaNs,
    including canonical NaN.

    :param ptr: Pointer to the memory location.
    :type ptr: Pointer
    :param val: Value to combine with memory.
    :type val: Float32
    :param sign_bit: Known sign bit of ``val``, defaults to None. WARNING: if
        provided, it MUST match ``val``'s actual sign — a wrong value silently
        produces incorrect results (no type error). Leave as None unless the
        sign is a compile-time constant.
    :type sign_bit: Optional[bool], optional
    :param sem: Memory semantic, defaults to None.
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]], optional
    :param scope: Memory scope, defaults to None.
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]], optional
    :return: Old value at ``ptr``.
    :rtype: Float32
    """
    ptr = _normalize_ptr(ptr, op="atomic_fmax", loc=loc, ip=ip)
    intval = llvm.bitcast(T.i32(), val.ir_value(loc=loc, ip=ip), loc=loc, ip=ip)
    then_body = lambda: atomic_min(
        ptr, Uint32(intval), sem=sem, scope=scope, loc=loc, ip=ip
    )
    else_body = lambda: atomic_max(
        ptr, Int32(intval), sem=sem, scope=scope, loc=loc, ip=ip
    )

    if sign_bit is None:
        old_intval = cutlass_dsl.if_generate(
            Int32(intval) < 0,
            then_body,
            else_body,
            [],
            [Int32],
            loc=loc,
            ip=ip,
        )
    elif sign_bit:
        old_intval = then_body()
    else:
        old_intval = else_body()

    assert not isinstance(old_intval, list)
    return Float32(
        llvm.bitcast(T.f32(), old_intval.ir_value(loc=loc, ip=ip), loc=loc, ip=ip)
    )


@dsl_user_op
def atomic_fmin(
    ptr: Pointer,
    val: Float32,
    *,
    sign_bit: Optional[bool] = None,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float32:
    """Atomically apply fmin through integer-bitcast atomics.

    This wrapper handles ``+inf``, ``-inf``, and sign-bit-zero NaNs,
    including canonical NaN.

    :param ptr: Pointer to the memory location.
    :type ptr: Pointer
    :param val: Value to combine with memory.
    :type val: Float32
    :param sign_bit: Known sign bit of ``val``, defaults to None. WARNING: if
        provided, it MUST match ``val``'s actual sign — a wrong value silently
        produces incorrect results (no type error). Leave as None unless the
        sign is a compile-time constant.
    :type sign_bit: Optional[bool], optional
    :param sem: Memory semantic, defaults to None.
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]], optional
    :param scope: Memory scope, defaults to None.
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]], optional
    :return: Old value at ``ptr``.
    :rtype: Float32
    """
    ptr = _normalize_ptr(ptr, op="atomic_fmin", loc=loc, ip=ip)
    intval = llvm.bitcast(T.i32(), val.ir_value(loc=loc, ip=ip), loc=loc, ip=ip)
    then_body = lambda: atomic_max(
        ptr, Uint32(intval), sem=sem, scope=scope, loc=loc, ip=ip
    )
    else_body = lambda: atomic_min(
        ptr, Int32(intval), sem=sem, scope=scope, loc=loc, ip=ip
    )

    if sign_bit is None:
        old_intval = cutlass_dsl.if_generate(
            Int32(intval) < 0,
            then_body,
            else_body,
            [],
            [Int32],
            loc=loc,
            ip=ip,
        )
    elif sign_bit:
        old_intval = then_body()
    else:
        old_intval = else_body()

    assert not isinstance(old_intval, list)
    return Float32(
        llvm.bitcast(T.f32(), old_intval.ir_value(loc=loc, ip=ip), loc=loc, ip=ip)
    )


@_deprecated("atomic_max_float32 is deprecated, use atomic_fmax instead")
def atomic_max_float32(
    ptr: Pointer,
    value: Float32,
    *,
    positive_only: bool = True,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Float32:
    """Deprecated: use atomic_fmax instead."""
    return atomic_fmax(
        ptr, value, sign_bit=False if positive_only else None, loc=loc, ip=ip
    )


@dsl_user_op
def atomic_cas(
    ptr: Pointer,
    *,
    cmp: Numeric,
    val: Numeric,
    sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Numeric:
    """
    Performs an atomic compare-and-swap (CAS) operation.

    Atomically compares the value at the memory location with `cmp`. If they are equal,
    stores `val` at the memory location and returns the old value.

    :param ptr: Pointer to memory location. Supports:
        - ir.Value (LLVM pointer)
        - cute.ptr (_Pointer instance)
    :param cmp: Value to compare against current memory value
    :type cmp: Numeric
    :param val: Value to store if comparison succeeds
    :type val: Numeric
    :param sem: Memory semantic ("relaxed", "release", "acquire", "acq_rel")
    :type sem: Optional[Literal["relaxed", "release", "acquire", "acq_rel"]]
    :param scope: Memory scope ("gpu", "cta", "cluster", "sys")
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: Old value at memory location
    :rtype: Numeric
    """
    from cutlass._mlir.dialects.nvvm import AtomicOpKind, MemOrderKind, MemScopeKind

    # Enhance enums and convert string literals to enum types
    MemOrderKind = _enhance_enum_with_str_mapping(MemOrderKind)
    MemScopeKind = _enhance_enum_with_str_mapping(MemScopeKind)

    sem = MemOrderKind.from_str(sem)
    scope = MemScopeKind.from_str(scope)

    # Normalize pointer type to MLIR ir.Value
    ptr = _normalize_ptr(ptr, op="atomic_cas", loc=loc, ip=ip)

    # * Hanldle `val`, `cmp` Numeric Type
    if not isinstance(cmp, Numeric):
        cmp = as_numeric(cmp)
    if not isinstance(val, Numeric):
        val = as_numeric(val)
    cmp_type = type(cmp)
    cmp_ir = cmp.ir_value(loc=loc, ip=ip)
    val_ir = val.ir_value(loc=loc, ip=ip)

    result = nvvm.atomicrmw(
        op=AtomicOpKind.CAS,
        ptr=ptr,
        a=cmp_ir,
        b=val_ir,
        mem_order=sem,
        syncscope=scope,
        loc=loc,
        ip=ip,
    )

    return cmp_type(result)


@dsl_user_op
def store(
    ptr: Pointer,
    val: Union[Numeric, Vector],
    *,
    level1_eviction_priority: Optional[
        Literal[
            "evict_normal",
            "evict_first",
            "evict_last",
            "evict_no_allocate",
            "evict_unchanged",
        ]
    ] = None,
    cop: Optional[Literal["wb", "cg", "cs", "wt"]] = None,
    ss: Optional[Literal["cta", "cluster"]] = None,
    sem: Optional[Literal["relaxed", "release"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Store a value to a memory location.

    :param ptr: Pointer to store to. Supports:
        - ir.Value (LLVM pointer)
        - cute.ptr (_Pointer instance)
    :param val: Value to store (scalar Numeric or cutlass.Vector). Narrow float
        types (f16/bf16 scalars, f8/f6/f4 scalars and vectors) are stored through
        a same-width integer bitcast; the bytes written are the element bit patterns.
    :type val: Union[Numeric, Vector]
    :param level1_eviction_priority: L1 cache eviction policy string literal:
        "evict_normal" : .level1::eviction_priority = .L1::evict_normal
        "evict_first" : .level1::eviction_priority = .L1::evict_first
        "evict_last" : .level1::eviction_priority = .L1::evict_last
        "evict_no_allocate" : .level1::eviction_priority = .L1::no_allocate
        "evict_unchanged" : .level1::eviction_priority = .L1::evict_unchanged
    :param cop: Store cache modifier string literal:
    :param ss: Shared memory space string literal:
        "cta" : .ss = .shared::cta
        "cluster" : .ss = .shared::cluster
        None : .ss = .global
    :param sem: Memory semantic string literal:
    :param scope: Memory scope string literal:

    """
    from cutlass._mlir.dialects.nvvm import (
        MemOrderKind,
        MemScopeKind,
        StoreCacheModifierKind,
        EvictKind,
        SharedSpace,
    )

    # Enhance enums and convert string literals to enum types
    MemOrderKind = _enhance_enum_with_str_mapping(MemOrderKind)
    MemScopeKind = _enhance_enum_with_str_mapping(MemScopeKind)
    StoreCacheModifierKind = _enhance_enum_with_str_mapping(StoreCacheModifierKind)
    EvictKind = _enhance_enum_with_str_mapping(EvictKind)
    SharedSpace = _enhance_enum_with_str_mapping(SharedSpace)

    sem = MemOrderKind.from_str(sem)
    scope = MemScopeKind.from_str(scope)
    cop = StoreCacheModifierKind.from_str(cop)
    level1_eviction_priority = EvictKind.from_str(level1_eviction_priority)
    ss = SharedSpace.from_str(ss)

    # Normalize pointer type to MLIR ir.Value
    ptr = _normalize_ptr(ptr, op="store", loc=loc, ip=ip)

    # Handle both scalar Numeric and vector ir.Value
    is_vector = isinstance(val, ir.Value) and isinstance(val.type, ir.VectorType)

    if is_vector:
        # Vector type store - val is already an ir.Value
        val_ir = val
    else:
        # Scalar type store - ensure val is a Numeric and convert to MLIR Value
        if not isinstance(val, Numeric):
            val = as_numeric(val)
        val_ir = val.ir_value(loc=loc, ip=ip)

    # nvvm.store.ext cannot carry narrow float types (f16/bf16 scalars, f8/f6/f4);
    # move them as same-width integers.
    val_ir = _bitcast_for_ext_mem_op(
        val_ir, _ext_mem_op_storage_type(val_ir.type), loc=loc, ip=ip
    )

    nvvm.store_ext(
        val_ir,
        ptr,
        order=sem,
        scope=scope,
        evict=level1_eviction_priority,
        cache_modifier=cop,
        shared_space=ss,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def load(
    ptr: Pointer,
    dtype: Union[type[Numeric], ir.VectorType],
    *,
    num_elements: Optional[int] = None,
    sem: Optional[Literal["relaxed", "acquire"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    level1_eviction_priority: Optional[
        Literal[
            "evict_normal",
            "evict_first",
            "evict_last",
            "evict_no_allocate",
            "evict_unchanged",
        ]
    ] = None,
    cop: Optional[Literal["ca", "cg", "cs", "lu", "cv"]] = None,
    ss: Optional[Literal["cta", "cluster"]] = None,
    level_prefetch_size: Optional[Literal["size_64b", "size_128b", "size_256b"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Numeric, "TensorSSA", Vector]:
    """
    Load a value from a memory location.

    :param ptr: Pointer to load from. Supports:
        - ir.Value (LLVM pointer)
        - cute.ptr (_Pointer instance)
    :param dtype: Data type to load. Can be:
        - Scalar: Numeric type class (Int8, Uint8, Int32, Float32, etc.)
        - Vector: ir.VectorType for vectorized load (e.g., ir.VectorType.get([4], Int64.mlir_type))
        Narrow float types (f16/bf16 scalars, f8/f6/f4 scalars and vectors) are loaded
        through a same-width integer bitcast; the result has the requested type.
    :type dtype: Union[type[Numeric], ir.VectorType]
    :param num_elements: Number of consecutive elements to load as a one-dimensional
        ``TensorSSA`` with shape ``(num_elements,)`` and element type ``dtype``.
        Must be a positive compile-time integer and requires a Numeric type class
        for ``dtype``. Omit for a scalar load or when passing an ``ir.VectorType``.
        The caller must provide enough accessible elements and the alignment
        required by the selected vector load. Supported widths and qualifiers
        depend on the target architecture.
    :param sem: Memory semantic string literal:
    :param scope: Memory scope string literal:
    :param level1_eviction_priority: L1 cache eviction policy string literal:
        "evict_normal" : .level1::eviction_priority = .L1::evict_normal
        "evict_first" : .level1::eviction_priority = .L1::evict_first
        "evict_last" : .level1::eviction_priority = .L1::evict_last
        "evict_no_allocate" : .level1::eviction_priority = .L1::no_allocate
        "evict_unchanged" : .level1::eviction_priority = .L1::evict_unchanged
    :param cop: Load cache modifier string literal:
    :param ss: Shared memory space string literal:
        "cta" : .ss = .shared::cta
        "cluster" : .ss = .shared::cluster
        None : .ss = .global
    :param level_prefetch_size: L2 cache prefetch size hint string literal:
        "size_64b" : .level::prefetch_size = .L2::64B
        "size_128b" : .level::prefetch_size = .L2::128B
        "size_256b" : .level::prefetch_size = .L2::256B
    :return: A scalar Numeric when ``num_elements`` is omitted, or a ``TensorSSA``
        when it is supplied. The legacy ``ir.VectorType`` form returns a ``Vector``.
    :rtype: Union[Numeric, TensorSSA, Vector]
    :raises TypeError: If ``num_elements`` is not a compile-time integer or its
        ``dtype`` is not a Numeric type class.
    :raises ValueError: If ``num_elements`` is not positive or is combined with
        an ``ir.VectorType``.

    Example::

        values = cute.arch.load(ptr, cutlass.Uint32, num_elements=4, cop="cg")
        shifted = values >> 1
    """
    from ..tensor import TensorSSA

    from cutlass._mlir.dialects.nvvm import (
        MemOrderKind,
        MemScopeKind,
        LoadCacheModifierKind,
        EvictKind,
        SharedSpace,
        L2PrefetchSize,
    )

    if num_elements is not None:
        if type(num_elements) is not int:
            raise TypeError("num_elements must be a compile-time integer")
        if num_elements <= 0:
            raise ValueError("num_elements must be positive")
        if isinstance(dtype, ir.VectorType):
            raise ValueError("num_elements cannot be combined with an ir.VectorType")
        if not isinstance(dtype, type) or not issubclass(dtype, Numeric):
            raise TypeError("num_elements requires a Numeric type class for dtype")

    # Enhance enums and convert string literals to enum types
    MemOrderKind = _enhance_enum_with_str_mapping(MemOrderKind)
    MemScopeKind = _enhance_enum_with_str_mapping(MemScopeKind)
    LoadCacheModifierKind = _enhance_enum_with_str_mapping(LoadCacheModifierKind)
    EvictKind = _enhance_enum_with_str_mapping(EvictKind)
    SharedSpace = _enhance_enum_with_str_mapping(SharedSpace)
    L2PrefetchSize = _enhance_enum_with_str_mapping(L2PrefetchSize)

    sem = MemOrderKind.from_str(sem)
    scope = MemScopeKind.from_str(scope)
    cop = LoadCacheModifierKind.from_str(cop)
    level1_eviction_priority = EvictKind.from_str(level1_eviction_priority)
    ss = SharedSpace.from_str(ss)
    level_prefetch_size = L2PrefetchSize.from_str(level_prefetch_size)

    # Normalize pointer type to MLIR ir.Value
    ptr = _normalize_ptr(ptr, op="load", loc=loc, ip=ip)

    if isinstance(dtype, ir.VectorType):
        mlir_type = dtype
    else:
        mlir_type = dtype.mlir_type
        if num_elements == 1:
            # Use a scalar bit load, including for types without a scalar NVVM load.
            mlir_type = ir.IntegerType.get_signless(dtype.width)
        elif num_elements is not None:
            mlir_type = ir.VectorType.get([num_elements], mlir_type, loc=loc)

    # nvvm.load.ext cannot carry narrow float types (f16/bf16 scalars, f8/f6/f4);
    # load them as same-width integers and bitcast to the requested type.
    storage_type = _ext_mem_op_storage_type(mlir_type)

    result = nvvm.load_ext(
        res=storage_type,
        addr=ptr,
        order=sem,
        scope=scope,
        evict=level1_eviction_priority,
        cache_modifier=cop,
        shared_space=ss,
        prefetch=level_prefetch_size,
        loc=loc,
        ip=ip,
    )

    result = _bitcast_for_ext_mem_op(result, mlir_type, loc=loc, ip=ip)

    if isinstance(dtype, ir.VectorType):
        return result
    if num_elements is not None:
        if num_elements == 1:
            if mlir_type != dtype.mlir_type:
                result = arith.bitcast(dtype.mlir_type, result, loc=loc, ip=ip)
            vector_type = ir.VectorType.get([1], dtype.mlir_type, loc=loc)
            result = vector.broadcast(vector_type, result, loc=loc, ip=ip)
        return TensorSSA(result, (num_elements,), dtype, loc=loc, ip=ip)
    return dtype(result)


@dsl_user_op
def red(
    ptr: Pointer,
    val: Union[Numeric, Vector],
    *,
    op: Literal["add", "min", "max", "umin", "umax", "and", "or", "xor"],
    dtype: Union[
        Literal[
            "b32",
            "b64",
            "u32",
            "u64",
            "s32",
            "s64",
            "f32",
            "f64",
            "f16",
            "f16x2",
            "bf16",
            "bf16x2",
        ],
        type[Numeric],
    ],
    sem: Optional[Literal["relaxed", "release"]] = None,
    scope: Optional[Literal["gpu", "cta", "cluster", "sys"]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Perform an atomic reduction operation on a memory location.

    Atomically computes: ptr = ptr x val, where x is the reduction operation.

    :param ptr: Pointer to memory location (global or shared). Supports:
        - ir.Value (LLVM pointer)
        - cute.ptr (_Pointer instance)
    :param val: Value to reduce with the memory location (scalar Numeric or cutlass.Vector)
    :type val: Union[Numeric, Vector]
    :param op: Reduction operation string literal:
        "add"  : Addition
        "min"  : Minimum (signedness determined by dtype)
        "max"  : Maximum (signedness determined by dtype)
        "umin" : Unsigned minimum (alias for "min", forces dtype to unsigned)
        "umax" : Unsigned maximum (alias for "max", forces dtype to unsigned)
        "and"  : Bitwise AND
        "or"   : Bitwise OR
        "xor"  : Bitwise XOR
    :type op: Literal["add", "min", "max", "umin", "umax", "and", "or", "xor"]
    :param dtype: Data type. Supports string literals ("b32", "b64", "u32", "u64", "s32", "s64",
        "f32", "f64", "f16", "f16x2", "bf16", "bf16x2") or cutlass types (Uint32, Uint64,
        Int32, Int64, Float32, Float64, Float16, BFloat16)
    :type dtype: Union[str, type[Numeric]]
    :param sem: Memory ordering semantics string literal:
        "relaxed" : Relaxed memory ordering
        "release" : Release memory ordering
        None : No memory ordering specified
    :type sem: Optional[Literal["relaxed", "release"]]
    :param scope: Memory scope string literal:
        "gpu" : GPU scope
        "cta" : CTA/block scope
        "cluster" : Cluster scope
        "sys" : System scope
        None : No scope specified
    :type scope: Optional[Literal["gpu", "cta", "cluster", "sys"]]
    :return: None (operation modifies memory in-place)
    :rtype: None

    .. note::
        This operation modifies memory in-place and returns None.
        The old value is NOT returned (unlike atomic_add, atomic_max, etc.).
        For operations that need the old value, use the atomic_* functions instead.
    """
    from cutlass._mlir.dialects.nvvm import (
        ReductionOp,
        ReductionType,
        MemOrderKind,
        MemScopeKind,
    )

    # Enhance enums and convert string literals to enum types
    ReductionOp = _enhance_enum_with_str_mapping(ReductionOp)
    ReductionType = _enhance_enum_with_str_mapping(ReductionType)
    MemOrderKind = _enhance_enum_with_str_mapping(MemOrderKind)
    MemScopeKind = _enhance_enum_with_str_mapping(MemScopeKind)

    # Handle "umax"/"umin" aliases: map to "max"/"min" and ensure unsigned dtype
    _unsigned_op_aliases: dict[str, Literal["max", "min"]] = {
        "umax": "max",
        "umin": "min",
    }
    if op in _unsigned_op_aliases:
        op = _unsigned_op_aliases[op]
        # If dtype is a cutlass signed type, promote to its unsigned counterpart
        _signed_to_unsigned: dict[type[Numeric], type[Numeric]] = {
            Int32: Uint32,
            Int64: Uint64,
        }
        if not isinstance(dtype, str) and dtype in _signed_to_unsigned:
            dtype = _signed_to_unsigned[dtype]
        # If dtype is a signed string literal, promote to unsigned
        _signed_str_to_unsigned: dict[str, Literal["u32", "u64"]] = {
            "s32": "u32",
            "s64": "u64",
        }
        if isinstance(dtype, str) and dtype in _signed_str_to_unsigned:
            dtype = _signed_str_to_unsigned[dtype]

    # Process dtype parameter: normalize to string literal and numeric type
    dtype_str: str
    if isinstance(dtype, str):
        # dtype is already a string literal (e.g., "u32")
        dtype_str = dtype
        dtype_numeric = _reduction_type_str_to_cutlass_dtype(dtype_str)
    else:
        # dtype is a cutlass numeric type (e.g., cutlass.Uint32)
        dtype_numeric = dtype
        dtype_str = _cutlass_dtype_to_reduction_type_str(dtype_numeric)

    # Convert string literals to enum types
    op_enum = ReductionOp.from_str(op)
    dtype_enum = ReductionType.from_str(dtype_str)
    sem = MemOrderKind.from_str(sem)
    scope = MemScopeKind.from_str(scope)

    # Normalize pointer type to MLIR ir.Value
    ptr = _normalize_ptr(ptr, op="red", loc=loc, ip=ip)

    # Determine if val is a vector type or scalar type
    is_vector = isinstance(val, ir.Value) and isinstance(val.type, ir.VectorType)

    if is_vector:
        val_ir = val
    else:
        if not isinstance(val, Numeric):
            # Use dtype_numeric to convert the value to the specified type
            val = dtype_numeric(val)
        val_ir = val.ir_value(loc=loc, ip=ip)

    nvvm.red(
        op=op_enum,
        type_=dtype_enum,
        a=ptr,
        b=val_ir,
        mem_order=sem,
        mem_scope=scope,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def cvt_f4e2m1_f16(
    src: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    # 0 padding for upper 4 bits
    zero = arith.constant(src.type, 0, loc=loc, ip=ip)
    vec2 = vector.from_elements(
        ir.VectorType.get([2], src.type, loc=loc), [src, zero], loc=loc, ip=ip
    )
    rst_vec2 = cvt_f4e2m1x2_to_f16x2(vec2, loc=loc, ip=ip)
    # only the 1st element is valid
    rst = vector.extract(
        rst_vec2, dynamic_position=[], static_position=[0], loc=loc, ip=ip
    )
    return rst


# Convert 2 float4e2m1 values to 2 float16 values
@dsl_user_op
def cvt_f4e2m1x2_to_f16x2(
    src_vec2: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    # pack 2 float4e2m1 into 1 int8 value and fill upper bits with 0
    src_i8 = llvm.bitcast(Int8.mlir_type, src_vec2, loc=loc, ip=ip)
    src_i16 = arith.extui(Int16.mlir_type, src_i8, loc=loc, ip=ip)
    rst_i32 = llvm.inline_asm(
        Int32.mlir_type,
        [src_i16],
        """{\n\t
            .reg .b8 b;\n\t
            mov.b16 {b,_}, $1;\n\t
            cvt.rn.f16x2.e2m1x2 $0, b;\n\t
        }""",
        "=r,h",
    )
    vec_f16x2_type = ir.VectorType.get([2], Float16.mlir_type, loc=loc)
    vec_f16x2 = llvm.bitcast(vec_f16x2_type, rst_i32, loc=loc, ip=ip)
    return vec_f16x2


# Convert 4 float4e2m1 values to 4 float16 values
@dsl_user_op
def cvt_f4e2m1x4_to_f16x4(
    src_vec4: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    # pack 4 float4e2m1 into 1 int16 value
    src_i16 = llvm.bitcast(Int16.mlir_type, src_vec4, loc=loc, ip=ip)
    rst_i32x2 = llvm.inline_asm(
        llvm.StructType.get_literal([T.i32(), T.i32()]),
        [src_i16],
        """{\n\t
            .reg .b8 b0, b1;\n\t
            mov.b16 {b0, b1}, $2;\n\t
            cvt.rn.f16x2.e2m1x2 $0, b0;\n\t
            cvt.rn.f16x2.e2m1x2 $1, b1;\n\t
        }""",
        "=r,=r,h",
    )
    res0 = llvm.extractvalue(T.i32(), rst_i32x2, [0])
    res1 = llvm.extractvalue(T.i32(), rst_i32x2, [1])
    vec_f32x2_type = ir.VectorType.get([2], Int32.mlir_type, loc=loc)
    vec_f32x2 = vector.from_elements(vec_f32x2_type, [res0, res1], loc=loc, ip=ip)
    vec_f16x4_type = ir.VectorType.get([4], Float16.mlir_type, loc=loc)
    vec_f16x4 = llvm.bitcast(vec_f16x4_type, vec_f32x2, loc=loc, ip=ip)
    return vec_f16x4


# Convert 8 float4e2m1 values to 8 float16 values
@dsl_user_op
def cvt_f4e2m1x8_to_f16x8(
    src_vec8: Vector,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    # pack 8 float4e2m1 into 1 int32 value and fill upper bits with 0
    src_i32 = llvm.bitcast(Int32.mlir_type, src_vec8, loc=loc, ip=ip)
    rst_i32x4 = llvm.inline_asm(
        llvm.StructType.get_literal([T.i32(), T.i32(), T.i32(), T.i32()]),
        [src_i32],
        """{\n\t
            .reg .b8 b0, b1, b2, b3;\n\t
            mov.b32 {b0, b1, b2, b3}, $4;\n\t
            cvt.rn.f16x2.e2m1x2 $0, b0;\n\t
            cvt.rn.f16x2.e2m1x2 $1, b1;\n\t
            cvt.rn.f16x2.e2m1x2 $2, b2;\n\t
            cvt.rn.f16x2.e2m1x2 $3, b3;\n\t
        }""",
        "=r,=r,=r,=r,r",
    )
    res0 = llvm.extractvalue(T.i32(), rst_i32x4, [0])
    res1 = llvm.extractvalue(T.i32(), rst_i32x4, [1])
    res2 = llvm.extractvalue(T.i32(), rst_i32x4, [2])
    res3 = llvm.extractvalue(T.i32(), rst_i32x4, [3])
    vec_f32x4_type = ir.VectorType.get([4], Int32.mlir_type, loc=loc)
    vec_f32x4 = vector.from_elements(
        vec_f32x4_type, [res0, res1, res2, res3], loc=loc, ip=ip
    )
    vec_f16x8_type = ir.VectorType.get([8], Float16.mlir_type, loc=loc)
    vec_f16x8 = llvm.bitcast(vec_f16x8_type, vec_f32x4, loc=loc, ip=ip)
    return vec_f16x8


@dsl_user_op
def cvt_f32x4_to_fp4x4(
    src_vec_f32: Vector,
    rbits: Union[int, Int32, Uint32],
    dst_ty: Type[Numeric],
    *,
    relu: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int16:
    """Convert ``vector<4xf32>`` to packed FP4x4 with stochastic rounding.

    This CuTe API wraps ``nvvm.convert.f32x4.to.f4x4`` and always uses
    stochastic rounding with finite saturation.

    :param src_vec_f32: Input ``vector<4xf32>``.
    :param rbits: Random bits used for stochastic rounding.
    :param dst_ty: Target FP4 element Numeric type class.
    :param relu: Whether to clamp negative values to zero.
    :return: Four packed FP4 values represented as ``Int16``.
    """
    arch = cutlass_dsl.BaseDSL._get_dsl().get_arch_enum()
    if arch not in cvt_f32x4_to_fp4x4.supported_archs:  # type: ignore[attr-defined]
        raise DSLRuntimeError(f"cvt_f32x4_to_fp4x4 is not supported on {arch}")
    dst_ir_type = getattr(dst_ty, "mlir_type", dst_ty)
    if not isinstance(dst_ir_type, ir.TypeAttr):
        dst_ir_type = ir.TypeAttr.get(dst_ir_type)
    return Int16(
        nvvm.convert_f32x4_to_f4x4(
            src_vec_f32,
            Int32(rbits),
            dst_ir_type,
            relu=relu,
            loc=loc,
            ip=ip,
        )
    )


@dsl_user_op
def cvt_f32x4_to_fp6x4(
    src_vec_f32: Vector,
    rbits: Union[int, Int32, Uint32],
    dst_ty: Type[Numeric],
    *,
    relu: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    """Convert ``vector<4xf32>`` to packed FP6x4 with stochastic rounding.

    This CuTe API wraps ``nvvm.convert.f32x4.to.f6x4`` and always uses
    stochastic rounding with finite saturation.

    :param src_vec_f32: Input ``vector<4xf32>``.
    :param rbits: Random bits used for stochastic rounding.
    :param dst_ty: Target FP6 element Numeric type class.
    :param relu: Whether to clamp negative values to zero.
    :return: Four packed FP6 values represented as ``vector<4xi8>``.
    """
    arch = cutlass_dsl.BaseDSL._get_dsl().get_arch_enum()
    if arch not in cvt_f32x4_to_fp6x4.supported_archs:  # type: ignore[attr-defined]
        raise DSLRuntimeError(f"cvt_f32x4_to_fp6x4 is not supported on {arch}")
    vec_i8x4_type = ir.VectorType.get([4], Int8.mlir_type, loc=loc)
    dst_ir_type = getattr(dst_ty, "mlir_type", dst_ty)
    if not isinstance(dst_ir_type, ir.TypeAttr):
        dst_ir_type = ir.TypeAttr.get(dst_ir_type)
    return nvvm.convert_f32x4_to_f6x4(
        vec_i8x4_type,
        src_vec_f32,
        Int32(rbits),
        dst_ir_type,
        relu=relu,
        loc=loc,
        ip=ip,
    )


@dsl_user_op
def cvt_f32x4_to_fp8x4(
    src_vec_f32: Vector,
    rbits: Union[int, Int32, Uint32],
    dst_ty: Type[Numeric],
    *,
    relu: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    """Convert ``vector<4xf32>`` to packed FP8x4 with stochastic rounding.

    This CuTe API wraps ``nvvm.convert.f32x4.to.f8x4`` and always uses
    stochastic rounding with finite saturation.

    :param src_vec_f32: Input ``vector<4xf32>``.
    :param rbits: Random bits used for stochastic rounding.
    :param dst_ty: Target FP8 element Numeric type class.
    :param relu: Whether to clamp negative values to zero.
    :return: Four packed FP8 values represented as ``vector<4xi8>``.
    """
    arch = cutlass_dsl.BaseDSL._get_dsl().get_arch_enum()
    if arch not in cvt_f32x4_to_fp8x4.supported_archs:  # type: ignore[attr-defined]
        raise DSLRuntimeError(f"cvt_f32x4_to_fp8x4 is not supported on {arch}")
    vec_i8x4_type = ir.VectorType.get([4], Int8.mlir_type, loc=loc)
    dst_ir_type = getattr(dst_ty, "mlir_type", dst_ty)
    if not isinstance(dst_ir_type, ir.TypeAttr):
        dst_ir_type = ir.TypeAttr.get(dst_ir_type)
    return nvvm.convert_f32x4_to_f8x4(
        vec_i8x4_type,
        src_vec_f32,
        Int32(rbits),
        dst_ir_type,
        relu=relu,
        loc=loc,
        ip=ip,
    )


cvt_f32x4_to_fp4x4.supported_archs = (  # type: ignore[attr-defined]
    base_dsl.Arch.sm_100a,
    base_dsl.Arch.sm_103a,
)
cvt_f32x4_to_fp6x4.supported_archs = (  # type: ignore[attr-defined]
    base_dsl.Arch.sm_100a,
    base_dsl.Arch.sm_103a,
)
cvt_f32x4_to_fp8x4.supported_archs = (  # type: ignore[attr-defined]
    base_dsl.Arch.sm_100a,
    base_dsl.Arch.sm_103a,
)



@dsl_user_op
def cvt_f32x4_to_fnv8e5m3x4(
    src_vec_f32: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    #  +-----------------------------------------------+
    #  |   [ 0 ]   |   [ 1 ]   |   [ 2 ]   |   [ 3 ]   |
    #  |   src0    |   src1    |   src2    |   src3    |
    #  +-----------+-----------+-----------+-----------+
    #  |       res0_i8x2       |       res1_i8x2       |
    #  +-----------+-----------+-----------+-----------+
    #  |        res0_i16       |       res1_i16        |
    #  +-----------+-----------+-----------+-----------+
    #  |                    res_i32                    |
    #  +-----------+-----------+-----------+-----------+

    src0 = vector.extract(
        src_vec_f32, dynamic_position=[], static_position=[0], loc=loc, ip=ip
    )
    src1 = vector.extract(
        src_vec_f32, dynamic_position=[], static_position=[1], loc=loc, ip=ip
    )
    src2 = vector.extract(
        src_vec_f32, dynamic_position=[], static_position=[2], loc=loc, ip=ip
    )
    src3 = vector.extract(
        src_vec_f32, dynamic_position=[], static_position=[3], loc=loc, ip=ip
    )

    # fnv8e5m3fnu is only used for scale factors, and so, similar to f8e8m0fnu
    # scale factors, we choose rounding to positive infinity (RP)
    res0_i8x2 = nvvm.convert_f32x2_to_f8x2(
        ir.VectorType.get([2], Int8.mlir_type),  # result type: vector<2xi8>
        Float32(src1).ir_value(loc=loc, ip=ip),  # a
        Float32(src0).ir_value(loc=loc, ip=ip),  # b
        ir.TypeAttr.get(FloatNV8E5M3FNU.mlir_type),  # dst_ty
        rnd=nvvm.FPRoundingMode.RP,
        loc=loc,
        ip=ip,
    )

    res0_i16 = llvm.bitcast(Int16.mlir_type, res0_i8x2, loc=loc, ip=ip)

    res1_i8x2 = nvvm.convert_f32x2_to_f8x2(
        ir.VectorType.get([2], Int8.mlir_type),  # result type: vector<2xi8>
        Float32(src3).ir_value(loc=loc, ip=ip),  # a
        Float32(src2).ir_value(loc=loc, ip=ip),  # b
        ir.TypeAttr.get(FloatNV8E5M3FNU.mlir_type),  # dst_ty
        rnd=nvvm.FPRoundingMode.RP,
        loc=loc,
        ip=ip,
    )

    res1_i16 = llvm.bitcast(Int16.mlir_type, res1_i8x2, loc=loc, ip=ip)

    # Create a new i32 value representation for the converted results:
    # the lower 16 bits are created as extending res0_i16 to i32
    # the higher 16 bits are created by shifting res1_i16 to left by 16 bits
    res_i32 = llvm.or_(
        llvm.zext(T.i32(), res0_i16, loc=loc, ip=ip),
        llvm.shl(
            llvm.zext(T.i32(), res1_i16, loc=loc, ip=ip),
            Int32(16).ir_value(loc=loc, ip=ip),
            llvm.IntegerOverflowFlags.none,
            loc=loc,
            ip=ip,
        ),
        loc=loc,
        ip=ip,
    )

    res_i8x4_type = ir.VectorType.get([4], Int8.mlir_type, loc=loc)
    res_i8x4 = llvm.bitcast(res_i8x4_type, res_i32, loc=loc, ip=ip)
    res_fnv8e5m3fnux4_type = ir.VectorType.get([4], FloatNV8E5M3FNU.mlir_type, loc=loc)
    res_fnv8e5m3fnux4 = builtin.unrealized_conversion_cast(
        [res_fnv8e5m3fnux4_type], [res_i8x4], loc=loc, ip=ip
    )
    return res_fnv8e5m3fnux4


@dsl_user_op
def cvt_f32x2_f16x2_pzo(
    src_vec2: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    """f32x2 -> f16x2 .pzo convert (-0.0 -> +0.0). sm_107+."""
    src0 = vector.extract(
        src_vec2, dynamic_position=[], static_position=[0], loc=loc, ip=ip
    )
    src1 = vector.extract(
        src_vec2, dynamic_position=[], static_position=[1], loc=loc, ip=ip
    )
    rst = llvm.inline_asm(
        T.i32(),
        [
            Float32(src1).ir_value(loc=loc, ip=ip),
            Float32(src0).ir_value(loc=loc, ip=ip),
        ],
        "cvt.rn.pzo.f16x2.f32 $0, $1, $2;",
        "=r,f,f",
        has_side_effects=True,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    return llvm.bitcast(
        ir.VectorType.get([2], Float16.mlir_type, loc=loc), rst, loc=loc, ip=ip
    )


@dsl_user_op
def cvt_f32x2_bf16x2_pzo(
    src_vec2: ir.Value,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    """f32x2 -> bf16x2 .pzo convert (-0.0 -> +0.0). sm_107+."""
    src0 = vector.extract(
        src_vec2, dynamic_position=[], static_position=[0], loc=loc, ip=ip
    )
    src1 = vector.extract(
        src_vec2, dynamic_position=[], static_position=[1], loc=loc, ip=ip
    )
    rst = llvm.inline_asm(
        T.i32(),
        [
            Float32(src1).ir_value(loc=loc, ip=ip),
            Float32(src0).ir_value(loc=loc, ip=ip),
        ],
        "cvt.rn.pzo.bf16x2.f32 $0, $1, $2;",
        "=r,f,f",
        has_side_effects=True,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
    )
    return llvm.bitcast(
        ir.VectorType.get([2], BFloat16.mlir_type, loc=loc), rst, loc=loc, ip=ip
    )


@dsl_user_op
def cvt_f32x2_f8x2_pzo(
    src_vec2: ir.Value,
    dst_dtype: Type[Numeric],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    """f32x2 -> f8x2 (e4m3/e5m2) .pzo convert (-0.0->+0.0). sm107+."""
    src0 = vector.extract(
        src_vec2, dynamic_position=[], static_position=[0], loc=loc, ip=ip
    )
    src1 = vector.extract(
        src_vec2, dynamic_position=[], static_position=[1], loc=loc, ip=ip
    )
    res_i16 = nvvm.convert_f32x2_to_f8x2(
        T.i16(),
        Float32(src1),
        Float32(src0),
        ir.TypeAttr.get(dst_dtype.mlir_type),
        is_pzo=True,
        rnd=nvvm.FPRoundingMode.RN,
        sat=nvvm.SaturationMode.SATFINITE,
        loc=loc,
        ip=ip,
    )
    return llvm.bitcast(
        ir.VectorType.get([2], dst_dtype.mlir_type, loc=loc), res_i16, loc=loc, ip=ip
    )


# Type alias for inline_ptx argument types
ScalarArg = Union[int, float, bool, Numeric]

_PTX_OPERAND_REF = re.compile(r"\{\$(w|r)(\d+)\}")


def _bit_width(ty: ir.Type) -> Optional[int]:
    if isinstance(ty, ir.VectorType):
        count = 1
        for dim in ty.shape:
            count *= dim
        width = _bit_width(ty.element_type)
        return None if width is None else width * count
    if isinstance(ty, (ir.FloatType, ir.IntegerType)):
        return ty.width
    return None


def _ptx_register_constraint(ty: ir.Type) -> str:
    if isinstance(ty, llvm.PointerType):
        # Shared memory is addressed with 32-bit pointers, as in nvvm.inline_ptx.
        return "r" if ty.address_space == 3 else "l"
    if isinstance(ty, ir.F32Type):
        return "f"
    if isinstance(ty, ir.F64Type):
        return "d"
    width = _bit_width(ty)
    constraint = None if width is None else {1: "b", 16: "h", 32: "r", 64: "l"}.get(width)
    if constraint is None:
        raise TypeError(f"inline_ptx has no PTX register type for {ty}")
    return constraint


def _inline_ptx_pure(
    ptx_code: str,
    write_only_types: list[Type[Numeric]],
    read_only_args: list[Union[ir.Value, Numeric]],
    *,
    loc: Optional[ir.Location],
    ip: Optional[ir.InsertionPoint],
) -> Union[Numeric, tuple[Numeric, ...]]:
    # nvvm.inline_ptx always lowers to a volatile llvm.inline_asm, so a pure
    # instruction is built on llvm.inline_asm directly.
    num_outputs = len(write_only_types)

    def operand(match: re.Match) -> str:
        index = int(match.group(2))
        return f"${index if match.group(1) == 'w' else num_outputs + index}"

    asm_string = _PTX_OPERAND_REF.sub(operand, ptx_code)
    inputs = [
        arg if isinstance(arg, ir.Value) else arg.ir_value(loc=loc, ip=ip)
        for arg in read_only_args
    ]
    result_types = [dtype.mlir_type for dtype in write_only_types]
    constraints = ",".join(
        [f"={_ptx_register_constraint(ty)}" for ty in result_types]
        + [_ptx_register_constraint(value.type) for value in inputs]
    )
    if num_outputs == 1:
        result_type = result_types[0]
    else:
        result_type = llvm.StructType.get_literal(result_types)
    result = llvm.inline_asm(
        result_type,
        inputs,
        asm_string,
        constraints,
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )
    if num_outputs == 1:
        return write_only_types[0](result)
    return tuple(
        dtype(llvm.extractvalue(ty, result, [i], loc=loc, ip=ip))
        for i, (dtype, ty) in enumerate(zip(write_only_types, result_types))
    )


@dsl_user_op
def inline_ptx(
    ptx_code: str,
    *,
    write_only_types: Optional[list[Type[Numeric]]] = None,
    read_only_args: Optional[list[ScalarArg]] = None,
    read_write_args: Optional[list[ScalarArg]] = None,
    predicate: Optional[Boolean] = None,
    has_side_effects: bool = True,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Numeric, tuple[Numeric, ...], None]:
    """
    Inline PTX assembly code into the current kernel.

    This function handles register size selection and sets the correct
    read/write access for each operand automatically.

    :param ptx_code: PTX assembly code string. Use named operand references (see below).
    :type ptx_code: str
    :param write_only_types: List of Numeric types for output-only values (corresponds to {$w0}, {$w1}, ... in PTX).
    :type write_only_types: list[Type[Numeric]], optional
    :param read_only_args: List of input values, each int, float, bool, or Numeric.
                          Python primitives are automatically converted to Numeric types.
                          These correspond to {$r0}, {$r1}, ... in PTX.
    :type read_only_args: list[ScalarArg], optional
    :param read_write_args: List of values that are both read and written (correspond to {$rw0}, {$rw1}, ... in PTX).
    :type read_write_args: list[ScalarArg], optional
    :param predicate: Optional Boolean value for conditional execution (corresponds to @$p prefix).
    :param has_side_effects: Whether the compiler must treat the PTX as volatile. When True
                             (the default), every call is kept, in order, even if two calls
                             compute the same value or a result is unused. Pass False for an
                             instruction that only computes its outputs from its inputs, such
                             as arithmetic, conversions or ``prmt``, so the compiler can CSE,
                             hoist or delete it. A call with False needs at least one output
                             and takes no ``predicate`` or ``read_write_args``.
    :type has_side_effects: bool, optional
    :type predicate: Boolean, optional
    :param loc: MLIR location (advanced use, typically None).
    :type loc: Any, optional
    :param ip: MLIR insertion point (advanced use, typically None).
    :type ip: Any, optional

    :return: None if no outputs; single Numeric if one output; or tuple of Numerics if multiple outputs are declared.
    :rtype: None or Numeric or tuple[Numeric, ...]

    **Operand Naming Convention:**

    Use curly braces with prefixes inside the PTX to denote operand roles:

        - {$r0}, {$r1}, ...    : Read-only operands (index 0, 1, ...)
        - {$w0}, {$w1}, ...    : Write-only operands (index 0, 1, ...)
        - {$rw0}, {$rw1}, ...  : Read-write operands (index 0, 1, ...)

    **Examples**:

    Read-only inputs (mbarrier init):

    .. code-block:: python

        barrier_ptr = ...  # pointer to mbarrier
        count = Int32(1)
        inline_ptx(
            "mbarrier.init.b64 [{$r0}], {$r1};",
            read_only_args=[barrier_ptr, count],
        )

    Write-only output (exponential approximation):

    .. code-block:: python

        input_val = Float32(2.0)
        result = inline_ptx(
            "ex2.approx.ftz.f32 {$w0}, {$r0};",
            write_only_types=[Float32],
            read_only_args=[input_val],
            has_side_effects=False,
        )

    Max of two Int32 values:

    .. code-block:: python

        a = Int32(10)
        b = Int32(20)
        max_val = inline_ptx(
            "max.s32 {$w0}, {$r0}, {$r1};",
            write_only_types=[Int32],
            read_only_args=[a, b],
            has_side_effects=False,
        )

    Read-write operands:

    .. code-block:: python

        tidx = thread_idx()[0]
        offset = tidx * Int32(4)
        w0, w1 = inline_ptx(
            ptx,
            write_only_types=[Float32, Float32],
            read_only_args=[tidx, offset],
            read_write_args=[arr[0], arr[1]],
        )

    .. note::
        Refer to the `PTX ISA documentation <https://docs.nvidia.com/cuda/parallel-thread-execution/>`_
        for instruction syntax.
    """
    # Initialize empty lists if None
    if write_only_types is None:
        write_only_types = []
    if read_only_args is None:
        read_only_args = []
    if read_write_args is None:
        read_write_args = []
    if not has_side_effects:
        if predicate is not None or read_write_args:
            raise ValueError(
                "inline_ptx with has_side_effects=False takes no predicate "
                "or read_write_args"
            )
        if not write_only_types:
            raise ValueError(
                "inline_ptx with has_side_effects=False needs write_only_types, "
                "since a call with no outputs and no side effects is dead code"
            )

    # Convert inputs to Numeric types or pass through address/raw IR values.
    def convert_arg(arg: object) -> Union[ir.Value, Numeric]:
        """Convert scalar args to Numeric and address args to LLVM IR values."""
        if isinstance(arg, Array):
            arg = arg.data_ptr(loc=loc, ip=ip)
        if isinstance(arg, ir.Value):
            return arg
        to_llvm_ptr = getattr(arg, "to_llvm_ptr", None)
        if callable(to_llvm_ptr):
            return to_llvm_ptr(loc=loc, ip=ip)
        llvm_ptr = getattr(arg, "llvm_ptr", None)
        if isinstance(llvm_ptr, ir.Value):
            return llvm_ptr
        return as_numeric(arg)

    def convert_read_only_arg(arg: object) -> Union[ir.Value, Numeric]:
        """Keep Float32 inputs in registers when lowering inline PTX.

        The 4.8 NVVM lowering can assign the integer-immediate constraint
        ``n`` when a Float32 operand folds to a constant.  An explicit register
        move prevents that invalid constraint while preserving the operand's
        value and bit pattern.
        """
        converted = convert_arg(arg)
        if isinstance(converted, Float32):
            value = converted.ir_value(loc=loc, ip=ip)
        elif isinstance(converted, ir.Value) and converted.type == Float32.mlir_type:
            value = converted
        else:
            return converted
        return llvm.inline_asm(
            Float32.mlir_type,
            [value],
            "mov.f32 $0, $1;",
            "=f,f",
            loc=loc,
            ip=ip,
        )

    if not has_side_effects:
        return _inline_ptx_pure(
            ptx_code,
            write_only_types,
            [convert_arg(arg) for arg in read_only_args],
            loc=loc,
            ip=ip,
        )

    read_only_ir = [convert_read_only_arg(arg) for arg in read_only_args]
    read_write_ir = [convert_arg(arg) for arg in read_write_args]

    # Build write_only result types
    write_only_mlir_types = [dtype.mlir_type for dtype in write_only_types]

    # Get predicate IR value if provided
    # The nvvm proxy will convert Numeric objects to ir.Value automatically
    predicate_ir = None
    if predicate is not None:
        predicate_ir = as_numeric(predicate)
        if not isinstance(predicate_ir, Boolean):
            raise ValueError("Predicate must be a Boolean")

    # Call nvvm.inline_ptx
    results = nvvm.inline_ptx(
        write_only_mlir_types,
        read_only_ir,
        read_write_ir,
        ptx_code,
        predicate=predicate_ir,
        loc=loc,
        ip=ip,
    )

    # Handle return value based on number of outputs
    if len(write_only_types) == 0:
        return None
    elif len(write_only_types) == 1:
        return write_only_types[0](results)
    else:
        # Multiple results - wrap each in its DSL type
        return tuple(dtype(result) for dtype, result in zip(write_only_types, results))

@dsl_user_op
def smid(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the SM (Streaming Multiprocessor) ID of the current thread.

    The SM ID is a unique identifier for the streaming multiprocessor executing
    the current thread. Valid range is 0 to nsmid() - 1.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-smid

    :return: SM ID of the current thread
    :rtype: Int32
    """
    return Int32(nvvm.read_ptx_sreg_smid(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def nsmid(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns the number of SMs (Streaming Multiprocessors) on the device.

    This returns the total count of SMs available on the GPU, which defines
    the valid range for smid() as [0, nsmid() - 1].

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-nsmid

    :return: Total number of SMs on the device
    :rtype: Int32
    """
    return Int32(nvvm.read_ptx_sreg_nsmid(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def clock(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int32:
    """
    Returns a 32-bit clock counter value.

    Reads the per-SM clock counter, which can be used for timing and profiling.
    The counter wraps around on overflow. For extended range, use clock64().

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-clock

    :return: 32-bit clock counter value
    :rtype: Int32
    """
    return Int32(nvvm.read_ptx_sreg_clock(T.i32(), loc=loc, ip=ip))


@dsl_user_op
def clock64(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Int64:
    """
    Returns a 64-bit clock counter value.

    Reads the per-SM 64-bit clock counter, providing extended range compared
    to the 32-bit clock(). Useful for timing longer operations without overflow.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-clock64

    :return: 64-bit clock counter value
    :rtype: Int64
    """
    return Int64(nvvm.read_ptx_sreg_clock64(T.i64(), loc=loc, ip=ip))


@dsl_user_op
def match_sync(
    mask: Union[int, Int32, Uint32, Int64, Uint64],
    value: Union[int, Int32, Uint32, Int64, Uint64],
    kind: Literal["any", "all"] = "any",
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32:
    """
    Finds threads in a warp with matching values using warp-synchronous matching.

    Performs a broadcast and compare of the operand value across threads specified
    by the mask. Returns a mask indicating which threads have matching values.

    - "any" mode: Returns mask of threads that have the same value as any other thread
    - "all" mode: Returns mask of threads where all active threads have the same value

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#parallel-synchronization-and-communication-instructions-match-sync

    :param mask: Mask of participating threads (typically 0xFFFFFFFF for full warp)
    :type mask: Union[int, Int32, Uint32]
    :param value: Value to match across threads
    :type value: Union[int, Int32, Uint32]
    :param kind: Match mode - "any" or "all"
    :type kind: Literal["any", "all"]
    :return: Mask of threads with matching values
    :rtype: Uint32
    """
    # Convert kind string to MatchSyncKind enum
    if kind == "any":
        kind_enum = nvvm.MatchSyncKind.any
    elif kind == "all":
        kind_enum = nvvm.MatchSyncKind.all
    else:
        raise ValueError(f"Invalid kind '{kind}', must be 'any' or 'all'")

    mask_ir = Int32(mask).ir_value(loc=loc, ip=ip)
    if isinstance(value, (Int64, Uint64)):
        value_ir = value.ir_value(loc=loc, ip=ip)
    else:
        value_ir = Int32(value).ir_value(loc=loc, ip=ip)

    if kind_enum == nvvm.MatchSyncKind.all:
        result = nvvm.match_sync(
            mask_ir,
            value_ir,
            kind_enum,
            loc=loc,
            ip=ip,
        )
        return Uint32(llvm.extractvalue(T.i32(), result, [0], loc=loc, ip=ip))
    else:
        result = nvvm.match_sync(
            mask_ir,
            value_ir,
            kind_enum,
            loc=loc,
            ip=ip,
        )
        return Uint32(result)


@dsl_user_op
def clz(
    value: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32:
    """
    Counts the number of leading zero bits (count leading zeros).

    https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-clz

    Returns the number of consecutive zero bits starting from the most significant bit.
    For a 32-bit value, returns a value in range [0, 32]. For 64-bit, range is [0, 64].

    :param value: Input value (32-bit or 64-bit integer)
    :type value: Union[Int32, Uint32, Int64, Uint64]
    :return: Count of leading zero bits (same bit width as input)
    :rtype: Union[Int32, Int64]
    """

    # Determine instruction and result type based on input type
    if isinstance(value, (Int32, Uint32)):
        asm_str = "clz.b32 $0, $1;"
        constraints = "=r,r"
    elif isinstance(value, (Int64, Uint64)):  # Int64 or Uint64
        asm_str = "clz.b64 $0, $1;"
        constraints = "=r,l"
    else:
        raise TypeError(f"Invalid value type for clz: {type(value)}")

    value_ir = value.ir_value(loc=loc, ip=ip)

    result = llvm.inline_asm(
        T.i32(),
        [value_ir],
        asm_str,
        constraints,
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return Uint32(result)


@dsl_user_op
def bfind(
    value: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32:
    """
    Finds the bit position of the most significant non-sign bit.

    For unsigned, finds the most significant 1 bit. For signed, finds the most
    significant bit that differs from the sign bit. Returns 0xFFFFFFFF if not found.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-bfind

    :param value: Input value (32-bit or 64-bit integer)
    :type value: Union[Int32, Uint32, Int64, Uint64]
    :return: Bit position (0-31 or 0-63) or 0xFFFFFFFF if not found
    :rtype: Union[Int32, Int64]
    """

    if not isinstance(value, (Int32, Uint32, Int64, Uint64)):
        raise TypeError(f"Invalid value type for bfind: {type(value)}")

    value_ir = value.ir_value(loc=loc, ip=ip)

    if isinstance(value, Int32):
        asm_str = "bfind.s32 $0, $1;"
        constraints = "=r,r"
        result_type = T.i32()
        return_type = Uint32
    elif isinstance(value, Int64):
        asm_str = "bfind.s64 $0, $1;"
        constraints = "=r,l"
        result_type = T.i32()
        return_type = Uint32
    elif isinstance(value, Uint32):
        asm_str = "bfind.u32 $0, $1;"
        constraints = "=r,r"
        result_type = T.i32()
        return_type = Int32  # type: ignore[assignment]
    elif isinstance(value, Uint64):  # Uint64
        asm_str = "bfind.u64 $0, $1;"
        constraints = "=r,l"
        result_type = T.i32()
        return_type = Uint32

    result = llvm.inline_asm(
        result_type,
        [value_ir],
        asm_str,
        constraints,
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return return_type(result)


@overload
def brev(
    value: Int32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32: ...


@overload
def brev(
    value: Uint32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32: ...


@overload
def brev(
    value: Int64,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int64: ...


@overload
def brev(
    value: Uint64,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint64: ...


@dsl_user_op
def brev(
    value: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Reverses the bits in the value.

    Returns the input value with bits reversed. Bit 0 becomes bit 31 (or 63),
    bit 1 becomes bit 30 (or 62), etc.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-brev

    :param value: Input value (32-bit or 64-bit integer)
    :type value: Union[Int32, Uint32, Int64, Uint64]
    :return: Bit-reversed value (same type as input)
    :rtype: Union[Int32, Uint32, Int64, Uint64]

    """
    if not isinstance(value, (Int32, Uint32, Int64, Uint64)):
        raise TypeError(f"Invalid value type for brev: {type(value)}")

    value_ir = value.ir_value(loc=loc, ip=ip)
    value_type = type(value)

    # Determine instruction based on input type
    if isinstance(value, (Int32, Uint32)):
        asm_str = "brev.b32 $0, $1;"
        constraints = "=r,r"
        result_type = T.i32()
    else:  # Int64 or Uint64
        asm_str = "brev.b64 $0, $1;"
        constraints = "=l,l"
        result_type = T.i64()

    result = llvm.inline_asm(
        result_type,
        [value_ir],
        asm_str,
        constraints,
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@overload
def bfe(
    value: Int32,
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32: ...


@overload
def bfe(
    value: Uint32,
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32: ...


@overload
def bfe(
    value: Int64,
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int64: ...


@overload
def bfe(
    value: Uint64,
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint64: ...


@dsl_user_op
def bfe(
    value: Union[Int32, Uint32, Int64, Uint64],
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """

    Extract bit field from value and place the zero or sign-extended result.
    Source start gives the bit field starting bit position, and source length gives the
    bit field length in bits.

    The result and value must have the same type.

    Start and length are 32 bits, but are restricted to the 8-bit value range 0..255.

    The sign bit of the extracted field is defined as:

    Uint32 or Uint64 value: zero

    Int32 or Int64 value:
    Most significant bit (msb) of input value if the extracted field extends beyond the
    msb of the input value, otherwise if the bit field length is zero, the result is zero.

    The result is padded with the sign bit of the extracted field.
    If the start position is beyond the msb of the input, the result is filled with the
    replicated sign bit of the extracted field.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-bfe

    :param value: Source value to extract from
    :type value: Union[Int32, Uint32]
    :param start: Starting bit position (0-31)
    :type start: Union[int, Int32, Uint32]
    :param length: Number of bits to extract (0-32)
    :type length: Union[int, Int32, Uint32]
    :return: Extracted bit field (right-justified)
    :rtype: Union[Int32, Uint32]
    """

    if not isinstance(value, (Int32, Uint32, Int64, Uint64)):
        raise TypeError(f"Invalid value type for bfe: {type(value)}")

    value_ir = value.ir_value(loc=loc, ip=ip)
    start_ir = Int32(start).ir_value(loc=loc, ip=ip)
    length_ir = Int32(length).ir_value(loc=loc, ip=ip)

    return_type: Type[Integer]
    if isinstance(value, (Int32, Uint32)):
        result_type = T.i32()
        constraints = "=r,r,r,r"
        if isinstance(value, Int32):
            asm_str = "bfe.s32 $0, $1, $2, $3;"
            return_type = Int32
        else:
            asm_str = "bfe.u32 $0, $1, $2, $3;"
            return_type = Uint32
    else:  # Int64 or Uint64
        result_type = T.i64()
        constraints = "=l,l,r,r"
        if isinstance(value, Int64):
            asm_str = "bfe.s64 $0, $1, $2, $3;"
            return_type = Int64
        else:
            asm_str = "bfe.u64 $0, $1, $2, $3;"
            return_type = Uint64

    result = llvm.inline_asm(
        result_type,
        [value_ir, start_ir, length_ir],
        asm_str,
        constraints,
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return return_type(result)


@overload
def bfi(
    replacement: Int32,
    value: Int32,
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32: ...


@overload
def bfi(
    replacement: Uint32,
    value: Uint32,
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32: ...


@overload
def bfi(
    replacement: Int64,
    value: Int64,
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int64: ...


@overload
def bfi(
    replacement: Uint64,
    value: Uint64,
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint64: ...


@dsl_user_op
def bfi(
    replacement: Union[Int32, Uint32, Int64, Uint64],
    value: Union[Int32, Uint32, Int64, Uint64],
    start: Union[int, Int32, Uint32],
    length: Union[int, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Inserts a bit field into a value (bit field insert).

    Replaces a contiguous sequence of bits in the value with bits from the
    replacement operand. Bits outside the specified field are preserved from
    the original value.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-bfi

    :param value: Original value to insert into
    :type value: Union[Int32, Uint32]
    :param replacement: Value containing bits to insert
    :type replacement: Union[Int32, Uint32]
    :param start: Starting bit position (0-31)
    :type start: Union[int, Int32, Uint32]
    :param length: Number of bits to insert (0-32)
    :type length: Union[int, Int32, Uint32]
    :return: Value with bit field replaced
    :rtype: Union[Int32, Uint32]

    **Architecture**: SM 20+

    **Example**::

        # Insert 0xF into bits [11:8] of 0x12345678
        result = bfi(Uint32(0x12345678), Uint32(0xF), start=8, length=4)
        # Returns 0x12345F78
    """
    if type(value) is not type(replacement):
        raise TypeError(
            "bfi requires value and replacement to have the same integer type"
        )

    if isinstance(value, (Int32, Uint32)):
        result_type = T.i32()
        asm_str = "bfi.b32 $0, $1, $2, $3, $4;"
        constraints = "=r,r,r,r,r"
    elif isinstance(value, (Int64, Uint64)):
        result_type = T.i64()
        asm_str = "bfi.b64 $0, $1, $2, $3, $4;"
        constraints = "=l,l,l,r,r"
    else:
        raise TypeError(f"Invalid value type for bfi: {type(value)}")

    replacement_ir = replacement.ir_value(loc=loc, ip=ip)
    value_ir = value.ir_value(loc=loc, ip=ip)
    start_ir = Int32(start).ir_value(loc=loc, ip=ip)
    length_ir = Int32(length).ir_value(loc=loc, ip=ip)

    result = llvm.inline_asm(
        result_type,
        [replacement_ir, value_ir, start_ir, length_ir],
        asm_str,
        constraints,
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return type(value)(result)


@overload
def mul_hi(
    a: Int32,
    b: Int32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32: ...


@overload
def mul_hi(
    a: Uint32,
    b: Uint32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32: ...


@overload
def mul_hi(
    a: Int64,
    b: Int64,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int64: ...


@overload
def mul_hi(
    a: Uint64,
    b: Uint64,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint64: ...


@dsl_user_op
def mul_hi(
    a: Union[Int32, Uint32, Int64, Uint64],
    b: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Multiplies two values and returns the high-order bits of the result.

    Performs a full-width multiplication and returns the upper half of the result.
    For 32-bit inputs, returns bits [63:32]. For 64-bit inputs, returns bits [127:64].

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-mul-hi

    :param a: First multiplicand
    :type a: Union[Int32, Uint32, Int64, Uint64]
    :param b: Second multiplicand
    :type b: Union[Int32, Uint32, Int64, Uint64]
    :return: High-order bits of the product (same type as inputs)
    :rtype: Union[Int32, Uint32, Int64, Uint64]
    """

    if type(a) is not type(b) or not isinstance(a, (Int32, Uint32, Int64, Uint64)):
        raise TypeError(
            "Invalid value types for mul_hi: a and b must be the same type "
            f"(both Int32, Uint32, Int64, or Uint64), got {type(a)} and {type(b)}"
        )

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    # Determine instruction based on type
    if isinstance(a, Int32):
        asm_str = "mul.hi.s32 $0, $1, $2;"
        constraints = "=r,r,r"
        result_type = T.i32()
    elif isinstance(a, Uint32):
        asm_str = "mul.hi.u32 $0, $1, $2;"
        constraints = "=r,r,r"
        result_type = T.i32()
    elif isinstance(a, Int64):
        asm_str = "mul.hi.s64 $0, $1, $2;"
        constraints = "=l,l,l"
        result_type = T.i64()
    else:  # Uint64
        asm_str = "mul.hi.u64 $0, $1, $2;"
        constraints = "=l,l,l"
        result_type = T.i64()

    result = llvm.inline_asm(
        result_type,
        [a_ir, b_ir],
        asm_str,
        constraints,
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@overload
def mul_wide(
    a: Int16,
    b: Int16,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32: ...


@overload
def mul_wide(
    a: Uint16,
    b: Uint16,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32: ...


@overload
def mul_wide(
    a: Int32,
    b: Int32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int64: ...


@overload
def mul_wide(
    a: Uint32,
    b: Uint32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint64: ...


@dsl_user_op
def mul_wide(
    a: Union[Int16, Uint16, Int32, Uint32],
    b: Union[Int16, Uint16, Int32, Uint32],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Multiplies two narrow values and returns a wide result.

    Performs multiplication with automatic widening of the result type.
    16-bit inputs produce 32-bit result. 32-bit inputs produce 64-bit result.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-mul

    :param a: First multiplicand (16-bit or 32-bit)
    :type a: Union[Int16, Uint16, Int32, Uint32]
    :param b: Second multiplicand (must match signedness of a)
    :type b: Union[Int16, Uint16, Int32, Uint32]
    :return: Wide product (32-bit for 16-bit inputs, 64-bit for 32-bit inputs)
    :rtype: Union[Int32, Uint32, Int64, Uint64]
    """
    if type(a) is not type(b) or not isinstance(a, (Int16, Uint16, Int32, Uint32)):
        raise TypeError(
            "Invalid value types for mul_wide: a and b must be the same type "
            f"(both Int16, Uint16, Int32, or Uint32), got {type(a)} and {type(b)}"
        )

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)

    # Determine instruction and return type based on input type
    return_type: Type[Integer]
    if isinstance(a, Int16):
        asm_str = "mul.wide.s16 $0, $1, $2;"
        constraints = "=r,h,h"
        result_type = T.i32()
        return_type = Int32
    elif isinstance(a, Uint16):
        asm_str = "mul.wide.u16 $0, $1, $2;"
        constraints = "=r,h,h"
        result_type = T.i32()
        return_type = Uint32
    elif isinstance(a, Int32):
        asm_str = "mul.wide.s32 $0, $1, $2;"
        constraints = "=l,r,r"
        result_type = T.i64()
        return_type = Int64
    else:  # Uint32
        asm_str = "mul.wide.u32 $0, $1, $2;"
        constraints = "=l,r,r"
        result_type = T.i64()
        return_type = Uint64

    result = llvm.inline_asm(
        result_type,
        [a_ir, b_ir],
        asm_str,
        constraints,
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return return_type(result)


@overload
def mul24(
    a: Int32,
    b: Int32,
    hi: bool = False,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32: ...


@overload
def mul24(
    a: Uint32,
    b: Uint32,
    hi: bool = False,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32: ...


@dsl_user_op
def mul24(
    a: Union[Int32, Uint32],
    b: Union[Int32, Uint32],
    hi: bool = False,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32]:
    """
    Fast 24-bit integer multiplication.

    Multiplies the low 24 bits of each operand. Bits [31:24] are ignored.
    Result can be either low 32 bits (hi=False) or high 32 bits (hi=True).

    t = a * b;
    d = t<47..16>    # for .hi variant (if hi is True)
    d = t<31..0>     # for .lo variant (if hi is False)

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-mul24

    :param a: First operand (only low 24 bits used)
    :type a: Union[Int32, Uint32]
    :param b: Second operand (only low 24 bits used)
    :type b: Union[Int32, Uint32]
    :param hi: If True, return high 32 bits; if False, return low 32 bits
    :type hi: bool
    :return: Product of low 24 bits
    :rtype: Union[Int32, Uint32]
    """

    if type(a) is not type(b) or not isinstance(a, (Int32, Uint32)):
        raise TypeError(
            "Invalid value types for mul24: a and b must be the same type "
            f"(both Int32, Uint32), got {type(a)} and {type(b)}"
        )

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    # Build instruction string
    lohi = "hi" if hi else "lo"
    if isinstance(a, Int32):
        asm_str = f"mul24.{lohi}.s32 $0, $1, $2;"
    else:  # Uint32
        asm_str = f"mul24.{lohi}.u32 $0, $1, $2;"

    result = llvm.inline_asm(
        T.i32(),
        [a_ir, b_ir],
        asm_str,
        "=r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@overload
def mad24(
    a: Int32,
    b: Int32,
    c: Int32,
    hi: bool = False,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32: ...


@overload
def mad24(
    a: Uint32,
    b: Uint32,
    c: Uint32,
    hi: bool = False,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32: ...


@dsl_user_op
def mad24(
    a: Union[Int32, Uint32],
    b: Union[Int32, Uint32],
    c: Union[Int32, Uint32],
    hi: bool = False,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32]:
    """
    Fast 24-bit integer multiply-add.

    Computes (a * b) + c using only the low 24 bits of a and b.
    Result can be either low 32 bits (hi=False) or high 32 bits (hi=True).

    t = a * b
    d = t<47..16> + c   # for .hi variant (if hi is True)
    d = t<31..0> + c    # for .lo variant (if hi is False)

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-mad24

    :param a: First multiplicand (only low 24 bits used)
    :type a: Union[Int32, Uint32]
    :param b: Second multiplicand (only low 24 bits used)
    :type b: Union[Int32, Uint32]
    :param c: Addend (all 32 bits used)
    :type c: Union[Int32, Uint32]
    :param hi: If True, return high 32 bits; if False, return low 32 bits
    :type hi: bool
    :return: (a * b) + c
    :rtype: Union[Int32, Uint32]
    """
    if not isinstance(a, (Int32, Uint32)):
        raise TypeError("mad24 requires a to be an Int32 or Uint32")

    if type(a) is not type(b) or type(a) is not type(c):
        raise TypeError("mad24 requires a, b, and c to have the same integer type")

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    c_ir = c.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    # Build instruction string
    lohi = "hi" if hi else "lo"
    if isinstance(a, Int32):
        asm_str = f"mad24.{lohi}.s32 $0, $1, $2, $3;"
    else:  # Uint32
        asm_str = f"mad24.{lohi}.u32 $0, $1, $2, $3;"

    result = llvm.inline_asm(
        T.i32(),
        [a_ir, b_ir, c_ir],
        asm_str,
        "=r,r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@dsl_user_op
def add_cc(
    a: Union[Int32, Uint32, Int64, Uint64],
    b: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Addition with carry-out (sets carry flag).

    Performs addition and sets the carry flag for use by subsequent addc() operations.
    This is the first operation in a multi-precision addition chain.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#extended-precision-arithmetic-instructions-add-cc

    :param a: First operand
    :type a: Union[Int32, Uint32]
    :param b: Second operand
    :type b: Union[Int32, Uint32]
    :return: Sum (a + b)
    :rtype: Union[Int32, Uint32]
    """
    if type(a) is not type(b) or not isinstance(a, (Int32, Uint32, Int64, Uint64)):
        raise TypeError(
            "Invalid value types for add_cc: a and b must be the same type "
            f"(both Int32, Uint32, Int64, or Uint64), got {type(a)} and {type(b)}"
        )

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    if isinstance(a, (Int32, Uint32)):
        result_type = T.i32()
        asm_str = "add.cc.u32 $0, $1, $2;"
        constraints = "=r,r,r"
    else:  # Int64 or Uint64
        result_type = T.i64()
        asm_str = "add.cc.u64 $0, $1, $2;"
        constraints = "=l,l,l"

    result = llvm.inline_asm(
        result_type,
        [a_ir, b_ir],
        asm_str,
        constraints,
        has_side_effects=True,  # Modifies carry flag
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@dsl_user_op
def addc(
    a: Union[Int32, Uint32, Int64, Uint64],
    b: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Addition with carry-in (reads carry flag).

    Performs addition including the carry flag set by add_cc() or previous addc().
    This continues a multi-precision addition chain.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#extended-precision-arithmetic-instructions-addc

    :param a: First operand
    :type a: Union[Int32, Uint32]
    :param b: Second operand
    :type b: Union[Int32, Uint32]
    :return: Sum (a + b + carry_flag)
    :rtype: Union[Int32, Uint32]
    """
    if type(a) is not type(b) or not isinstance(a, (Int32, Uint32, Int64, Uint64)):
        raise TypeError(
            "Invalid value types for addc: a and b must be the same type "
            f"(both Int32, Uint32, Int64, or Uint64), got {type(a)} and {type(b)}"
        )

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    if isinstance(a, (Int32, Uint32)):
        result_type = T.i32()
        asm_str = "addc.u32 $0, $1, $2;"
        constraints = "=r,r,r"
    else:  # Int64 or Uint64
        result_type = T.i64()
        asm_str = "addc.u64 $0, $1, $2;"
        constraints = "=l,l,l"

    result = llvm.inline_asm(
        result_type,
        [a_ir, b_ir],
        asm_str,
        constraints,
        has_side_effects=True,  # Reads and may modify carry flag
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@dsl_user_op
def sub_cc(
    a: Union[Int32, Uint32, Int64, Uint64],
    b: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Subtraction with carry-out (sets carry/borrow flag).

    Performs subtraction and sets the carry flag for use by subsequent subc() operations.
    This is the first operation in a multi-precision subtraction chain.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#extended-precision-arithmetic-instructions-sub-cc

    :param a: Value to subtract from
    :type a: Union[Int32, Uint32]
    :param b: Value to subtract
    :type b: Union[Int32, Uint32]
    :return: Difference (a - b)
    :rtype: Union[Int32, Uint32]
    """
    if type(a) is not type(b) or not isinstance(a, (Int32, Uint32, Int64, Uint64)):
        raise TypeError(
            "Invalid value types for sub_cc: a and b must be the same type "
            f"(both Int32, Uint32, Int64, or Uint64), got {type(a)} and {type(b)}"
        )

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    if isinstance(a, (Int32, Uint32)):
        result_type = T.i32()
        asm_str = "sub.cc.u32 $0, $1, $2;"
        constraints = "=r,r,r"
    else:  # Int64 or Uint64
        result_type = T.i64()
        asm_str = "sub.cc.u64 $0, $1, $2;"
        constraints = "=l,l,l"

    result = llvm.inline_asm(
        result_type,
        [a_ir, b_ir],
        asm_str,
        constraints,
        has_side_effects=True,  # Modifies carry flag
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@dsl_user_op
def subc(
    a: Union[Int32, Uint32, Int64, Uint64],
    b: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Subtraction with carry-in (reads carry/borrow flag).

    Performs subtraction including the carry flag set by sub_cc() or previous subc().
    This continues a multi-precision subtraction chain.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#extended-precision-arithmetic-instructions-subc

    :param a: Value to subtract from
    :type a: Union[Int32, Uint32]
    :param b: Value to subtract
    :type b: Union[Int32, Uint32]
    :return: Difference (a - b - carry_flag)
    :rtype: Union[Int32, Uint32]
    """
    if type(a) is not type(b) or not isinstance(a, (Int32, Uint32, Int64, Uint64)):
        raise TypeError(
            "Invalid value types for subc: a and b must be the same type "
            f"(both Int32, Uint32, Int64, or Uint64), got {type(a)} and {type(b)}"
        )

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    if isinstance(a, (Int32, Uint32)):
        result_type = T.i32()
        asm_str = "subc.u32 $0, $1, $2;"
        constraints = "=r,r,r"
    else:  # Int64 or Uint64
        result_type = T.i64()
        asm_str = "subc.u64 $0, $1, $2;"
        constraints = "=l,l,l"

    result = llvm.inline_asm(
        result_type,
        [a_ir, b_ir],
        asm_str,
        constraints,
        has_side_effects=True,  # Reads and may modify carry flag
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@dsl_user_op
def mad_cc(
    a: Union[Int32, Uint32, Int64, Uint64],
    b: Union[Int32, Uint32, Int64, Uint64],
    c: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Multiply-add with carry-out (sets carry flag).

    Performs (a * b) + c and sets the carry flag for use by subsequent madc() operations.
    This starts a multi-precision multiply-add chain.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#extended-precision-arithmetic-instructions-mad-cc

    :param a: First multiplicand
    :type a: Union[Int32, Uint32]
    :param b: Second multiplicand
    :type b: Union[Int32, Uint32]
    :param c: Addend
    :type c: Union[Int32, Uint32]
    :return: Low 32 bits of (a * b) + c
    :rtype: Union[Int32, Uint32]
    """
    if (
        not isinstance(a, (Int32, Uint32, Int64, Uint64))
        or not isinstance(b, (Int32, Uint32, Int64, Uint64))
        or not isinstance(c, (Int32, Uint32, Int64, Uint64))
    ):
        raise TypeError(
            "mad_cc requires Int32/Uint32/Int64/Uint64 operands for a, b, and c"
        )

    if type(a) is not type(b) or type(a) is not type(c):
        raise TypeError("mad_cc requires a, b, and c to have the same integer type")

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    c_ir = c.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    # Use .lo variant for low half of the product.
    if isinstance(a, Int32):
        asm_str = "mad.lo.cc.s32 $0, $1, $2, $3;"
        constraints = "=r,r,r,r"
        result_type = T.i32()
    elif isinstance(a, Uint32):
        asm_str = "mad.lo.cc.u32 $0, $1, $2, $3;"
        constraints = "=r,r,r,r"
        result_type = T.i32()
    elif isinstance(a, Int64):
        asm_str = "mad.lo.cc.s64 $0, $1, $2, $3;"
        constraints = "=l,l,l,l"
        result_type = T.i64()
    else:  # Uint64
        asm_str = "mad.lo.cc.u64 $0, $1, $2, $3;"
        constraints = "=l,l,l,l"
        result_type = T.i64()

    result = llvm.inline_asm(
        result_type,
        [a_ir, b_ir, c_ir],
        asm_str,
        constraints,
        has_side_effects=True,  # Modifies carry flag
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@dsl_user_op
def madc(
    a: Union[Int32, Uint32, Int64, Uint64],
    b: Union[Int32, Uint32, Int64, Uint64],
    c: Union[Int32, Uint32, Int64, Uint64],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32, Int64, Uint64]:
    """
    Multiply-add with carry-in (reads carry flag).

    Performs (a * b) + c + carry_flag. This continues a multi-precision multiply-add chain.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#extended-precision-arithmetic-instructions-madc
    :param a: First multiplicand
    :type a: Union[Int32, Uint32]
    :param b: Second multiplicand
    :type b: Union[Int32, Uint32]
    :param c: Addend
    :type c: Union[Int32, Uint32]
    :return: Low 32 bits of (a * b) + c + carry_flag
    :rtype: Union[Int32, Uint32]
    """
    if (
        type(a) is not type(b)
        or type(a) is not type(c)
        or not isinstance(a, (Int32, Uint32, Int64, Uint64))
    ):
        raise TypeError(
            "Invalid value types for madc: a, b, and c must be the same type "
            f"(both Int32, Uint32, Int64, or Uint64), got {type(a)}, {type(b)}, and {type(c)}"
        )

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    c_ir = c.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    # Use .lo variant for low half of the product.
    if isinstance(a, Int32):
        asm_str = "madc.lo.s32 $0, $1, $2, $3;"
        constraints = "=r,r,r,r"
        result_type = T.i32()
    elif isinstance(a, Uint32):
        asm_str = "madc.lo.u32 $0, $1, $2, $3;"
        constraints = "=r,r,r,r"
        result_type = T.i32()
    elif isinstance(a, Int64):
        asm_str = "madc.lo.s64 $0, $1, $2, $3;"
        constraints = "=l,l,l,l"
        result_type = T.i64()
    else:  # Uint64
        asm_str = "madc.lo.u64 $0, $1, $2, $3;"
        constraints = "=l,l,l,l"
        result_type = T.i64()

    result = llvm.inline_asm(
        result_type,
        [a_ir, b_ir, c_ir],
        asm_str,
        constraints,
        has_side_effects=True,  # Reads and may modify carry flag
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@dsl_user_op
def activemask(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Uint32:
    """
    Returns the mask of currently active threads in the warp.

    Returns a 32-bit mask where bit N is set if thread N in the warp is active
    (not exited or diverged away). This reflects the current execution state.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#parallel-synchronization-and-communication-instructions-activemask

    :return: Mask of active threads in warp
    :rtype: Uint32
    """
    result = llvm.inline_asm(
        T.i32(),
        [],
        "activemask.b32 $0;",
        "=r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return Uint32(result)


@dsl_user_op
def lanemask_lt(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Uint32:
    """
    Returns mask of lanes with ID less than current lane.

    Returns a 32-bit mask where bit N is set if N < current_lane_id.
    For lane 0, returns 0x00000000. For lane 31, returns 0x7FFFFFFF.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-lanemask-lt

    :return: Mask of lanes with index < current lane
    :rtype: Uint32

    """
    result = llvm.inline_asm(
        T.i32(),
        [],
        "mov.u32 $0, %lanemask_lt;",
        "=r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return Uint32(result)


@dsl_user_op
def lanemask_le(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Uint32:
    """
    Returns mask of lanes with ID less than or equal to current lane.

    Returns a 32-bit mask where bit N is set if N <= current_lane_id.
    For lane 0, returns 0x00000001. For lane 31, returns 0xFFFFFFFF.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-lanemask-le

    :return: Mask of lanes with index <= current lane
    :rtype: Uint32

    """
    result = llvm.inline_asm(
        T.i32(),
        [],
        "mov.u32 $0, %lanemask_le;",
        "=r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return Uint32(result)


@dsl_user_op
def lanemask_eq(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Uint32:
    """
    Returns mask with only the current lane's bit set.

    Returns a 32-bit mask where only bit current_lane_id is set.
    Equivalent to (1 << lane_idx()).

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-lanemask-eq

    :return: Mask with only current lane bit set
    :rtype: Uint32

    """
    result = llvm.inline_asm(
        T.i32(),
        [],
        "mov.u32 $0, %lanemask_eq;",
        "=r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return Uint32(result)


@dsl_user_op
def lanemask_ge(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Uint32:
    """
    Returns mask of lanes with ID greater than or equal to current lane.

    Returns a 32-bit mask where bit N is set if N >= current_lane_id.
    For lane 0, returns 0xFFFFFFFF. For lane 31, returns 0x80000000.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-lanemask-ge

    :return: Mask of lanes with index >= current lane
    :rtype: Uint32

    """
    result = llvm.inline_asm(
        T.i32(),
        [],
        "mov.u32 $0, %lanemask_ge;",
        "=r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return Uint32(result)


@dsl_user_op
def lanemask_gt(
    *, loc: Optional[ir.Location] = None, ip: Optional[ir.InsertionPoint] = None
) -> Uint32:
    """
    Returns mask of lanes with ID greater than current lane.

    Returns a 32-bit mask where bit N is set if N > current_lane_id.
    For lane 0, returns 0xFFFFFFFE. For lane 31, returns 0x00000000.

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-lanemask-gt

    :return: Mask of lanes with index > current lane
    :rtype: Uint32

    """
    result = llvm.inline_asm(
        T.i32(),
        [],
        "mov.u32 $0, %lanemask_gt;",
        "=r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return Uint32(result)


@dsl_user_op
def add_sat_int(
    a: Int32,
    b: Int32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32:
    """
    Saturating signed 32-bit addition.

    Performs addition with saturation. If the result overflows, it saturates to
    INT32_MAX (0x7FFFFFFF). If it underflows, saturates to INT32_MIN (0x80000000).

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-add

    :param a: First operand
    :type a: Int32
    :param b: Second operand
    :type b: Int32
    :return: Saturated sum
    :rtype: Int32
    """
    if not isinstance(a, Int32) or not isinstance(b, Int32):
        raise TypeError("add_sat expects Int32 operands")

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)

    result = llvm.inline_asm(
        T.i32(),
        [a_ir, b_ir],
        "add.sat.s32 $0, $1, $2;",
        "=r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return Int32(result)


@dsl_user_op
def sub_sat_int(
    a: Int32,
    b: Int32,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32:
    """
    Saturating signed 32-bit subtraction.

    Performs subtraction with saturation. If the result overflows, it saturates to
    INT32_MAX (0x7FFFFFFF). If it underflows, saturates to INT32_MIN (0x80000000).

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#integer-arithmetic-instructions-sub

    :param a: Minuend
    :type a: Int32
    :param b: Subtrahend
    :type b: Int32
    :return: Saturated difference
    :rtype: Int32
    """
    if not isinstance(a, Int32) or not isinstance(b, Int32):
        raise TypeError("sub_sat expects Int32 operands")

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)

    result = llvm.inline_asm(
        T.i32(),
        [a_ir, b_ir],
        "sub.sat.s32 $0, $1, $2;",
        "=r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return Int32(result)


@overload
def lop3(
    a: Int32,
    b: Int32,
    c: Int32,
    lut: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32: ...


@overload
def lop3(
    a: Uint32,
    b: Uint32,
    c: Uint32,
    lut: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32: ...


@dsl_user_op
def lop3(
    a: Union[Int32, Uint32],
    b: Union[Int32, Uint32],
    c: Union[Int32, Uint32],
    lut: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32]:
    """
    Three-input logic operation with lookup table.

    Performs an arbitrary 3-input boolean function defined by an 8-bit lookup table.
    Each bit of the LUT corresponds to one combination of input bits (a, b, c).

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#logic-and-shift-instructions-lop3

    :param a: First input
    :type a: Union[Int32, Uint32]
    :param b: Second input
    :type b: Union[Int32, Uint32]
    :param c: Third input
    :type c: Union[Int32, Uint32]
    :param lut: 8-bit lookup table defining the boolean function
    :type lut: Union[int, Int32, Uint32]
    :return: Result of the 3-input logic operation
    :rtype: Union[Int32, Uint32]

    """
    if not isinstance(a, (Int32, Uint32)):
        raise TypeError("lop3 expects Int32/Uint32 operands")
    if type(a) is not type(b) or type(a) is not type(c):
        raise TypeError("lop3 requires a, b, and c to have the same integer type")

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    c_ir = c.ir_value(loc=loc, ip=ip)
    value_type = type(a)

    # LUT must be a constant
    if not isinstance(lut, int):
        raise TypeError("lut parameter must be an integer constant")

    lut = lut & 0xFF

    result = llvm.inline_asm(
        T.i32(),
        [a_ir, b_ir, c_ir],
        f"lop3.b32 $0, $1, $2, $3, {lut};",
        "=r,r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@overload
def shf(
    a: Int32,
    b: Int32,
    shift: Union[int, Int32, Uint32],
    kind: Literal["l", "r", "clamp"] = "l",
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Int32: ...


@overload
def shf(
    a: Uint32,
    b: Uint32,
    shift: Union[int, Int32, Uint32],
    kind: Literal["l", "r", "clamp"] = "l",
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Uint32: ...


@dsl_user_op
def shf(
    a: Union[Int32, Uint32],
    b: Union[Int32, Uint32],
    shift: Union[int, Int32, Uint32],
    kind: Literal["l", "r", "clamp_left", "clamp_right"] = "l",
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Int32, Uint32]:
    """
    Funnel shift operation.

    Concatenates two 32-bit values into a 64-bit value and shifts/extracts a 32-bit result.

    - "l" (left): Shift left, extract high 32 bits
    - "r" (right): Shift right, extract low 32 bits
    - "clamp_left": Clamp shift left amount to [0, 32]
    - "clamp_right": Clamp shift right amount to [0, 32]

    See https://docs.nvidia.com/cuda/parallel-thread-execution/#logic-and-shift-instructions-shf

    :param a: First 32-bit value (high part of concatenation)
    :type a: Union[Int32, Uint32]
    :param b: Second 32-bit value (low part of concatenation)
    :type b: Union[Int32, Uint32]
    :param shift: Shift amount
    :type shift: Union[int, Int32, Uint32]
    :param kind: Shift direction - "l" (left), "r" (right), or "clamp"
    :type kind: Literal["l", "r", "clamp"]
    :return: 32-bit result after funnel shift
    :rtype: Union[Int32, Uint32]
    """
    if not isinstance(a, (Int32, Uint32)) or not isinstance(b, (Int32, Uint32)):
        raise TypeError("shf expects Int32/Uint32 inputs for a and b")
    if type(a) is not type(b):
        raise TypeError("shf requires a and b to have the same integer type")

    a_ir = a.ir_value(loc=loc, ip=ip)
    b_ir = b.ir_value(loc=loc, ip=ip)
    shift_ir = Int32(shift).ir_value(loc=loc, ip=ip)
    value_type = type(a)

    # Build instruction string
    if kind == "l":
        direction = "l"
        wrap_mode = "wrap"
    elif kind == "r":
        direction = "r"
        wrap_mode = "wrap"
    elif kind == "clamp_left":
        direction = "l"
        wrap_mode = "clamp"
    elif kind == "clamp_right":
        direction = "r"
        wrap_mode = "clamp"
    else:
        raise ValueError(
            f"Invalid kind '{kind}', must be 'l', 'r', 'clamp_left', or 'clamp_right'"
        )

    asm_str = f"shf.{direction}.{wrap_mode}.b32 $0, $1, $2, $3;"

    result = llvm.inline_asm(
        T.i32(),
        [a_ir, b_ir, shift_ir],
        asm_str,
        "=r,r,r,r",
        has_side_effects=False,
        is_align_stack=False,
        asm_dialect=llvm.AsmDialect.AD_ATT,
        loc=loc,
        ip=ip,
    )

    return value_type(result)


@dsl_user_op
def prefetch(
    addr: Any,
    *,
    cache_level: Optional[Literal["L1", "L2"]] = None,
    evict_priority: Optional[Any] = None,
    predicate: Optional[Any] = None,
    tensormap: Optional[bool] = None,
    uniform: Optional[bool] = None,
    in_param_space: Optional[bool] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Prefetch data or TMA descriptor to cache.

    :param addr: Pointer to prefetch (cute.Pointer or `!llvm.ptr` value).
    :param cache_level: Prefetch cache level string ("L1", "L2"). Mutually exclusive with tensormap.
    :param evict_priority: Cache eviction priority.
    :param predicate: Optional predicate for conditional execution.
    :param tensormap: If True, prefetch a tensormap descriptor.
    :param uniform: If True, use uniform prefetch.
    :param in_param_space: If True, address is in parameter space.
    """
    if cache_level is not None and tensormap is not None:
        raise ValueError("prefetch: cache_level and tensormap are mutually exclusive")

    # Default to L1 when neither cache_level nor tensormap is specified
    if cache_level is None and tensormap is None:
        cache_level = "L1"

    if cache_level is not None:
        PrefetchCacheLevel = _enhance_enum_with_str_mapping(nvvm.PrefetchCacheLevel)
        cache_level = PrefetchCacheLevel.from_str(cache_level)

    addr = _normalize_ptr(addr, op="prefetch", param="addr", loc=loc, ip=ip)
    nvvm.prefetch(
        addr,
        cache_level=cache_level,
        evict_priority=evict_priority,
        predicate=predicate,
        tensormap=tensormap,
        uniform=uniform,
        in_param_space=in_param_space,
        loc=loc,
        ip=ip,
    )


vote_sync_op = _deprecated(
    "cute.arch.vote_sync_op is deprecated, use cute.arch.vote_ballot_sync, vote_any_sync, vote_all_sync or vote_uni_sync instead"
)(_vote_sync_op)
