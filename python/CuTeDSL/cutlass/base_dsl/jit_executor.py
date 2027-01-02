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
This module provides jit executor related classes.

Pointer-address runtime arguments are opt-in. A compile-time example such as
``cute.runtime.nullptr(dtype, space)`` marks the corresponding runtime argument as a
pointer slot, and
``ExecutionArgs.record_arg_specs_from_compile_args`` records that
metadata in ``_pointer_address_arg_specs``. Runtime calls may then pass an
integer address, ``ctypes.c_void_p``, a ctypes pointer object, or
``cute.runtime.nullptr(...)`` for a null address. Native JIT execution packs raw
addresses into stable ``ctypes.c_void_p`` storage via ``_RuntimePointerArg``;
``cute.runtime.nullptr(...)`` already provides that storage itself and is retained as a
keepalive when used as a temporary runtime argument. TVM FFI receives raw
integer addresses instead.

Plain integers are treated as pointer addresses only when the function
annotation is pointer-shaped. This avoids silently repacking ordinary scalar
integer parameters. Nested list/tuple compile-time arguments preserve the
sequence shape; mismatched runtime sequence lengths are left unchanged.
Arguments beyond the filtered runtime signature do not have annotation
metadata, so plain integer tail arguments stay scalar. Explicit ctypes pointer
tail arguments are still packed as pointer slots.
"""

import abc
import array
import ctypes
from functools import lru_cache
import inspect
import io
from typing import (
    Any,
    Literal,
    NamedTuple,
    TYPE_CHECKING,
    ClassVar,
    TypeVar,
    cast,
    get_args,
    get_origin,
    overload,
)
from collections.abc import Callable, Sequence
import weakref
import threading
import collections
import os
import sys
import tempfile
from dataclasses import dataclass

# MLIR modules imports
from .._mlir import ir
from .._mlir.dialects import llvm

# Local modules imports
from . import typing as t
from .dsl_lock import with_dsl_lock
from .common import (
    DSLRuntimeError,
    DSLUserCodeError,
    DSLCudaRuntimeError,
)
from .diagnostics import DiagId
from .runtime import cuda as cuda_helpers
from .runtime.jit_arg_adapters import JitArgAdapterRegistry, is_arg_annotation_constexpr
from .typing import get_c_pointers
from .utils.logger import log
from .utils.timer import timer

if TYPE_CHECKING:
    from .compiler import HostTarget
    from .dsl import BaseDSL
    from .export.export import SignatureProcessor
    from .export.c_header_generator import CHeaderGenerator


@dataclass
class CudaModuleAndKernel:
    """A loaded CUDA kernel and its metadata."""

    sym: str
    cuda_module: Any
    kernel: Any
    attrs: dict[Any, int]


def get_escaped_cubin_bytes(cubin_data: bytes) -> bytes:
    """This function escapes cubin data from mlir raw bytecode to executable binary bytes"""

    def ishex(inp: int) -> bool:
        return (0x30 <= inp < 0x3A) or (0x41 <= inp < 0x47) or (0x61 <= inp < 0x67)

    converted = bytearray()
    idx = 0
    while idx < len(cubin_data):
        # escape the original bytes
        if cubin_data[idx] == 0x5C:
            # if data of idx is b'\\'
            if ishex(cubin_data[idx + 1]) and ishex(cubin_data[idx + 2]):
                converted += bytearray.fromhex(cubin_data[idx + 1 : idx + 3].decode())
                idx += 3
            elif cubin_data[idx + 1] == 0x5C:
                converted.append(cubin_data[idx])
                idx += 2
        else:
            # no escape, directly write
            converted.append(cubin_data[idx])
            idx += 1
    return bytes(converted)


def _decode_gpu_binary_cubin(raw_bytecode: bytes) -> bytes:
    """Extract and unescape the cubin payload from a serialized ``gpu.binary`` op.

    The op's bytecode embeds the cubin as ``bin = "...">``; this slices that out
    and converts the escaped MLIR bytes back into executable binary bytes.
    """
    cubin_data = raw_bytecode.split(b'bin = "')[1].split(b'">')[0]
    return get_escaped_cubin_bytes(cubin_data)


def _make_cuda_module_and_kernel(
    cuda_module: Any, sym: str, func_sym: str, attrs: dict[Any, int]
) -> CudaModuleAndKernel:
    """Resolve ``func_sym`` in a loaded CUDA module and wrap it with launch attrs.

    ``attrs`` is copied before the driver-version-gated non-portable-cluster-size
    attribute is added, so a shared ``kernel_info`` entry passed in by the caller
    is never mutated in place.
    """
    kernel = cuda_helpers.get_library_kernel(cuda_module, func_sym)
    attrs = dict(attrs)
    if cuda_helpers.get_driver_version() >= 11080:
        attrs[
            cuda_helpers.cuda.CUfunction_attribute.CU_FUNC_ATTRIBUTE_NON_PORTABLE_CLUSTER_SIZE_ALLOWED
        ] = 1
    return CudaModuleAndKernel(sym, cuda_module, kernel, attrs)


def walk_module_and_get_cubin_data(
    module: ir.Module, sym: str, callback: Callable[[str, str, bytes], None]
) -> None:
    """This function is used to walk gpu binary op, extract the cubin inside, and process cubin data with callback."""

    def walk_gpu_binary_op(op: ir.Operation) -> ir.WalkResult:
        if op.name != "gpu.binary":
            return ir.WalkResult.ADVANCE
        s = io.BytesIO()
        op.write_bytecode(s)
        cubin_data = s.getvalue()
        if sym.encode() not in cubin_data:
            return ir.WalkResult.ADVANCE

        if "kernels" != op.opview.sym_name.value and sym != op.opview.sym_name.value:
            return ir.WalkResult.ADVANCE
        # function symbol of kernel(gpu.launch_func) is equal to sym name in mlir
        func_sym = sym
        if sym == op.opview.sym_name.value and not sym.endswith("_kernel"):
            func_sym = sym.rsplit("_", 1)[0]

        cubin_data = _decode_gpu_binary_cubin(cubin_data)
        callback(sym, func_sym, cubin_data)
        return ir.WalkResult.ADVANCE

    module.operation.walk(walk_gpu_binary_op)


def load_kernels_from_ir_module(
    module: ir.Module, kernel_info: dict[str, Any] | None
) -> list[CudaModuleAndKernel]:
    """Loads all kernels from the IR module that match the given set of symbols."""
    if not kernel_info:
        return []  # no modules

    # don't sort because the external kernel pointers are recorded in the order called in ir module.
    kernel_symbols = tuple(kernel_info.keys())

    # load cuda module/get function pointer from module and cache
    kernel_modules = collections.OrderedDict()
    for sym in kernel_symbols:
        def walk_callback(sym: str, func_sym: str, cubin_data: bytes) -> None:
            cubin_module = cuda_helpers.load_library_data(cubin_data)
            kernel_modules[sym] = _make_cuda_module_and_kernel(
                cubin_module, sym, func_sym, kernel_info[sym]
            )

        walk_module_and_get_cubin_data(module, sym, walk_callback)

    return list(kernel_modules.values())


@dataclass
class ArgMeta:
    """Metadata for function arguments."""

    pos_names: list[str]
    kwonly_names: list[str]
    all_names: list[str]
    annotated_types: list[object]
    numeric_flags: list[bool]
    name_to_index: dict[str, int]
    pos_defaults: list[object]
    kwonly_defaults: list[object]
    arg_count: int


class KwargsWrapperSpec(NamedTuple):
    """A specification for keyword arguments wrapper."""

    arg_names: list[str]
    arg_defaults: tuple[Any, ...]
    kwonly_names: list[str]
    kwonly_defaults: dict[str, Any]


def _validate_pointer_address(address: int) -> None:
    if address < 0:
        raise DSLUserCodeError(
            DiagId.ARG_POINTER_NEGATIVE,
            address=address,
        )


class _RuntimePointerArg:
    """JIT argument wrapper for a raw pointer address supplied from Python."""

    def __init__(self, address: int) -> None:
        _validate_pointer_address(address)
        self._desc = ctypes.c_void_p(address)
        self._c_pointers_cache = [ctypes.addressof(self._desc)]

    def __c_pointers__(self) -> list[int]:
        return self._c_pointers_cache


PointerAddressArgSpec = bool | list[object] | tuple[object, ...] | None
TvmFfiWrappedArgSpec = bool | list[object] | tuple[object, ...] | None


def _is_ctypes_pointer(arg: object) -> bool:
    return isinstance(arg, (ctypes.c_void_p, ctypes._Pointer))


def _is_pointer_annotation(annotation: object) -> bool:
    if annotation is None:
        return False

    if isinstance(annotation, t.PointerMeta):
        return True

    if type(annotation).__name__ == "TypedPointer":
        return True

    if any(_is_pointer_annotation(arg) for arg in get_args(annotation)):
        return True

    return getattr(annotation, "__name__", None) == "Pointer" and getattr(
        annotation, "__module__", ""
    ).endswith(
        (
            "cutlass.base_dsl.typing",
            "cutlass.cute.typing",
            "cutlass.cute.core",
        )
    )


def _sequence_element_annotations(
    annotation: object, length: int, *, is_tuple: bool
) -> list[object]:
    args = get_args(annotation)
    if not args:
        return [None] * length

    origin = get_origin(annotation)
    if origin is tuple:
        if not is_tuple:
            return [None] * length
        if len(args) == 2 and args[1] is Ellipsis:
            return [args[0]] * length
        if len(args) == length:
            return list(args)
        return [None] * length

    if origin in (list, Sequence):
        return [args[0]] * length

    return [None] * length


def _python_pointer_address(arg: object) -> int | None:
    if isinstance(arg, bool):
        return None
    if getattr(arg, "_python_pointer_address_arg", False) is True:
        return 0
    if isinstance(arg, int):
        return arg
    if isinstance(arg, ctypes.c_void_p):
        return 0 if arg.value is None else int(arg.value)
    if isinstance(arg, ctypes._Pointer):
        value = ctypes.cast(arg, ctypes.c_void_p).value
        return 0 if value is None else int(value)
    return None


def _pointer_address_spec_from_compile_arg(
    arg: object, annotation: object = None
) -> PointerAddressArgSpec:
    if getattr(arg, "_python_pointer_address_arg", False) is True:
        return True

    if isinstance(arg, (list, tuple)):
        child_annotations = _sequence_element_annotations(
            annotation, len(arg), is_tuple=isinstance(arg, tuple)
        )
        child_specs = [
            _pointer_address_spec_from_compile_arg(x, child_annotations[index])
            for index, x in enumerate(arg)
        ]
        if any(spec is not None for spec in child_specs):
            return cast(
                PointerAddressArgSpec,
                tuple(child_specs) if isinstance(arg, tuple) else child_specs,
            )

    address = _python_pointer_address(arg)
    if address is not None:
        if _is_ctypes_pointer(arg) or _is_pointer_annotation(annotation):
            return True
        return None

    return None


class _CudaEventTvmFFIWrapper:
    """Wraps a CUDA event handle so TVM FFI accepts it as an opaque pointer."""

    def __init__(self, event: cuda_helpers.cuda.CUevent) -> None:
        self._event = event

    def __tvm_ffi_opaque_ptr__(self) -> object:
        return int(self._event)


# Python types whose values don't marshal into a TVM-FFI call argument on
# their own, but that a small wrapper can fix by implementing TVM-FFI's
# argument protocols (e.g. __tvm_ffi_opaque_ptr__). Keyed by type (not
# a predicate) so isinstance() -- and therefore subclasses like
# cuda.bindings.runtime.cudaEvent_t -- are picked up for free.
_TVM_FFI_ARG_WRAPPERS: dict[type, Callable[[Any], Any]] = {
    cuda_helpers.cuda.CUevent: _CudaEventTvmFFIWrapper,
}


def _tvm_ffi_arg_wrapper_for(arg: object) -> Callable[[Any], Any] | None:
    """Return the wrapper factory for ``arg``'s type, if one is registered."""
    for python_type, wrapper in _TVM_FFI_ARG_WRAPPERS.items():
        if isinstance(arg, python_type):
            return wrapper
    return None


def _tvm_ffi_wrapped_arg_spec_from_compile_arg(arg: object) -> TvmFfiWrappedArgSpec:
    """Mirror ``_pointer_address_spec_from_compile_arg`` for wrapped types.

    Unlike pointer-shapedness, whether an argument needs a TVM FFI wrapper is
    unambiguous from its runtime type alone (no annotation needed to
    disambiguate it from a plain scalar), so this only needs to recurse
    through list/tuple containers and test ``_tvm_ffi_arg_wrapper_for`` at
    each leaf.
    """
    if isinstance(arg, (list, tuple)):
        child_specs = [_tvm_ffi_wrapped_arg_spec_from_compile_arg(x) for x in arg]
        if any(spec is not None for spec in child_specs):
            return cast(
                TvmFfiWrappedArgSpec,
                tuple(child_specs) if isinstance(arg, tuple) else child_specs,
            )
        return None

    return True if _tvm_ffi_arg_wrapper_for(arg) is not None else None


