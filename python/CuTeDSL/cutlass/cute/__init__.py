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

from collections.abc import Callable
from typing import Any

# Keep AddressSpace aligned with the public cutlass namespace.
from cutlass import AddressSpace as _AddressSpace
from cutlass.base_dsl.common import _warn_deprecated
from cutlass._mlir.dialects.cute_nvgpu import CacheEvictionPriority

# Explicitly import types that might be directly used by other modules.
# This is a fix for using Sphinx to generate documentation
# Because Sphinx processes each module in isolation, it won't be able to rely
# on re-exported symbols via wildcard imports (from .typing import *) in the
# same way that Python does at runtime.
from .typing import (
    Shape,
    Stride,
    IntTuple,
    Coord,
    Tile,
    XTuple,
    Tiler,
    Layout,
    ComposedLayout,
    Pointer,
    Tensor,
    SymInt,
    Numeric,
    Int32,
    Int16,
)

# Import everything else
from .typing import *

from .core import (
    IntValue,
    is_valid_leaf,
    has_scaled_basis,
    assume,
    is_static,
    size,
    static,
    get_leaves,
    has_underscore,
    slice_,
    make_ptr,
    make_layout,
    recast_layout,
    depth,
    rank,
    flatten,
    shape,
    size_in_bytes,
    make_identity_layout,
    make_ordered_layout,
    make_layout_like,
    make_composed_layout,
    make_layout_tv,
    make_swizzle,
    make_sparse_elem,
    get_sparse_elem_type,
    recast_ptr,
    get,
    select,
    front,
    is_major,
    leading_dim,
    coalesce,
    group_modes,
    cosize,
    dice,
    prepend,
    append,
    prepend_ones,
    append_ones,
    ceil_div,
    slice_and_offset,
    crd2idx,
    idx2crd,
    increment_coord,
    filter_zeros,
    filter,
    tile_to_shape,
    shape_div,
    composition,
    complement,
    right_inverse,
    left_inverse,
    max_common_layout,
    max_common_vector,
    logical_product,
    zipped_product,
    tiled_product,
    flat_product,
    raked_product,
    blocked_product,
    flat_divide,
    logical_divide,
    zipped_divide,
    tiled_divide,
    local_partition,
    local_tile,
    printf,
    get_nonswizzle_portion,
    get_swizzle_portion,
    # Wrapper classes
    Swizzle,
    E,
    # User defined struct
    struct,
    union,
    pretty_str,
    make_layout_image_mask,
    repeat,
    repeat_as_tuple,
    repeat_like,
    round_up,
    is_congruent,
    is_weakly_congruent,
    ScaledBasis,
    get_divisibility,
    Ratio,
    # FastDivmod operations
    FastDivmodDivisor,
    FastDivmodDivisorV2,
    fast_divmod_create_divisor,
    fast_divmod_create_divisor_v2,
    basis_value,
    basis_get,
    nullspace,
)

from .tuple import (
    transform_leaf,
    find_if,
    find,
    flatten_to_tuple,
    unflatten,
    product,
    product_like,
    product_each,
    elem_less,
    tuple_cat,
    transform_apply,
    filter_tuple,
    unwrap,
    wrap,
)
from cutlass._mlir.dialects.cute_nvgpu import ReductionKind as ReductionKind
from .tensor import (
    TensorSSA,
    ReductionOp,
    make_tensor,
    make_identity_tensor,
    make_fragment_like,
    make_rmem_tensor_like,
    make_rmem_tensor,
    recast_tensor,
    domain_offset,
    print_tensor,
    full,
    full_like,
    empty_like,
    ones_like,
    zeros_like,
    where,
    any_,
    all_,
)
from .atom import (
    Atom,
    MmaAtom,
    CopyAtom,
    TiledCopy,
    TiledMma,
    ThrMma,
    ThrCopy,
    make_atom,
    # tiled mma/tiled copy
    make_mma_atom,
    make_tiled_mma,
    make_copy_atom,
    make_tiled_copy_tv,
    make_tiled_copy,
    make_tiled_copy_S,
    make_tiled_copy_D,
    make_tiled_copy_A,
    make_tiled_copy_B,
    make_tiled_copy_C,
    make_tiled_copy_C_atom,
    make_cotiled_copy,
    copy_atom_call,
    mma_atom_call,
)
from .algorithm import gemm, copy, basic_copy, basic_copy_if, autovec_copy, prefetch

