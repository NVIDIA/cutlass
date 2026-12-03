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

from ._mlir._mlir_libs import _cutlass_ir

_cutlass_ir.populate(_cutlass_ir)


def _ensure_mlir_type_compat() -> None:
    """Patch `.isinstance()` onto MLIR type classes that no longer expose it."""
    try:
        from ._mlir import ir as _mlir_ir
    except Exception:
        return
    for name in dir(_mlir_ir):
        if not name.endswith("Type"):
            continue
        cls = getattr(_mlir_ir, name)
        if not isinstance(cls, type) or hasattr(cls, "isinstance"):
            continue
        try:
            cls.isinstance = staticmethod(lambda ty, _cls=cls: isinstance(ty, _cls))  # type: ignore[attr-defined]
        except Exception:
            continue


_ensure_mlir_type_compat()
del _ensure_mlir_type_compat

__version__ = "@CUTLASS_IR_WHEEL_RELEASE_VERSION@"
# Monkey patch CUDA/DSL version query functions
from ._mlir._mlir_libs._cutlass_ir._base_dsl import (
    NumericCast as _NumericCast,
    get_cuda_version as _get_cuda_version,
)
from .base_dsl import common as _common
from .base_dsl import typing as _base_dsl_typing

_common._get_cuda_version = _get_cuda_version
_base_dsl_typing._native_numeric_cast = _NumericCast


def _get_dsl_version() -> str:
    # In source trees where the wheel release version has not been substituted
    # yet (e.g. when the package is imported straight from a source checkout,
    # as the docs build does), fall back to a dev-style version so the package
    # stays importable; DSL-version gates like target_version(kind="dsl", ...)
    # then evaluate to False.
    if __version__.startswith("@"):
        return "0.0.0"
    return __version__


_common._get_dsl_version = _get_dsl_version

# Import CUDA/DSL versions from base_dsl
from .base_dsl.version_info import CUDA_VERSION, DSL_VERSION
from .base_dsl import AddressSpace, Arch
from .base_dsl.common import (
    DSLDeprecationWarning,
    DSLUserCodeIndexError,
    DSLUserCodeRuntimeError,
    DSLUserCodeTypeError,
    DSLUserCodeValueError,
    DSLWarning,
)

from .cutlass_dsl import (
    Constexpr,
    dsl_user_op,
    as_numeric,
    min,
    max,
    and_,
    or_,
    not_,
    all_,
    any_,
    select_,
    # Control-flow without AST pre-processor
    if_generate,
    weighted_condition,
    for_generate,
    LoopUnroll,
    while_generate,
    yield_out,
    # Control-flow with AST pre-processor
    range,
    range_constexpr,
    range_dynamic,
    const_expr,
    dynamic_expr,
    # Data types
    dtype,  # Provides conversions to types inheriting from NumericType
    DSLRuntimeError,
    DSLUserCodeError,
    JitArgAdapterRegistry,
    # Construction utilities for user-defined classes
    extract_mlir_values,
    new_from_mlir_values,
    DSLCudaVersion,
    DSLVersion,
    target_version,
)

from .cute.typing import *

from .base_dsl.typing import Pointer as Pointer  # type: ignore[assignment]
from .base_dsl.typing import (
    TypedPointer,
    Uint128,
    align,
    GridConstant,
    grid_constant,
)
from .base_dsl.pointer import inttoptr
from .base_dsl.jit_executor import (
    register_library_unload_callback,
    unregister_library_unload_callback,
)
from .base_dsl.swizzle import Swizzle, apply_swizzle, load_swizzled, store_swizzled
from ._mlir_helpers.vector import Vector, full, full_like, print_nd_vector

# Utilities not belonging to CuTe
from .base_dsl import vector as vector

# Array view factory: build a cutlass.Array over an existing cute.Tensor (no
# allocation). Defined next to the Array type in base_dsl.array. To view a raw
# pointer, call cutlass.Array(pointer, shape=..., dtype=...) directly. For a typed
# TMEM pointer, use prims.make_tmem_ptr(addr, dtype).
from .base_dsl.array import make_array_view

from . import runtime as runtime
from . import block as block
from . import memory as memory
from . import tensor_utils as tensor_utils

import importlib as _importlib
import types as _types
import typing as _typing

if _typing.TYPE_CHECKING:
    from . import pipeline as pipeline
    from . import utils as utils
    from . import experimental as experimental
_LAZY_SUBMODULES: tuple[str, ...] = ("pipeline", "utils", "experimental")