def _convert_python_tvm_ffi_wrapped_arg(
    arg: object, spec: TvmFfiWrappedArgSpec
) -> tuple[object, bool]:
    """Wrap registered-type arguments for TVM FFI calls.

    Only called from the TVM FFI call path (see
    ``convert_python_pointer_args_for_tvm_ffi``); native execution never
    consults ``TvmFfiWrappedArgSpec`` at all.
    """
    if spec is None:
        return arg, False

    if spec is True:
        wrapper = _tvm_ffi_arg_wrapper_for(arg)
        if wrapper is not None:
            return wrapper(arg), True
        return arg, False

    if isinstance(spec, (list, tuple)) and isinstance(arg, (list, tuple)):
        if len(arg) != len(spec):
            return arg, False
        changed = False
        converted = []
        for item, item_spec in zip(arg, spec):
            converted_item, item_changed = _convert_python_tvm_ffi_wrapped_arg(
                item, cast(TvmFfiWrappedArgSpec, item_spec)
            )
            converted.append(converted_item)
            changed = changed or item_changed
        if not changed:
            return arg, False
        return tuple(converted) if isinstance(arg, tuple) else converted, True

    return arg, False


def _convert_python_pointer_arg(
    arg: object, spec: PointerAddressArgSpec, *, for_tvm_ffi: bool = False
) -> tuple[object, bool]:
    if spec is None:
        return arg, False

    if spec is True:
        if (
            not for_tvm_ffi
            and getattr(arg, "_python_pointer_address_arg", False) is True
        ):
            return arg, True
        address = _python_pointer_address(arg)
        if address is None:
            return arg, False
        _validate_pointer_address(address)
        if for_tvm_ffi:
            return address, True
        return _RuntimePointerArg(address), True

    if isinstance(spec, (list, tuple)) and isinstance(arg, (list, tuple)):
        if len(arg) != len(spec):
            return arg, False
        changed = False
        converted = []
        for item, item_spec in zip(arg, spec):
            converted_item, item_changed = _convert_python_pointer_arg(
                item, cast(PointerAddressArgSpec, item_spec), for_tvm_ffi=for_tvm_ffi
            )
            converted.append(converted_item)
            changed = changed or item_changed
        if not changed:
            return arg, False
        return tuple(converted) if isinstance(arg, tuple) else converted, True

    return arg, False


_FAST_PATH_FALLBACK = object()

# Byte-aligned scalar types that marshal directly to a single ctypes cell
# without intermediate Numeric wrapper / list allocation.
_SCALAR_INT8 = 0
_SCALAR_INT16 = 1
_SCALAR_INT32 = 2
_SCALAR_INT64 = 3
_SCALAR_UINT8 = 4
_SCALAR_UINT16 = 5
_SCALAR_UINT32 = 6
_SCALAR_UINT64 = 7
_SCALAR_FLOAT32 = 8
_SCALAR_FLOAT64 = 9
_SCALAR_BOOL = 10

_CUDA_HANDLE_KIND = 11
_DIRECT_CPTR_KIND = 12
_TORCH_MEMREF_KIND = 13

_I32_MIN = -(1 << 31)
_I32_MAX = (1 << 31) - 1
_I64_MIN = -(1 << 63)
_I64_MAX = (1 << 63) - 1


def _get_torch_dtype_map() -> dict[Any, Any]:
    """Return cached mapping from byte-aligned CuTe Numeric types to torch.dtype."""
    cached = getattr(_get_torch_dtype_map, "_cache", None)
    if cached is not None:
        return cached
    import torch

    mapping: dict[Any, Any] = {
        t.Boolean: torch.bool,
        t.Int8: torch.int8,
        t.Int16: torch.int16,
        t.Int32: torch.int32,
        t.Int64: torch.int64,
        t.Uint8: torch.uint8,
        t.Uint16: getattr(torch, "uint16", None),
        t.Uint32: getattr(torch, "uint32", None),
        t.Uint64: getattr(torch, "uint64", None),
        t.Float16: torch.float16,
        t.BFloat16: torch.bfloat16,
        t.Float32: torch.float32,
        t.Float64: torch.float64,
        t.Float8E4M3FN: getattr(torch, "float8_e4m3fn", None),
        t.Float8E5M2: getattr(torch, "float8_e5m2", None),
    }
    mapping = {k: v for k, v in mapping.items() if v is not None}
    _get_torch_dtype_map._cache = mapping  # type: ignore[attr-defined]
    return mapping


def _make_scalar_slot_spec(ann: Any) -> tuple[int, int, int] | None:
    """Build a fast scalar packing spec for 1-pointer ctypes-marshalable types."""
    specs: dict[Any, tuple[int, int, int]] = {
        t.Int8: (_SCALAR_INT8, -128, 127),
        t.Int16: (_SCALAR_INT16, -32768, 32767),
        t.Int32: (_SCALAR_INT32, _I32_MIN, _I32_MAX),
        t.Int64: (_SCALAR_INT64, _I64_MIN, _I64_MAX),
        t.Uint8: (_SCALAR_UINT8, 0, 255),
        t.Uint16: (_SCALAR_UINT16, 0, 65535),
        t.Uint32: (_SCALAR_UINT32, 0, (1 << 32) - 1),
        t.Uint64: (_SCALAR_UINT64, 0, -1),
        t.Float32: (_SCALAR_FLOAT32, 0, 0),
        t.TFloat32: (_SCALAR_FLOAT32, 0, 0),
        t.Float64: (_SCALAR_FLOAT64, 0, 0),
        t.Boolean: (_SCALAR_BOOL, 0, 0),
    }
    return specs.get(ann)


@lru_cache(maxsize=64)
def _memref_struct_type(
    n_shapes: int, n_strides: int, stride_is_32bit: bool
) -> type[ctypes.Structure]:
    """Return a cached ctypes.Structure matching cute::abi::MemRef flat layout."""
    fields: list[tuple[str, Any]] = [("data_ptr", ctypes.c_uint64)]
    for k in range(n_shapes):
        fields.append((f"s{k}", ctypes.c_int32))
    st_type = ctypes.c_int32 if stride_is_32bit else ctypes.c_int64
    for j in range(n_strides):
        fields.append((f"d{j}", st_type))
    return type(f"_MemRef_{n_shapes}_{n_strides}_{int(stride_is_32bit)}", (ctypes.Structure,), {"_fields_": fields})


def _write_flat_memref_u32(
    buf: Any,
    ptr: int,
    dyn_shape_indices: tuple[int, ...],
    dyn_stride_indices: tuple[int, ...],
    dyn_shape_u32_offsets: tuple[int, ...],
    dyn_stride_u32_offsets: tuple[int, ...],
    stride_is_32bit: bool,
    shape: Sequence[int],
    strides: Sequence[int],
) -> bool:
    """Write a flat dynamic CuTe MemRef descriptor into ``buf`` (c_uint32 array).

    Returns ``False`` without mutating caller-visible invariants if any dynamic
    shape or stride falls outside the target integer width.
    """
    buf[0] = ptr & 0xFFFFFFFF
    buf[1] = (ptr >> 32) & 0xFFFFFFFF
    for d, off in zip(dyn_shape_indices, dyn_shape_u32_offsets):
        s = shape[d]
        if s < 0 or s > _I32_MAX:
            return False
        buf[off] = s
    if stride_is_32bit:
        for d, off in zip(dyn_stride_indices, dyn_stride_u32_offsets):
            st = strides[d]
            if st < _I32_MIN or st > _I32_MAX:
                return False
            buf[off] = st & 0xFFFFFFFF
    else:
        for d, off in zip(dyn_stride_indices, dyn_stride_u32_offsets):
            st = strides[d]
            if st < _I64_MIN or st > _I64_MAX:
                return False
            buf[off] = st & 0xFFFFFFFF
            buf[off + 1] = (st >> 32) & 0xFFFFFFFF
    return True