from . import typing as typing_module
from . import core
from . import arch
from . import dsmem

from . import export

from . import nvgpu
from . import testing
from . import runtime
from . import math

import importlib as _importlib
import typing as _typing

if _typing.TYPE_CHECKING:
    from cutlass import AddressSpace as AddressSpace
    from . import experimental as experimental


if not _typing.TYPE_CHECKING:

    def __getattr__(name: str) -> Any:
        """Resolve compatibility aliases and lazy submodules.

        Nothing in ``cutlass.cute`` depends on the experimental API, so binding it
        on first use keeps its import cost out of ``import cutlass.cute`` while
        ``cute.experimental.X`` and ``from cutlass.cute import experimental`` keep
        working unchanged.

        Defined only at run time so type checkers still reject unknown names.
        """
        if name == "AddressSpace":
            _warn_deprecated(
                "cutlass.cute.AddressSpace is deprecated; use cutlass.AddressSpace instead."
            )
            return _AddressSpace
        if name == "experimental":
            return _importlib.import_module(f"{__name__}.experimental")
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    def __dir__() -> list[str]:
        return sorted({*globals(), "AddressSpace", "experimental"})


# Export all math ops without "math."
from .math import *

# Package-private symbol used by exported aliases below.
from .. import cutlass_dsl as _dsl

from .ffi import ffi, extern, BitCode, ConstValue, mangle

from .launch_facts import _get_launch_facts

# Aliases
jit: Callable[..., Any] = _dsl.CuTeDSL.jit
kernel: Callable[..., Any] = _dsl.CuTeDSL.kernel
register_jit_arg_adapter = _dsl.JitArgAdapterRegistry.register_jit_arg_adapter
compile = _dsl.CompileCallable()
compile_to = compile.compile_to
OptLevel = _dsl.OptLevel



PtxasOptions = _dsl.PtxasOptions
EnableAssertions = _dsl.EnableAssertions
GenerateLineInfo = _dsl.GenerateLineInfo
KeepCUBIN = _dsl.KeepCUBIN
KeepPTX = _dsl.KeepPTX
KeepSASS = _dsl.KeepSASS
NvdisasmOptions = _dsl.NvdisasmOptions
GPUArch = _dsl.GPUArch
LinkLibraries = _dsl.LinkLibraries
EnableTVMFFI = _dsl.EnableTVMFFI
DeviceTarget = _dsl.DeviceTarget
EnableCuteExtCompile = _dsl.EnableCuteExtCompile
DisableCuteExtCompile = _dsl.DisableCuteExtCompile
FrontendNext = _dsl.FrontendNext
DivmodSemantics = _dsl.DivmodSemantics
RDC = _dsl.RDC
RemarkFilter = _dsl.RemarkFilter
RemarkOutput = _dsl.RemarkOutput

native_struct = _dsl.native_struct
make_native_struct = _dsl.make_native_struct  # factory for dynamic struct types

# Environment options are snapshotted when a DSL singleton is constructed;
# build both singletons at import so os.environ mutations after import
# cannot change DSL behavior. GPU-arch detection stays deferred to first use.
_dsl.CuTeDSL._get_dsl()
_dsl.CuteExperimentalDSL._get_dsl()

from . import viz