if not _typing.TYPE_CHECKING:

    def __getattr__(name: str) -> _types.ModuleType:
        """Import the optional subpackages on first attribute access.

        ``cutlass.pipeline`` and ``cutlass.utils`` are not needed to import
        ``cutlass`` or ``cutlass.cute``, and together they pull in every pipeline
        class, tile scheduler and GEMM helper. ``cutlass.experimental`` is opt-in
        by convention.

        Defined only at run time: type checkers would otherwise treat every
        unknown attribute of this package as a module, hiding real errors.
        """
        if name in _LAZY_SUBMODULES:
            return _importlib.import_module(f"{__name__}.{name}")
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    def __dir__() -> list[str]:
        return sorted({*globals(), *_LAZY_SUBMODULES})


from . import testing as testing
# Package-private symbol used by exported aliases below.
from . import cutlass_dsl as _dsl

# Aliases
LaunchConfig = _dsl.BaseDSL.LaunchConfig
register_jit_arg_adapter = _dsl.JitArgAdapterRegistry.register_jit_arg_adapter
gpu = _dsl.cutlass_gpu
cuda = _dsl.cuda_helpers

import sys as _sys

_sys.modules.setdefault(__name__ + ".cuda", cuda)
del _sys

# Jax Framework support
from . import jax as jax

CACHE_FILE = "compiled_cache.db"

__all__ = [
    "Int4",
    "Int8",
    "Int16",
    "Int32",
    "Int64",
    "Int128",
    "Uint8",
    "Uint16",
    "Uint32",
    "Uint64",
    "Float16",
    "BFloat16",
    "TFloat32",
    "Float32",
    "Float64",
    "Float8E5M2",
    "Float8E4M3FN",
    "Float8E4M3B11FNUZ",
    "Float8E4M3",
    "Float8E8M0FNU",
    "Float4E2M1FN",
    "Float6E2M3FN",
    "Float6E3M2FN",
    "Boolean",
    "Integer",
    "Float",
    "Numeric",
    "NumericMeta",
    "SymInt",
    "sym_int",
    "sym_int32",
    "sym_int64",
    "IntTuple",
    "Shape",
    "Stride",
    "Coord",
    "Tile",
    "XTuple",
    "Tiler",
    "Layout",
    "ComposedLayout",
    "Tensor",
    "TypedTensor",
    "AddressSpace",
    "as_numeric",
    "is_integer",
    "is_int_tuple",
    "dtype",
    "Constexpr",
    "LaunchConfig",
    "Arch",
    "DSLCudaVersion",
    "target_version",
    "DSLRuntimeError",
    "DSLUserCodeError",
    "DSLUserCodeTypeError",
    "DSLUserCodeValueError",
    "DSLUserCodeIndexError",
    "DSLUserCodeRuntimeError",
    "DSLWarning",
    "DSLDeprecationWarning",
    "if_generate",
    "for_generate",
    "while_generate",
    "LoopUnroll",
    "yield_out",
    "range",
    "range_constexpr",
    "const_expr",
    "range_dynamic",
    "dynamic_expr",
    "min",
    "max",
    "and_",
    "or_",
    "not_",
    "all_",
    "any_",
    "select_",
    "register_jit_arg_adapter",
    "JitArgAdapterRegistry",
    "extract_mlir_values",
    "new_from_mlir_values",
    "dsl_user_op",
]

# --- cutlass namespace extension gate ----------------------------------------
# `cutlass` is shipped as a regular package (this __init__.py)
# rather than a PEP 420 namespace, so this file fully controls
# what goes in the `cutlass.*` namespace.
#
# A small, explicitly-named set of NVIDIA-owned sibling distributions outside of
# nvidia-cutlass-dsl are permitted to ship subpackages under `cutlass.*`.
# They are listed below. For each one that is actually installed, we resolve where
# pip placed its `cutlass/` portion on disk and append that directory to
# cutlass.__path__, so that `import cutlass.<sibling>` finds it via the standard
# import system.
#
# Anything NOT in this allowlist is silently ignored, even if it ships
# files at <site-packages>/cutlass/<X>/: the regular-package rule keeps it
# invisible. Adding a new approved sibling requires a release of
# nvidia-cutlass-dsl.
_APPROVED_CUTLASS_SIBLINGS = ("nvidia-cutlass-operators",)


def _extend_cutlass_path_for_approved_siblings() -> None:
    import importlib.metadata as _md
    from pathlib import Path

    for dist_name in _APPROVED_CUTLASS_SIBLINGS:
        try:
            dist = _md.distribution(dist_name)
        except _md.PackageNotFoundError:
            continue

        sibling_path = str(dist.locate_file("cutlass"))
        if Path(sibling_path).is_dir() and sibling_path not in __path__:
            __path__.append(sibling_path)


_extend_cutlass_path_for_approved_siblings()
del _extend_cutlass_path_for_approved_siblings
# --- end namespace extension gate --------------------------------------------