def _build_torch_memref_spec(
    rt_tensor: Any,
) -> tuple[Any, tuple[Any, ...]] | None:
    """Derive and self-verify a flat-memref fast-pack spec from a compile-time _Tensor.

    Returns ``(slot_spec, keepalive)`` where ``slot_spec`` retains no reference
    to the compile-time tensor storage. Performs a one-time byte-for-byte check
    against ``DLTensorWrapper.build_memref_desc`` so the fast path can never
    drift from the runtime C ABI.
    """
    get_spec = getattr(rt_tensor, "_get_fast_memref_spec", None)
    if get_spec is None:
        return None
    raw = get_spec()
    if raw is None:
        return None
    dtype, device_type, static_shape, static_stride, stride_is_32bit, layout_spec = raw
    if static_stride is None:
        return None
    torch_dtype_map = _get_torch_dtype_map()
    torch_dtype = torch_dtype_map.get(dtype)
    if torch_dtype is None:
        return None

    layout_mode = layout_spec[0]
    rank = len(static_shape)
    if layout_mode == "layout_dynamic":
        leading_dim = layout_spec[1]
        dyn_shape_mask = layout_spec[2]
        dyn_stride_mask = layout_spec[3]
        if len(dyn_shape_mask) != rank or len(dyn_stride_mask) != rank:
            return None
        if not all(m in (0, 1) for m in dyn_shape_mask) or not all(
            m in (0, 1) for m in dyn_stride_mask
        ):
            return None
        dyn_shape_indices = tuple(d for d, m in enumerate(dyn_shape_mask) if m)
        dyn_stride_indices = tuple(d for d, m in enumerate(dyn_stride_mask) if m)
        compact_mode = -1
        compact_stride_order: tuple[int, ...] | None = None
        compact_divisibility = 1
    elif layout_mode == "compact_shape_dynamic":
        compact_mode = layout_spec[1]
        compact_stride_order = layout_spec[2]
        compact_divisibility = layout_spec[3]
        dyn_shape_mask = layout_spec[4]
        dyn_stride_mask = layout_spec[5]
        leading_dim = None
        if len(dyn_shape_mask) != rank or len(dyn_stride_mask) != rank:
            return None
        if not all(m in (0, 1) for m in dyn_shape_mask) or not all(
            m in (0, 1) for m in dyn_stride_mask
        ):
            return None
        if compact_stride_order is None:
            # Deduce default compact stride order from compile-time strides (innermost first).
            compact_stride_order = tuple(
                sorted(range(rank), key=lambda d: (static_stride[d], d))
            )
        if len(compact_stride_order) != rank:
            return None
        dyn_shape_indices = tuple(d for d, m in enumerate(dyn_shape_mask) if m)
        dyn_stride_indices = tuple(d for d, m in enumerate(dyn_stride_mask) if m)
    elif layout_mode == "static":
        if layout_spec[1] != rank:
            return None
        leading_dim = None
        dyn_shape_mask = (0,) * rank
        dyn_stride_mask = (0,) * rank
        dyn_shape_indices = ()
        dyn_stride_indices = ()
        compact_mode = -1
        compact_stride_order = None
        compact_divisibility = 1
    else:
        return None

    # Compute exact byte offsets matching cute::abi::MemRef flat descriptor:
    #   offset 0:                 void* data (8 bytes)
    #   offset 8:                 int32_t dyn_shapes[N] (4 * N bytes)
    #   [optional 4B align pad]:  present when dyn_strides is i64 and offset % 8 != 0
    #   offset S:                 int64_t/int32_t dyn_strides[M]
    byte_off = 8 + 4 * len(dyn_shape_indices)
    if dyn_stride_indices and not stride_is_32bit and (byte_off & 7):
        byte_off += 4
    dyn_shape_u32_offsets = tuple(2 + k for k in range(len(dyn_shape_indices)))
    if stride_is_32bit:
        dyn_stride_u32_offsets = tuple(
            (byte_off // 4) + j for j in range(len(dyn_stride_indices))
        )
        total_bytes = byte_off + 4 * len(dyn_stride_indices)
    else:
        dyn_stride_u32_offsets = tuple(
            (byte_off // 4) + 2 * j for j in range(len(dyn_stride_indices))
        )
        total_bytes = byte_off + 8 * len(dyn_stride_indices)
    buf_u32_len = max(2, ((total_bytes + 7) // 8) * 2)

    # Self-verify byte-for-byte against build_memref_desc on the compile-time tensor.
    try:
        wrapper = rt_tensor._dltensor_wrapper
        data_ptr = wrapper.data_ptr
        c_ptrs = rt_tensor.__c_pointers__()
        if len(c_ptrs) != 1:
            return None
        check_buf = (ctypes.c_uint32 * buf_u32_len)()
        if not _write_flat_memref_u32(
            check_buf,
            data_ptr,
            dyn_shape_indices,
            dyn_stride_indices,
            dyn_shape_u32_offsets,
            dyn_stride_u32_offsets,
            stride_is_32bit,
            static_shape,
            static_stride,
        ):
            return None
        if ctypes.string_at(c_ptrs[0], buf_u32_len * 4) != bytes(check_buf):
            return None
    except Exception:
        return None

    # Keep the compile-time tensor's memref capsule alive only if needed; the
    # slot spec itself stores purely immutable Python primitives and types.
    _ = rt_tensor
    slot_spec = (
        _TORCH_MEMREF_KIND,
        torch_dtype,
        device_type,
        rank,
        stride_is_32bit,
        dyn_shape_indices,
        dyn_stride_indices,
        dyn_shape_u32_offsets,
        dyn_stride_u32_offsets,
        buf_u32_len,
        layout_mode,
        leading_dim,
        tuple(dyn_stride_mask),
        static_shape,
        static_stride,
        compact_mode,
        compact_stride_order,
        compact_divisibility,
    )
    return slot_spec, None


class ExecutionArgs:
    """Runtime argument binder for compiled JIT functions.

    Besides normal signature rectification and scalar casting, this class owns
    the pointer-address conversion contract.
    ``record_arg_specs_from_compile_args`` derives a lightweight spec
    tree from compile-time arguments, and
    ``generate_execution_args`` / ``convert_python_pointer_args_for_tvm_ffi`` use
    that spec to decide where Python pointer-like values may replace runtime
    pointer objects. ``adapter_scope`` is retained so later runtime calls use the
    same dialect-specific argument adapters as compilation, including for nested
    containers. Extra tail arguments are outside the signature and have no
    ``name_to_index`` entry or compile-example spec; only explicit ctypes
    pointer objects are repacked there.
    """

    def __init__(
        self,
        signature: inspect.Signature,
        function_name: str,
        full_arg_check: bool = False,
        adapter_scope: str | None = None,
    ) -> None:
        self.function_name = function_name
        self.signature = self.filter_runtime_signature(signature)
        self.original_signature = signature
        self._missing = object()
        self._meta = self._build_meta()
        self._pointer_address_arg_specs: list[PointerAddressArgSpec] = [
            None
        ] * self._meta.arg_count
        self._has_pointer_address_arg_specs = False
        self._tvm_ffi_wrapped_arg_specs: list[TvmFfiWrappedArgSpec] = [
            None
        ] * self._meta.arg_count
        self._has_tvm_ffi_wrapped_arg_specs = False
        # Whether the function was compiled with ``None`` in each argument slot,
        # or "unknown" when the compile-time arguments were not recorded.
        self._compiled_with_none: list[Any] = ["unknown"] * self._meta.arg_count
        self._fast_slot_specs: list[Any] = [None] * self._meta.arg_count
        # When True (set when debugging mode is ON), generate_execution_args
        # runs thorough per-argument validation that is otherwise skipped to
        # keep the launch path fast.
        self._full_arg_check = full_arg_check
        self._jit_arg_adapter_scope = adapter_scope
        self._tls = threading.local()

    def set_adapter_scope(self, adapter_scope: str | None) -> None:
        """Select adapters for the DSL that compiled this function.

        Reset the per-thread adapter cache so changing the scope can never reuse
        a callable selected for a different dialect.
        """
        if adapter_scope != self._jit_arg_adapter_scope:
            self._jit_arg_adapter_scope = adapter_scope
            self._tls = threading.local()
            self._fast_slot_specs = [None] * self._meta.arg_count

    @property
    def has_pointer_address_arg_specs(self) -> bool:
        """Whether this compiled signature has pointer-address conversion slots."""
        return self._has_pointer_address_arg_specs

    @property
    def args_require_tvm_ffi_conversion(self) -> bool:
        """Whether any runtime argument needs rewriting before a TVM FFI call.

        When True, clients should call ``convert_python_pointer_args_for_tvm_ffi``
        to convert the arguments before calling the function.
        """
        return (
            self._has_pointer_address_arg_specs or self._has_tvm_ffi_wrapped_arg_specs
        )

    def record_arg_specs_from_compile_args(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> None:
        """Record pointer/TVM-FFI-wrapper conversion metadata from compile-time args.

        The resulting ``_pointer_address_arg_specs`` list is indexed like the
        filtered runtime signature. Each leaf is ``True`` for an argument slot
        that may accept a raw pointer address, ``None`` for ordinary arguments,
        or a nested list/tuple spec for sequence arguments.

        ``_pointer_address_spec_from_compile_arg`` marks explicit pointer
        arguments such as ``cute.runtime.nullptr(...)`` and ctypes pointer objects. Plain
        ``int`` compile-time arguments are marked only when the corresponding
        annotation is pointer-shaped; this keeps scalar integer parameters from
        being packed as pointer slots. For mixed tuple annotations, element
        annotations are matched positionally. For generic sequence annotations
        such as
        ``list[cutlass.Pointer]`` or ``Sequence[cutlass.Pointer]``, the inner annotation
        is applied to each element.

        The same pass records ``_compiled_with_none``, marking which slots held
        ``None``. Tracing takes ``None`` as a constexpr and folds it into the
        kernel, so those slots carry no runtime argument; ``_validate_args_full``
        needs to tell them apart from slots the kernel really does expect an
        argument for, which the annotation cannot say.

        The same pass also builds ``_tvm_ffi_wrapped_arg_specs`` (mirroring the
        same indexed/nested shape, via
        ``_tvm_ffi_wrapped_arg_spec_from_compile_arg``) for any compile-time
        argument that is, or contains, an instance of a type registered in
        ``_TVM_FFI_ARG_WRAPPERS`` (e.g. ``cuda.CUevent``), so
        ``args_require_tvm_ffi_conversion`` can report signatures needing a
        wrapper — including ones nested in lists/tuples — without a second
        walk over the arguments.

        ``args``/``kwargs`` are first rectified through the function signature
        unless they already exactly match the positional runtime shape. That
        path may raise the usual argument-binding ``DSLRuntimeError`` cases:
        missing, unexpected, or duplicate arguments.
        """
        if not args and not kwargs:
            return

        if not kwargs and len(args) == self._meta.arg_count:
            input_args: Sequence[Any] = args
        else:
            input_args = self.get_rectified_args(args, kwargs)

        pointer_address_arg_specs: list[PointerAddressArgSpec] = []
        tvm_ffi_wrapped_arg_specs: list[TvmFfiWrappedArgSpec] = []
        compiled_with_none: list[Any] = []
        for index, arg in enumerate(input_args):
            pointer_address_arg_specs.append(
                _pointer_address_spec_from_compile_arg(
                    arg, self._meta.annotated_types[index]
                )
            )
            tvm_ffi_wrapped_arg_specs.append(
                _tvm_ffi_wrapped_arg_spec_from_compile_arg(arg)
            )
            compiled_with_none.append(arg is None)

        self._compiled_with_none = compiled_with_none
        self._pointer_address_arg_specs = pointer_address_arg_specs
        self._has_pointer_address_arg_specs = any(
            spec is not None for spec in pointer_address_arg_specs
        )

        self._tvm_ffi_wrapped_arg_specs = tvm_ffi_wrapped_arg_specs
        self._has_tvm_ffi_wrapped_arg_specs = any(
            spec is not None for spec in tvm_ffi_wrapped_arg_specs
        )
        self._record_fast_slot_specs(input_args)

    def _record_fast_slot_specs(self, input_args: Sequence[Any]) -> None:
        """Record static per-slot fast-launch specs from compile-time arguments.

        Only immutable type/layout metadata is stored; no references to
        compile-time tensor storage are retained.
        """
        arg_count = self._meta.arg_count
        fast_specs: list[Any] = [None] * arg_count
        if self._full_arg_check or self._has_pointer_address_arg_specs:
            self._fast_slot_specs = fast_specs
            return

        # Lazily inspect runtime _Tensor type if cute.runtime is loaded.
        runtime_tensor_type: type | None = None
        cute_runtime_mod = sys.modules.get("cutlass.cute.runtime")
        if cute_runtime_mod is not None:
            runtime_tensor_type = getattr(cute_runtime_mod, "_Tensor", None)

        # Lazily inspect CudaHandleAdapter subclasses if loaded.
        cuda_handle_type: type | None = None
        cuda_handle_mod = sys.modules.get("cutlass.base_dsl.runtime.cuda_handle_adapter")
        if cuda_handle_mod is not None:
            cuda_handle_type = getattr(cuda_handle_mod, "CudaHandleAdapter", None)

        with JitArgAdapterRegistry.using_scope(self._jit_arg_adapter_scope):
            for index, arg in enumerate(input_args):
                ann = self._meta.annotated_types[index]
                if self._meta.numeric_flags[index]:
                    fast_specs[index] = _make_scalar_slot_spec(ann)
                    continue

                if runtime_tensor_type is not None and type(arg) is runtime_tensor_type:
                    built = _build_torch_memref_spec(arg)
                    if built is not None:
                        fast_specs[index] = built[0]
                        continue

                if cuda_handle_type is not None and isinstance(arg, cuda_handle_type):
                    fast_specs[index] = (_CUDA_HANDLE_KIND, type(arg))
                    continue

                adapter = JitArgAdapterRegistry.get_registered_adapter(arg)
                if adapter is not None:
                    # Avoid calling adapters for arbitrary user types unless they
                    # are known fast-eligible runtime adapters.
                    adapter_mod = getattr(adapter, "__module__", "")
                    if (
                        adapter_mod == "cutlass.cute.runtime"
                        and getattr(adapter, "__name__", "") == "TensorAdapter"
                    ):
                        try:
                            adapted = adapter(arg)
                            inner = getattr(adapted, "_arg", None)
                            if inner is not None:
                                built = _build_torch_memref_spec(inner)
                                if built is not None:
                                    fast_specs[index] = built[0]
                                    continue
                        except Exception:
                            pass
                    elif (
                        cuda_handle_type is not None
                        and isinstance(adapter, type)
                        and issubclass(adapter, cuda_handle_type)
                    ):
                        fast_specs[index] = (_CUDA_HANDLE_KIND, type(arg))
                        continue

                cptr_method = getattr(arg, "__c_pointers__", None)
                if cptr_method is not None:
                    try:
                        cptrs = cptr_method()
                        if len(cptrs) == 1:
                            fast_specs[index] = (_DIRECT_CPTR_KIND, type(arg))
                            continue
                    except Exception:
                        pass

        self._fast_slot_specs = fast_specs

    def can_use_fast_launch(self) -> bool:
        """Return True when every runtime parameter slot has a fast-pack spec."""
        if self._full_arg_check or self._has_pointer_address_arg_specs:
            return False
        specs = self._fast_slot_specs
        return bool(specs) and all(s is not None for s in specs)

    def convert_python_pointer_args_for_tvm_ffi(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> tuple[tuple[Any, ...], dict[str, Any]]:
        """Convert pointer-like Python arguments for TVM FFI calls.

        TVM FFI expects pointer values as integer addresses rather than native
        JIT pointer-slot storage. This method walks positional arguments and
        keyword arguments using ``_pointer_address_arg_specs`` and
        ``_convert_python_pointer_arg``. ``name_to_index`` maps keyword names
        back to the signature slot whose compile-time spec controls conversion.
        It also runs ``_tvm_ffi_wrapped_arg_specs`` through
        ``_convert_python_tvm_ffi_wrapped_arg`` to wrap any argument whose
        type is registered in ``_TVM_FFI_ARG_WRAPPERS`` (including ones nested
        in lists/tuples) -- e.g. a CUDA event handle, since TVM FFI's own
        marshaling has no CUevent support to begin with (unlike ``CUstream``,
        which it special-cases). A registered type is never pointer-shaped, so
        running both conversions on the same slot is safe: the pointer pass is
        always a no-op on it.

        Returns the original ``args`` and ``kwargs`` objects when nothing
        changed. If any conversion happens, returns a new positional tuple and,
        only when needed, a copied kwargs dict. Sequence shapes are preserved
        only when runtime list/tuple lengths match the compile-time arguments;
        a mismatched or unsupported value is left unchanged. Negative pointer
        addresses raise ``DSLRuntimeError``.
        """
        if not self.args_require_tvm_ffi_conversion:
            return args, kwargs

        converted_args = list(args)
        changed = False
        positional_count = min(len(converted_args), self._meta.arg_count)
        for index in range(positional_count):
            converted, did_convert = _convert_python_pointer_arg(
                converted_args[index],
                self._pointer_address_arg_specs[index],
                for_tvm_ffi=True,
            )
            if did_convert:
                converted_args[index] = converted
                changed = True

            converted, did_convert = _convert_python_tvm_ffi_wrapped_arg(
                converted_args[index], self._tvm_ffi_wrapped_arg_specs[index]
            )
            if did_convert:
                converted_args[index] = converted
                changed = True

        converted_kwargs = kwargs
        for name, value in kwargs.items():
            kw_index = self._meta.name_to_index.get(name)
            if kw_index is None or kw_index >= len(self._pointer_address_arg_specs):
                continue
            converted, did_convert = _convert_python_pointer_arg(
                value,
                self._pointer_address_arg_specs[kw_index],
                for_tvm_ffi=True,
            )
            if did_convert:
                if converted_kwargs is kwargs:
                    converted_kwargs = dict(kwargs)
                converted_kwargs[name] = converted
                changed = True
                value = converted

            converted, did_convert = _convert_python_tvm_ffi_wrapped_arg(
                value, self._tvm_ffi_wrapped_arg_specs[kw_index]
            )
            if did_convert:
                if converted_kwargs is kwargs:
                    converted_kwargs = dict(kwargs)
                converted_kwargs[name] = converted
                changed = True

        if not changed:
            return args, kwargs
        return tuple(converted_args), converted_kwargs

    def _build_meta(self) -> ArgMeta:
        """
        Precompute metadata for the fast-path execution.
        This metadata is static per function signature.
        """
        sig = self.signature

        pos_names = []
        kwonly_names = []
        annotated_types = []
        numeric_flags = []
        name_to_index = {}
        pos_defaults = []
        kwonly_defaults = []

        for name, param in sig.parameters.items():
            if param.kind == inspect.Parameter.KEYWORD_ONLY:
                kwonly_names.append(name)
                if param.default is not inspect.Parameter.empty:
                    kwonly_defaults.append(param.default)
                else:
                    kwonly_defaults.append(self._missing)
            else:
                pos_names.append(name)
                if param.default is not inspect.Parameter.empty:
                    pos_defaults.append(param.default)
                else:
                    pos_defaults.append(self._missing)
            annotated_types.append(
                param.annotation
                if param.annotation is not inspect.Parameter.empty
                else None
            )
            numeric_flags.append(isinstance(param.annotation, t.NumericMeta))
            name_to_index[name] = len(pos_names) + len(kwonly_names) - 1

        return ArgMeta(
            pos_names=pos_names,
            kwonly_names=kwonly_names,
            all_names=pos_names + kwonly_names,
            annotated_types=annotated_types,
            numeric_flags=numeric_flags,
            name_to_index=name_to_index,
            pos_defaults=pos_defaults,
            kwonly_defaults=kwonly_defaults,
            arg_count=len(pos_names) + len(kwonly_names),
        )

    def get_rectified_args(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> list[Any]:
        """
        This function is used to rectify the args and kwargs to a final runtime argument list according to the args_spec.
        """
        pos_count = len(self._meta.pos_names)
        if len(args) > pos_count:
            raise DSLUserCodeError(
                DiagId.CALL_TOO_MANY_ARGS,
                expected=len(self._meta.pos_names),
                provided=len(args),
            )

        # Start with every slot marked missing, we overwrite as values/defaults bind
        rectified = [self._missing] * self._meta.arg_count
        pos_len = len(args)

        # Fill positional slots with the values from the caller
        rectified[:pos_len] = args

        # Fill positional slots the caller skipped with the defaults
        for i in range(pos_len, pos_count):
            default = self._meta.pos_defaults[i]
            if default is not self._missing:
                rectified[i] = default

        # Fill keyword-only slots with the defaults before user kwargs
        for j, default in enumerate(self._meta.kwonly_defaults):
            idx = pos_count + j
            if default is not self._missing:
                rectified[idx] = default

        # Fill keyword slots with the values from the caller
        for name, value in kwargs.items():
            idx = self._meta.name_to_index.get(name)  # type: ignore[assignment]
            if idx is None:
                raise DSLUserCodeError(
                    DiagId.CALL_UNEXPECTED_KWARG,
                    argument_name=name,
                )
            if idx < pos_len:
                raise DSLUserCodeError(
                    DiagId.CALL_DUPLICATE_ARGUMENT,
                    argument_name=name,
                )
            rectified[idx] = value

        if self._missing in rectified:
            missing_args = [
                name
                for i, name in enumerate(self._meta.all_names)
                if rectified[i] is self._missing
            ]
            raise DSLUserCodeError(
                DiagId.CALL_MISSING_ARGS,
                missing=missing_args,
            )

        return rectified

    def bound_call_arguments(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> dict[str, Any]:
        """THIS call's launch binding as name->value facts: the same tail-arg
        slice and rectification ``_generate_execution_args`` performs, keyed
        by the filtered runtime signature's parameter names."""
        n = self._meta.arg_count
        head = args[:n] if len(args) > n else args
        if not kwargs and len(head) == n:
            input_args: Sequence[Any] = head
        else:
            input_args = self.get_rectified_args(head, kwargs)
        return dict(zip(self._meta.all_names, input_args))

    def generate_execution_args(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> tuple[list[Any], list[Any]]:
        """
        This function is the prune version of `generate_mlir_function_types` which only generates execution args
        to get rid of mlir context.
        """
        return self._generate_execution_args(args, kwargs)

    @staticmethod
    def _adapt_and_get_c_pointers(
        arg: Any, cache: dict[type, Any], adapted_args: list[Any]
    ) -> list[ctypes.c_void_p]:
        """Resolve, apply, and marshal an adapter in the active scope."""
        arg_type = type(arg)
        adapter = cache.get(arg_type)
        if adapter is None:
            adapter = JitArgAdapterRegistry.get_registered_adapter(arg)
            if adapter is not None:
                cache[arg_type] = adapter

        if adapter is not None:
            arg = adapter(arg)
            adapted_args.append(arg)

        return get_c_pointers(arg)

    def _generate_execution_args(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> tuple[list[Any], list[Any]]:
        n = self._meta.arg_count
        extra_args = args[n:] if len(args) > n else ()
        args = args[:n] if len(args) > n else args

        exe_arg_chunks: list[list[ctypes.c_void_p] | None] = [None] * n

        adapted_args = []
        tls = self._tls
        adapter_caches = getattr(tls, "adapter_caches", None)
        if adapter_caches is None:
            adapter_caches = [dict() for _ in range(n)]
            tls.adapter_caches = adapter_caches

        input_args: Sequence[Any]
        if not kwargs and len(args) == n:
            input_args = args
        else:
            input_args = self.get_rectified_args(args, kwargs)

        def _fill_all_args() -> None:
            for index, arg in enumerate(input_args):
                pointer_arg, is_pointer_address = _convert_python_pointer_arg(
                    arg, self._pointer_address_arg_specs[index]
                )
                if is_pointer_address:
                    adapted_args.append(pointer_arg)
                    exe_arg_chunks[index] = get_c_pointers(pointer_arg)
                    continue

                cptr_method = getattr(arg, "__c_pointers__", None)
                if cptr_method is not None:
                    exe_arg_chunks[index] = cptr_method()
                    continue

                if self._meta.numeric_flags[index]:
                    arg = t.cast(arg, self._meta.annotated_types[index])  # type: ignore[arg-type]
                    exe_arg_chunks[index] = get_c_pointers(arg)
                else:
                    cache = adapter_caches[index]
                    exe_arg_chunks[index] = self._adapt_and_get_c_pointers(
                        arg, cache, adapted_args
                    )

        if self._full_arg_check:
            def _validate_and_fill() -> None:
                self._validate_args_full(input_args)
                _fill_all_args()

            JitArgAdapterRegistry.call_with_scope(
                self._jit_arg_adapter_scope, _validate_and_fill
            )
        else:
            JitArgAdapterRegistry.call_with_scope(
                self._jit_arg_adapter_scope, _fill_all_args
            )

        exe_args = [p for chunk in exe_arg_chunks for p in chunk]  # type: ignore[union-attr]

        # Insert extra auxiliary arguments if any.
        for arg in extra_args:
            cptr_method = getattr(arg, "__c_pointers__", None)
            if cptr_method is not None:
                exe_args.extend(cptr_method())
            else:
                address = (
                    _python_pointer_address(arg) if _is_ctypes_pointer(arg) else None
                )
                if address is None:
                    exe_args.append(arg)
                else:
                    pointer_arg = _RuntimePointerArg(address)
                    adapted_args.append(pointer_arg)
                    exe_args.extend(pointer_arg.__c_pointers__())

        return exe_args, adapted_args

    def _arg_marshals_to_pointers(self, arg: Any, spec: PointerAddressArgSpec) -> bool:
        """Whether ``arg`` will contribute at least one C pointer at launch.

        Mirrors the marshalling decisions in ``generate_execution_args``:
        pointer-address slots, ``__c_pointers__`` providers, registered JIT
        argument adapters, and (recursively) sequences. An argument that
        matches none of these is silently dropped by ``get_c_pointers`` (it
        returns ``[]``), so the kernel would receive the wrong arguments.
        """
        # Pointer-address slot: converted to a _RuntimePointerArg when the value
        # carries a pointer address (raw int / ctypes pointer / nullptr marker,
        # which _python_pointer_address already reports). When it does not,
        # generate_execution_args falls through to the branches below, so we do
        # too rather than rejecting a value that still marshals.
        if spec is True and _python_pointer_address(arg) is not None:
            return True
        if hasattr(arg, "__c_pointers__"):
            return True
        try:
            if JitArgAdapterRegistry.get_registered_adapter(arg) is not None:
                return True
        except Exception:
            # Classification is best-effort; if adapter lookup itself trips,
            # defer to the normal launch path rather than raising here.
            return True
        if isinstance(arg, (list, tuple)):
            if isinstance(spec, (list, tuple)) and len(spec) == len(arg):
                return all(
                    self._arg_marshals_to_pointers(
                        item, cast(PointerAddressArgSpec, item_spec)
                    )
                    for item, item_spec in zip(arg, spec)
                )
            return all(self._arg_marshals_to_pointers(item, None) for item in arg)
        return False

    def _validate_args_full(self, input_args: Sequence[Any]) -> None:
        """Thorough per-argument validation, run when debugging mode is ON.

        The normal launch path skips these checks to minimize overhead and
        trusts the caller to pass well-formed arguments. When debugging mode is
        ON we instead validate each argument against the recorded specs and
        raise a precise error rather than silently mis-marshalling (an argument
        that yields zero C pointers) or crashing inside the C call.

        Note: mismatched runtime sequence lengths are intentionally tolerated
        (see the module docstring) and are not flagged here.
        """
        meta = self._meta
        for index, arg in enumerate(input_args):
            name = meta.all_names[index] if index < len(meta.all_names) else f"#{index}"
            spec = self._pointer_address_arg_specs[index]

            # A parameter compiled with `None` was baked in as a constexpr, so `None` is the only value
            # it can take, and marshalling it to zero C pointers is correct.
            compiled_with_none = self._compiled_with_none[index]
            if compiled_with_none is True:
                if arg is not None:
                    raise DSLUserCodeError(
                        DiagId.ARG_CONSTEXPR_MISMATCH,
                        arg_name=name,
                        arg_type=type(arg).__name__,
                        context={"position": index},
                    )
                continue

            # Skip validation if not recorded.
            if arg is None and compiled_with_none == "unknown":
                continue
            # Numeric scalars must be number-like so the later t.cast succeeds;
            # only reject clearly non-numeric values to avoid false positives on
            # the DSL's own numeric wrapper types.
            if meta.numeric_flags[index]:
                if arg is None or isinstance(arg, (str, bytes, list, tuple, dict, set)):
                    raise DSLUserCodeError(
                        DiagId.ARG_NOT_NUMERIC,
                        arg_name=name,
                        arg_type=type(arg).__name__,
                        context={"position": index},
                    )
                continue

            if not self._arg_marshals_to_pointers(arg, spec):
                raise DSLUserCodeError(
                    DiagId.ARG_NOT_MARSHALABLE,
                    arg_name=name,
                    arg_type=type(arg).__name__,
                    context={"position": index},
                )

    def get_kwargs_wrapper_spec(
        self, exclude_arg_names: Sequence[str] = ()
    ) -> KwargsWrapperSpec:
        """
        This function is used to get the kwargs wrapper spec from the original signature.
        """
        excluded_arg_names = set(exclude_arg_names)
        sig = self.original_signature

        arg_names = []
        arg_defaults = []
        kwonly_names = []
        kwonly_defaults = {}

        for i, (name, param) in enumerate(sig.parameters.items()):
            # We don't want *args or **kwargs to be included in the
            # KwargsWrapperSpec, so skip them here. Including them
            # breaks functions that use *args or **kwargs.
            if param.kind in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            ):
                continue
            is_kwonly = param.kind == inspect.Parameter.KEYWORD_ONLY
            annotation = param.annotation
            if (
                is_arg_annotation_constexpr(annotation, name, i, None)
                or name in excluded_arg_names
            ):
                continue
            arg_names.append(name) if not is_kwonly else kwonly_names.append(name)
            if param.default is not inspect.Parameter.empty:
                if is_kwonly:
                    kwonly_defaults[name] = param.default
                else:
                    arg_defaults.append(param.default)

        return KwargsWrapperSpec(
            arg_names=arg_names,
            arg_defaults=tuple(arg_defaults),
            kwonly_names=kwonly_names,
            kwonly_defaults=kwonly_defaults,
        )

    def get_rectified_args_from_original_args(
        self, full_args: Sequence[Any], full_kwargs: dict[str, Any]
    ) -> tuple[Any]:
        """
        This function is used to rectify the original arguments to the runtime
        arguments that matched the original signature.

        :param full_args: The original full arguments to filter.
        :param full_kwargs: The original full keyword arguments to filter.
        :return: The filtered arguments and keyword arguments.
        """
        sig = self.original_signature
        try:
            bound_args = sig.bind_partial(*full_args, **full_kwargs)
            bound_args.apply_defaults()
        except Exception as e:
            raise DSLRuntimeError(
                "failed to bind arguments to function signature",
                cause=e,
            )

        # Filter out the constexpr arguments
        for i, (name, param) in enumerate(sig.parameters.items()):
            if is_arg_annotation_constexpr(param.annotation, name, i, None):
                bound_args.arguments.pop(name)
                continue

        # Once the constexpr arguments are filtered out, we need to convert the bound arguments to the signature's type.
        bound_args = inspect.BoundArguments(self.signature, bound_args.arguments)
        runtime_args = bound_args.args
        runtime_kwargs = bound_args.kwargs

        pos_count = sum(
            1
            for param in self.signature.parameters.values()
            if param.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        )
        kw_count = sum(
            1
            for param in self.signature.parameters.values()
            if param.kind == inspect.Parameter.KEYWORD_ONLY
        )

        if len(runtime_args) != pos_count or len(runtime_kwargs) != kw_count:
            raise DSLUserCodeError(
                DiagId.CALL_SIGNATURE_MISMATCH,
                provided=len(runtime_args),
                provided_kw=len(runtime_kwargs),
            )

        return runtime_args + tuple(runtime_kwargs.values())

    def filter_runtime_signature(self, sig: inspect.Signature) -> inspect.Signature:
        filtered_params = []
        for i, (name, param) in enumerate(sig.parameters.items()):
            if param.kind in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            ):
                filtered_params.append(param)
                continue

            annotation = param.annotation

            if is_arg_annotation_constexpr(annotation, name, i, None):
                continue

            filtered_params.append(param)

        return sig.replace(parameters=filtered_params)

    def get_constexpr_args(self) -> list[dict[str, Any]]:
        """
        This function returns the constexpr args that have been pruned from the original function signature.
        The return type is a list of dicts, each dict contains the argument index (argument_index) and argument name (argument_name).

        :return: list of dicts, each dict contains the argument index (argument_index) and argument name (argument_name).
        :rtype: list[dict[str, int | str | None]]
        """
        if self.original_signature is None:
            return list()

        constexpr_args = list()
        for i, (name, param) in enumerate(self.original_signature.parameters.items()):
            if name not in self.signature.parameters.keys():
                constexpr_args.append({"argument_index": i, "argument_name": name})
        return constexpr_args


# Callbacks invoked with a library handle (int) right before that CUDA library
# is unloaded. External runtimes that registered the library (e.g. NVSHMEM)
# hook in here to drop their references while the handle is still valid.
_library_unload_callbacks: list[Callable[[int], None]] = []


def register_library_unload_callback(
    callback: Callable[[int], None],
) -> Callable[[int], None]:
    """Register a callback invoked with the CUlibrary handle (int) right
    before the DSL unloads that library. Callbacks may run on any thread,
    must be idempotent, and exceptions they raise are logged and ignored.
    Returns the callback so it can be used as a decorator."""
    _library_unload_callbacks.append(callback)
    return callback


def unregister_library_unload_callback(callback: Callable[[int], None]) -> None:
    """Remove a registered unload callback; unknown callbacks are ignored."""
    try:
        _library_unload_callbacks.remove(callback)
    except ValueError:
        pass


def _notify_library_unload(handle: int) -> None:
    for callback in list(_library_unload_callbacks):
        try:
            callback(handle)
        except Exception:
            log().warning(
                f"library unload callback {callback!r} raised for handle "
                f"{handle:#x}; continuing"
            )


class JitExecuteContext:
    """Holds device specific context for execution."""

    def __init__(
        self,
        module: "JitModule",
        kernel_fns: list[Any] | None = None,
        context: cuda_helpers.DevicePrimaryContext | None = None,
    ) -> None:
        if kernel_fns is None:
            kernel_fns = []
        self.module = module
        self.kernel_functions: list[Any] = kernel_fns
        self.kernel_functions_ptrs = [ctypes.c_void_p(k.getPtr()) for k in kernel_fns]
        self.context = context


class JitModule:
    """Holds the execution engine and cuda modules."""

    def __init__(
        self,
        engine: Any,
        capi_func: Any,
        execution_args: ExecutionArgs,
        modules: list[CudaModuleAndKernel],
    ) -> None:
        self.engine = engine
        self.capi_func = capi_func
        self.execution_args = execution_args
        self.cuda_modules = modules
        self._unloaded = False

    def get_device_execute_context(self, device: Any = None) -> JitExecuteContext:
        if self._unloaded:
            raise RuntimeError(f"Can not get executor for unloaded module.")

        # Host only code no need to setup kernels
        if not self.cuda_modules:
            return JitExecuteContext(self)

        # We need a device at this point so get one if not provided.
        if device is None:
            device = cuda_helpers.get_current_device()
        elif isinstance(device, int):
            device = cuda_helpers.get_device(device)

        # Activate a primary context for the device:
        context = cuda_helpers.DevicePrimaryContext(device)

        # Get kernel functions from the kernels
        kernel_fns = []
        for m in self.cuda_modules:
            fn = cuda_helpers.get_function_from_kernel(m.kernel)
            kernel_fns.append(fn)

            # Set attributes for the kernel function
            for attr, val in m.attrs.items():
                cuda_helpers.set_kernel_attribute(fn, attr, val)

        # This instance will "own" a reference to the primary device context.
        # It will release the the reference once its no longer alive or
        # an explicit call to unload is made.
        #
        # The default module loading mode is CU_MODULE_LAZY_LOADING so
        # the module will not be loaded to the device until the first call
        # to execute it. # This can be modified using CUDA_MODULE_LOADING
        # environment variable.
        return JitExecuteContext(self, kernel_fns, context)

    @with_dsl_lock
    def unload(self) -> None:
        try:
            for m in set([m.cuda_module for m in self.cuda_modules]):
                # Notify subscribers (e.g. NVSHMEM interop) while the handle is
                # still valid so they can drop their references first.
                _notify_library_unload(int(m))
                cuda_helpers.unload_library(m)
            self.cuda_modules.clear()
        except Exception:
            pass
        finally:
            self._unloaded = True

    def __del__(self) -> None:
        # At interpreter shutdown leave libraries to the driver: unload
        # callbacks and driver calls are not safe during teardown.
        if not sys.is_finalizing():
            self.unload()


def _pyir_validate_spec_reentry(
    spec: "tuple | None",
    execution_args: "ExecutionArgs | None",
    args: tuple,
    kwargs: dict,
) -> None:
    """Lazy hook into the F-SPEC re-entry engine (pyir_spec); a handle with
    no sealed spec never imports the engine."""
    if spec is None:
        return
    from .pyir_spec import _pyir_validate_spec_reentry as _validate

    _validate(spec, execution_args, args, kwargs)


def _make_scalar_cell(kind: int) -> Any:
    """Allocate a single ctypes cell for a fast-packed scalar argument."""
    if kind == _SCALAR_INT8:
        return ctypes.c_int8()
    if kind == _SCALAR_INT16:
        return ctypes.c_int16()
    if kind == _SCALAR_INT32:
        return ctypes.c_int32()
    if kind == _SCALAR_INT64:
        return ctypes.c_int64()
    if kind == _SCALAR_UINT8:
        return ctypes.c_uint8()
    if kind == _SCALAR_UINT16:
        return ctypes.c_uint16()
    if kind == _SCALAR_UINT32:
        return ctypes.c_uint32()
    if kind == _SCALAR_UINT64:
        return ctypes.c_uint64()
    if kind == _SCALAR_FLOAT32:
        return ctypes.c_float()
    if kind == _SCALAR_FLOAT64:
        return ctypes.c_double()
    if kind == _SCALAR_BOOL:
        return ctypes.c_uint8()
    raise ValueError(f"Unsupported scalar kind: {kind}")


def _check_auto_leading_dim(
    strides: Sequence[int],
    shape: Sequence[int],
    expected_mask: tuple[int, ...],
) -> bool:
    """Match DLTensorWrapper.mark_layout_dynamic(None) stride-mask deduction."""
    unit_mode = -1
    for d, st in enumerate(strides):
        if st == 1:
            if unit_mode == -1:
                unit_mode = d
            else:
                unit_mode = -2
                break
    if unit_mode == -2:
        for d, (st, sh) in enumerate(zip(strides, shape)):
            if st == 1 and sh > 1:
                if unit_mode == -2:
                    unit_mode = d
                else:
                    return False
        if unit_mode == -2:
            return False
    if unit_mode >= 0:
        for d, st in enumerate(strides):
            if d == unit_mode or st == 0:
                if expected_mask[d] != 0:
                    return False
            elif expected_mask[d] != 1:
                return False
    else:
        for m in expected_mask:
            if m != 1:
                return False
    return True


def _make_memref_slot_packer(
    spec: tuple[Any, ...],
    buf: Any,
    packed_args: Any,
    slot_idx: int,
    torch_tensor_type: type,
    runtime_tensor_type: type,
) -> Callable[[Any], bool]:
    """Build a tight per-slot packer for flat dynamic/static runtime _Tensor slots."""
    (
        _,
        expected_torch_dtype,
        device_type,
        rank,
        stride_is_32bit,
        dyn_shape_indices,
        dyn_stride_indices,
        dyn_shape_u32_offsets,
        dyn_stride_u32_offsets,
        _,
        layout_mode,
        leading_dim,
        expected_dyn_stride_mask,
        expected_static_shape,
        expected_static_stride,
        compact_mode,
        compact_stride_order,
        compact_divisibility,
    ) = spec
    is_cuda = device_type == "cuda"
    st_lo = _I32_MIN if stride_is_32bit else _I64_MIN
    st_hi = _I32_MAX if stride_is_32bit else _I64_MAX

    # Struct-backed fast descriptor buffer for all-dynamic-shape layouts where
    # ctypes.Structure writes data_ptr/shapes/strides directly in C.
    s_buf: Any = None
    d_field_names: tuple[str, ...] = ()
    if layout_mode != "static" and len(dyn_shape_indices) == rank:
        struct_cls = _memref_struct_type(
            rank, len(dyn_stride_indices), stride_is_32bit
        )
        s_buf = struct_cls.from_buffer(buf)
        d_field_names = tuple(f"d{j}" for j in range(len(dyn_stride_indices)))

    def _write_fields(
        ptr: int, shape: Sequence[int], strides: Sequence[int]
    ) -> bool:
        if s_buf is not None:
            s_buf.data_ptr = ptr
            for k, fname in enumerate(_SHAPE_FIELD_NAMES[rank]):
                v = shape[k]
                if v < 0 or v > _I32_MAX:
                    return False
                setattr(s_buf, fname, v)
            for d, fname in zip(dyn_stride_indices, d_field_names):
                st = strides[d]
                if st < st_lo or st > st_hi:
                    return False
                setattr(s_buf, fname, st)
            return True
        return _write_flat_memref_u32(
            buf,
            ptr,
            dyn_shape_indices,
            dyn_stride_indices,
            dyn_shape_u32_offsets,
            dyn_stride_u32_offsets,
            stride_is_32bit,
            shape,
            strides,
        )

    def _pack_runtime_tensor(arg: Any) -> bool:
        cptrs = arg.__c_pointers__()
        if len(cptrs) != 1:
            return False
        packed_args[slot_idx] = cptrs[0]
        return True

    if layout_mode == "static":
        c_u64_buf = ctypes.c_uint64.from_buffer(buf)

        def _pack_static(arg: Any) -> bool:
            arg_type = type(arg)
            if arg_type is torch_tensor_type:
                if (
                    arg.dtype is not expected_torch_dtype
                    or arg.ndim != rank
                    or (not arg.is_cuda if is_cuda else not arg.is_cpu)
                    or arg.is_conj()
                    or arg.is_neg()
                ):
                    return False
                if (
                    arg.shape != expected_static_shape
                    or arg.stride() != expected_static_stride
                ):
                    return False
                c_u64_buf.value = arg.data_ptr()
                return True
            return arg_type is runtime_tensor_type and _pack_runtime_tensor(arg)

        return _pack_static

    if layout_mode == "layout_dynamic":
        if leading_dim is None:
            # Unrolled hot path for 2D row-major/col-major dynamic layouts.
            if s_buf is not None and rank == 2:
                m0, m1 = expected_dyn_stride_mask
                d0_idx = dyn_stride_indices[0] if dyn_stride_indices else -1
                n_st = len(dyn_stride_indices)

                def _pack_2d_auto(arg: Any) -> bool:
                    arg_type = type(arg)
                    if arg_type is torch_tensor_type:
                        if (
                            arg.dtype is not expected_torch_dtype
                            or arg.ndim != 2
                            or (not arg.is_cuda if is_cuda else not arg.is_cpu)
                            or arg.is_conj()
                            or arg.is_neg()
                        ):
                            return False
                        st0, st1 = arg.stride()
                        if st1 == 1:
                            if m1 != 0 or (st0 == 0 and m0 != 0) or (st0 != 0 and m0 != 1):
                                return False
                        elif st0 == 1:
                            if m0 != 0 or (st1 == 0 and m1 != 0) or (st1 != 0 and m1 != 1):
                                return False
                        elif m0 != 1 or m1 != 1:
                            return False
                        sh0, sh1 = arg.shape
                        if sh0 < 0 or sh0 > _I32_MAX or sh1 < 0 or sh1 > _I32_MAX:
                            return False
                        s_buf.data_ptr = arg.data_ptr()
                        s_buf.s0 = sh0
                        s_buf.s1 = sh1
                        if n_st == 1:
                            st = st0 if d0_idx == 0 else st1
                            if st < st_lo or st > st_hi:
                                return False
                            s_buf.d0 = st
                        elif n_st == 2:
                            if (
                                st0 < st_lo
                                or st0 > st_hi
                                or st1 < st_lo
                                or st1 > st_hi
                            ):
                                return False
                            s_buf.d0 = st0
                            s_buf.d1 = st1
                        return True
                    return arg_type is runtime_tensor_type and _pack_runtime_tensor(arg)

                return _pack_2d_auto

            def _pack_layout_auto(arg: Any) -> bool:
                arg_type = type(arg)
                if arg_type is torch_tensor_type:
                    if (
                        arg.dtype is not expected_torch_dtype
                        or arg.ndim != rank
                        or (not arg.is_cuda if is_cuda else not arg.is_cpu)
                        or arg.is_conj()
                        or arg.is_neg()
                    ):
                        return False
                    strides = arg.stride()
                    shape = arg.shape
                    if not _check_auto_leading_dim(
                        strides, shape, expected_dyn_stride_mask
                    ):
                        return False
                    return _write_fields(arg.data_ptr(), shape, strides)
                return arg_type is runtime_tensor_type and _pack_runtime_tensor(arg)

            return _pack_layout_auto

        def _pack_layout_fixed(arg: Any) -> bool:
            arg_type = type(arg)
            if arg_type is torch_tensor_type:
                if (
                    arg.dtype is not expected_torch_dtype
                    or arg.ndim != rank
                    or (not arg.is_cuda if is_cuda else not arg.is_cpu)
                    or arg.is_conj()
                    or arg.is_neg()
                ):
                    return False
                strides = arg.stride()
                if (
                    strides[leading_dim] != 1
                    or expected_dyn_stride_mask[leading_dim] != 0
                ):
                    return False
                return _write_fields(arg.data_ptr(), arg.shape, strides)
            return arg_type is runtime_tensor_type and _pack_runtime_tensor(arg)

        return _pack_layout_fixed

    # compact_shape_dynamic
    static_dims = tuple(
        (d, expected_static_shape[d])
        for d in range(rank)
        if d not in dyn_shape_indices
    )

    def _pack_compact(arg: Any) -> bool:
        arg_type = type(arg)
        if arg_type is torch_tensor_type:
            if (
                arg.dtype is not expected_torch_dtype
                or arg.ndim != rank
                or (not arg.is_cuda if is_cuda else not arg.is_cpu)
                or arg.is_conj()
                or arg.is_neg()
            ):
                return False
            shape = arg.shape
            if compact_divisibility > 1 and (
                shape[compact_mode] % compact_divisibility
            ) != 0:
                return False
            for sh in shape:
                if sh == 0:
                    return False
            for d, expected_s in static_dims:
                if shape[d] != expected_s:
                    return False
            strides = arg.stride()
            expected_st = 1
            for d in compact_stride_order:  # type: ignore[union-attr]
                if strides[d] != expected_st:
                    return False
                expected_st *= shape[d]
            return _write_fields(arg.data_ptr(), shape, strides)
        return arg_type is runtime_tensor_type and _pack_runtime_tensor(arg)

    return _pack_compact


_SHAPE_FIELD_NAMES: dict[int, tuple[str, ...]] = {
    r: tuple(f"s{k}" for k in range(r)) for r in range(1, 9)
}


def _make_slot_packer(
    spec: tuple[Any, ...],
    buf: Any,
    packed_args: Any,
    slot_idx: int,
    torch_tensor_type: type | None,
    runtime_tensor_type: type | None,
) -> Callable[[Any], bool]:
    """Build a tight per-slot packer closure for the compiled launch fast path."""
    kind = spec[0]
    if kind == _TORCH_MEMREF_KIND:
        assert torch_tensor_type is not None and runtime_tensor_type is not None
        return _make_memref_slot_packer(
            spec, buf, packed_args, slot_idx, torch_tensor_type, runtime_tensor_type
        )

    if kind == _CUDA_HANDLE_KIND:
        handle_type = spec[1]

        def _pack_handle(arg: Any) -> bool:
            if type(arg) is not handle_type:
                return False
            packed_args[slot_idx] = arg.getPtr()
            return True

        return _pack_handle

    if kind == _DIRECT_CPTR_KIND:
        expected_type = spec[1]

        def _pack_direct_cptr(arg: Any) -> bool:
            if type(arg) is not expected_type:
                return False
            cptrs = arg.__c_pointers__()
            if len(cptrs) != 1:
                return False
            packed_args[slot_idx] = cptrs[0]
            return True

        return _pack_direct_cptr

    # Scalar numeric kinds
    cell = buf
    if kind == _SCALAR_INT32:
        def _pack_i32(arg: Any) -> bool:
            if type(arg) is int and _I32_MIN <= arg <= _I32_MAX:
                cell.value = arg
                return True
            return False

        return _pack_i32
    if kind == _SCALAR_FLOAT32 or kind == _SCALAR_FLOAT64:
        def _pack_float(arg: Any) -> bool:
            if type(arg) is float:
                cell.value = arg
                return True
            return False

        return _pack_float
    if kind == _SCALAR_INT64:
        def _pack_i64(arg: Any) -> bool:
            if type(arg) is int and _I64_MIN <= arg <= _I64_MAX:
                cell.value = arg
                return True
            return False

        return _pack_i64
    if kind == _SCALAR_BOOL:
        def _pack_bool(arg: Any) -> bool:
            if type(arg) is bool:
                cell.value = 1 if arg else 0
                return True
            return False

        return _pack_bool

    min_val, max_val = spec[1], spec[2]

    def _pack_other_scalar(arg: Any) -> bool:
        if type(arg) is not int or arg < min_val:
            return False
        if max_val >= 0 and arg > max_val:
            return False
        cell.value = arg
        return True

    return _pack_other_scalar


class JitExecutor:
    """An executable function that can be called to launch a device kernel.

    JitExecutor is tired to a specific device context and should only be called
    in a context on that device.
    """

    def __init__(
        self,
        jit_module: JitModule | Any,
        exec_context: JitExecuteContext | None,
        jit_time_profiling: bool,
        spec: "tuple | None" = None,
    ) -> None:
        # JitExecutor will keep JitCompiledFunction alive so that the underlying
        # ExecutionEngine and module data is not discarded until runtime callables
        # are garbage collected.
        self.jit_module = jit_module
        self.exec_context = exec_context
        # F-SPEC: (record, complete, entry_func, receiver) sealed by the trace that
        # produced this module; validated at every __call__ re-entry.
        self._pyir_spec = spec
        self.profiler = timer(enable=jit_time_profiling) if jit_time_profiling else None

        # Get the cuda result type from the capi function.
        # This is only set to i32 if CudaDialectJitModule is used. The status
        # slot itself is allocated per thread (see ``cuda_result``): its address
        # is baked into the packed arguments, so a slot shared between threads
        # would let one launch read the status written by another.
        self._cuda_result_type = self.jit_module.capi_func.restype
        self._has_cuda_result = self._cuda_result_type is not None

        if jit_time_profiling:
            self._get_invoke_packed_args_func = self.profiler(  # type: ignore[misc]
                type(self)._get_invoke_packed_args
            )
            self.capi_func = self.profiler(self.jit_module.capi_func)  # type: ignore[misc]
        else:
            self._get_invoke_packed_args_func = type(self)._get_invoke_packed_args
            self.capi_func = self.jit_module.capi_func

        # Pre-compute packed args metadata
        self._num_extra_args = 0
        if self._has_cuda_result:
            self._num_extra_args += 1
        self._kernel_ptrs: list[ctypes.c_void_p] | None
        if self.exec_context is not None:
            self._kernel_ptrs = self.exec_context.kernel_functions_ptrs
            self._num_extra_args += len(self._kernel_ptrs)
        else:
            self._kernel_ptrs = None
        self._tls = threading.local()
        self._fast_launch: Callable[[tuple[Any, ...]], Any] | None = (
            self._build_fast_launch()
        )

    def _build_fast_launch(self) -> Callable[[tuple[Any, ...]], Any] | None:
        """Build a zero-allocation thread-local fast launch closure if eligible."""
        if self.profiler is not None or self._pyir_spec is not None:
            return None
        if (
            self._get_invoke_packed_args_func is not type(self)._get_invoke_packed_args
            or type(self)._get_invoke_packed_args is not JitExecutor._get_invoke_packed_args
            or type(self).run_compiled_program is not JitExecutor.run_compiled_program
        ):
            return None
        execution_args = getattr(self.jit_module, "execution_args", None)
        if execution_args is None or not execution_args.can_use_fast_launch():
            return None
        if (
            type(execution_args).generate_execution_args
            is not ExecutionArgs.generate_execution_args
            or type(execution_args)._generate_execution_args
            is not ExecutionArgs._generate_execution_args
        ):
            return None
        if getattr(self.jit_module, "total_added_arguments", 0) != 0:
            return None

        specs = tuple(execution_args._fast_slot_specs)
        has_torch_memref = any(s[0] == _TORCH_MEMREF_KIND for s in specs)
        torch_tensor_type: type | None = None
        runtime_tensor_type: type | None = None
        if has_torch_memref:
            import torch

            cute_runtime_mod = sys.modules.get("cutlass.cute.runtime")
            if cute_runtime_mod is None:
                return None
            runtime_tensor_type = getattr(cute_runtime_mod, "_Tensor", None)
            if runtime_tensor_type is None:
                return None
            torch_tensor_type = torch.Tensor

        executor = self

        def _get_thread_state() -> tuple[Any, Any, tuple[Callable[[Any], bool], ...]]:
            state = getattr(executor._tls, "fast_state", None)
            if state is not None:
                return state
            n_base = len(specs)
            total_args = n_base + executor._num_extra_args
            packed = (ctypes.c_void_p * total_args)()
            cuda_res = executor.cuda_result
            idx = n_base
            if executor._has_cuda_result:
                packed[idx] = ctypes.addressof(cuda_res)
                idx += 1
            if executor._kernel_ptrs is not None:
                for ptr in executor._kernel_ptrs:
                    packed[idx] = ptr
                    idx += 1
            bufs: list[Any] = []
            packers: list[Callable[[Any], bool]] = []
            for slot_idx, slot_spec in enumerate(specs):
                kind = slot_spec[0]
                if kind == _TORCH_MEMREF_KIND:
                    buf = (ctypes.c_uint32 * slot_spec[9])()
                    packed[slot_idx] = ctypes.addressof(buf)
                    bufs.append(buf)
                    packers.append(
                        _make_slot_packer(
                            slot_spec,
                            buf,
                            packed,
                            slot_idx,
                            torch_tensor_type,
                            runtime_tensor_type,
                        )
                    )
                elif kind <= _SCALAR_BOOL:
                    cell = _make_scalar_cell(kind)
                    packed[slot_idx] = ctypes.addressof(cell)
                    bufs.append(cell)
                    packers.append(
                        _make_slot_packer(
                            slot_spec,
                            cell,
                            packed,
                            slot_idx,
                            torch_tensor_type,
                            runtime_tensor_type,
                        )
                    )
                else:
                    packers.append(
                        _make_slot_packer(
                            slot_spec,
                            None,
                            packed,
                            slot_idx,
                            torch_tensor_type,
                            runtime_tensor_type,
                        )
                    )
            state = (packed, cuda_res, tuple(packers))
            executor._tls.fast_state = state
            return state

        # Eagerly initialize current thread's fast state so subsequent launches
        # avoid extra initialization overhead.
        _get_thread_state()
        capi_func = self.capi_func
        has_cuda_result = self._has_cuda_result
        n_base = len(specs)

        if n_base <= 8:
            def _fast_call_unrolled(args: tuple[Any, ...]) -> Any:
                tls = executor._tls
                state = getattr(tls, "fast_state", None)
                if state is None:
                    state = _get_thread_state()
                packed, cuda_res, cur_packers = state
                for p, a in zip(cur_packers, args):
                    if not p(a):
                        return _FAST_PATH_FALLBACK
                capi_func(packed)
                if has_cuda_result:
                    error_code = cuda_res.value
                    if error_code == 0:
                        return error_code
                    raise cuda_helpers.create_cuda_runtime_error(
                        error_code, cuda_helpers.cudart.cudaError_t
                    )
                return None

            return _fast_call_unrolled

        def _fast_call(args: tuple[Any, ...]) -> Any:
            tls = executor._tls
            state = getattr(tls, "fast_state", None)
            if state is None:
                state = _get_thread_state()
            packed, cuda_res, cur_packers = state
            for idx, arg in enumerate(args):
                if not cur_packers[idx](arg):
                    return _FAST_PATH_FALLBACK
            capi_func(packed)
            if has_cuda_result:
                error_code = cuda_res.value
                if error_code == 0:
                    return error_code
                raise cuda_helpers.create_cuda_runtime_error(
                    error_code, cuda_helpers.cudart.cudaError_t
                )
            return None

        return _fast_call

    @property
    def cuda_result(self) -> Any:
        """The calling thread's CUDA status slot, or None for host-only modules.

        Each thread owns one slot for the lifetime of the executor. The slot
        is created on first use and its address is baked into that thread's
        packed arguments, so concurrent launches from different threads never
        share a status word.
        """
        if not self._has_cuda_result:
            return None
        tls = self._tls
        slot = getattr(tls, "cuda_result", None)
        if slot is None:
            slot = self._cuda_result_type()
            tls.cuda_result = slot
        return slot

    # Assume each execution args has type `c_void_p` to reduce the overhead of `ctypes.cast`.
    def _get_invoke_packed_args(
        self, exe_args: list[Any]
    ) -> ctypes.Array[ctypes.c_void_p]:
        # Pre-calculate sizes once during init and cache
        num_base_args = len(exe_args)
        total_args = num_base_args + self._num_extra_args

        # Re-use packed args buffer if possible
        tls = self._tls
        packed_args = getattr(tls, "packed_args", None)
        capacity = getattr(tls, "capacity", 0)

        if packed_args is None or capacity < total_args:
            packed_args = (ctypes.c_void_p * total_args)()
            tls.packed_args = packed_args
            tls.capacity = total_args

            idx = num_base_args
            if self._has_cuda_result:
                packed_args[idx] = ctypes.addressof(self.cuda_result)
                idx += 1
            if self._kernel_ptrs is not None:
                for ptr in self._kernel_ptrs:
                    packed_args[idx] = ptr
                    idx += 1

        for i in range(num_base_args):
            arg = exe_args[i]
            packed_args[i] = (
                arg if type(arg) is ctypes.c_void_p else ctypes.c_void_p(arg).value
            )

        return packed_args

    def generate_execution_args(
        self, *args: Any, **kwargs: Any
    ) -> tuple[list[Any], list[Any]]:
        return self.jit_module.execution_args.generate_execution_args(args, kwargs)

    def run_compiled_program(self, exe_args: list[Any]) -> int | None:
        try:
            packed_args = self._get_invoke_packed_args_func(self, exe_args)
            self.capi_func(packed_args)
            if not self._has_cuda_result:
                return None
            error_code = self._tls.cuda_result.value
            if error_code == 0:
                return error_code
            raise cuda_helpers.create_cuda_runtime_error(
                error_code, cuda_helpers.cudart.cudaError_t
            )
        except DSLCudaRuntimeError as e:
            raise e
        except Exception as e:
            raise DSLRuntimeError(f"💥💥💥 Runtime Crash 💥💥💥", cause=e)

    def __call__(self, *args: Any, **kwargs: Any) -> int | None:
        if self._pyir_spec is not None:
            _pyir_validate_spec_reentry(
                self._pyir_spec,
                getattr(self.jit_module, "execution_args", None),
                args,
                kwargs,
            )
        elif (
            not kwargs
            and self._fast_launch is not None
            and len(args) == self.jit_module.execution_args._meta.arg_count
            and type(self).generate_execution_args is JitExecutor.generate_execution_args
        ):
            res = self._fast_launch(args)
            if res is not _FAST_PATH_FALLBACK:
                return res
        exe_args, adapted_args = self.generate_execution_args(*args, **kwargs)
        return self.run_compiled_program(exe_args)


@dataclass
class JitFunctionArtifacts:
    """Holds artifacts for a JIT-compiled function."""

    PTX: str | None
    CUBIN: str | bytes | None
    SASS: str | None
    MLIR: str | None
    # Device compilation artifacts (set when DeviceTarget is enabled)
    device_header: str | None = None
    device_object_path: str | None = None

    @staticmethod
    def _read_artifact_file(path: str, label: str, *, binary: bool = False) -> Any:
        """Read an artifact file, wrapping IO errors in a DSLRuntimeError."""
        try:
            with open(path, "rb" if binary else "r") as f:
                return f.read()
        except (IOError, OSError) as e:
            raise DSLRuntimeError(f"Failed to read {label} file {path!r}: {e}")

    def __post_init__(self) -> None:
        # (attribute name, human label, binary?). CUBIN is the only binary read.
        text_fields = [
            ("PTX", "PTX", False),
            ("CUBIN", "CUBIN", True),
            ("SASS", "SASS", False),
            ("MLIR", "MLIR", False),
        ]
        for attr, label, binary in text_fields:
            path = getattr(self, attr)
            if path is not None and os.path.exists(path):
                setattr(
                    self, attr, self._read_artifact_file(path, label, binary=binary)
                )


@dataclass
class ExportProvider:
    """Holds the dsl specific settings for the export of the jit-compiled function."""

    dsl: "type[BaseDSL]"
    signature_processor: "SignatureProcessor"
    c_header_generator: "CHeaderGenerator"
    object_file_version: str
    mlirExecutionEngine: Any


class AuxRuntimeFunc(abc.ABC):
    """Abstract base class for auxiliary runtime host functions compiled by the DSL.

    Subclasses declare a ``name`` class attribute matching the complete symbol
    or a kernel-scoped symbol suffix, and implement ``__call__`` with the
    user-facing argument signature.

    Instances are created by :meth:`JitCompiledFunction.get_aux_func`.
    """

    name: ClassVar[str]  # subclasses must set this

    def __init__(self, func_ptr: int, execution_args: ExecutionArgs) -> None:
        """Declare the constructor contract for auxiliary-function lookups.

        Subclasses replace this with an implementation; they are not required to
        call ``super().__init__``.
        """


AuxRuntimeFuncT = TypeVar("AuxRuntimeFuncT", bound=AuxRuntimeFunc)


class JitCompiledFunction:
    """Holds a compiled function."""

    export_provider: ExportProvider | None = None
    _jit_arg_adapter_scope = JitArgAdapterRegistry.GPU_DIALECT_SCOPE
    # Intentionally no default: every compiled-function producer must state
    # whether absence of the workspace-query helper is valid for its artifact.
    _requires_workspace_query_func: bool

    def __init__(
        self,
        ir_module: ir.Module,
        engine: Any,
        capi_func: Any,
        signature: inspect.Signature | None,
        function_name: str,
        kernel_info: dict[str, Any] | None,
        jit_time_profiling: bool,
        jit_function_artifacts: JitFunctionArtifacts | None,
        prefix: str | None = None,
        load_from_binary: bool = False,
        dynamic_args: tuple[Any] = tuple[Any](),
        dynamic_kwargs: dict[str, Any] = dict[str, Any](),
        has_gpu_module: bool = True,
        host_target: "HostTarget | None" = None,
    ) -> None:
        self.ir_module = ir_module
        self.engine = engine
        self.capi_func = capi_func
        self.function_name = function_name
        self.kernel_info = kernel_info if kernel_info is not None else dict[str, Any]()
        if signature is not None:
            # Enable thorough per-launch argument validation when debugging mode
            # is ON. Read it from the DSL's env manager so the launch path reads
            # a single stored boolean instead of the env on every call; when
            # export_provider is unset, validation stays off.
            full_arg_check = False
            if self.export_provider is not None:
                full_arg_check = self.export_provider.dsl._get_dsl().envar.debug
            self.execution_args = ExecutionArgs(
                signature,
                self.function_name,
                full_arg_check=full_arg_check,
                adapter_scope=self._jit_arg_adapter_scope,
            )
            self.execution_args.record_arg_specs_from_compile_args(
                tuple(dynamic_args or ()), dynamic_kwargs or {}
            )
        self.jit_time_profiling = jit_time_profiling

        assert (
            isinstance(jit_function_artifacts, JitFunctionArtifacts)
            or jit_function_artifacts is None
        )
        self.artifacts = jit_function_artifacts
        self.prefix = prefix
        self.load_from_binary = load_from_binary

        # AOT cross-compile target for the host shim object. ``None`` or
        # an empty HostTarget = native build host (preserves prior behavior).
        # Lazy import: .compiler imports .env_manager which transitively
        # imports this module, so a top-level import would close the cycle.
        if host_target is None:
            from .compiler import HostTarget as _HostTarget

            host_target = _HostTarget("")
        self.host_target: "HostTarget" = host_target

        # This runtime state is stored here so that we can preserve the module
        # in the compiler cache. Callers can extend the lifetime of the module
        # by creating and retaining the executor.
        self.jit_module: JitModule | None = None
        self._executor_lock = threading.RLock()
        self._default_executor: JitExecutor | None = None

        # F-SPEC: (record, complete, entry_func, receiver) sealed by the producing
        # trace; validated at __call__ re-entry on this handle and propagated
        # to every executor derived from it.
        self._pyir_spec: "tuple | None" = None

        # This is used to do early generation of the c header arguments to release the reference to the dynamic arguments.
        self._generate_c_header_arguments(dynamic_args, dynamic_kwargs)

        self.has_gpu_module = has_gpu_module

    @property
    def __ptx__(self) -> str | None:
        """Returns the PTX code of the JIT-compiled function."""
        return self.artifacts.PTX if self.artifacts is not None else None

    @property
    def __cubin__(self) -> str | bytes | None:
        """Returns the CUBIN data of the JIT-compiled function."""
        return self.artifacts.CUBIN if self.artifacts is not None else None

    @property
    def __sass__(self) -> str | None:
        """Returns the SASS code of the JIT-compiled function."""
        return self.artifacts.SASS if self.artifacts is not None else None

    @property
    def __mlir__(self) -> str | None:
        """Returns the MLIR code of the JIT-compiled function."""
        return self.artifacts.MLIR if self.artifacts is not None else None

    def _deserializer(self) -> list[CudaModuleAndKernel]:
        """Load the cuda module from the binary execution engine. This function will be injected as the
        JitCompiledFunction method which will be called by the jit executor to load the cuda module by AOT flow.
        @param self: The JitCompiledFunction object. This is the JitCompiledFunction object to load the cuda module.
        @param name: The name of the function. This is the unique identifier name of the function to avoid symbol conflict in the generated object file.
        @param execution_engine: The binary execution engine. This is the execution engine to load the cuda module.
        @param kernel_info: The kernel info. This is the kernel info to load the cuda module.
        @return: The list of cuda modules.
        """
        cubin_suffix = "cubin"
        if self.prefix is None:
            raise DSLRuntimeError("prefix is required to be set for binary loading")
        cubin_data = self.engine.lookup("_".join([self.prefix, cubin_suffix]))
        if not cubin_data:
            raise RuntimeError(
                "Unknown function " + "_".join([self.prefix, cubin_suffix])
            )
        cubin_module = cuda_helpers.load_library_data(cubin_data)
        # load cuda module/get function pointer from module and cache
        kernel_modules: collections.OrderedDict[str, CudaModuleAndKernel] = (
            collections.OrderedDict()
        )
        assert self.kernel_info is not None
        for sym, attrs in self.kernel_info.items():
            kernel_modules[sym] = _make_cuda_module_and_kernel(
                cubin_module, sym, sym, attrs
            )
        return list(kernel_modules.values())

    def _validate_engine(self) -> None:
        if self.engine is None:
            raise DSLRuntimeError(
                "The compiled function does not have a valid execution engine.",
                suggestion="For cross-compilation, please use `JitCompiledFunction.export_to_c` to serialize the compiled function and load/execute it on target device.",
            )

    def to(self, device: Any = None) -> JitExecutor:
        """Returns an executable function bound to the given device.

        For multi-device execution this method can be called for each device where
        the kernel will run.

        :param device: Specifies the device for the executor. If None the current device is used.
        :type device: Optional[Union[int, CUdevice]]
        :return: A callable executor function.
        :rtype: JitExecutor
        """
        self._validate_engine()
        with self._executor_lock:
            # We need to ensure that the modules are loaded if not already
            if self.jit_module is None:
                if self.ir_module is not None:
                    cuda_modules = load_kernels_from_ir_module(
                        self.ir_module, self.kernel_info
                    )
                self.jit_module = JitModule(
                    self.engine, self.capi_func, self.execution_args, cuda_modules
                )

            # Create a new executor that will be tied to a device context
            # n.b. host only modules do not load device specific modules or context.
            context = self.jit_module.get_device_execute_context(device)
            return JitExecutor(
                self.jit_module,
                context,
                self.jit_time_profiling,
                spec=self._pyir_spec,
            )

    def generate_execution_args(
        self, *args: Any, **kwargs: Any
    ) -> tuple[list[Any], list[Any]]:
        return self.execution_args.generate_execution_args(args, kwargs)

    @overload
    def get_aux_func(
        self,
        func_class: type[AuxRuntimeFuncT],
        kernel: Callable[..., Any] | None = None,
        *,
        required: Literal[True] = True,
    ) -> AuxRuntimeFuncT: ...

    @overload
    def get_aux_func(
        self,
        func_class: type[AuxRuntimeFuncT],
        kernel: Callable[..., Any] | None = None,
        *,
        required: Literal[False],
    ) -> AuxRuntimeFuncT | None: ...

    def get_aux_func(
        self,
        func_class: type[AuxRuntimeFuncT],
        kernel: Callable[..., Any] | None = None,
        *,
        required: bool = True,
    ) -> AuxRuntimeFuncT | None:
        """Look up and return an auxiliary runtime function.

        When ``kernel`` is provided, resolves
        ``{kernel_name}_{func_class.name}``. Otherwise, resolves
        ``func_class.name`` directly.

        :param func_class: A subclass of :class:`AuxRuntimeFunc` whose
            ``name`` class attribute identifies the full symbol when ``kernel``
            is omitted or the host function suffix when ``kernel`` is provided.
        :param kernel: An optional ``@dsl_name.kernel``-annotated callable. If
            provided, it must have been called at least once inside a
            ``@dsl_name.jit`` function so that ``_dsl_kernel_name`` is set.
        :param required: Whether an unavailable auxiliary function is an error.
            If false, a missing execution engine or symbol returns ``None``.
        :return: An instance of ``func_class`` initialised with the matched
            function pointer, or ``None`` when the symbol is not required and
            is absent.
        :raises TypeError: If ``func_class`` is not a subclass of
            :class:`AuxRuntimeFunc`.
        :raises ValueError: If ``kernel`` has no ``_dsl_kernel_name`` attribute.
        :raises DSLRuntimeError: If ``required`` is true and the execution
            engine is unavailable or no matching symbol is found in it.
        """
        if not (
            isinstance(func_class, type) and issubclass(func_class, AuxRuntimeFunc)
        ):
            raise TypeError(
                f"func_class must be a subclass of AuxRuntimeFunc, got {func_class!r}"
            )

        sym_name = func_class.name
        candidate = sym_name
        if kernel is not None:
            # Unwrap bound methods then @wraps wrappers to reach the original funcBody.
            func_body = getattr(kernel, "__func__", kernel)
            func_body = getattr(func_body, "__wrapped__", func_body)
            kernel_name = getattr(func_body, "_dsl_kernel_name", None)
            if kernel_name is None:
                raise ValueError(
                    f"kernel {kernel!r} has no '_dsl_kernel_name' attribute. "
                    "Make sure it has been called at least once inside a "
                    "@cute.jit function."
                )
            candidate = f"{kernel_name}_{sym_name}"

        if self.engine is None and not required:
            return None

        self._validate_engine()

        candidates = [candidate]
        if self.prefix is not None:
            candidates = [f"_mlir_{self.prefix}_{candidate}"] + candidates

        fn_ptr = None
        for c in candidates:
            fn_ptr = self.engine.raw_lookup(c)
            if fn_ptr:
                break

        if not fn_ptr:
            if not required:
                return None
            raise DSLRuntimeError(
                f"Host function '{sym_name}' not found in JIT engine. "
                f"Tried: {candidates}"
            )
        return func_class(fn_ptr, self.execution_args)

    def seal_specialization(self, spec: "tuple | None") -> None:
        """Attach the producing trace's F-SPEC (record, complete, entry_func, receiver);
        __call__ re-entries on this handle validate against it (V-11)."""
        self._pyir_spec = spec

    def __call__(self, *args: Any, **kwargs: Any) -> int | None:
        """Executes the jit-compiled function under the currently active CUDA context.

        Calling this method multiple devices is not allowed and will result in unexpected
        CUDA errors. If you need to call the kernel on multiple devices use `to`
        to return a per-device function.
        """
        if self._pyir_spec is not None:
            _pyir_validate_spec_reentry(
                self._pyir_spec,
                getattr(self, "execution_args", None),
                args,
                kwargs,
            )
        executor = self._default_executor
        if executor is not None:  # Only lock on first call
            fast = executor._fast_launch
            if (
                fast is not None
                and not kwargs
                and len(args) == self.execution_args._meta.arg_count
            ):
                res = fast(args)
                if res is not _FAST_PATH_FALLBACK:
                    return res
            exe_args, adapted_args = self.execution_args.generate_execution_args(
                args, kwargs
            )
            return executor.run_compiled_program(exe_args)
        exe_args, adapted_args = self.execution_args.generate_execution_args(
            args, kwargs
        )
        return self.run_compiled_program(exe_args)

    def run_compiled_program(self, exe_args: list[Any]) -> int | None:
        """Executes the jit-compiled function under the currently active CUDA context.

        Calling this method multiple devices is not allowed and will result in unexpected
        CUDA errors. If you need to call the kernel on multiple devices use `to`
        to return a per-device function.
        """
        with self._executor_lock:
            if self._default_executor is None:
                log().debug("Creating default executor.")
                # We use a weak reference here so that this instance does not keep this
                # object alive as it hold a reference to self.
                proxy_self = weakref.proxy(self)
                self._default_executor = proxy_self.to(None)
        assert self._default_executor is not None
        return self._default_executor.run_compiled_program(exe_args)

    def _generate_c_header_arguments(
        self,
        dynamic_args: tuple[Any],
        dynamic_kwargs: dict[str, Any],
    ) -> None:
        """Generates the c header arguments for the AOT C header generation."""
        self.c_header_arguments = None
        from .export import CHeaderArguments

        if dynamic_args or dynamic_kwargs:
            self.dummy_prefix_name = "dummy_prefix_name"
            try:
                # This arguments may be generated failure due to not all the arguments (e.g. custom types) are supported by the AOT C header generator.
                assert self.export_provider is not None
                assert self.export_provider.c_header_generator is not None
                c_header_arguments, packed_args, declarations = (
                    self.export_provider.c_header_generator._generate_arguments(
                        self.dummy_prefix_name,
                        self.execution_args,
                        dynamic_args,
                        dynamic_kwargs,
                    )
                )
                self.c_header_arguments = CHeaderArguments(
                    self.dummy_prefix_name,
                    c_header_arguments,
                    packed_args,
                    declarations,
                    None,
                )
            except Exception as e:
                self.c_header_arguments = CHeaderArguments(
                    self.dummy_prefix_name,
                    [],
                    [],
                    [],
                    str(e),
                )

    def dump_to_object(
        self,
        function_prefix: str,
    ) -> bytes:
        """Dump the compiled ir function to a bytes object with ELF format. The bytes object contains the host
        launch entry function and cubin inside.

        @param function_prefix: The prefix name of the function. This is the user provided unique identifier name of the function to avoid symbol conflict in the generated object file.
        @return: The bytes object of the function.
        """
        # lazy import to avoid circular dependency
        from .export import get_export_module, encode_metadata_into_ir_module

        assert self.export_provider is not None, (
            "Export provider is not set for JitCompiledFunction."
        )
        export_module = get_export_module(self.ir_module, function_prefix)
        export_module = encode_metadata_into_ir_module(
            function_prefix,
            export_module,
            self.execution_args.signature,
            self.function_name,
            self.kernel_info,
            self.export_provider.signature_processor,
            self.export_provider.object_file_version,
        )

        cubin_data = None

        def strip_gpu_binary_op(op: ir.Operation) -> ir.WalkResult:
            if op.name == "gpu.binary":
                s = io.BytesIO()
                op.operation.write_bytecode(s)
                nonlocal cubin_data
                cubin_data = _decode_gpu_binary_cubin(s.getvalue())
                op.erase()
                return ir.WalkResult.ADVANCE
            return ir.WalkResult.ADVANCE

        # Strip gpu related to avoid the object file generating builtin module load/unload functions
        export_module.operation.walk(strip_gpu_binary_op)
        cubin_suffix = "cubin"
        if cubin_data is not None:
            cubin_array = array.array("b", cubin_data)
            with (
                export_module.context,
                ir.Location.unknown(),
                ir.InsertionPoint(export_module.body),
            ):
                llvm.GlobalOp(
                    sym_name="_".join([function_prefix, cubin_suffix]),
                    global_type=ir.Type.parse(f"!llvm.array<{len(cubin_array)} x i8>"),
                    linkage=ir.Attribute.parse("#llvm.linkage<external>"),
                    value=ir.DenseIntElementsAttr.get(cubin_array),
                    constant=True,
                )

        if "gpu.container_module" in export_module.operation.attributes:
            del export_module.operation.attributes["gpu.container_module"]
        # Generate the object file

        try:
            # A directory rather than NamedTemporaryFile: Windows opens the
            # latter exclusively, so neither the writer below nor the reopen
            # can touch it while the handle is alive.
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_object_path = os.path.join(tmp_dir, "module.o")
                self.export_provider.mlirExecutionEngine.dump_object_file_pic(
                    export_module,
                    tmp_object_path,
                    "_".join([function_prefix, self.function_name]),
                    host_triple=self.host_target.triple,
                    host_cpu=self.host_target.cpu,
                    host_features=self.host_target.features,
                    no_jit_engine=self.engine is None,
                )
                with open(tmp_object_path, "rb") as f:
                    ret = f.read()
                return ret
        except Exception as e:
            raise DSLRuntimeError(f"Error dumping object file: {e}") from e

    def export_to_c(
        self,
        file_path: str,
        file_name: str,
        function_prefix: str = "",
    ) -> None:
        """Exports the jit-compiled function to a C compatible files(header/library).
        This is used for c/cpp AOT support.
        The `file_path` will be used as the directory to save the header and object files.
        The `file_name` will be used as the name of the header and object files. The same file name will always overwrite the existing file.
        The `function_prefix` will be used as the symbol prefix of the generated functions, it is guaranteed by
        the caller that the generated functions are unique.


        The c header file is generated with following components:
        1. The host launch entry function. And the structure definitions of the arguments.
        2. The device metadata load/unload functions.
        3. The cubin data array and len.

        The library contains the binary of the underlying host launch entry function.

        Host cross-compilation:
            The host CPU/OS that the emitted ``.o`` targets is set at
            compile time via the options string passed to ``cute.compile``,
            not via this method. To emit a cross-targeted host shim
            (currently AArch64 only)::

                compiled = cute.compile(
                    fn, *args,
                    options="--gpu-arch sm_100a --host-target linux-aarch64",
                )
                compiled.export_to_c(out_dir, "kernel")

            The resulting ``kernel.o`` is an ELF object for the requested
            AArch64 triple. Linking is the user's responsibility — invoke
            their cross linker against a sysroot containing ``<cuda.h>``
            and a target-built ``libcuda_dialect_runtime``. See
            ``python -m cutlass.cute.export.aot_config --target ...`` for
            ``-L`` / ``-l`` flag discovery. Non-AArch64 triples are not
            supported and fail with a clean "target not registered" error.

        @param jit_function: The jit-compiled function from `cute.compile`.
        @param file_path: The path to the directory where the header and object files will be saved.
        @param file_name: The name of the header and object files.
        @param function_prefix: The prefix of the function. This is the unique identifier name of the function to avoid symbol conflict in the generated object file. Default to the `file_name`.
        """
        if function_prefix is None or function_prefix == "":
            function_prefix = file_name

        assert self.export_provider is not None, (
            "Export provider is not set for JitCompiledFunction."
        )
        # lazy import to avoid circular dependency
        from .export import get_export_module

        export_module = get_export_module(self.ir_module, function_prefix)
        # Generate the c header file
        assert self.export_provider.c_header_generator is not None
        assert self.export_provider.dsl is not None
        header_file_content = self.export_provider.c_header_generator(
            function_prefix,
            export_module,
            self.execution_args,
            self.function_name,
            self.kernel_info,
            self.c_header_arguments,  # type: ignore[arg-type]
            self.export_provider.dsl._get_dsl().name,
        )
        try:
            with open(os.path.join(file_path, file_name + ".h"), "w") as f:
                f.write(header_file_content)
        except Exception as e:
            raise DSLRuntimeError(f"Error writing header file: {e}") from e

        # Generate the object file
        object_file_content = self.dump_to_object(function_prefix)
        try:
            with open(os.path.join(file_path, file_name + ".o"), "wb") as f:
                f.write(object_file_content)
        except Exception as e:
            raise DSLRuntimeError(f"Error writing object file: {e}") from e