# Explicitly export all symbols for documentation generation
__all__ = [
    # Core types
    "IntValue",
    "AddressSpace",
    "CacheEvictionPriority",
    "Tensor",
    "Layout",
    "Numeric",
    "ComposedLayout",
    "Swizzle",
    "E",
    "ScaledBasis",
    "Atom",
    "MmaAtom",
    "CopyAtom",
    "TiledCopy",
    "TiledMma",
    "ThrMma",
    "ThrCopy",
    "TensorSSA",
    "ReductionOp",
    "ReductionKind",
    "SymInt",
    "Pointer",
    "TypedTensor",
    "IntTuple",
    "Shape",
    "Stride",
    "Coord",
    "Tile",
    "XTuple",
    "Tiler",
    "sym_int",
    "sym_int32",
    "sym_int64",
    # Basic utility functions
    "assume",
    "is_integer",
    "is_int_tuple",
    "is_int_tuple_type",
    "is_static",
    "is_valid_leaf",
    "has_scaled_basis",
    "get_divisibility",
    "static",
    "get_leaves",
    "size",
    "has_underscore",
    "slice_",
    "depth",
    "rank",
    "shape",
    "printf",
    "print_tensor",
    "pretty_str",
    # Layout functions
    "make_layout",
    "recast_layout",
    "make_identity_layout",
    "make_ordered_layout",
    "make_layout_like",
    "make_composed_layout",
    "make_layout_tv",
    "make_layout_image_mask",
    "make_swizzle",
    "get_nonswizzle_portion",
    "get_swizzle_portion",
    "nullspace",
    # Tensor functions
    "make_ptr",
    "make_tensor",
    "make_identity_tensor",
    "make_fragment_like",
    "make_rmem_tensor",
    "make_rmem_tensor_like",
    "recast_ptr",
    "recast_tensor",
    # Tensor manipulation
    "get",
    "select",
    "front",
    "is_major",
    "leading_dim",
    "find",
    "find_if",
    "transform_leaf",
    "basis_value",
    "basis_get",
    "coalesce",
    "group_modes",
    "cosize",
    "size_in_bytes",
    # Tuple operations
    "flatten_to_tuple",
    "flatten",
    "unflatten",
    "product",
    "product_like",
    "product_each",
    "prepend",
    "append",
    "prepend_ones",
    "append_ones",
    "elem_less",
    "tuple_cat",
    "transform_apply",
    "filter_tuple",
    "unwrap",
    "wrap",
    # Math operations
    "ceil_div",
    "round_up",
    # Layout operations
    "slice_and_offset",
    "crd2idx",
    "idx2crd",
    "increment_coord",
    "domain_offset",
    "filter_zeros",
    "filter",
    "tile_to_shape",
    "shape_div",
    "dice",
    # Layout algebra
    "composition",
    "complement",
    "right_inverse",
    "left_inverse",
    "max_common_layout",
    "max_common_vector",
    "is_congruent",
    "is_weakly_congruent",
    # Product operations
    "logical_product",
    "zipped_product",
    "tiled_product",
    "flat_product",
    "raked_product",
    "blocked_product",
    # Division operations
    "flat_divide",
    "logical_divide",
    "zipped_divide",
    "tiled_divide",
    "local_partition",
    "local_tile",
    # MMA and Copy atom operations
    "make_atom",
    "make_mma_atom",
    "make_tiled_mma",
    "make_copy_atom",
    "make_tiled_copy_tv",
    "make_tiled_copy",
    "make_tiled_copy_S",
    "make_tiled_copy_D",
    "make_tiled_copy_A",
    "make_tiled_copy_B",
    "make_tiled_copy_C",
    "make_tiled_copy_C_atom",
    "make_cotiled_copy",
    "copy_atom_call",
    "mma_atom_call",
    # Algorithm operations
    "basic_copy",
    "basic_copy_if",
    "autovec_copy",
    "copy",
    "prefetch",
    "gemm",
    # Tensor SSA
    "full",
    "full_like",
    "empty_like",
    "ones_like",
    "zeros_like",
    "where",
    "any_",
    "all_",
    "repeat_as_tuple",
    "repeat",
    "repeat_like",
    # User defined struct
    "struct",
    "union",
    # FastDivmod operations
    "FastDivmodDivisor",
    "FastDivmodDivisorV2",
    "fast_divmod_create_divisor",
    "fast_divmod_create_divisor_v2",
    # Modules
    "arch",
    "export",
    "nvgpu",
    "testing",
    "runtime",
    "viz",
    # Math utils
    *math.__all__,
    # Decorators and code generation
    "jit",
    "kernel",
    "register_jit_arg_adapter",
    "compile",
    "DivmodSemantics",
    "compile_to",
    "EnableCuteExtCompile",
    "DisableCuteExtCompile",
    # Foreign function interface
    "ffi",
    "extern",
    "BitCode",
    "ConstValue",
    "mangle",
]
