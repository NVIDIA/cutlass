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
This module provides a DSL for Cutlass Dialects. It also includes utils with
regarding to that dialect.
"""

# Local module imports
from types import GenericAlias, UnionType
from typing_extensions import override
from typing import (
    Callable,
    Generator,
    Optional,
    Union,
    Annotated,
    List,
    Literal,
    Tuple,
    Sequence,
    Iterable,
    ForwardRef,
    Any,
    ClassVar,
    get_origin,
    get_args,
    cast as typing_cast,
)
import dataclasses
import functools
import inspect
import enum
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from numbers import Integral
from itertools import chain
import sys
from pathlib import Path
import builtins
import ctypes
import hashlib
import os
import re
import warnings

from ..base_dsl import *
from ..base_dsl import compiler
from ..base_dsl.dsl import (
    is_dynamic_expression,
    extract_mlir_values,
    BaseDSL,
    DSLLocation,
    new_from_mlir_values,
    implements_dynamic_expression,
)
from ..base_dsl.enums import Arch
from ..base_dsl.typing import *
from ..base_dsl.typing import (
    get_mlir_types,
    Pointer,
    Int32,
    Int64,
    Int8,
    Integer,
    Boolean,
    Numeric,
    NumericMeta,
    TypedPointer,
    DslType,
    as_numeric,
    get_c_pointers,
    cast,
)
from ..base_dsl.common import (
    DSLCudaRuntimeError,
    DSLRuntimeError,
    DSLUserCodeError,
    DSLUserCodeRuntimeError,
    DSLUserCodeTypeError,
    DSLNotImplemented,
    active_compile_options,
    active_env_manager,
    target_version,
    _deprecated,
)
from ..base_dsl.diagnostics import DiagId, find_user_source_location
from ..base_dsl.enums import Arch
from ..base_dsl.env_manager import (
    _prefixed_env_var_suffixes,
    env_var,
    EnvironmentVarManager,
    get_bool_env_var,
)
from ..base_dsl.utils.logger import log
from ..base_dsl.utils.tree_utils import (
    Leaf,
    PyTreeDef,
    tree_flatten,
    tree_unflatten,
    DSLTreeFlattenError,
    is_constexpr_field,
)
from ..base_dsl.utils.leaf_utils import is_frozen_dataclass
from ..base_dsl.utils.mlir_value_tree import _is_staged_membership_operand
from ..base_dsl.runtime.jit_arg_adapters import (
    JitArgAdapterRegistry,
    is_arg_annotation_constexpr,
)
from ..base_dsl.jit_executor import ExecutionArgs, _is_pointer_annotation  # noqa: F401
from ..base_dsl.runtime import cuda as cuda_helpers
from ..base_dsl.version_info import CUDA_VERSION
from .cuda_stream_adapter import CudaDriverStreamAdapter, CudaRuntimeStreamAdapter  # noqa: F401
import cuda.bindings.driver as cuda_driver
import cuda.bindings.runtime as cuda_runtime
from .cuda_library_adapter import CudaDialectLibraryAdapter  # noqa: F401
from .cuda_event_adapter import CudaDriverEventAdapter, CudaRuntimeEventAdapter  # noqa: F401
from .cuda_jit_executor import CudaDialectJitCompiledFunction
from .cutlass_env_manager import CutlassFamilyDSL, CuTeDSLEnvironmentManager

# MLIR Imports
from cutlass._mlir import ir, execution_engine, passmanager
from cutlass._mlir.dialects import (
    arith,
    func,  # noqa: F401
    gpu,  # noqa: F401
    scf,
    cute,
    gpu as cutlass_gpu,  # noqa: F401
    cuda as cuda_dialect,
)
from cutlass._mlir.dialects._ods_common import (
    get_op_result_or_op_results as _get_op_result_or_op_results,
)

try:
    from cutlass._mlir.dialects import lir as cutlass_lir
except ImportError:
    cutlass_lir = None

from cutlass._mlir.extras import types as T

# Helpers
from .._mlir_helpers import arith as cutlass_arith
from .._mlir_helpers import cuda as cuda_helper
from .._mlir_helpers.op import dsl_user_op
from .._mlir_helpers.arith import const
from .._mlir_helpers.vector import Vector

from ..base_dsl.ast_helpers import (
    _public_type_name,
    executor,
    truth_of,
    traced_attr_read,
)

from .cutlass_ast_decorators import (
    _loop_execute_range_dynamic,
    _if_execute_dynamic,
    _while_execute_dynamic,
    _ifexp_execute_dynamic,
    LoopUnroll,
)

from ._launch_facts_metadata import (
    CLUSTER_LAUNCH_FIELD,
    COOPERATIVE_LAUNCH_FIELD,
    CUDA_LAUNCH_DIM_MAX,
    EXACT_BLOCK_DIM_FIELD,
    EXACT_CLUSTER_DIM_FIELD,
    EXACT_GRID_DIM_FIELD,
    LAUNCH_FACTS_ATTR,
    LAUNCH_FACTS_SCHEMA_VERSION,
    LAUNCH_FACTS_SCHEMA_VERSION_FIELD,
    int64_attr,
)

_CUTE_BRANCH_WEIGHTS_ATTR = "cute.branch_weights"
_I32_MAX = (1 << 31) - 1


def _normalize_branch_weights(branch_weights: Sequence[int]) -> List[int]:
    if len(branch_weights) != 2:
        raise ValueError("branch_weights must contain exactly two weights")

    weights: List[int] = []
    for weight in branch_weights:
        if isinstance(weight, bool) or not isinstance(weight, Integral):
            raise TypeError("branch_weights must contain integer weights")
        normalized = int(weight)
        if normalized < 0 or normalized > _I32_MAX:
            raise ValueError("branch_weights must fit in non-negative i32 values")
        weights.append(normalized)
    return weights


def _set_cute_branch_weights(
    op: ir.Operation, branch_weights: Optional[Sequence[int]]
) -> None:
    if branch_weights is None:
        return
    op.attributes[_CUTE_BRANCH_WEIGHTS_ATTR] = ir.DenseI32ArrayAttr.get(
        _normalize_branch_weights(branch_weights)
    )


class _WeightedCondition:
    _dsl_condition: Any
    _dsl_branch_weights: Tuple[int, int]

    def __init__(self, cond: Any, branch_weights: Sequence[int]) -> None:
        weights = _normalize_branch_weights(branch_weights)
        self._dsl_condition = cond
        self._dsl_branch_weights = (weights[0], weights[1])

    def __bool__(self) -> bool:
        return bool(self._dsl_condition)


def weighted_condition(cond: Any, *, then_weight: int, else_weight: int) -> Any:
    """Mark an ``if`` condition with branch-frequency weights.

    Dynamic ``if`` lowering unwraps this marker and attaches
    ``cute.branch_weights`` to the generated ``scf.if``.
    """
    return _WeightedCondition(cond, (then_weight, else_weight))


# =============================================================================
# Cutlass DSL Device Info
# =============================================================================

# Contains a map of SM architecture to shared memory capacity in bytes
SMEM_CAPACITY_MAP = {
    "sm_121": (100 - 1) * 1024,
    "sm_120": (100 - 1) * 1024,
    "sm_107": (328 - 1) * 1024,
    "sm_110": (228 - 1) * 1024,
    "sm_103": (228 - 1) * 1024,
    "sm_101": (228 - 1) * 1024,
    "sm_100": (228 - 1) * 1024,
    "sm_90": (228 - 1) * 1024,
    "sm_89": (100 - 1) * 1024,
    "sm_86": (100 - 1) * 1024,
    "sm_87": (164 - 1) * 1024,
    "sm_80": (164 - 1) * 1024,
}


def _supports_oversized_smem(arch: Arch) -> bool:
    """Whether the compilation target supports oversized memory, with any suffix."""
    return (arch.major, arch.minor) in (
        (10, 7),
    )


# =============================================================================
# Cutlass DSL Base Abstract Class
# =============================================================================


def _get_max_cpu_threads() -> int:
    """Return a safe thread-pool size: half of CPU count, clamped to [1, 16]."""
    return builtins.max(1, builtins.min(16, (os.cpu_count() or 8) // 2))


def _get_baked_dso_digest(so_name: str) -> bytes:
    """Look up the build-time SHA-256 of the loaded compiler DSO."""
    from importlib import import_module

    name_parts = so_name.split(".")
    ctk_tag = name_parts[1] if len(name_parts) > 1 else ""
    if not (ctk_tag.startswith("cu") and ctk_tag[2:].isdigit()):
        raise DSLRuntimeError(
            f"Unexpected shared library name {so_name}. Please re-install the package."
        )
    version_module_name = f"cutlass._mlir._mlir_libs._cutlass_ir_version_{ctk_tag}"
    try:
        version_module = import_module(version_module_name)
        return bytes.fromhex(version_module.DSO_SHA256[so_name])
    except (ImportError, AttributeError, KeyError, ValueError) as e:
        raise DSLRuntimeError(
            f"Missing or stale DSO version module {version_module_name} "
            f"for {so_name}. Please rebuild or re-install the package."
        ) from e


# Return a ctype class that represents the in-memory layout expected
# for a CuTe hierarchical tuple type.
def get_sparse_tuple_ctype(dyn: Union[int, Sequence[object]]) -> type:
    # When there is a single dynamic value, the sparse CuTe
    # representation is a single integer.
    if isinstance(dyn, int):
        return ctypes.c_int32

    dyn_seq: Sequence[object] = dyn

    # For zero or greater than 1 dynamic values, the tuple
    # representation will be a struct with a field for each dynamic
    # value. The representation is flattened, even for hierarchical CuTe
    # profiles.
    class TupleDescriptor(ctypes.Structure):
        _fields_ = [(f"x{idx}", ctypes.c_int32) for idx in range(len(dyn_seq))]

        def __str__(self) -> str:
            return f"struct<{str(self._fields_)}>"

    return TupleDescriptor


def is_cute_algebra_type(arg_spec: object) -> bool:
    # Walk through the arg_spec to check if it's a cute algebra type
    _cute_algebra_type_aliases = (
        "Shape",
        "Stride",
        "Coord",
        "Tile",
        "IntTuple",
    )

    origin = get_origin(arg_spec)
    if origin is Union:
        for sub_ty in get_args(arg_spec):
            sub_origin = get_origin(sub_ty)
            if sub_origin is Tuple or (
                type(sub_origin) is type and issubclass(sub_origin, tuple)
            ):
                tuple_arg0 = get_args(sub_ty)[0]
                if isinstance(
                    tuple_arg0, ForwardRef
                ) and tuple_arg0.__forward_arg__ in (_cute_algebra_type_aliases):
                    return True
    return False


def _flatten_cute_algebra_runtime_values(arg: object) -> List[object]:
    """Flatten a hierarchical CuTe algebra value in ABI leaf order."""
    if isinstance(arg, (tuple, list)):
        return list(
            chain.from_iterable(_flatten_cute_algebra_runtime_values(x) for x in arg)
        )
    if isinstance(arg, Numeric):
        return [arg.value]
    return [arg]


def _normalize_cutlass_pointer_annotation(
    annotation: object,
) -> TypedPointer | type[Pointer] | None:
    """Return the underlying Cutlass pointer annotation, ignoring metadata."""
    while get_origin(annotation) is Annotated:
        annotation = get_args(annotation)[0]
    if isinstance(annotation, TypedPointer):
        return annotation
    if annotation is Pointer:
        return Pointer
    return None


def _is_cutlass_pointer_annotation(annotation: object) -> bool:
    return _normalize_cutlass_pointer_annotation(annotation) is not None


def _is_cute_pointer_like(arg: object) -> bool:
    module = type(arg).__module__
    return (
        module.startswith("cutlass.cute")
        and hasattr(arg, "dtype")
        and hasattr(arg, "memspace")
        and (
            hasattr(arg, "__get_mlir_types__")
            or hasattr(arg, "__extract_mlir_values__")
        )
    )


def _is_cutlass_array_annotation(annotation: object) -> bool:
    """True iff the parameter is annotated with the bare ``cutlass.Array`` type.

    (The canonical bare array type is ``cutlass.Array`` =
    ``cutlass.base_dsl.array.Array``; this matches it.)
    Only a *bare* ``cutlass.Array`` is matched, never a subscripted
    ``cutlass.Array[Float32]`` (a ``typing`` ``GenericAlias``): the subscripted
    form historically skipped validation and silently handed the kernel a
    ``cute.Tensor`` instead of an Array, so it must NOT be treated as an
    Array-entry annotation here. The import is deferred to avoid import cycles.
    """
    if not isinstance(annotation, type):
        return False
    try:
        from cutlass.base_dsl.array import Array as _CutlassArray
    except Exception:  # noqa: BLE001 - array module may be unavailable in some builds
        return False
    return annotation is _CutlassArray


def _is_cutlass_array_subscripted_annotation(annotation: object) -> bool:
    """True iff ``annotation`` is a subscripted ``cutlass.Array[...]`` alias.

    Only the *bare* ``cutlass.Array`` is a valid host-entry annotation. The subscripted
    form (e.g. ``cutlass.Array[Float32]``, a ``typing`` generic alias) is matched by none
    of the bare-type branches, so without an explicit guard it silently passes validation
    and the kernel body is handed a ``cute.Tensor`` instead of an Array. Detecting it lets
    the validator reject it with a clear author-facing error.
    """
    try:
        from typing import get_origin
        from cutlass.base_dsl.array import Array as _CutlassArray
    except Exception:  # noqa: BLE001 - array module may be unavailable in some builds
        return False
    return get_origin(annotation) is _CutlassArray


def _is_cutlass_array(arg: object) -> bool:
    """True iff ``arg`` is already a real in-kernel ``cutlass.Array`` instance.

    Note: ``_FakeArray`` lies about ``__class__`` (it reports ``cutlass.Array``)
    so ``isinstance(_fake_array, cutlass.Array)`` is also True here. That is
    intentional — both should be reconstructed via the Array path.
    """
    try:
        from cutlass.base_dsl.array import Array as _CutlassArray
    except Exception:  # noqa: BLE001
        return False
    return isinstance(arg, _CutlassArray)


def _is_cute_tensor_like(arg: object) -> bool:
    """True iff ``arg`` is a cute tensor / fake tensor host-entry argument.

    Covers the eager dlpack path (``cute.runtime._Tensor`` and the in-kernel
    ``CoreTensor`` reconstruction) as well as any future ``Tensor`` subclass
    that carries the JitArgument protocol. ``_FakeArray`` descends from
    ``_FakeTensor`` so it also satisfies ``isinstance(arg, CuteTensor)``;
    callers that need to distinguish a real Array first should check
    :func:`_is_cutlass_array` before this.
    """
    from cutlass.cute.typing import Tensor as CuteTensor

    return isinstance(arg, CuteTensor) and (
        hasattr(arg, "__get_mlir_types__") or hasattr(arg, "__extract_mlir_values__")
    )


def _cutlass_pointer_dtype_addrspace(
    annotation: object,
    arg: object,
) -> tuple[type[Numeric], int]:
    pointer_annotation = _normalize_cutlass_pointer_annotation(annotation)
    assert pointer_annotation is not None
    if isinstance(pointer_annotation, TypedPointer):
        dtype = pointer_annotation.dtype
        space = pointer_annotation.space
    else:
        dtype = getattr(arg, "dtype", Int8)
        space = getattr(arg, "memspace", 0)
    addrspace = getattr(space, "value", space)
    return dtype, int(addrspace)


def _build_kernel_attrs(config: BaseDSL.LaunchConfig) -> dict:
    """Build launch-time CUDA function attrs that are known before compilation."""
    ATTR_SMEM_CARVEOUT = cuda_helpers.cuda.CUfunction_attribute.CU_FUNC_ATTRIBUTE_PREFERRED_SHARED_MEMORY_CARVEOUT
    kernel_attrs = {}
    if config.preferred_smem_carveout is not None:
        assert isinstance(config.preferred_smem_carveout, int)
        kernel_attrs = {ATTR_SMEM_CARVEOUT: config.preferred_smem_carveout}

    return kernel_attrs


def _base_cu_attrs() -> dict:
    """The ``cu_attrs`` every kernel op carries, independent of launch config.

    ``cu_attrs`` is the only channel that reaches the driver on the CUDA dialect
    path: ``createLoadFunc`` replays it through ``cudaFuncSetAttribute`` inside
    the generated ``cuda_load_to_device``, which every launch path executes.
    Kept here so the kernel-op builders and the launch-config-aware path cannot
    drift apart.
    """
    return {
        str(
            cuda_dialect.CUFunctionAttribute.non_portable_cluster_size_allowed
        ): ir.IntegerAttr.get(ir.IntegerType.get_signless(32), 1),
        str(
            cuda_dialect.CUFunctionAttribute.max_dynamic_shared_size_bytes
        ): cuda_dialect.DevMaxSharedMemoryOptinAttr.get(),
    }


def _is_pyir_watched_meta(value: object) -> bool:
    """Return whether ``value`` may be promoted from a PyIR meta value.

    Watched integers and booleans deliberately subclass ``int`` and are not
    recognized by ``is_dynamic_expression``. Treating their trace-time shadow
    as exact would leave stale launch metadata if PyIR later promotes the slot.
    """

    try:
        from ..base_dsl.pyir_runtime import _WatchedM
    except ImportError:
        return False
    return isinstance(value, _WatchedM)


def _static_launch_dim(dims: Sequence[Any]) -> tuple[int, int, int] | None:
    """Return a verified static CUDA dimension, or ``None`` for SSA values."""

    normalized: list[int] = []
    for dim in dims:
        value = dim.value if isinstance(dim, Integer) else dim
        if _is_pyir_watched_meta(value):
            return None
        if is_dynamic_expression(value):
            return None
        if isinstance(value, bool) or not isinstance(value, Integral):
            return None
        value = int(value)
        if value <= 0 or value > CUDA_LAUNCH_DIM_MAX:
            return None
        normalized.append(value)
    if len(normalized) != 3:
        return None
    return tuple(normalized)  # type: ignore[return-value]


def _static_launch_bool(value: object) -> bool | None:
    """Return a verified static launch Boolean, or ``None`` for SSA values."""

    if isinstance(value, Boolean):
        value = value.value
        if _is_pyir_watched_meta(value):
            return None
        # Static DSL booleans use the integer representation inherited from
        # ``Integer`` even though their constructor canonicalizes through bool.
        if isinstance(value, int) and value in (0, 1):
            return bool(value)
    return value if isinstance(value, bool) else None


def _build_launch_facts_attr(config: BaseDSL.LaunchConfig) -> ir.DictAttr:
    """Encode exact facts from the same ``LaunchConfig`` used for launch.

    Mixed preferred/fallback cluster launches omit ``exact_cluster_dim`` when
    the runtime may select different shapes. Dynamic fields are omitted rather
    than represented as exact facts.
    """

    cluster_launch = config.has_cluster or config.has_fallback_cluster
    facts: dict[str, ir.Attribute] = {
        LAUNCH_FACTS_SCHEMA_VERSION_FIELD: int64_attr(LAUNCH_FACTS_SCHEMA_VERSION),
        CLUSTER_LAUNCH_FIELD: ir.BoolAttr.get(cluster_launch),
    }
    cooperative_launch = _static_launch_bool(config.cooperative)
    if cooperative_launch is not None:
        facts[COOPERATIVE_LAUNCH_FIELD] = ir.BoolAttr.get(cooperative_launch)
    block = _static_launch_dim(config.block)
    if block is not None:
        facts[EXACT_BLOCK_DIM_FIELD] = ir.DenseI64ArrayAttr.get(block)
    grid = _static_launch_dim(config.grid)
    if grid is not None:
        facts[EXACT_GRID_DIM_FIELD] = ir.DenseI64ArrayAttr.get(grid)

    exact_cluster: tuple[int, int, int] | None = None
    if config.has_cluster:
        assert config.cluster is not None
        if not config.has_fallback_cluster:
            exact_cluster = _static_launch_dim(config.cluster)
        else:
            assert config.fallback_cluster is not None
            preferred = _static_launch_dim(config.cluster)
            fallback = _static_launch_dim(config.fallback_cluster)
            if preferred is not None and preferred == fallback:
                exact_cluster = preferred
    elif config.has_fallback_cluster:
        assert config.fallback_cluster is not None
        exact_cluster = _static_launch_dim(config.fallback_cluster)
    if exact_cluster is not None:
        facts[EXACT_CLUSTER_DIM_FIELD] = ir.DenseI64ArrayAttr.get(exact_cluster)
    return ir.DictAttr.get(facts)


class _CompilerPipeline(str, enum.Enum):
    """Logical CuTe compiler stages addressable by scoped options.

    The values describe stable stage boundaries rather than registered MLIR
    pipeline names. Keeping the registered-name mapping here lets compiler
    pipelines be renamed without changing user code.
    """

    CUTE_EXT = "cute_ext"
    CUTE = "cute"

    __str__ = str.__str__


_MLIR_PIPELINE_NAMES = {
    _CompilerPipeline.CUTE_EXT: "lir-to-cute-dsl",
    _CompilerPipeline.CUTE: "cute-to-nvvm",
}


def _format_pipeline_section(pipeline: _CompilerPipeline, options: str) -> str:
    """Format one registered MLIR pipeline and its scoped option body."""
    name = _MLIR_PIPELINE_NAMES[pipeline]
    return f"{name}{{{options}}}" if options else name


def _canonical_tvm_ffi_value(value: Any) -> Any:
    """Convert TVM-FFI spec objects to a deterministic JSON-serializable structure."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if value is inspect.Parameter.empty:
        return "<empty>"
    if isinstance(value, enum.Enum):
        return {
            "__enum__": f"{type(value).__module__}.{type(value).__qualname__}",
            "value": _canonical_tvm_ffi_value(value.value),
        }
    if isinstance(value, bytes):
        return {"__bytes__": value.hex()}
    if isinstance(value, ir.Type):
        return {"__ir_type__": str(value)}
    if isinstance(value, type):
        return {"__type__": f"{value.__module__}.{value.__qualname__}"}
    if isinstance(value, (list, tuple)):
        return [_canonical_tvm_ffi_value(v) for v in value]
    if isinstance(value, dict):
        return [
            [str(k), _canonical_tvm_ffi_value(v)]
            for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))
        ]
    if isinstance(value, (set, frozenset)):
        return sorted(
            (_canonical_tvm_ffi_value(v) for v in value),
            key=lambda x: str(x),
        )
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            "__dataclass__": f"{type(value).__module__}.{type(value).__qualname__}",
            "fields": {
                f.name: _canonical_tvm_ffi_value(getattr(value, f.name))
                for f in dataclasses.fields(value)
            },
        }
    mod = getattr(value, "__module__", "")
    if isinstance(mod, str) and mod.startswith("tvm_ffi"):
        return {
            "__tvm_ffi__": f"{type(value).__module__}.{type(value).__qualname__}:{value}"
        }
    if hasattr(value, "__dict__"):
        return {
            "__obj__": f"{type(value).__module__}.{type(value).__qualname__}",
            "attrs": {
                k: _canonical_tvm_ffi_value(v)
                for k, v in sorted(vars(value).items())
                if not callable(v)
            },
        }
    return repr(value)


class CutlassBaseDSL(BaseDSL):
    """This abstract class provides a DSL for Cutlass."""

    dsl_kind: ClassVar[CutlassFamilyDSL]
    _jit_arg_adapter_scope = JitArgAdapterRegistry.CUDA_DIALECT_SCOPE
    _name_mangling_prefix = "cutlass"
    _ALLOWED_EXTRA_KERNEL_VALUE_ATTRS: frozenset[str] = frozenset()
    _KERNEL_ATTR_SPEC_FIELD: Optional[str] = None
    decorator_location: DSLLocation | None
    _arch_checked: bool = False
    envar: CuTeDSLEnvironmentManager
    _env_class = CuTeDSLEnvironmentManager

    @override
    def _is_supported_arch(self) -> None:
        # Avoid duplicated arch check in one compilation
        if self._arch_checked:
            return

        arch = self.get_arch_enum()
        target_unsupported_archs = False

        if target_version(max_version="13.3"):
            target_unsupported_archs = arch in Arch.RubinArchs()
        if target_unsupported_archs:
            raise DSLRuntimeError(
                f"Unsupported GPU architecture '{arch}' with CUDA toolkit version '{CUDA_VERSION}'.",
                suggestion="Install DSL with a higher CUDA toolkit version.",
            )
        self._arch_checked = True

    @override
    def _create_environment_manager(self) -> CuTeDSLEnvironmentManager:
        """Create the CuTe manager for the concrete DSL variant."""
        return CuTeDSLEnvironmentManager(self.dsl_kind)

    @staticmethod
    def _make_kernel_decorator(
        target_cls: type["CutlassBaseDSL"],
        location: DSLLocation,
        *dargs: Any,
        **dkwargs: Any,
    ) -> Any:
        """Build a ``@kernel`` decorator that dispatches through ``target_cls``.

        Centralises the ``attributes=...`` kwarg handling shared by
        ``CuTeDSL.kernel`` and ``CuteExperimentalDSL.kernel``. When
        ``attributes`` is supplied, the resulting decorator stamps the spec
        onto the function via ``target_cls._KERNEL_ATTR_SPEC_FIELD`` before
        running the normal jit wrapping logic. The caller is responsible for
        resolving the user's call site, so source locations point there rather
        than at this helper.
        """
        attr_spec = dkwargs.pop("attributes", None)
        kernel_decorator = BaseDSL.jit_runner(
            target_cls, "_kernel_helper", location, *dargs, **dkwargs
        )
        if attr_spec is None:
            return kernel_decorator

        def attach_and_decorate(func: Callable[..., None]) -> Callable[..., None]:
            if target_cls._KERNEL_ATTR_SPEC_FIELD is None:
                raise DSLUserCodeError(
                    DiagId.CONFIG_ATTRIBUTES_UNSUPPORTED,
                )
            setattr(func, target_cls._KERNEL_ATTR_SPEC_FIELD, attr_spec)
            return kernel_decorator(func)

        return attach_and_decorate

    def __init__(
        self,
        compiler_provider: compiler.Compiler,
        pass_sm_arch_name: str,
        device_compilation_only: bool = False,
        preprocess: bool = False,
    ) -> None:
        super().__init__(
            name=str(self.dsl_kind),
            dsl_package_name=["cutlass"],
            compiler_provider=compiler_provider,
            pass_sm_arch_name=pass_sm_arch_name,
            device_compilation_only=device_compilation_only,
            preprocess=preprocess,
        )
        self._smem_partition_num: Optional[int] = 2
        self._smem_usage_tracker: Optional[tuple] = None
        # extra function to convert cute arguments to tvm ffi spec params
        # this needs to be reverse registered because the arg convention
        # depends on the runtime type of the DSL arguments
        self._tvm_ffi_args_spec_converter: Optional[Callable[..., Any]] = None
        # KernelLaunchers built during the current host trace, so we can reject
        # any left un-launched (see `_track_deferred_kernel_launches`); None
        # when no host body is being traced.
        self._pending_launches: Optional[List["KernelLauncher"]] = None

    @contextmanager
    def _track_deferred_kernel_launches(self) -> Generator[None, None, None]:
        # Calling a @cute.kernel returns a KernelLauncher; the kernel only runs
        # when it is launched. A bare `my_kernel(...)` statement thus compiles
        # to nothing. Launchers built here register on `_pending_launches`; on
        # clean exit any that were never launched are a mistake. (On an
        # exception the generator resumes at `yield`, so the check is skipped.)
        outer, self._pending_launches = self._pending_launches, []
        try:
            yield
            pending = self._pending_launches
        finally:
            self._pending_launches = outer
        for launcher in pending:
            if not launcher._launched:
                filename, lineno, col, end_col = launcher._creation_loc
                raise DSLUserCodeError(
                    DiagId.LAUNCH_NEVER_ISSUED,
                    filename=filename,
                    lineno=lineno,
                    col_offset=col,
                    end_col_offset=end_col,
                    kernel_name=getattr(launcher.funcBody, "__name__", "<kernel>"),
                )

    def _set_smem_tracking(
        self, allocator: object, callback: Callable[[object], int]
    ) -> None:
        self._smem_usage_tracker = (allocator, callback)

    def _reset_smem_tracking(self) -> None:
        self._smem_usage_tracker = None

    def _get_smem_usage(self) -> int:
        if not self._smem_usage_tracker:
            return 0
        allocator, callback = self._smem_usage_tracker
        return callback(allocator)

    # this method is not useful for cutlass_dsl, so we only provide a dummy implementation.
    def _is_tensor_descriptor(self, maybe_tensor_descriptor: object) -> bool:
        return False

    # this method is not useful for cutlass_dsl, so we only provide a dummy implementation.
    def _handle_tensor_descriptor(
        self, maybe_tensor: object, arg_name: str, need_gpu_memory: bool
    ) -> bool:
        return False

    def _collect_raw_kernel_attrs_from_decorator(
        self, func_body: Callable[..., None], func_args: tuple
    ) -> dict:
        field = self._KERNEL_ATTR_SPEC_FIELD
        if field is None:
            return {}
        attr_spec = getattr(func_body, field, None)
        if attr_spec is None:
            return {}

        if isinstance(attr_spec, dict):
            return attr_spec
        if callable(attr_spec):
            # Resolver signature: (owner, kernel_name) -> dict | None
            # *owner* is the first argument passed to the kernel (typically
            # ``self``), or ``None`` for free-function kernels.
            owner = func_args[0] if func_args else None
            resolved = attr_spec(owner, func_body.__name__)
            if resolved is None:
                return {}
            if not isinstance(resolved, dict):
                raise DSLUserCodeError(
                    DiagId.CONFIG_RESOLVER_INVALID_RETURN,
                )
            return resolved

        raise DSLUserCodeError(
            DiagId.CONFIG_ATTRIBUTES_INVALID_TYPE,
        )

    def _collect_extra_kernel_value_attrs(
        self, func_body: Callable[..., None], func_args: tuple, func_kwargs: dict
    ) -> dict[str, ir.Attribute]:
        del func_kwargs
        raw_attrs = self._collect_raw_kernel_attrs_from_decorator(func_body, func_args)
        if not raw_attrs:
            return {}
        return self._convert_extra_kernel_value_attrs(raw_attrs)

    def _convert_extra_kernel_value_attrs(
        self, raw_attrs: dict[str, Any]
    ) -> dict[str, ir.Attribute]:
        """Validate and convert resolved kernel attributes to MLIR attributes."""
        converted_attrs: dict[str, ir.Attribute] = {}
        for key, value in raw_attrs.items():
            if key not in self._ALLOWED_EXTRA_KERNEL_VALUE_ATTRS:
                allowed_keys = ", ".join(sorted(self._ALLOWED_EXTRA_KERNEL_VALUE_ATTRS))
                if allowed_keys:
                    suggestion = f"Use one of the allowed keys: {allowed_keys}."
                else:
                    suggestion = f"No extra kernel function attributes are supported for '{self.name}'."
                raise DSLUserCodeError(
                    DiagId.CONFIG_ATTR_KEY_UNSUPPORTED,
                    key=key,
                    suggestion=suggestion,
                )
            if isinstance(value, ir.Attribute):
                converted_attrs[key] = value
            elif isinstance(value, str):
                converted_attrs[key] = ir.StringAttr.get(value)
            else:
                raise DSLUserCodeError(
                    DiagId.CONFIG_ATTR_VALUE_TYPE_INVALID,
                    key=key,
                )
        return converted_attrs

    def _build_gpu_module(
        self, attrs: dict[str, str], loc: Optional[ir.Location] = None
    ) -> None:
        log().info(f"self : {self}")
        log().info(f"Building GPU module for {self.name}")
        self.gpu_module = gpu.GPUModuleOp(ir.StringAttr.get("kernels"), loc=loc)
        log().info(f"GPU module: {self.gpu_module}")
        with ir.InsertionPoint(self.gpu_module.bodyRegion.blocks.append(*[])):
            pass

        for attr_name in attrs:
            self.gpu_module.attributes[attr_name] = ir.Attribute.parse(attrs[attr_name])

    def _get_pipeline(self, pipeline: Optional[str]) -> str:
        pipeline = super()._get_pipeline(pipeline)
        self._validate_pipeline_options(pipeline, self._active_compiler_pipelines())
        if pipeline is None:
            # cubin format is required to be cubin as we launch cuda module at python level.
            cute_options = (
                "check-inline-asm=false cubin-format=bin "
                + self.compile_options.to_str()
                + "use-auto-fdd-pass=false "
                + "use-grid-invariant-code-motion-pass=false "
            )
            cute_options = self.compile_options.merge_pipeline_options(
                _CompilerPipeline.CUTE, cute_options
            )
            if (
                _CompilerPipeline.CUTE.value
                in self.compile_options.configured_pipelines
            ):
                # The Python runtime requires a loadable cubin. Opaque user
                # options precede this driver invariant, so the invariant wins
                # without the DSL interpreting individual pass option names.
                separator = (
                    "" if not cute_options or cute_options[-1].isspace() else " "
                )
                cute_options += separator + "cubin-format=bin "
            return (
                "builtin.module("
                + _format_pipeline_section(_CompilerPipeline.CUTE, cute_options)
                + ")"
            )

        return pipeline

    def _validate_pipeline_options(
        self,
        custom_pipeline: Optional[str],
        active_pipelines: frozenset[_CompilerPipeline],
    ) -> None:
        """Reject scoped options that the selected route cannot consume."""
        configured = self.compile_options.configured_pipelines
        if not configured:
            return
        if custom_pipeline is not None:
            raise DSLUserCodeError(
                "Scoped pipeline options cannot be combined with a custom "
                "pass pipeline supplied through pipeline= or "
                "CUTE_DSL_PIPELINE because they are merged only into the "
                "default compiler pipelines.",
                suggestion=(
                    "Put the options directly in the custom pipeline string, "
                    "unset CUTE_DSL_PIPELINE if applicable, or use the default "
                    "pipeline."
                ),
            )
        active_pipeline_names = frozenset(
            pipeline.value for pipeline in active_pipelines
        )
        inactive = configured - active_pipeline_names
        if inactive:
            names = ", ".join(sorted(inactive))
            raise DSLUserCodeError(
                f"Options were provided for inactive pipeline(s): {names}.",
                suggestion=(
                    "Select a compilation route that includes those pipelines "
                    "or remove their scoped options."
                ),
            )

    def _active_compiler_pipelines(self) -> frozenset[_CompilerPipeline]:
        """Return the stages used by this DSL's default compilation route."""
        return frozenset({_CompilerPipeline.CUTE})

    def _validate_compile_pipeline_options(
        self,
        pipeline: Optional[str],
        *,
        compile_to_precompiled_mlir: bool,
    ) -> None:
        """Validate scoped intent at the shared compile funnel."""
        custom_pipeline = BaseDSL._get_pipeline(self, pipeline)
        if compile_to_precompiled_mlir or self.envar.dryrun:
            active_pipelines: frozenset[_CompilerPipeline] = frozenset()
        else:
            active_pipelines = self._active_compiler_pipelines()
        self._validate_pipeline_options(custom_pipeline, active_pipelines)

    def _get_extension_pipeline(self, pipeline: Optional[str]) -> str:
        """Return the compiler pipeline used by CuTe extension APIs."""
        pipeline = BaseDSL._get_pipeline(self, pipeline)
        self._validate_pipeline_options(pipeline, self._active_compiler_pipelines())
        if pipeline is None:
            # Build each logical stage independently so options cannot leak
            # from extension lowering into the CuTe-to-NVVM pipeline.
            lir_options = self.compile_options.merge_pipeline_options(
                _CompilerPipeline.CUTE_EXT, ""
            )
            # PyIR is a frontend-state invariant, not a user pass option. Put
            # it after the opaque group so it remains authoritative without
            # parsing or reserving names in the DSL.
            if self.envar.enable_pyir:
                separator = "" if not lir_options or lir_options[-1].isspace() else " "
                lir_options += separator + "enable-pyir=true"
            cute_options = (
                "check-inline-asm=false cubin-format=bin enable-cuda-dialect "
                + self.compile_options.to_str()
                + "use-auto-fdd-pass=false "
                + "use-grid-invariant-code-motion-pass=false "
            )
            cute_options = self.compile_options.merge_pipeline_options(
                _CompilerPipeline.CUTE, cute_options
            )
            if (
                _CompilerPipeline.CUTE.value
                in self.compile_options.configured_pipelines
            ):
                separator = (
                    "" if not cute_options or cute_options[-1].isspace() else " "
                )
                cute_options += separator + "cubin-format=bin "
            return (
                "builtin.module("
                + _format_pipeline_section(_CompilerPipeline.CUTE_EXT, lir_options)
                + ", "
                + _format_pipeline_section(_CompilerPipeline.CUTE, cute_options)
                + ")"
            )
        return pipeline

    def preprocess_pipeline(self, pipeline: str, arch: str) -> str:
        pipeline = super().preprocess_pipeline(pipeline, arch)
        pipeline = (
            pipeline.rstrip("})")
            + " enable-cuda-dialect=true cuda-dialect-external-module=true})"
        )
        return pipeline

    def _enter_gpu_module(self) -> ir.InsertionPoint:
        log().info(f"self: {self}")
        log().info(f"Entering GPU module for {self.name}")
        log().info(f"GPU module: {self.gpu_module}")
        return ir.InsertionPoint(self.gpu_module.bodyRegion.blocks[0])

    def generate_func_ret_op(
        self,
        loc: Optional[ir.Location] = None,
        ip: Optional[ir.InsertionPoint] = None,
        _use_extension_compilation: Optional[bool] = None,
    ) -> None:
        raise NotImplementedError(
            "generate_func_ret_op() must be implemented by subclasses."
        )

    def generate_func_op(
        self,
        arg_types: List[ir.Type],
        arg_attrs: Optional[List[ir.Attribute]],
        kernel_name: str,
        loc: Optional[ir.Location] = None,
    ) -> ir.Operation:
        raise NotImplementedError(
            "generate_func_op() must be implemented by subclasses."
        )

    def _generate_kernel_attrs(self, config: BaseDSL.LaunchConfig) -> dict:
        assert isinstance(config, BaseDSL.LaunchConfig), (
            f"Expect LaunchConfig for @kernel, but got {type(config)}"
        )

        ret = {LAUNCH_FACTS_ATTR: _build_launch_facts_attr(config)}
        if not config.has_max_number_threads():
            block_str = ", ".join(map(str, config.block))
            has_dynamic = any(is_dynamic_expression(dim) for dim in config.block)
            if not has_dynamic:
                # Case 1. Auto-generate reqntid from block size
                ret["nvvm.reqntid"] = ir.Attribute.parse(f"array<i32 : {block_str}>")
            else:
                # Case 2. Don't auto-generate reqntid from block size
                self.print_warning_once(
                    f"Dynamic variable in block size {block_str}, cannot auto-generate `nvvm.reqntid`"
                )
        else:
            # Case 3. Use user-defined value for maxntid
            max_ntid_str = ", ".join(map(str, config.max_number_threads))
            for value in config.max_number_threads:
                if is_dynamic_expression(value):
                    raise DSLUserCodeError(
                        DiagId.CONFIG_MAX_THREADS_DYNAMIC,
                    )
            # Use user-defined maxntid
            ret["nvvm.maxntid"] = ir.Attribute.parse(f"array<i32 : {max_ntid_str}>")

        # Add optional minimum blocks per multiprocessor
        if config.min_blocks_per_mp > 0:
            ret["nvvm.minctasm"] = ir.Attribute.parse(
                f"{config.min_blocks_per_mp} : i32"
            )
        # Add optional maximum shared memory per multiprocessor
        # to support preferred shared memory carveout calculation
        # Infer carveout only from a device matching the compilation target.
        if config.preferred_smem_carveout is None and config.min_blocks_per_mp > 1:
            target_arch = self.get_arch_enum()
            try:
                major, minor = cuda_helpers.get_compute_capability_major_minor()
            except DSLCudaRuntimeError:
                major, minor = None, None
            if (major, minor) == (target_arch.major, target_arch.minor):
                max_smem_per_mp = cuda_helpers.get_device_attribute(
                    cuda_helpers.cuda.CUdevice_attribute.CU_DEVICE_ATTRIBUTE_MAX_SHARED_MEMORY_PER_MULTIPROCESSOR
                )
                ret["smem.max_smem_per_mp"] = ir.Attribute.parse(
                    f"{max_smem_per_mp} : i64"
                )
            else:
                device_arch = (
                    f"sm_{major}{minor}"
                    if major is not None and minor is not None
                    else "unavailable"
                )
                self.print_warning_once(
                    f"Skip auto `preferred_smem_carveout` for target {target_arch}: "
                    f"CUDA device architecture is {device_arch}. "
                    "Automatic carveout setting requires a matching device."
                )

        # Carry the carveout preference to the driver through `cu_attrs`, which
        # `createLoadFunc` replays inside the generated `cuda_load_to_device`.
        # `_build_kernel_attrs` only reaches the legacy `JitModule` path, which
        # applies `kernel_info` itself; the CUDA dialect executor stores
        # `kernel_info` without ever reading it, so without this the setting is
        # silently dropped there. These attributes are assigned onto the kernel
        # op after `generate_func_op` has built it, so the entry must repeat the
        # base attributes rather than only add to them.
        if config.preferred_smem_carveout is not None:
            ret["cu_attrs"] = ir.DictAttr.get(
                {
                    **_base_cu_attrs(),
                    str(
                        cuda_dialect.CUFunctionAttribute.preferred_shared_memory_carveout
                    ): ir.IntegerAttr.get(
                        ir.IntegerType.get_signless(32),
                        config.preferred_smem_carveout,
                    ),
                }
            )

        # Pass user config specified smem size to support calculation
        if config.smem is not None and isinstance(config.smem, int):
            ret["smem.config_smem_size"] = ir.Attribute.parse(f"{config.smem} : i64")

        # Allow mutually exclusive code paths to reuse shared memory
        if config.smem_merge_branch_allocs:
            ret["smem.merge_branch_allocs"] = ir.UnitAttr.get()

        # Hint compiler to keep the dynamic-SMEM base ptr in a warp-uniform register
        if config.hint_smem_base_uniform:
            ret["smem.hint_smem_base_uniform"] = ir.UnitAttr.get()

        # Set smem partition num
        if self._smem_partition_num is not None:
            ret["smem.partition_num"] = ir.IntegerAttr.get(
                ir.IntegerType.get_signless(32), self._smem_partition_num
            )

        return ret

    @staticmethod
    def _normalize_static_cluster_dim(dim: Any, config_name: str) -> int:
        if is_dynamic_expression(dim):
            raise DSLUserCodeError(
                DiagId.CONFIG_CLUSTER_DYNAMIC,
                config_name=config_name,
            )

        value = dim.value if isinstance(dim, Integer) else dim
        if isinstance(value, bool) or not isinstance(value, Integral):
            raise DSLUserCodeError(
                DiagId.TYPE_CLUSTER_NOT_INT,
                config_name=config_name,
            )

        return int(value)

    @classmethod
    def _materialize_cluster_shape_attr(
        cls, dims: Sequence[Any], config_name: str
    ) -> ir.Attribute:
        normalized_dims = [
            cls._normalize_static_cluster_dim(dim, config_name) for dim in dims
        ]
        dims_str = ",".join(map(str, normalized_dims))
        return ir.Attribute.parse(f'#cute.shape<"({dims_str})">')

    @staticmethod
    def _cluster_dims_are_static(dims: Sequence[Any]) -> bool:
        """Return whether every cluster dimension is known at trace time."""
        return not is_dynamic_expression(list(dims))

    @classmethod
    def _get_cluster_kernel_attrs(
        cls, config: BaseDSL.LaunchConfig
    ) -> dict[str, ir.Attribute]:
        if config.has_fallback_cluster and not config.has_cluster:
            raise DSLUserCodeError(
                DiagId.CONFIG_FALLBACK_CLUSTER_REQUIRES_CLUSTER,
            )

        if config.has_fallback_cluster:
            assert config.cluster is not None
            assert config.fallback_cluster is not None
            # Preferred and fallback shapes must both be encoded as static kernel
            # attributes. Dynamic dimensions instead flow through the runtime
            # launch configuration, so neither attribute can be attached.
            if not (
                cls._cluster_dims_are_static(config.cluster)
                and cls._cluster_dims_are_static(config.fallback_cluster)
            ):
                return {}
            if not (
                cls._cluster_dims_are_static(config.cluster)
                and cls._cluster_dims_are_static(config.fallback_cluster)
            ):
                return {}
            if tuple(config.cluster) == tuple(config.fallback_cluster):
                return {
                    "cluster_shape": cls._materialize_cluster_shape_attr(
                        config.cluster, "cluster"
                    )
                }
            return {
                "preferred_cluster_shape": cls._materialize_cluster_shape_attr(
                    config.cluster, "cluster"
                ),
                "cluster_shape": cls._materialize_cluster_shape_attr(
                    config.fallback_cluster, "fallback_cluster"
                ),
            }

        if config.has_cluster:
            assert config.cluster is not None
            # Dynamic cluster dimensions are carried by the runtime launch and
            # cannot be represented by the static cluster_shape attribute.
            if not cls._cluster_dims_are_static(config.cluster):
                return {}
            return {
                "cluster_shape": cls._materialize_cluster_shape_attr(
                    config.cluster, "cluster"
                )
            }

        return {}

    @functools.lru_cache(maxsize=1)
    def get_version(self) -> Any:
        """
        Get the version of cutlass dsl, used for computing the hash key of the cache.
        Including source python files and the shared library.
        """
        dsl_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        loaded = sys.modules.get("cutlass._mlir._mlir_libs._cutlass_ir")
        loaded_file = getattr(loaded, "__file__", None) if loaded is not None else None
        if not loaded_file:
            # Loader hasn't run (very early import path, or someone deleted
            # the sys.modules entry). Force it to run via import_module.
            # This is idempotent if the module is already loaded.
            # Otherwise this routes through the CTK-aware loader in
            # _mlir_libs/__init__.py so we fingerprint exactly the binary
            # the runtime would use. Avoids a non-deterministic glob
            # fallback (which could pick the wrong flavor when both cu12
            # and cu13 .so files coexist).
            from importlib import import_module

            try:
                loaded = import_module("cutlass._mlir._mlir_libs._cutlass_ir")
            except ImportError as e:
                raise DSLRuntimeError(
                    "Could not load cutlass._mlir._mlir_libs._cutlass_ir. "
                    "Please re-install the package."
                ) from e
            loaded_file = getattr(loaded, "__file__", None)
            if not loaded_file:
                raise DSLRuntimeError(
                    "Loaded cutlass._mlir._mlir_libs._cutlass_ir has no "
                    "__file__ attribute. Please re-install the package."
                )
        giant_dso_name = Path(loaded_file).name
        digests = [(giant_dso_name, _get_baked_dso_digest(giant_dso_name))]
        py_files = []

        # Walk the filesystem to collect .py files for hashing. We deliberately
        # avoid pkgutil.walk_packages here because it imports every module it
        # discovers — and modules with top-level decorator side effects (e.g.
        # _mlir_helpers/arith.py's @ir.register_value_caster) blow up if they
        # end up reachable via two import paths in the same process. The hash
        # only needs file contents, not importability.
        for entry in sorted(os.listdir(dsl_path)):
            sub = os.path.join(dsl_path, entry)
            if not os.path.isdir(sub):
                continue
            if not os.path.isfile(os.path.join(sub, "__init__.py")):
                # Skip non-package directories (build/, examples/, doc/, ...).
                # This matches pkgutil.walk_packages, which only descends into
                # regular packages found on the given path list.
                continue
            for root, dirs, fnames in os.walk(sub):
                # Only descend into subdirectories that are themselves
                # regular packages — matches pkgutil.walk_packages, which
                # treats dirs without __init__.py as outside the import
                # namespace and skips them.
                dirs[:] = [
                    d
                    for d in dirs
                    if d != "__pycache__"
                    and os.path.isfile(os.path.join(root, d, "__init__.py"))
                ]
                for fname in fnames:
                    if not fname.endswith(".py"):
                        continue
                    path = os.path.join(root, fname)
                    rel = os.path.relpath(path, dsl_path)
                    no_ext = rel[: -len(".py")]
                    init_suffix = os.sep + "__init__"
                    if no_ext.endswith(init_suffix):
                        no_ext = no_ext[: -len(init_suffix)]
                    key = "cutlass." + no_ext.replace(os.sep, ".")
                    py_files.append((key, path))

        def _hash_py_file(item: tuple[str, str]) -> tuple[str, bytes]:
            key, path = item
            try:
                with open(path, "rb") as f:
                    content = f.read()
            except OSError as e:
                raise DSLRuntimeError(
                    f"Failed to read module file {key}. "
                    "The file may not exist or may not be readable. "
                    "Please re-install the package."
                ) from e
            return key, hashlib.sha256(content).digest()

        # Reading a few thousand source files is I/O-latency bound (network
        # filesystems especially), so hash them in a thread pool.
        with ThreadPoolExecutor(max_workers=_get_max_cpu_threads()) as ex:
            digests.extend(ex.map(_hash_py_file, py_files))

        version_hash = hashlib.sha256()
        # Since digests list is in arbitrary order, sort by key for determinism
        for key, digest in sorted(digests):
            version_hash.update(key.encode("utf-8"))
            version_hash.update(digest)

        return version_hash

    def get_return_types(self) -> List[ir.Type]:
        """
        Get the return types of the function.
        With cuda dialect, the return type is i32 to indicate cuda result.
        """
        i32_ty = ir.IntegerType.get_signless(32)
        return [i32_ty]

    def generate_default_return_values(
        self, ip: Optional[ir.InsertionPoint] = None
    ) -> List[ir.Value]:
        """
        Generate the default return values of the function.
        With cuda dialect, the default return value is 0 to indicate success.
        """
        if ip is None:
            raise DSLRuntimeError("ip is required to generate default return values")
        return_types = self.get_return_types()
        if len(return_types) != 1:
            raise DSLRuntimeError(
                f"Expected exactly one return type, but got {len(return_types)}"
            )
        return_type = return_types[0]
        with ip:
            zero = arith.ConstantOp(return_type, 0).result
        return [zero]

    def _runtime_can_run_compiled(
        self, runtime_arch: Optional[str], compiled_arch: Optional[str]
    ) -> bool:
        """Allow a family-portable target (e.g. sm_100f) to run on its family
        hardware (e.g. sm_100a), in addition to an exact arch match."""
        if runtime_arch == compiled_arch:
            return True
        if runtime_arch is None or compiled_arch is None:
            return False
        from ..base_dsl import Arch

        try:
            return Arch.from_string(runtime_arch).can_run_binary_built_for(
                Arch.from_string(compiled_arch)
            )
        except KeyError:
            return False

    @staticmethod
    def _module_requires_workspace_query_func(module: ir.Module) -> bool:
        """Return whether extension finalization must emit a workspace query."""
        requires_workspace_query_func = False

        def check_op(op: ir.Operation) -> ir.WalkResult:
            nonlocal requires_workspace_query_func
            if op.name == "lir.func":
                requires_workspace_query_func = True
                return ir.WalkResult.INTERRUPT
            return ir.WalkResult.ADVANCE

        # A post-order walk visits the whole kernel before seeing lir.func.
        # Its presence alone determines this requirement, independent of body.
        module.operation.walk(
            check_op,
            walk_order=ir.WalkOrder.PRE_ORDER,
            op_class=cutlass_lir.FuncOp if cutlass_lir is not None else None,
        )
        return requires_workspace_query_func

    def _resolve_tvm_ffi_args_spec(
        self,
        function_name: str,
        signature: inspect.Signature,
        full_args: Any,
        full_kwargs: Any,
        adapted_args: list[Any] | None = None,
    ) -> tuple[Any, Any, Any] | None:
        """Compute TVM-FFI argument specs when TVM-FFI is enabled, or None."""
        if not self.compile_options.enable_tvm_ffi:
            return None
        if self._tvm_ffi_args_spec_converter is None:
            from cutlass.cute._tvm_ffi_args_spec_converter import (
                attach_args_spec_converter,
            )

            attach_args_spec_converter(self)
        assert self._tvm_ffi_args_spec_converter is not None
        try:
            return self._tvm_ffi_args_spec_converter(
                function_name,
                signature,
                full_args or (),
                full_kwargs or {},
                adapted_args,
            )
        except ModuleNotFoundError:
            # Defer missing-tvm_ffi diagnostic to compile_and_cache.
            return None

    def get_extra_module_hash_bytes(
        self,
        function_name: str,
        sig: inspect.Signature,
        args: tuple[Any, ...],
        kwonlyargs: dict[str, Any],
        adapted_args: list[Any] | None = None,
    ) -> bytes:
        """Mix TVM-FFI ABI / kwargs / dataclass / launch-check state into the cache key."""
        import hashlib
        import json

        enable_tvm_ffi = bool(self.compile_options.enable_tvm_ffi)
        debug_launch_check = bool(self.compile_options.debug_launch_check)
        resolved = (
            self._resolve_tvm_ffi_args_spec(
                function_name, sig, args, kwonlyargs, adapted_args
            )
            if enable_tvm_ffi
            else None
        )
        self._cached_tvm_ffi_resolved = (
            (function_name, sig, resolved) if resolved is not None else None
        )
        payload = {
            "enable_tvm_ffi": enable_tvm_ffi,
            "debug_launch_check": debug_launch_check,
            "tvm_ffi_spec": (
                _canonical_tvm_ffi_value(resolved) if resolved is not None else None
            ),
        }
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).digest()

    def compile_and_cache(
        self,
        module: ir.Module,
        module_hash: "str | None",
        function_name: str,
        pipeline: Optional[str],
        signature: inspect.Signature,
        no_cache: bool,
        no_jit_engine: bool,
        func_type: Callable[..., Any] = CudaDialectJitCompiledFunction,
        *,
        extra_link_libs: tuple[str, ...] = (),
        full_args: Optional[tuple] = None,
        full_kwargs: Optional[dict] = None,
        dynamic_args: Optional[list] = None,
        dynamic_kwargs: Optional[dict] = None,
        original_function_name: Optional[str] = None,
        funcBody: Optional[Callable[..., None]] = None,
        adapted_args: list[Any] | None = None,
    ) -> CudaDialectJitCompiledFunction:
        """
        Compile the module and cache the result.

        :param module: The MLIR module to compile.
        :param module_hash: The hash of the MLIR module.
        :param function_name: The name of the function to compile.
        :param pipeline: The pipeline to use for compilation.
        :param signature: The signature of the function to compile.
        :param no_cache: Whether to cache the result.
        :param no_jit_engine: Whether to create JIT execution engine.
        :param full_args: The full arguments to use for compilation.
        :param full_kwargs: The full keyword arguments to use for compilation.
        :param dynamic_args: The dynamic arguments to use for compilation.
        :param dynamic_kwargs: The dynamic keyword arguments to use for compilation.
        :param original_function_name: The name of the original function without mangling.
        :param adapted_args: Adapted version of the original Python arguments.
          Elements are in signature order, with None values for arguments that
          did not need to be adapted to be processed which creating
          the MLIR arguments.
        :return: The compiled function.
        """
        requires_workspace_query_func = self._module_requires_workspace_query_func(
            module
        )
        if self.compile_options.enable_tvm_ffi:
            # TVM FFI post compile logic
            # attach extra ABI function to the MLIR module
            from .tvm_ffi_provider import (
                TVMFFIJitCompiledFunction,
                TVMFFIJitCompiledFunctionWithKwargs,
                TVMFFICuteCallProvider,
                _create_tvm_ffi_engine,
            )
            from cutlass.base_dsl.tvm_ffi_builder import attach_ffi_func

            cached_resolved = getattr(self, "_cached_tvm_ffi_resolved", None)
            if (
                cached_resolved is not None
                and cached_resolved[0] == function_name
                and cached_resolved[1] == signature
            ):
                self._cached_tvm_ffi_resolved = None
                (
                    tvm_ffi_spec_params,
                    kwargs_wrapper_spec,
                    map_dataclass_to_tuple,
                ) = cached_resolved[2]
            else:
                if self._tvm_ffi_args_spec_converter is None:
                    from cutlass.cute._tvm_ffi_args_spec_converter import (
                        attach_args_spec_converter,
                    )

                    attach_args_spec_converter(self)
                assert self._tvm_ffi_args_spec_converter is not None
                (
                    tvm_ffi_spec_params,
                    kwargs_wrapper_spec,
                    map_dataclass_to_tuple,
                ) = self._tvm_ffi_args_spec_converter(
                    function_name, signature, full_args, full_kwargs, adapted_args
                )
            tvm_ffi_provider = TVMFFICuteCallProvider(
                function_name, has_gpu_module=self.num_kernels > 0
            )
            shared_libs = self.get_shared_libs(extra_link_libs)

            # ensure we run the postprocessor hook after the compiler has run its passes
            def post_compile_hook(module: ir.Module) -> None:
                from cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder import (
                    TVMFFIFunctionBuilder,
                )

                with module.context, module.operation.location:
                    # When reloading a lowered module from the on-disk file cache,
                    # the TVM-FFI wrapper and preflight instrumentation are already
                    # attached under the exact TVM-FFI-keyed module_hash.
                    if TVMFFIFunctionBuilder(module)._module_symbol_exists(
                        module, f"__tvm_ffi_{function_name}"
                    ):
                        return
                    if self.compile_options.debug_launch_check:
                        # debug{launch-check} changes the module bytecode here,
                        # so it is naturally represented in the JIT cache key.
                        TVMFFIFunctionBuilder(
                            module
                        ).instrument_cuda_launch_preflight_checks(function_name)
                    # attach the tvm ffi function to the mlir module
                    attach_ffi_func(
                        module,
                        function_name,
                        tvm_ffi_spec_params,
                        tvm_ffi_provider,
                        fn_display_name=original_function_name,
                    )
                    tvm_ffi_provider.attach_module_initializer(module)
                module.operation.verify()

            def _make_compiled_func(*args: Any, **kwargs: Any) -> Any:
                # Route through the kwargs-capable compiled class whenever
                # the signature has kwonly/defaults OR any positional arg
                # carries a dataclass instance (detected by the spec
                # converter, including Union[...] over dataclasses). The
                # kwargs wrapper is the only place tvm-ffi's
                # ``map_dataclass_to_tuple`` unpack hook fires.
                if (
                    kwargs_wrapper_spec.kwonly_names
                    or kwargs_wrapper_spec.arg_defaults
                    or kwargs_wrapper_spec.arg_names
                    or map_dataclass_to_tuple
                ):
                    return TVMFFIJitCompiledFunctionWithKwargs(
                        *args,
                        **kwargs,
                        shared_libs=shared_libs,
                        kwargs_wrapper_spec=kwargs_wrapper_spec,
                        map_dataclass_to_tuple=map_dataclass_to_tuple,
                    )
                else:
                    return TVMFFIJitCompiledFunction(
                        *args, **kwargs, shared_libs=shared_libs
                    )

            # ensure the compiler can run post-compile hook after its passes
            # the context will restore the previous post-compile hook after it exits
            with compiler.PostCompileHookContext(
                self.compiler_provider,
                post_compile_hook,
                jit_engine_factory=_create_tvm_ffi_engine,
            ):
                compiled_fn = super().compile_and_cache(
                    module,
                    module_hash,
                    function_name,
                    pipeline,
                    signature,
                    no_cache,
                    no_jit_engine,
                    _make_compiled_func,
                    extra_link_libs=extra_link_libs,
                    full_args=full_args,
                    full_kwargs=full_kwargs,
                    dynamic_args=dynamic_args,
                    dynamic_kwargs=dynamic_kwargs,
                    funcBody=funcBody,
                    adapted_args=adapted_args,
                )
            compiled_fn._requires_workspace_query_func = requires_workspace_query_func
            return compiled_fn  # type: ignore[return-value]

        compiled_fn = super().compile_and_cache(
            module,
            module_hash,
            function_name,
            pipeline,
            signature,
            no_cache,
            no_jit_engine,
            CudaDialectJitCompiledFunction,
            extra_link_libs=extra_link_libs,
            full_args=full_args,
            full_kwargs=full_kwargs,
            dynamic_args=dynamic_args,
            dynamic_kwargs=dynamic_kwargs,
            original_function_name=original_function_name,
            funcBody=funcBody,
            adapted_args=adapted_args,
        )
        compiled_fn._requires_workspace_query_func = requires_workspace_query_func
        return compiled_fn  # type: ignore[return-value]

    @staticmethod
    def cuda_launch_func(
        stream: Union[list, tuple],
        kernel: ir.SymbolRefAttr,
        grid_size_x: Union[Int32, int],
        grid_size_y: Union[Int32, int],
        grid_size_z: Union[Int32, int],
        block_size_x: Union[Int32, int],
        block_size_y: Union[Int32, int],
        block_size_z: Union[Int32, int],
        kernel_operands: List[ir.Value],
        *,
        arch: Arch,
        cluster_size_x: Optional[Union[Int32, int]] = None,
        cluster_size_y: Optional[Union[Int32, int]] = None,
        cluster_size_z: Optional[Union[Int32, int]] = None,
        preferred_cluster_size_x: Optional[Union[Int32, int]] = None,
        preferred_cluster_size_y: Optional[Union[Int32, int]] = None,
        preferred_cluster_size_z: Optional[Union[Int32, int]] = None,
        dynamic_shared_memory_size: Optional[Union[Int64, int]] = None,
        oversized_smem: Literal["auto", "allow", "disable"] = "allow",
        use_pdl: bool = False,
        cooperative: bool = False,
        launch_completion_event: Optional[ir.Value] = None,
        launch_completion_event_flags: Optional[int | Int32] = None,
        programmatic_event: Optional[ir.Value] = None,
        programmatic_event_flags: Optional[int | Int32] = None,
        programmatic_event_trigger_at_block_start: Optional[int | Int32] = None,
        loc: Optional[ir.Location] = None,
        ip: Optional[ir.InsertionPoint] = None,
    ) -> None:
        max_num_attributes = 16
        launch_config_type = cuda_dialect.LaunchConfigType.get(max_num_attributes)

        # `stream` is empty (legacy default stream 0) or holds a single
        # `!cuda.stream` value or 64-bit integer handle, as validated by
        # `_normalize_async_deps`; a handle is cast to `!cuda.stream` the same
        # way the default stream is.  A kernel launch runs on exactly one
        # stream: several entries are refused rather than silently dropping all
        # but the first (gpu.launch tokens are the only multi-dep consumer).
        if len(stream) > 1:
            raise DSLUserCodeError(
                DiagId.LAUNCH_INVALID_STREAM,
                got=f"{len(stream)} entries; "
                "a kernel launch runs on exactly one stream",
            )
        stream_value: Any = stream[0] if len(stream) else 0
        if not isinstance(stream_value, ir.Value):
            stream_value = cuda_dialect.CastOp(
                src=Int64(stream_value).ir_value(loc=loc, ip=ip),
                dst=cuda_dialect.StreamType.get(),
                loc=loc,
                ip=ip,
            )

        dynamic_shared_memory_size = Int64(dynamic_shared_memory_size).ir_value()
        block_size_x = Int32(block_size_x).ir_value()
        block_size_y = Int32(block_size_y).ir_value()
        block_size_z = Int32(block_size_z).ir_value()
        grid_size_x = Int32(grid_size_x).ir_value()
        grid_size_y = Int32(grid_size_y).ir_value()
        grid_size_z = Int32(grid_size_z).ir_value()

        cfg = cuda_dialect.launch_cfg_create(
            # Launch config type
            launch_config_type,
            ir.IntegerAttr.get(ir.IntegerType.get_signless(32), max_num_attributes),
            block_size_x,
            block_size_y,
            block_size_z,
            dynamic_shared_memory_size,
            grid_size_x,
            grid_size_y,
            grid_size_z,
            stream_value,
            loc=loc,
            ip=ip,
        )

        cuda_dialect.launch_cfg_programmatic_stream_serialization_allowed(
            cfg, Int32(use_pdl).ir_value(), loc=loc, ip=ip
        )

        # Check whether the target supports oversized smem
        # Unsupported targets and "disable" skip both opt-in and size queries
        arch_supports_oversized = _supports_oversized_smem(arch)
        if arch_supports_oversized and oversized_smem == "allow":
            # "allow" opt-in oversized smem for supported targets
            cuda_dialect.launch_cfg_shared_memory_mode(
                cfg,
                cuda_dialect.CudaSharedMemoryMode.cudaSharedMemoryModeAllowOversizedSharedMemory,
                loc=loc,
                ip=ip,
            )
        elif arch_supports_oversized and oversized_smem == "auto":
            # "auto" codegen to opt-in when static + dynamic smem exceeds normal limit
            device = cuda_helper.get_device(loc=loc, ip=ip)
            normal_limit = cuda_helper.device_get_attribute(
                cuda_dialect.CUDeviceAttr.maxSharedMemoryPerBlockOptin,
                device,
                loc=loc,
                ip=ip,
            )
            static_smem = cuda_helper.kernel_get_attribute(
                kernel,
                cuda_dialect.CUFunctionAttribute.shared_size_bytes,
                device,
                loc=loc,
                ip=ip,
            )

            def enable() -> None:
                cuda_dialect.launch_cfg_shared_memory_mode(
                    cfg,
                    cuda_dialect.CudaSharedMemoryMode.cudaSharedMemoryModeAllowOversizedSharedMemory,
                    loc=loc,
                )

            # Compare against the normal limit minus CUDA's reported static usage
            needs_oversized = Int64(dynamic_shared_memory_size) > (
                Int64(normal_limit) - Int64(static_smem)
            )
            if_generate(needs_oversized, enable, loc=loc, ip=ip)

        if launch_completion_event is not None:
            event = launch_completion_event
            if launch_completion_event_flags is None:
                launch_completion_event_flags = 0
            flags = Int32(launch_completion_event_flags).ir_value(loc=loc, ip=ip)
            cuda_dialect.launch_cfg_launch_completion_event(
                cfg, event, flags, loc=loc, ip=ip
            )

        if programmatic_event is not None:
            event = programmatic_event
            if programmatic_event_flags is None:
                programmatic_event_flags = 0
            flags = Int32(programmatic_event_flags).ir_value(loc=loc, ip=ip)
            if programmatic_event_trigger_at_block_start is None:
                programmatic_event_trigger_at_block_start = 0
            trigger_at_block_start = Int32(
                programmatic_event_trigger_at_block_start
            ).ir_value(loc=loc, ip=ip)
            cuda_dialect.launch_cfg_programmatic_event(
                cfg, event, flags, trigger_at_block_start, loc=loc, ip=ip
            )

        if cluster_size_x is not None:
            if cluster_size_y is None:
                cluster_size_y = 1
            if cluster_size_z is None:
                cluster_size_z = 1
            cluster_size_x = Int32(cluster_size_x).ir_value(loc=loc, ip=ip)
            cluster_size_y = Int32(cluster_size_y).ir_value(loc=loc, ip=ip)
            cluster_size_z = Int32(cluster_size_z).ir_value(loc=loc, ip=ip)
            cuda_dialect.launch_cfg_cluster_dim(
                cfg, cluster_size_x, cluster_size_y, cluster_size_z, loc=loc, ip=ip
            )

        if preferred_cluster_size_x is not None:
            if preferred_cluster_size_y is None:
                preferred_cluster_size_y = 1
            if preferred_cluster_size_z is None:
                preferred_cluster_size_z = 1
            preferred_x = Int32(preferred_cluster_size_x).ir_value(loc=loc, ip=ip)
            preferred_y = Int32(preferred_cluster_size_y).ir_value(loc=loc, ip=ip)
            preferred_z = Int32(preferred_cluster_size_z).ir_value(loc=loc, ip=ip)
            cuda_dialect.launch_cfg_preferred_cluster_dim(
                cfg, preferred_x, preferred_y, preferred_z, loc=loc, ip=ip
            )

        cuda_dialect.launch_cfg_cooperative(
            cfg, Int32(cooperative).ir_value(loc=loc, ip=ip), loc=loc, ip=ip
        )

        op = cuda_dialect.launch_ex(
            kernel,
            cfg,
            kernel_operands,
            results=[cuda_dialect.ResultType.get()],
            # This is true for any DSL generated kernel
            assume_kernel_attr=ir.Attribute.parse("#cuda.assume_kernel_attr<true>"),
            loc=loc,
            ip=ip,
        )

        res_i32 = cuda_dialect.CastOp(
            src=op,
            dst=cuda_dialect.IntegerType.get_signless(32),
            loc=loc,
            ip=ip,
        )

        cuda_dialect.return_if_error([res_i32], loc=loc, ip=ip)
        return None

    @staticmethod
    def gpu_launch_func(
        async_token: ir.Value,
        async_dependencies: List[ir.Value],
        kernel: ir.Value,
        grid_size_x: Union[Int32, int],
        grid_size_y: Union[Int32, int],
        grid_size_z: Union[Int32, int],
        block_size_x: Union[Int32, int],
        block_size_y: Union[Int32, int],
        block_size_z: Union[Int32, int],
        kernel_operands: List[ir.Value],
        *,
        cluster_size_x: Optional[Union[Int32, int]] = None,
        cluster_size_y: Optional[Union[Int32, int]] = None,
        cluster_size_z: Optional[Union[Int32, int]] = None,
        dynamic_shared_memory_size: Optional[Union[Int64, int]] = None,
        async_object: Optional[ir.Value] = None,
        use_pdl: Any = False,
        loc: Optional[ir.Location] = None,
        ip: Optional[ir.InsertionPoint] = None,
    ) -> ir.Value:
        op = gpu.LaunchFuncOp(
            asyncToken=async_token,
            asyncDependencies=async_dependencies,
            kernel=kernel,
            gridSizeX=grid_size_x,
            gridSizeY=grid_size_y,
            gridSizeZ=grid_size_z,
            blockSizeX=block_size_x,
            blockSizeY=block_size_y,
            blockSizeZ=block_size_z,
            kernelOperands=kernel_operands,
            clusterSizeX=cluster_size_x,
            clusterSizeY=cluster_size_y,
            clusterSizeZ=cluster_size_z,
            dynamicSharedMemorySize=dynamic_shared_memory_size,
            asyncObject=async_object,
            loc=loc,
            ip=ip,
        )
        op.attributes["use_pdl"] = use_pdl.ir_value()
        return _get_op_result_or_op_results(op)

    def _kernel_helper(  # type: ignore[override]
        self, funcBody: Callable[..., None], *args: Any, **kwargs: Any
    ) -> "KernelLauncher":
        class _CutlassIrKernelGenHelper(BaseDSL._KernelGenHelper):
            def __init__(self, dsl: CutlassBaseDSL):
                super().__init__()
                self.dsl = dsl
                self._uses_extension_compilation = False

            def generate_func_op(
                self,
                arg_types: List[ir.Type],
                arg_attrs: Optional[List[ir.Attribute]],
                kernel_name: str,
                loc: Optional[ir.Location] = None,
            ) -> ir.Operation:
                assert arg_attrs is not None
                super().generate_func_op(arg_types, arg_attrs, kernel_name)
                self.func_op = self.dsl.generate_func_op(
                    arg_types, arg_attrs, kernel_name, loc
                )
                self._uses_extension_compilation = getattr(
                    self.dsl, "_current_func_uses_extension_compilation", False
                )
                self.arg_types = arg_types
                return self.func_op

            def generate_func_ret_op(
                self,
                loc: Optional[ir.Location] = None,
                ip: Optional[ir.InsertionPoint] = None,
            ) -> None:
                self.dsl.generate_func_ret_op(
                    loc,
                    ip,
                    _use_extension_compilation=self._uses_extension_compilation,
                )

            def get_func_body_start(self) -> ir.Block:
                assert self.func_op is not None, "Invalid func_op is not expected!"
                arg_locs = [self.func_op.operation.location for _ in self.arg_types]
                return self.func_op.add_entry_block(arg_locs=arg_locs)

            def generate_launch_op(self, *args: Any, **kwargs: Any) -> None:
                # Extract args and do validation
                kernelSym = kwargs.get("kernelSym", None)
                kernelOperands = kwargs.get("kernelOperands", None)
                requiredArgs = kwargs.get("requiredArgs", None)
                loc = kwargs.get("loc", None)
                launch_loc = kwargs.get("launch_loc", loc)
                assert kernelSym is not None, "kernelSym being None is not expected!"
                assert requiredArgs is not None, (
                    "requiredArgs being None is not expected!"
                )
                assert kernelOperands is not None, (
                    "kernelOperands being None is not expected!"
                )
                assert isinstance(requiredArgs.config, BaseDSL.LaunchConfig), (
                    f"Expect LaunchConfig for @kernel, but got {type(requiredArgs.config)}"
                )

                cfg = requiredArgs.config
                # kernel_smem_size to auto infer smem size
                smem_usage = cute.kernel_smem_size(kernel_name=kernelSym, loc=loc)
                # Use auto inferred smem size when user not specify
                if cfg.smem is None:
                    cfg.smem = smem_usage
                else:
                    # Warn user if specified launch cfg.smem size is insufficient
                    cfg.smem = const(cfg.smem)
                    smem_msg = (
                        f"\nError: shared memory usage in '{kernelSym}' "
                        "may exceed available memory set in kernel launch. "
                        "Allocated: {} bytes. Used: {} bytes.\n\n"
                    )
                    if_generate(
                        Int64(cfg.smem) < smem_usage,
                        lambda: cute.print_([cfg.smem, smem_usage], fmt=smem_msg),
                        loc=loc,
                    )

                # Warn user if shared memory exceed arch max
                # Currently runtime only show 'CUDA_ERROR_INVALID_VALUE' error which is not useful
                arch = self.dsl.get_arch_enum()
                arch_str = f"sm_{arch.major}{arch.minor}"
                if arch_str in SMEM_CAPACITY_MAP:
                    arch_smem = SMEM_CAPACITY_MAP[arch_str]
                    smem_msg = (
                        f"\nError: kernel '{kernelSym}' launch shared memory "
                        f"exceeds current GPU arch {arch} allowed. "
                        f"Allocated: {{}} bytes. Max: {arch_smem} bytes.\n\n"
                    )
                    if_generate(
                        arch_smem < cfg.smem,
                        lambda: cute.print_([cfg.smem], fmt=smem_msg),
                        loc=loc,
                    )
                else:
                    raise DSLRuntimeError(
                        f"Lack smem capacity info for GPU arch {arch}."
                    )

                async_deps = cfg.async_deps
                if not isinstance(cfg.async_deps, (list, tuple)):
                    async_deps = [cfg.async_deps]

                launch_kwargs = {}

                if cfg.has_fallback_cluster:
                    assert cfg.fallback_cluster is not None
                    assert cfg.cluster is not None
                    launch_kwargs.update(
                        dict(
                            zip(
                                ("cluster_size_x", "cluster_size_y", "cluster_size_z"),
                                tuple(cfg.fallback_cluster),
                            )
                        )
                    )
                    launch_kwargs.update(
                        dict(
                            zip(
                                (
                                    "preferred_cluster_size_x",
                                    "preferred_cluster_size_y",
                                    "preferred_cluster_size_z",
                                ),
                                tuple(cfg.cluster),
                            )
                        )
                    )
                elif cfg.has_cluster:
                    assert cfg.cluster is not None
                    launch_kwargs.update(
                        dict(
                            zip(
                                ("cluster_size_x", "cluster_size_y", "cluster_size_z"),
                                tuple(cfg.cluster),
                            )
                        )
                    )

                CutlassBaseDSL.cuda_launch_func(  # type: ignore[misc]
                    async_deps,
                    kernelSym,
                    *cfg.grid,
                    *cfg.block,
                    kernelOperands,
                    arch=arch,
                    **launch_kwargs,
                    dynamic_shared_memory_size=cfg.smem,
                    oversized_smem=cfg.oversized_smem,
                    use_pdl=cfg.use_pdl,
                    cooperative=cfg.cooperative,
                    launch_completion_event=cfg.launch_completion_event,
                    launch_completion_event_flags=cfg.launch_completion_event_flags,
                    programmatic_event=cfg.programmatic_event,
                    programmatic_event_flags=cfg.programmatic_event_flags,
                    programmatic_event_trigger_at_block_start=cfg.programmatic_event_trigger_at_block_start,
                    loc=launch_loc,
                )
                return None

        return KernelLauncher(
            self,
            lambda: _CutlassIrKernelGenHelper(self),  # type: ignore[arg-type]
            funcBody,
            *args,
            **kwargs,
        )

    def _preprocess_launch_config_args(self, args: tuple, kwargs: dict) -> None:
        """Helper to preprocess args and kwargs for LaunchConfig"""
        if "stream" in kwargs:
            kwargs["async_deps"] = kwargs.pop("stream")
        if "async_deps" in kwargs:
            kwargs["async_deps"] = self._normalize_async_deps(kwargs["async_deps"])

    @staticmethod
    def _normalize_async_deps(deps: object) -> list:
        """Validate the launch ``stream=`` / ``async_deps=`` value(s) up front.

        Accepted: a ``!cuda.stream`` value (what a ``cuda.CUstream`` host
        parameter is at trace time), a ``!gpu.async.token``, or a 64-bit
        integer stream handle (Python int, ``Int64``/``Uint64``), which
        ``cuda_launch_func`` casts to ``!cuda.stream`` exactly like the default
        stream.  A ``cuda.CUstream`` / ``cudaStream_t`` object built at trace
        time is its integer handle, baked in the way the jit-arg adapters bake
        a host parameter's.  Anything else -- notably an ``Int32``, which is
        what an un-annotated Python int is marshalled as and would truncate the
        handle -- is an author mistake; reject it here instead of letting the
        ``cuda.launch_cfg.create`` op builder fail with a raw ``ValueError``.
        """
        deps = list(deps) if isinstance(deps, (list, tuple)) else [deps]
        # Both are parameterless types, so equality against the singleton is
        # exact (``AsyncTokenType.isinstance`` is only the ``ir.Type`` shim).
        stream_types = (cuda_dialect.StreamType.get(), gpu.AsyncTokenType.get())
        for i, dep in enumerate(deps):
            if isinstance(dep, (cuda_driver.CUstream, cuda_runtime.cudaStream_t)):
                deps[i] = dep = int(dep)
            if isinstance(dep, ir.Value):
                if any(dep.type == ty for ty in stream_types):
                    continue
                got = f"an MLIR value of type `{dep.type}`"
            elif isinstance(dep, Integer) and not isinstance(dep, Boolean):
                if type(dep).width == 64:
                    continue
                got = f"`{type(dep).__name__}` ({type(dep).width}-bit)"
            elif isinstance(dep, int) and not isinstance(dep, bool):
                continue
            else:
                got = f"`{type(dep).__name__}`"
            raise DSLUserCodeError(DiagId.LAUNCH_INVALID_STREAM, got=got)
        return deps

    @staticmethod
    def _mangles_scalar_by_type(arg: Any, annotation: Any) -> bool:
        """True for a bare Python scalar bound to a runtime Numeric parameter.

        Such an argument is implicitly coerced to its annotated Numeric type and
        staged into a plain function argument (``%argN``), so its value never
        shapes the generated IR body -- only its type does. ``Constexpr`` and
        ``Constexpr[T]`` annotations are not ``NumericMeta`` instances, so
        template-style parameters keep mangling by value.
        """
        return isinstance(arg, (bool, int, float)) and isinstance(
            annotation, NumericMeta
        )

    @staticmethod
    def _in_active_trace() -> bool:
        # The condition _func_impl uses to detect an in-progress trace: the
        # host-entry mangle runs before any MLIR context exists, while the
        # kernel-name mangle runs while ops are being inserted. Unlike
        # Context.current, InsertionPoint.current raises when unset.
        if ir.Context.current is None:
            return False
        try:
            return ir.InsertionPoint.current is not None
        except ValueError:
            return False

    def mangle_name(
        self, function_name: str, args: tuple[Any, ...], signature: inspect.Signature
    ) -> str:
        """Mangle the name of the function to avoid conflicts with other functions"""
        function_name = f"{self._name_mangling_prefix}_{function_name}"
        if self.envar.mangle_scalar_by_type and not self._in_active_trace():
            # Erase the values of scalars that stage into runtime arguments, so
            # the mangled name -- and with it the module hash -- stays the same
            # across values and the call hits the JIT cache instead of
            # recompiling identical IR. The replacement is "" rather than a
            # type tag so a bare call mangles exactly like a wrapped one
            # (str(Int32(x)) is "?", scrubbed to nothing) and both share one
            # cache entry. Skipped mid-trace to leave kernel names untouched.
            args = tuple(
                "" if self._mangles_scalar_by_type(arg, param.annotation) else arg
                for param, arg in zip(signature.parameters.values(), args)
            )
        return super().mangle_name(function_name, args, signature)

    def _validate_arg(
        self,
        arg: object,
        arg_index: int,
        arg_name: str,
        arg_annotation: object,
    ) -> Optional[DSLUserCodeError]:
        """
        Validates if the arg is really of the annotated type.

        A type mismatch is an author mistake (the wrong value was passed for a
        parameter), so it is reported as a ``DSLUserCodeError`` carrying
        ``DiagId.ARG_ANNOTATION_MISMATCH`` -- the author gets a "here is your
        mistake + how to fix it" message pointing at their call site, not the
        "internal compiler bug, please report" envelope of ``DSLRuntimeError``.
        """

        if (
            is_arg_annotation_constexpr(arg_annotation, arg_name, arg_index, None)
            or arg_annotation is Any
        ):
            pass
        else:
            # Ignore metadata for annotated types
            if get_origin(arg_annotation) is Annotated:
                arg_annotation = get_args(arg_annotation)[0]

            origin = get_origin(arg_annotation)
            # Handle special case where annotation is Type[X] but arg is an actual type
            if origin is type and isinstance(arg, type):
                # Get the expected base type from Type[X]
                expected_base = get_args(arg_annotation)[0]
                if not issubclass(arg, expected_base):
                    return DSLUserCodeError(
                        DiagId.ARG_ANNOTATION_MISMATCH,
                        num=arg_index + 1,
                        arg_name=arg_name,
                        expected=f"Type[{expected_base}]",
                        got=f"{arg}",
                    )
            # Handle Union types and generic types
            elif origin is Union or isinstance(arg_annotation, UnionType):
                # For Union types, check if arg matches any of the allowed types
                allowed_types = get_args(arg_annotation)
                if not any(
                    (ty is Any)
                    or (isinstance(ty, type) and isinstance(arg, ty))
                    or (
                        _is_cutlass_pointer_annotation(ty)
                        and _is_cute_pointer_like(arg)
                    )
                    or (get_origin(ty) is tuple and isinstance(arg, tuple))
                    or (
                        get_origin(ty) is Annotated and isinstance(arg, get_args(ty)[0])
                    )
                    for ty in allowed_types
                ):
                    return DSLUserCodeError(
                        DiagId.ARG_ANNOTATION_MISMATCH,
                        num=arg_index + 1,
                        arg_name=arg_name,
                        expected=f"one of {allowed_types}",
                        got=f"{type(arg)}",
                    )
            elif _is_cutlass_array_subscripted_annotation(arg_annotation):
                # A subscripted ``cutlass.Array[...]`` (e.g. ``cutlass.Array[Float32]``) is NOT a
                # valid host-entry annotation -- only the *bare* ``cutlass.Array`` is. Without this
                # guard the subscripted alias matches none of the branches below, validation
                # silently passes, and the kernel body is handed a ``cute.Tensor`` instead of an
                # Array. Reject it with a clear author-facing error pointing at the fix.
                return DSLUserCodeError(
                    DiagId.ARG_ANNOTATION_MISMATCH,
                    num=arg_index + 1,
                    arg_name=arg_name,
                    expected="a bare `cutlass.Array` (drop the `[...]` subscript)",
                    got=f"{arg_annotation}",
                )

            elif isinstance(arg_annotation, GenericAlias):
                # skip generic types such as List[int], Tuple[int, int], etc. for performance consideration?
                pass

            elif (
                getattr(arg_annotation, "__name__", None) == "CUstream"
                and arg.__class__.__name__ == "FakeStream"
            ):
                # allow FakeStream to be passed as CUDA stream
                pass

            elif getattr(
                arg, "_python_pointer_address_arg", False
            ) is True and _is_pointer_annotation(arg_annotation):
                pass

            elif _is_cutlass_pointer_annotation(
                arg_annotation
            ) and _is_cute_pointer_like(arg):
                pass

            elif _is_cutlass_array_annotation(arg_annotation) and (
                _is_cutlass_array(arg) or _is_cute_tensor_like(arg)
            ):
                # A ``cutlass.Array`` host parameter accepts, in addition to a real
                # ``cutlass.Array``/``_FakeArray`` (which lies that its ``__class__``
                # is ``cutlass.Array``), a live cute tensor produced by
                # ``cute.runtime.from_dlpack`` (the eager dlpack path). The
                # tensor's pointer + real layout are reconstructed into an
                # in-kernel ``cutlass.Array`` later in
                # ``_generate_execution_arguments_for_known_types``. This keeps
                # user code free of any explicit ``make_array_view`` call.
                pass

            elif isinstance(arg_annotation, type):
                # Handle simple type annotations
                if not isinstance(arg, arg_annotation) and arg is not None:
                    return DSLUserCodeError(
                        DiagId.ARG_ANNOTATION_MISMATCH,
                        num=arg_index + 1,
                        arg_name=arg_name,
                        expected=f"{arg_annotation}",
                        got=f"{type(arg)}",
                    )
        # Everything looks good if we are here
        return None

    def _generate_jit_func_args_for_known_types(
        self,
        func: Callable[..., None],
        arg: Any,
        arg_name: str,
        arg_spec: object,
        arg_index: int,
        *,
        is_host: bool = True,
    ) -> Tuple[
        Optional[List[object]],
        Optional[List[ir.Type]],
        Optional[List[ir.Attribute]],
    ]:
        jit_arg_type: Optional[List[ir.Type]] = []
        jit_arg_attr: Optional[List[ir.Attribute]] = []
        jit_exec_arg: Optional[List[object]] = []
        default_attr = ir.DictAttr.get({})

        (
            jit_exec_arg,
            jit_arg_type,
            jit_arg_attr,
        ) = super()._generate_jit_func_args_for_known_types(
            func, arg, arg_name, arg_spec, arg_index, is_host=is_host
        )

        if jit_arg_type is not None and len(jit_arg_type) == 0:
            assert jit_arg_attr is not None
            assert jit_exec_arg is not None
            # Handle DSL specific types
            if _is_cutlass_pointer_annotation(arg_spec) and _is_cute_pointer_like(arg):
                _dtype, addrspace = _cutlass_pointer_dtype_addrspace(arg_spec, arg)
                from cutlass._mlir.dialects import llvm as llvm_dialect

                jit_arg_type.append(llvm_dialect.PointerType.get(addrspace))
                jit_arg_attr.append(default_attr)
                if is_host:
                    jit_exec_arg.extend(get_c_pointers(arg))
                else:
                    jit_exec_arg.append(arg.to_llvm_ptr())
            elif is_cute_algebra_type(arg_spec):
                dyn_vals = extract_mlir_values(arg)
                if dyn_vals:
                    # Handle dynamic types
                    jit_arg_type.extend([v.type for v in dyn_vals])
                    jit_arg_attr.extend([default_attr] * len(dyn_vals))
                    if is_host and self.envar.enable_tvm_ffi:
                        import tvm_ffi

                        shape_values = _flatten_cute_algebra_runtime_values(arg)
                        jit_exec_arg.extend(
                            [
                                tvm_ffi.Shape(shape_values)  # type: ignore[arg-type]
                            ]
                        )
                    else:
                        jit_exec_arg.extend(
                            get_c_pointers(arg) if is_host else dyn_vals
                        )
                else:
                    return None, None, None
            elif not is_host and not implements_dynamic_expression(arg, partial=True):
                # Try tree_flatten
                try:
                    dyn_vals, attr_vals, _ = tree_flatten(arg)
                except DSLTreeFlattenError:
                    # If fails, just return the original arg
                    return jit_exec_arg, jit_arg_type, jit_arg_attr

                if dyn_vals:
                    jit_arg_type.extend([v.type for v in dyn_vals])
                    jit_arg_attr.extend(attr_vals)
                    jit_exec_arg.extend(dyn_vals)
                else:
                    return None, None, None
        return jit_exec_arg, jit_arg_type, jit_arg_attr

    def _generate_execution_arguments_for_known_types(
        self,
        arg: object,
        arg_spec: object,
        arg_name: str,
        i: int,
        fop_args: List[ir.Value],
        iv_block_args: int,
    ) -> Tuple[List[object], int]:
        ir_arg, iv_block_args = super()._generate_execution_arguments_for_known_types(
            arg, arg_spec, arg_name, i, fop_args, iv_block_args
        )
        if not ir_arg:
            # Handling DSL specific types
            if _is_cutlass_array_annotation(arg_spec) and (
                _is_cutlass_array(arg) or _is_cute_tensor_like(arg)
            ):
                # Reconstruct the in-kernel value as a ``cutlass.Array`` carrying
                # the REAL layout of the passed tensor. ``new_from_mlir_values``
                # rebuilds the cute-side object from the function's block args:
                #   * For ``_FakeArray`` it already returns a ``cutlass.Array`` (its
                #     ``__new_from_mlir_values__`` wraps via ``make_array_view``).
                #   * For a live ``cute.runtime._Tensor`` (eager dlpack) it
                #     returns a ``CoreTensor`` carrying the tensor's static
                #     layout/strides — we wrap it with ``make_array_view`` so the
                #     body sees a ``cutlass.Array``. ``make_array_view`` copies
                #     ``base.shape``/``base.stride`` verbatim, so a row-major
                #     (contiguous) torch tensor stays row-major: ``a[i, k]``
                #     reads element ``(i, k)`` with no transpose.
                n_args = len(get_mlir_types(arg))
                blk_args = fop_args[iv_block_args : iv_block_args + n_args]
                rebuilt = new_from_mlir_values(arg, blk_args)
                iv_block_args += n_args
                if _is_cutlass_array(rebuilt):
                    ir_arg.append(rebuilt)
                else:
                    from ..base_dsl.array import make_array_view

                    ir_arg.append(make_array_view(rebuilt))
            elif _is_cutlass_pointer_annotation(arg_spec) and _is_cute_pointer_like(
                arg
            ):
                dtype, addrspace = _cutlass_pointer_dtype_addrspace(arg_spec, arg)
                blk_args = fop_args[iv_block_args : iv_block_args + 1]
                ir_arg.append(Pointer(blk_args[0], dtype=dtype, space=addrspace))
                iv_block_args += 1
            elif is_cute_algebra_type(arg_spec):
                n_args = len(get_mlir_types(arg))
                blk_args = fop_args[iv_block_args : iv_block_args + n_args]
                ir_arg.append(new_from_mlir_values(arg, blk_args))
                iv_block_args += n_args
            elif not implements_dynamic_expression(arg, partial=True):
                # Try tree_unflatten
                try:
                    # we just need the length of flattened values,
                    # and we don't expect to emit arith.constant ops
                    # to get ir values from python literals.
                    flat_vals, _, tree_def = tree_flatten(arg, return_ir_values=False)
                    block_args = fop_args[
                        iv_block_args : iv_block_args + len(flat_vals)
                    ]
                    ir_arg.append(tree_unflatten(tree_def, block_args))  # type: ignore[arg-type]
                    iv_block_args += len(flat_vals)
                except DSLTreeFlattenError:
                    return ir_arg, iv_block_args

        return ir_arg, iv_block_args


# =============================================================================
# Cute DSL Class
# =============================================================================


@functools.cache
def _cute_env_prefix_replacements() -> tuple[tuple[str, str], ...]:
    """Return old-to-new names for the shared CuTe DSL environment surface.

    DSL-specific extensions are intentionally excluded: they have no old-prefix
    setting whose ownership changes when a decorator is migrated.
    """
    return tuple(
        (
            f"CUTE_EXPERIMENTAL_DSL_{suffix}",
            f"CUTE_DSL_{suffix}",
        )
        for suffix in _prefixed_env_var_suffixes()
    )


_cute_env_prefix_warning_emitted = False


def _warn_if_cute_env_prefix_migration_needed(module_name: str) -> None:
    """Warn once when old-prefix settings cannot affect an ordinary ``@cute.jit``."""
    global _cute_env_prefix_warning_emitted
    if _cute_env_prefix_warning_emitted:
        return

    if module_name == "cutlass" or module_name.startswith("cutlass."):
        # Importing cutlass defines its library helpers with @cute.jit. Those
        # definitions do not indicate that user code has migrated decorators.
        return

    unmatched = tuple(
        (old_name, new_name)
        for old_name, new_name in _cute_env_prefix_replacements()
        if old_name in os.environ and new_name not in os.environ
    )
    if not unmatched:
        return

    _cute_env_prefix_warning_emitted = True
    replacements = "\n".join(
        f"  {old_name} -> {new_name}" for old_name, new_name in unmatched
    )
    warnings.warn(
        "The following CuteExperimentalDSL environment variables do not configure "
        f"this @cute.jit program:\n{replacements}\n"
        "Set the CUTE_DSL_* replacements if these settings should apply here. "
        "The CUTE_EXPERIMENTAL_DSL_* variables continue to configure "
        "@cute.experimental.jit programs.",
        UserWarning,
        stacklevel=3,
    )


def _caller_location_and_module(frame: Any) -> tuple[DSLLocation, str]:
    """Resolve a caller frame to its source location and defining module name.

    """
    return (
        BaseDSL.get_location_from_frame(frame),
        frame.f_globals.get("__name__", ""),
    )


class CuTeDSL(CutlassBaseDSL):
    """
    This is a concrete DSL subclass for the CuTe dialect.
    """

    _env_class = CuTeDSLEnvironmentManager
    _ALLOWED_EXTRA_KERNEL_VALUE_ATTRS: frozenset[str] = frozenset(
        {
            "lir.tma_update_mode",
            "lir.tma_override_mode",
        }
    )
    _KERNEL_ATTR_SPEC_FIELD: Optional[str] = "_cute_kernel_attributes"
    dsl_kind: ClassVar[CutlassFamilyDSL] = CutlassFamilyDSL.CUTE
    envar: CuTeDSLEnvironmentManager

    def __init__(self) -> None:
        compiler_provider = compiler.Compiler(passmanager, execution_engine)
        pass_sm_arch_name = "cubin-chip"

        super().__init__(compiler_provider, pass_sm_arch_name, preprocess=True)

    @classmethod
    def jit(cls, *dargs: Any, **dkwargs: Any) -> Any:
        """
        Decorator to mark a function for JIT compilation for Host code.
        """
        # Capture the user's call site (mirroring BaseDSL.jit) so that
        # decorator source locations are reported relative to the caller,
        # not this override. The warning is emitted from this frame so its
        # stacklevel still reaches the user.
        location, caller_module = _caller_location_and_module(
            inspect.currentframe().f_back  # type: ignore[union-attr]
        )
        _warn_if_cute_env_prefix_migration_needed(caller_module)
        return BaseDSL.jit_runner(
            cls,
            "_func",
            location,
            *dargs,
            **dkwargs,
        )

    def _should_use_extension_compilation(self) -> bool:
        """Return whether the current compilation uses the extension compiler."""
        if self.compile_options.options[compiler.DisableCuteExtCompile].value:
            return False
        if self.compile_options.options[compiler.EnableCuteExtCompile].value:
            return True

        # No per-compile route was selected, so use the rollout default.
        return self.envar.use_extension_compiler

    @override
    def _collect_extra_kernel_value_attrs(
        self, func_body: Callable[..., None], func_args: tuple, func_kwargs: dict
    ) -> dict[str, ir.Attribute]:
        """Collect extension kernel attributes only for extension compilation."""
        del func_kwargs
        raw_attrs = self._collect_raw_kernel_attrs_from_decorator(func_body, func_args)
        if not raw_attrs:
            return {}
        if not self._should_use_extension_compilation():
            raise DSLUserCodeError(DiagId.CONFIG_ATTRIBUTES_UNSUPPORTED)
        return self._convert_extra_kernel_value_attrs(raw_attrs)

    def _active_compiler_pipelines(self) -> frozenset[_CompilerPipeline]:
        if self._should_use_extension_compilation():
            return frozenset(
                {
                    _CompilerPipeline.CUTE_EXT,
                    _CompilerPipeline.CUTE,
                }
            )
        return super()._active_compiler_pipelines()

    def _get_pipeline(self, pipeline: Optional[str]) -> str:
        if _CompilerPipeline.CUTE_EXT in self._active_compiler_pipelines():
            return self._get_extension_pipeline(pipeline)
        return super()._get_pipeline(pipeline)

    def _generate_kernel_attrs(self, config: BaseDSL.LaunchConfig) -> dict:
        ret = super()._generate_kernel_attrs(config)
        if not self._should_use_extension_compilation():
            return ret

        ret.update(self._get_cluster_kernel_attrs(config))

        arch_enum = self.get_arch_enum()
        sm_match = re.match(r"(sm_\d+)", arch_enum.to_string())
        if sm_match:
            ret["cc_attr"] = ir.Attribute.parse(
                f"#core.compute_capability<arch = {sm_match.group(1)}>"
            )

        return ret

    @classmethod
    def kernel(cls, *dargs: Any, **dkwargs: Any) -> Any:
        """
        Decorator to mark a function for JIT compilation for GPU device code.

        Parameters
        ----------
        attributes : optional
            Kernel-level attribute spec. ``CuTeDSL`` kernels support the
            extension attribute allowlist when extension compilation is selected.
        """
        # Capture the user's call site here rather than relying on a
        # nested method, so source locations point at the caller rather
        # than this override.
        return CutlassBaseDSL._make_kernel_decorator(
            cls,
            BaseDSL.get_location_from_frame(
                inspect.currentframe().f_back  # type: ignore[union-attr]
            ),
            *dargs,
            **dkwargs,
        )

    def generate_func_op(
        self,
        arg_types: List[ir.Type],
        arg_attrs: Optional[List[ir.Attribute]],
        kernel_name: str,
        loc: Optional[ir.Location] = None,
    ) -> ir.Operation:
        if not self._should_use_extension_compilation():
            self._current_func_uses_extension_compilation = False
            return self._generate_cuda_kernel_op(arg_types, arg_attrs, kernel_name, loc)

        self._current_func_uses_extension_compilation = True
        return self._generate_extension_kernel_op(
            arg_types,
            arg_attrs,
            kernel_name,
            loc,
        )

    @staticmethod
    def _generate_extension_kernel_op(
        arg_types: List[ir.Type],
        arg_attrs: Optional[List[ir.Attribute]],
        kernel_name: str,
        loc: Optional[ir.Location] = None,
    ) -> ir.Operation:
        """Build the kernel function shared by ordinary and legacy entry points."""
        func_op = cutlass_lir.FuncOp(
            ir.StringAttr.get(kernel_name),
            ir.TypeAttr.get(ir.FunctionType.get(arg_types, [])),
            loc=loc,
        )
        func_op.attributes["cu_attrs"] = ir.DictAttr.get(_base_cu_attrs())
        if arg_attrs is not None:
            func_op.arg_attrs = ir.ArrayAttr.get(arg_attrs)
        # Monkey patch FuncOp to add an add_entry_block method, if not already defined.
        if not hasattr(func_op, "add_entry_block"):

            def add_entry_block(arg_locs: List[ir.Location]) -> ir.Block:
                if len(func_op.body.blocks) != 0:
                    raise RuntimeError("The function already has an entry block.")
                func_op.body.blocks.append(*arg_types)
                return func_op.body.blocks[0]

            func_op.add_entry_block = add_entry_block
        return func_op

    @staticmethod
    def _generate_cuda_kernel_op(
        arg_types: List[ir.Type],
        arg_attrs: Optional[List[ir.Attribute]],
        kernel_name: str,
        loc: Optional[ir.Location] = None,
    ) -> ir.Operation:
        func_op = cuda_dialect.KernelOp(
            kernel_name, ir.FunctionType.get(arg_types, []), loc=loc
        )
        func_op.attributes["cu_attrs"] = ir.DictAttr.get(_base_cu_attrs())
        if arg_attrs is not None:
            func_op.arg_attrs = arg_attrs
        return func_op

    def generate_func_ret_op(
        self,
        loc: Optional[ir.Location] = None,
        ip: Optional[ir.InsertionPoint] = None,
        _use_extension_compilation: Optional[bool] = None,
    ) -> Any:
        uses_extension_compilation = (
            _use_extension_compilation
            if _use_extension_compilation is not None
            else getattr(self, "_current_func_uses_extension_compilation", False)
        )
        if uses_extension_compilation:
            return cutlass_lir.ReturnOp([], loc=loc, ip=ip)
        return cuda_dialect.ReturnOp([], loc=loc, ip=ip)

    @staticmethod
    def generate_device_func_op(
        arg_types: List[Any],
        ret_types: List[Any],
        func_name: str,
        arg_attrs: Any = None,
        loc: Optional[ir.Location] = None,
    ) -> Any:
        """Generate a cuda.func op (__device__ function) with optional return types."""
        func_op = cuda_dialect.FuncOp(
            func_name, ir.FunctionType.get(arg_types, ret_types), loc=loc
        )
        if arg_attrs is not None:
            func_op.arg_attrs = arg_attrs
        return func_op

    @staticmethod
    def _resolve_device_func_ret_types(ret_annotation: Any) -> List[ir.Type]:
        """Convert a Python return annotation to the MLIR types for a
        ``cuda.func`` return list.

        Accepts the annotation as-is from
        ``inspect.Signature.return_annotation``: ``inspect.Signature.empty``
        and ``None`` map to ``[]`` (void); a DSL Numeric / type exposing
        ``mlir_type`` (optionally callable) and a ``@native_struct`` class
        exposing ``_struct_type`` map to a single MLIR type.

        Annotations that are neither a DSL type nor a native struct are
        rejected with :data:`DiagId.TYPE_DEVICE_FUNC_RETURN_INVALID` so
        mis-typed signatures fail at trace time with an author-facing
        diagnostic rather than being silently lowered as void (which would
        drop the result and break the device ABI).  Shared by
        :meth:`_device_func` and :meth:`instantiate` so both code paths
        accept the exact same return-type vocabulary and reject the same
        mistakes identically.
        """
        if ret_annotation is None or ret_annotation is inspect.Signature.empty:
            return []
        if hasattr(ret_annotation, "mlir_type"):
            mt = ret_annotation.mlir_type
            return [mt() if callable(mt) else mt]
        if hasattr(ret_annotation, "_struct_type"):
            return [ret_annotation._struct_type]
        raise DSLUserCodeError(DiagId.TYPE_DEVICE_FUNC_RETURN_INVALID)

    @staticmethod
    def _extract_single_ret_value(
        result: Any,
        ret_types: List[ir.Type],
    ) -> Optional[Any]:
        """Decode a Python return object into the single ``ir.Value`` that
        should feed a ``cuda.return`` / ``func.return`` terminator.

        Returns ``None`` when ``ret_types`` is empty (void signature).  For
        a non-void signature, decodes ``result`` with the same conventions
        used elsewhere in the DSL: DSL Numeric wrappers via ``ir_value()``,
        native structs via ``__extract_mlir_values__`` (which must produce
        exactly one value), and otherwise a raw ``ir.Value`` (or a value
        coercible to one).

        A ``None`` result for a non-void function indicates a missing
        ``return`` in the user body
        (:data:`DiagId.TYPE_DEVICE_FUNC_RETURN_NONE`), and a struct that
        decodes to anything other than one MLIR value is likewise rejected
        (:data:`DiagId.TYPE_DEVICE_FUNC_RETURN_COUNT`) so the failure is
        reported at trace time with an author-facing diagnostic rather
        than later by the func / cuda dialect verifier.  Shared by
        :meth:`_emit_device_func_ret_op` (cuda.return) and
        :meth:`_emit_host_func_ret_op` (func.return) so both targets agree
        on how a Python return object maps to a single MLIR SSA value.
        """
        if not ret_types:
            return None
        if result is None:
            raise DSLUserCodeError(DiagId.TYPE_DEVICE_FUNC_RETURN_NONE)
        if hasattr(result, "ir_value"):
            return result.ir_value()
        if hasattr(result, "__extract_mlir_values__"):
            extracted_vals = result.__extract_mlir_values__()
            if len(extracted_vals) != 1:
                raise DSLUserCodeError(
                    DiagId.TYPE_DEVICE_FUNC_RETURN_COUNT,
                    count=len(extracted_vals),
                )
            return extracted_vals[0]
        return result

    @staticmethod
    def _emit_device_func_ret_op(
        result: Any,
        ret_types: List[ir.Type],
        loc: Optional[ir.Location] = None,
    ) -> None:
        """Emit a ``cuda.return`` op closing a ``cuda.func`` body.

        ``ret_types`` selects between the void form (``cuda.return``) and
        the value-returning form (``cuda.return %v``).  The caller is
        responsible for having declared the ``cuda.func`` signature with
        matching return types — passing a non-empty ``ret_types`` here
        with a void-signed func op would fail later in the verifier.

        Value decoding is delegated to :meth:`_extract_single_ret_value`
        so ``_device_func``, :meth:`_instantiate_device` and
        :meth:`_instantiate_host` all agree on the return-value ABI.
        """
        ret_val = CuTeDSL._extract_single_ret_value(result, ret_types)
        if ret_val is None:
            cuda_dialect.ReturnOp([], loc=loc)
        else:
            cuda_dialect.ReturnOp([ret_val], loc=loc)

    @staticmethod
    def _reject_lir_ops_in_device_func(module: ir.Module, function_name: str) -> None:
        """Reject cute_ext operations that have no standalone device lowering.

        Device functions remain cuda.func in the unified compiler pipeline.
        The cute_ext body lowering and finalization passes only visit kernels, so
        diagnose unsupported operations before the CuTe backend runs.

        Whole-kernel requirements are not introduced by cute_ext routing:
        ordinary CuTe operations can also depend on kernel-owned resources.
        More cute_ext operations require whole-kernel compilation because their
        higher-level abstractions leave host setup, resource allocation, and
        kernel parameter rewriting to the compiler. Supporting these in standalone
        functions requires preserving the callable ABI and defining resource ownership.
        This guard preserves the existing support boundary; it does not imply
        that every cute_ext operation inherently requires whole-kernel compilation.
        """
        offending: List[str] = []

        def _check(op: Any) -> ir.WalkResult:
            if op.name.startswith("lir."):
                offending.append(op.name)
            return ir.WalkResult.ADVANCE

        module.operation.walk(_check)
        if offending:
            # The offending op is a `lir.*` op internally, but that dialect name
            # is not user-facing; the diagnostic refers to it as a cute_ext op.
            raise DSLUserCodeError(
                DiagId.UNSUP_CUTE_EXT_OP_IN_DEVICE_FUNC,
                function_name=function_name,
            )

    def _device_func(
        self, funcBody: Callable[..., Any], *args: Any, **kwargs: Any
    ) -> Any:
        """Generate a __device__ function (cuda.func inside gpu.module).

        Unlike _func (host wrapper) or _kernel_helper (__global__ kernel),
        this generates only a gpu.module containing a cuda.func with no
        host-side wrapper and no launch op. Supports return values.
        """
        # Device compilation can be invoked directly by cute.compile.
        with active_env_manager(self.envar):
            return self._device_func_impl(funcBody, *args, **kwargs)

    def _device_func_impl(
        self, funcBody: Callable[..., Any], *args: Any, **kwargs: Any
    ) -> Any:
        if ir.Context.current is not None and ir.InsertionPoint.current is not None:
            # PyIR trace-arg intake for the INLINE device-function call.
            # Only a missing pyir layer is tolerable; a real intake error
            # must surface, not be swallowed.
            try:
                from ..base_dsl.pyir_runtime import _pyir_register_trace_args
            except ImportError:
                pass
            else:
                _pyir_register_trace_args(args, kwargs)
            return funcBody(*args, **kwargs)

        # Device functions have no host entry point — never create a JIT engine.
        kwargs.pop("no_jit_engine", None)
        setup = self._prepare_compilation(funcBody, *args, **kwargs)
        self._validate_compile_pipeline_options(
            setup.pipeline,
            compile_to_precompiled_mlir=False,
        )

        # Extract return type from Python annotation (e.g. -> Float32)
        ret_annotation = setup.sig.return_annotation
        if ret_annotation is inspect.Signature.empty:
            ret_annotation = None

        log().debug(f"Generating MLIR for device function '{setup.function_name}'")

        # Generate MLIR
        with (
            ir.Context() as ctx,
            self.get_ir_location(setup.location),
            active_compile_options(self.compile_options),
        ):
            ctx.enable_multithreading(False)
            try:
                from cutlass._mlir.dialects import llvm as llvm_dialect
                from ..base_dsl.typing import NumericMeta

                # Auto-instantiate bare types (e.g. Int32, MyStruct) into
                # zero-valued instances. Struct construction creates MLIR ops,
                # so we build them in a temporary module then discard it.
                def _instantiate_bare(arg: Any) -> Any:
                    if isinstance(arg, NumericMeta):
                        return arg(0)
                    if isinstance(arg, type) and hasattr(arg, "_field_names"):
                        kw = {}
                        for fn in arg._field_names:
                            kw[fn] = _instantiate_bare(arg._field_annotations[fn])  # type: ignore[attr-defined]
                        return arg(**kw)
                    return arg

                needs_instantiation = any(
                    isinstance(a, (type, NumericMeta)) for a in setup.canonicalized_args
                )
                if needs_instantiation:
                    from .._mlir.dialects import func as func_dialect

                    tmp = ir.Module.create()
                    with ir.InsertionPoint(tmp.body):
                        tmp_fop = func_dialect.FuncOp(
                            "_bare_type_init", ir.FunctionType.get([], [])
                        )
                        with ir.InsertionPoint(tmp_fop.add_entry_block()):
                            setup.canonicalized_args = tuple(
                                _instantiate_bare(a) for a in setup.canonicalized_args
                            )
                            func_dialect.ReturnOp([])

                OpaquePointer: Optional[type] = None
                # For device functions, opaque pointer annotations mean
                # "pointer in generic address space".  Create a copy of the
                # annotations with those replaced so the type-generation
                # path doesn't reject them, but keep the originals intact for
                # header generation.
                pointer_arg_indices = set()
                typegen_sig = setup.sig
                if OpaquePointer is not None:
                    typegen_params = []
                    for idx, (name, param) in enumerate(setup.sig.parameters.items()):
                        if param.annotation is OpaquePointer:
                            pointer_arg_indices.add(idx)
                            typegen_params.append(
                                param.replace(annotation=inspect.Parameter.empty)
                            )
                        else:
                            typegen_params.append(param)
                    if pointer_arg_indices:
                        typegen_sig = setup.sig.replace(parameters=typegen_params)

                _mlir_func_args = self.generate_mlir_function_types(
                    funcBody,
                    setup.function_name,
                    setup.canonicalized_args,
                    setup.canonicalized_kwargs,
                    typegen_sig,
                    compile_only=setup.compile_only,
                )
                exe_args = _mlir_func_args.values
                func_types = _mlir_func_args.types
                adapted_args = _mlir_func_args.adapted_python_args

                # Device function pointers use generic address space (0).
                generic_ptr = llvm_dialect.PointerType.get(0)
                for i, ty in enumerate(func_types):
                    if i in pointer_arg_indices:
                        func_types[i] = generic_ptr
                        continue
                    try:
                        ptr_ty = llvm_dialect.PointerType(ty)
                        if ptr_ty.address_space != 0:
                            func_types[i] = generic_ptr
                    except Exception:
                        pass

                # Resolve return types from the Python annotation.  Shared
                # with cute.instantiate so the nested device compile here and
                # the standalone device compile agree on the ABI and reject
                # the same mistyped annotations identically.
                ret_types = self._resolve_device_func_ret_types(ret_annotation)

                loc = self.get_ir_location(setup.location)
                module = ir.Module.create(loc=loc)
                module.operation.attributes["gpu.container_module"] = ir.UnitAttr.get()

                with ir.InsertionPoint(module.body):
                    self._build_gpu_module(setup.gpu_module_attrs, loc=loc)

                    with self._enter_gpu_module():
                        fop = self.generate_device_func_op(
                            func_types,
                            ret_types,
                            setup.function_name,
                            loc=loc,
                        )
                        fop.sym_visibility = ir.StringAttr.get("public")

                        arg_locs = [fop.operation.location for _ in func_types]
                        entry_block = fop.add_entry_block(arg_locs=arg_locs)

                        with ir.InsertionPoint(entry_block):
                            ir_args, ir_kwargs = self.generate_execution_arguments(
                                setup.canonicalized_args,
                                setup.canonicalized_kwargs,
                                fop,
                                setup.sig,
                            )

                            from ..base_dsl.multi_stage_manager import isolated_region

                            with isolated_region():
                                # PyIR trace-arg intake: register the device-function trace's block-arg reconstructions.
                                # Only a missing pyir layer is tolerable; a
                                # real intake error must surface.
                                try:
                                    from ..base_dsl.pyir_runtime import (
                                        _pyir_register_trace_args,
                                    )
                                except ImportError:
                                    pass
                                else:
                                    _pyir_register_trace_args(ir_args, ir_kwargs)
                                result = funcBody(*ir_args, **ir_kwargs)

                            # Emit the cuda.return terminator (shared with
                            # cute.instantiate): void for an empty ret_types,
                            # value-bearing otherwise, rejecting a missing
                            # return for a non-void signature.
                            self._emit_device_func_ret_op(result, ret_types, loc=loc)

                # Increment kernel count so the gpu.module is not removed
                self.num_kernels += 1

                from ..base_dsl.export.c_header_generator import CHeaderGenerator

                ptr_types = (OpaquePointer,) if OpaquePointer is not None else ()
                device_header = CHeaderGenerator.generate_device_header(
                    setup.function_name,
                    setup.sig,
                    ret_annotation=ret_annotation,
                    pointer_types=ptr_types,
                )

                self._run_trace_finalize_hooks(module, setup.function_name)
                module = self.build_module(module, setup.function_name)

                # The unified pipeline preserves cuda.func but does not lower
                # cute_ext operations inside it. Keep the existing device-op guard.
                self._reject_lir_ops_in_device_func(module, setup.function_name)

                if setup.compile_to_precompiled_mlir:
                    from .._mlir._mlir_libs import _cutlass_ir

                    return self._emit_precompiled_artifact(
                        module,
                        setup.function_name,
                        setup.sig,
                        tuple(setup.canonicalized_args),
                        setup.canonicalized_kwargs,
                        funcBody,
                        target_kind=_cutlass_ir.TargetKind.Device,
                    )

                # dryrun: generate IR and header, skip compilation
                if self.envar.dryrun:
                    print(device_header)
                    return result

                module_hash = self.get_module_hash(
                    module,
                    setup.function_name,
                    extra_link_libs=setup.extra_link_libs,
                )
                # Pass the unresolved user pipeline through so the
                # compile funnel performs the one authoritative resolution.
                jit_function = self.compile_and_cache(
                    module,
                    module_hash,
                    setup.function_name,
                    setup.pipeline,
                    setup.sig,
                    setup.no_cache,
                    no_jit_engine=True,
                    extra_link_libs=setup.extra_link_libs,
                    full_args=tuple(setup.canonicalized_args),
                    full_kwargs=setup.canonicalized_kwargs,
                    funcBody=funcBody,
                )

                # Attach device compilation artifacts.
                # The pipeline always dumps .cubin; with --compile-only it's a
                # relocatable object, so rename to .o for clarity.
                cubin_path = self.compile_options.full_cubin_path
                obj_path = None
                if cubin_path:
                    obj_path = cubin_path.rsplit(".cubin", 1)[0] + ".o"
                    try:
                        # os.replace: Windows rename raises if the .o exists.
                        os.replace(cubin_path, obj_path)
                    except FileNotFoundError:
                        # Already renamed or not produced.
                        if not os.path.exists(obj_path):
                            obj_path = None

                jit_function.device_header = device_header
                jit_function.device_object_path = obj_path

                ptx_path = self.compile_options.full_ptx_path
                jit_function.device_ptx_path = (
                    ptx_path if ptx_path and os.path.exists(ptx_path) else None
                )
            finally:
                self.post_compilation_cleanup()
        if setup.compile_only:
            return jit_function

        return result


# =============================================================================
# CuteExperimentalJitCompiledFunction Class
# =============================================================================


class _CuteExperimentalJitCompiledFunction(CudaDialectJitCompiledFunction):
    """Compatibility subclass for ``CuteExperimentalDSL`` compiled functions."""


# =============================================================================
# CuteExperimental DSL Class
# =============================================================================


class CuteExperimentalDSL(CutlassBaseDSL):
    """Legacy entry points; new code should use ``CuTeDSL``.

    Keep a distinct owner while these entry points remain supported: they read
    ``CUTE_EXPERIMENTAL_DSL_*`` and always select extension compilation.
    """

    dsl_kind: ClassVar[CutlassFamilyDSL] = CutlassFamilyDSL.CUTE_EXPERIMENTAL
    _ALLOWED_EXTRA_KERNEL_VALUE_ATTRS: frozenset[str] = frozenset(
        {
            "lir.tma_update_mode",
            "lir.tma_override_mode",
        }
    )
    _KERNEL_ATTR_SPEC_FIELD: Optional[str] = "_cute_experimental_kernel_attributes"
    JitCompiledFunction = _CuteExperimentalJitCompiledFunction

    def _active_compiler_pipelines(self) -> frozenset[_CompilerPipeline]:
        return frozenset(
            {
                _CompilerPipeline.CUTE_EXT,
                _CompilerPipeline.CUTE,
            }
        )

    # Reuse CuTeDSL's device-function codegen (the two are siblings, so it is
    # not inherited). Device functions remain cuda.func in the unified pipeline,
    # so kernel-only lowering and finalization skip them. The cute_ext-op guard
    # is aliased too, since _device_func_impl calls it via self.
    generate_device_func_op = staticmethod(CuTeDSL.generate_device_func_op)
    _resolve_device_func_ret_types = staticmethod(
        CuTeDSL._resolve_device_func_ret_types
    )
    _emit_device_func_ret_op = staticmethod(CuTeDSL._emit_device_func_ret_op)
    _reject_lir_ops_in_device_func = staticmethod(
        CuTeDSL._reject_lir_ops_in_device_func
    )
    _device_func_impl = CuTeDSL._device_func_impl
    _device_func = CuTeDSL._device_func

    def __init__(self) -> None:
        compiler_provider = compiler.Compiler(passmanager, execution_engine)
        pass_sm_arch_name = "cubin-chip"

        super().__init__(compiler_provider, pass_sm_arch_name, preprocess=True)

    @classmethod
    def kernel(cls, *dargs: Any, **dkwargs: Any) -> Any:
        # Capture the caller's frame here rather than delegating to a
        # nested helper that uses ``inspect.currentframe().f_back``,
        # which would record *this* frame instead of the user's source
        # location (f_back would land in this override rather than in
        # the user file).
        return CutlassBaseDSL._make_kernel_decorator(
            cls,
            BaseDSL.get_location_from_frame(
                inspect.currentframe().f_back  # type: ignore[union-attr]
            ),
            *dargs,
            **dkwargs,
        )

    def _generate_kernel_attrs(self, config: BaseDSL.LaunchConfig) -> dict:
        import re

        ret = super()._generate_kernel_attrs(config)
        ret.update(self._get_cluster_kernel_attrs(config))

        # Add compute capability attribute from the target arch.
        # get_arch_enum() validates the arch string; strip the portability
        # suffix (a/f) since C++ GpuArchitecture only has base names.
        arch_enum = self.get_arch_enum()
        sm_match = re.match(r"(sm_\d+)", arch_enum.to_string())
        if sm_match:
            sm_name = sm_match.group(1)
            ret["cc_attr"] = ir.Attribute.parse(
                f"#core.compute_capability<arch = {sm_name}>"
            )

        return ret

    def _get_pipeline(self, pipeline: Optional[str]) -> str:
        if _CompilerPipeline.CUTE_EXT in self._active_compiler_pipelines():
            return self._get_extension_pipeline(pipeline)
        return super()._get_pipeline(pipeline)

    generate_func_op = staticmethod(CuTeDSL._generate_extension_kernel_op)

    @staticmethod
    def generate_func_ret_op(
        loc: Optional[ir.Location] = None,
        ip: Optional[ir.InsertionPoint] = None,
        _use_extension_compilation: Optional[bool] = None,
    ) -> Any:
        del _use_extension_compilation
        return cutlass_lir.ReturnOp([], loc=loc, ip=ip)

    def compile_and_cache(
        self,
        module: ir.Module,
        module_hash: "str | None",
        function_name: str,
        pipeline: Optional[str],
        signature: inspect.Signature,
        no_cache: bool,
        no_jit_engine: bool,
        func_type: Callable[..., Any] = CudaDialectJitCompiledFunction,
        *,
        extra_link_libs: tuple[str, ...] = (),
        full_args: Optional[tuple] = None,
        full_kwargs: Optional[dict] = None,
        dynamic_args: Optional[list] = None,
        dynamic_kwargs: Optional[dict] = None,
        original_function_name: Optional[str] = None,
        funcBody: Optional[Callable[..., None]] = None,
        adapted_args: list[Any] | None = None,
    ) -> CudaDialectJitCompiledFunction:
        fn = super().compile_and_cache(
            module,
            module_hash,
            function_name,
            pipeline,
            signature,
            no_cache,
            no_jit_engine,
            func_type,
            extra_link_libs=extra_link_libs,
            full_args=full_args,
            full_kwargs=full_kwargs,
            dynamic_args=dynamic_args,
            dynamic_kwargs=dynamic_kwargs,
            original_function_name=original_function_name,
            funcBody=funcBody,
            adapted_args=adapted_args,
        )
        # The common CUDA executor initializes workspace metadata itself.
        # Preserve the legacy metadata surface for alternative backend wrappers.
        if not isinstance(fn, CudaDialectJitCompiledFunction):
            fn.kernel_extra_args = {}
            fn.total_added_arguments = 0
            if fn.ir_module is not None:
                attrs = fn.ir_module.operation.attributes
                attr_name = CudaDialectJitCompiledFunction._KERNEL_EXTRA_ARGS_ATTR
                if attr_name in attrs:
                    for named in ir.DictAttr(attrs[attr_name]):
                        fn.kernel_extra_args[named.name] = ir.IntegerAttr(
                            named.attr
                        ).value
                    fn.total_added_arguments = fn.kernel_extra_args.pop(
                        "total_added_arguments", 0
                    )
        if type(fn) is CudaDialectJitCompiledFunction:
            fn.__class__ = CuteExperimentalDSL.JitCompiledFunction
        return fn


# =============================================================================
# KernelLauncher
# =============================================================================


class KernelLauncher:
    """
    This class is used to launch a kernel function.
    Usage:
        ```python
        @cute.kernel
        def kernel(arg1, arg2, ...):
            ...

        @cute.jit
        def launch_kernel():
            kernel(arg1, arg2, ...).launch(grid=[1, 1, 1], block=[1, 1, 1], ...)
            # or
            kernel(arg1, arg2, ...)(grid=[1, 1, 1], block=[1, 1, 1], ...)
        ```
    """

    def __init__(
        self,
        dsl: "CutlassBaseDSL",
        kernelGenHelper: BaseDSL._KernelGenHelper,
        funcBody: Callable[..., None],
        /,
        *func_args: Any,
        **func_kwargs: Any,
    ) -> None:
        self.dsl = dsl
        self.kernelGenHelper = kernelGenHelper
        self.funcBody = funcBody
        self.func_args = func_args
        self.func_kwargs = func_kwargs

        self._name_options = dsl._get_name_options(funcBody)
        self._launch_name = None

        # While a host body is being traced, register so an un-launched call is
        # reported (see `_track_deferred_kernel_launches`); capture the call
        # site now, while the user's frame is live, for the diagnostic's caret.
        # No active trace => a launch outside @cute.jit (LAUNCH_OUTSIDE_JIT).
        self._launched = False
        self._creation_loc: Tuple[
            Optional[str], Optional[int], Optional[int], Optional[int]
        ] = (None, None, None, None)
        if dsl._pending_launches is not None:
            self._creation_loc = find_user_source_location()
            dsl._pending_launches.append(self)

        self._check_func_args(funcBody, *func_args, **func_kwargs)

    def _check_func_args(
        self, funcBody: Any, *func_args: Any, **func_kwargs: Any
    ) -> None:
        # Get function signature
        sig = inspect.signature(funcBody)

        # func_args and func_kwargs should match funcBody's signature,
        # no extra or missing arguments.
        try:
            sig.bind(*func_args, **func_kwargs)
        except TypeError as e:
            raise DSLUserCodeError(
                DiagId.ARG_BIND_FAILED,
                cause=e,
            )

    @_deprecated(
        "`smem_usage()` is deprecated, "
        "use public API `arch.dynamic_smem_size()` instead."
    )
    def smem_usage(self) -> Int32:
        """
        Check smem usage for this kernel, only available after `launch`
        """
        if self._launch_name is None:
            raise ValueError("kernel smem usage only available after `launch`")
        kernel_sym = ir.SymbolRefAttr.get(["kernels", self._launch_name])
        smem_usage = cute.kernel_smem_size(kernel_name=kernel_sym)
        return Int32(smem_usage)

    def launch(self, *args: Any, **kwargs: Any) -> Any:
        # No active MLIR context means there is no @cute.jit compilation in
        # progress to emit the launch into — fail before the first MLIR call
        # below surfaces a raw binding error. The RuntimeError flavor keeps
        # the error catchable as before (the raw error was a RuntimeError).
        if ir.Context.current is None:
            raise DSLUserCodeRuntimeError(
                DiagId.LAUNCH_OUTSIDE_JIT,
                kernel_name=getattr(self.funcBody, "__name__", "<kernel>"),
            )
        # A launch is being issued: this launcher is no longer a dangling
        # `my_kernel(...)` call (see `_track_deferred_kernel_launches`).
        self._launched = True
        launch_location = None
        if self.dsl.compile_options.debug_launch_check:
            launch_filename, launch_lineno, launch_col, _ = find_user_source_location()
            if launch_filename is not None and launch_lineno is not None:
                launch_location = self.dsl.get_ir_location(
                    DSLLocation(
                        filename=launch_filename,
                        lineno=launch_lineno,
                        col_offset=launch_col or 0,
                        function_name="launch",
                        caller_locs=(),
                    )
                )
        launch_emitter = kwargs.pop("_launch_emitter", None)

        self.dsl._preprocess_launch_config_args(args, kwargs)
        config = self.dsl.LaunchConfig(*args, **kwargs)
        kernel_attrs = _build_kernel_attrs(config)
        value_attrs = self.dsl._generate_kernel_attrs(config)
        collector = getattr(self.dsl, "_collect_extra_kernel_value_attrs", None)
        if callable(collector):
            value_attrs.update(
                collector(self.funcBody, self.func_args, self.func_kwargs)
            )

        kernel_generator = self.dsl.kernel_launcher(
            requiredArgs=["config"],
            unitAttrNames=["gpu.kernel", "cute.kernel"],
            valueAttrDict=value_attrs,
            kernelGenHelper=self.kernelGenHelper,
            _name_options=self._name_options,
        )(self.funcBody)

        if launch_location is not None:
            ret, name = kernel_generator(
                *self.func_args,
                **self.func_kwargs,
                config=config,
                _launch_loc=launch_location,
                _launch_emitter=launch_emitter,
            )
        else:
            ret, name = kernel_generator(
                *self.func_args,
                **self.func_kwargs,
                config=config,
                _launch_emitter=launch_emitter,
            )
        self.dsl.kernel_info[name] = kernel_attrs
        self._launch_name = name
        return ret.launch_op_ret

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        return self.launch(*args, **kwargs)


# =============================================================================
# Utils
# =============================================================================
def _filter_readonly_frozen_dataclass(
    iter_args: List[Any], items_to_filter: List[Any], full_write_args_count: int
) -> List[Any]:
    """
    Filter items based on whether corresponding iter_args are frozen dataclasses.

    This function filters items (which can be values or names) based on the same
    logic: keep items if they correspond to full-write arguments (index < full_write_args_count)
    or if the corresponding iter_arg is not a frozen dataclass.

    Args:
        iter_args: List of arguments to check for frozen dataclass status
        items_to_filter: List of items to filter (values or names)
        full_write_args_count: Number of arguments that are always written (not read-only)

    Returns:
        Filtered list of items

    Examples:
        # Filter values (original remove_read_only_frozen_dataclass behavior)
        filtered_values = _filter_readonly_frozen_dataclass(iter_args, iter_args, full_write_args_count)

        # Filter names (original filter_readonly_frozen_dataclass_names behavior)
        filtered_names = _filter_readonly_frozen_dataclass(iter_args, iter_args_names, full_write_args_count)
    """
    return [
        item
        for i, item in enumerate(items_to_filter)
        if i < full_write_args_count or not is_frozen_dataclass(iter_args[i])
    ]


def remove_read_only_frozen_dataclass(
    iter_args: List[Any], full_write_args_count: int
) -> List[Any]:
    """Filter out frozen dataclass arguments that are not full-write arguments."""
    return _filter_readonly_frozen_dataclass(
        iter_args, iter_args, full_write_args_count
    )


def filter_readonly_frozen_dataclass_names(
    iter_args: List[Any], iter_args_names: List[str], full_write_args_count: int
) -> List[str]:
    """Filter names based on whether corresponding iter_args are frozen dataclasses."""
    return _filter_readonly_frozen_dataclass(
        iter_args, iter_args_names, full_write_args_count
    )


def insert_read_only_frozen_dataclass(
    iter_args: List[Any], original_iter_args: List[Any], full_write_args_count: int
) -> List[Any]:
    """
    Insert read-only frozen dataclass arguments back into the iteration arguments.

    This function takes the new iteration arguments and the original arguments,
    and preserves frozen dataclass instances from the original arguments while
    using the new arguments for non-frozen dataclass instances.

    Args:
        iter_args: New iteration arguments to use for non-frozen dataclass instances
        original_iter_args: Original iteration arguments to preserve frozen dataclass instances from
        full_write_args_count: Number of arguments that are always written (not read-only)

    Returns:
        List of arguments with frozen dataclass instances preserved from original
    """
    # Take full-write arguments from new iter_args
    full_write_args = (
        iter_args[:full_write_args_count] if full_write_args_count > 0 else []
    )

    # Process remaining arguments: preserve frozen dataclass from original, use new for others
    remaining_original = original_iter_args[full_write_args_count:]
    remaining_new = iter_args[full_write_args_count:]

    def process_remaining_arg(original_arg: object, new_arg_iter: Any) -> object:
        """Process a single remaining argument, preserving frozen dataclass if present"""
        return original_arg if is_frozen_dataclass(original_arg) else next(new_arg_iter)

    # Use zip to pair original args with new args, then map the processing function
    new_arg_iter = iter(remaining_new)
    processed_remaining = [
        process_remaining_arg(orig_arg, new_arg_iter) for orig_arg in remaining_original
    ]

    return full_write_args + processed_remaining


def _failing_region_value(
    mixed_values: List[Any],
    body_name: str,
    full_write_args_count: int,
    names: List[str] | None,
) -> Tuple[str | None, Any, bool]:
    """The name and value of the region value that fails to flatten, and whether
    it is an invoked arg: a value the region only calls methods on. Without
    `names`, or for a ternary, `(None, None, False)`.

    Classify the region value that failed, not the leaf that failed inside it.
    """
    # For a for/while/if, filter as unpack_to_irvalue did, so `values` is the
    # list that failed to flatten. A ternary is not searched: its names are
    # placeholders, and its values have no assigned/invoked split.
    if names is not None and body_name != "ifexp":
        values = remove_read_only_frozen_dataclass(mixed_values, full_write_args_count)
        value_names = filter_readonly_frozen_dataclass_names(
            mixed_values, names, full_write_args_count
        )
        # Assigned names come first and are never filtered out; invoked args
        # follow them.
        for index, (name, value) in enumerate(zip(value_names, values)):
            try:
                tree_flatten(value)
            except DSLTreeFlattenError:
                return name, value, index >= full_write_args_count
    return None, None, False


def unpack_to_irvalue(
    mixed_values: List[Any],
    body_name: str,
    full_write_args_count: int,
    names: List[str] | None = None,
) -> Tuple[List[ir.Value], Union[PyTreeDef, Leaf]]:
    # DEBUG: Print input values before tree_flatten (only if enabled)
    from ..base_dsl.dsl import (
        debug_print_mlir_values,
        should_print_dynamic_debug,
        get_dynamic_debug_level,
    )

    if should_print_dynamic_debug():
        import traceback
        import re

        level = get_dynamic_debug_level()
        indent = "  " * level  # Indent based on level

        print("=" * 80)
        print(f"{indent}[Level {level}] DEBUG '{body_name}'")
        # Find the source location - look for generated DSL function names in stack
        # These are created by the AST transformer: loop_body_N, then_block_N, etc.
        generated_func_pattern = re.compile(
            r"^(loop_body|while_region|while_before_block|while_after_block|if_region|then_block|else_block|elif_region)_\d+$"
        )
        stack = traceback.extract_stack()
        for frame_info in reversed(stack):
            if generated_func_pattern.match(frame_info.name):
                print(f"{indent}  source: {frame_info.filename}:{frame_info.lineno}")
                if frame_info.line:
                    print(f"{indent}    {frame_info.line}")
                break
        print(f"{indent}  mixed_values count: {len(mixed_values)}")
        print(f"{indent}  full_write_args_count: {full_write_args_count}")
        for idx, packed in enumerate(mixed_values):
            print(f"{indent}  [{idx}] type: {type(packed).__name__}")
            if hasattr(packed, "__extract_mlir_values__"):
                # Add extra indentation for the tree print
                tree_str = debug_print_mlir_values(
                    packed, indent=3 + level, types_only=True
                )
                print(tree_str)
        print("=" * 80)

    try:
        # Expression results must participate in selection even when frozen.
        values_to_flatten = (
            mixed_values
            if body_name == "ifexp"
            else remove_read_only_frozen_dataclass(mixed_values, full_write_args_count)
        )
        unpacked_values, _, treedef = tree_flatten(values_to_flatten)
    except DSLTreeFlattenError as e:
        # Strip the "builtins." prefix so the author sees a plain type name.
        py_type = str(e.type_str).rsplit(".", 1)[-1]
        # Keep a specific reason (e.g. "`MyClass(...)` has extra field `a`") as a
        # note, but drop the generic internal "Flatten Error" marker.
        detail = str(e.message) if e.message else ""
        context = detail if detail and "Flatten Error" not in detail else None
        # Name the failing value when `names` (aligned with `mixed_values`) are
        # given. Only region entry passes them, before the body can change a
        # value.
        name, obj, is_invoked_arg = _failing_region_value(
            mixed_values, body_name, full_write_args_count, names
        )
        value = (
            f"`{name}` (type `{type(obj).__name__}`)"
            if name is not None
            else f"a value of type `{py_type}`"
        )
        suggestion = None
        # At region entry the body has not run, so the method has not changed the
        # receiver yet. A specific reason already says what to fix.
        if is_invoked_arg and context is None:
            context = (
                f"The compiler assumes that calling a method on `{name}` may change "
                f"it. This applies even when the method does not actually change "
                f"`{name}`."
            )
            _, catalog_fixes = DiagId.TYPE_DYNAMIC_EXPR_UNSUPPORTED.fill(
                body_name=body_name, value=value, py_type=py_type
            )
            suggestion = [
                f"If the method does not change `{name}`, inline its body inside the "
                f"`{body_name}`.",
                *catalog_fixes,
            ]
        raise DSLUserCodeError(
            DiagId.TYPE_DYNAMIC_EXPR_UNSUPPORTED,
            body_name=body_name,
            value=value,
            py_type=py_type,
            context=context,
            suggestion=suggestion,
        )

    # DEBUG: Print unpacked values after tree_flatten
    if should_print_dynamic_debug():
        level = get_dynamic_debug_level()
        indent = "  " * level
        print(f"{indent}  => flattened to {len(unpacked_values)} ir.Values")
        print("=" * 80)

    log().debug("------------------ ")
    log().debug("------------------ ")

    return unpacked_values, treedef


def pack_from_irvalue(
    ir_values: List["ir.Value"],
    pytree_def: PyTreeDef,
    mixed_values: List[Any],
    full_write_args_count: int,
    body_name: str = "",
) -> List[Any]:
    """
    Packs MLIR values into a list of mixed values.

    body_name must match unpack_to_irvalue so ifexp results are rebuilt
    instead of being replaced by the original frozen instances.
    """
    log().debug("===--- Values Pack (%d)", len(ir_values))
    log().debug("------------------ ")

    unflattened = tree_unflatten(pytree_def, ir_values)
    if body_name == "ifexp":
        return unflattened
    return insert_read_only_frozen_dataclass(
        unflattened, mixed_values, full_write_args_count
    )


def to_index(value: Union[Numeric, ir.Value, int]) -> ir.Value:
    """Converts a value to an index, either by casting or coercing to int."""
    if is_dynamic_expression(value):
        if isinstance(value, Numeric):
            value = value.ir_value()
        assert isinstance(value, ir.Value)
        assert isinstance(value.type, ir.IntegerType), (
            f"expects integer type, but got {value.type}"
        )
        res = arith.index_cast(T.index(), value)
    else:
        res = const(int(value), ty=T.index())

    return res


def _validate_iter_args_structure(iter_args: object, ir_values: object) -> bool:
    """
    Validates that iter_args structure contains the same number of atomic values
    as there are IR values.

    Args:
        iter_args: Original iteration arguments, possibly nested sequences
        ir_values: Flattened MLIR values extracted from iter_args

    Returns:
        bool: True if the number of atomic values in iter_args matches
              the number of values in ir_values
    """
    # Handle non-sequence case
    if not isinstance(iter_args, (tuple, list, set)):
        return not isinstance(ir_values, (tuple, list, set)) or len(ir_values) == 1

    # If we have a sequence but ir_values isn't one, there's a mismatch
    if not isinstance(ir_values, (tuple, list, set)):
        return False

    # Count all non-sequence values recursively
    def count_values(args: object) -> int:
        if not isinstance(args, (tuple, list, set)):
            return 1
        else:
            return sum(count_values(arg) for arg in args)

    return count_values(iter_args) == len(ir_values)


# =============================================================================
# DSL implementation of Python Build-in Operators
# =============================================================================


def _minmax(
    op: Any,
    *args: Union[Numeric, ir.Value, int, float, bool],
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Numeric, int, float]:
    """Computes the minimum or maximum value from the provided arguments."""
    from ..base_dsl.typing import _binary_op_type_promote

    # AST Traversal doesn't support early exit in if executor
    x = None
    res = None
    if len(args) == 1:
        # Handle case for min([a, b, c, d, ..])
        if hasattr(args[0], "__iter__"):
            x = op(*tuple(args[0]))
        # Handle case for min(a)
        else:
            x = args[0]
    # Handle case for min(a, b, c, ...) and min([x, y], [b]) and min(a, (x, y, z))
    elif len(args) > 1:
        res, *xs = tuple(args)

        for x in xs:
            emitter = getattr(cutlass_arith, f"_{op.__name__}")
            if not (is_dynamic_expression(res) or is_dynamic_expression(x)):
                res = emitter(op(res), op(x), loc=loc, ip=ip)
            elif (
                hasattr(res, "type")
                and hasattr(x, "type")
                and isinstance(res.type, T.VectorType)
                and isinstance(x.type, T.VectorType)
            ):
                lhs = op(res, loc=loc, ip=ip)
                rhs = op(x, loc=loc, ip=ip)
                return lhs.apply_op(emitter, rhs, loc=loc, ip=ip)
            else:
                lhs = as_numeric(op(res, loc=loc, ip=ip))
                rhs = as_numeric(op(x, loc=loc, ip=ip))
                lhs, rhs, res_type = _binary_op_type_promote(
                    lhs, rhs, promote_bool=True
                )

                lhs_val: Union[bool, int, float, ir.Value, cutlass_arith.ArithValue]
                if isinstance(lhs.value, cutlass_arith.ArithValue) and isinstance(
                    lhs, Integer
                ):
                    lhs_val = lhs.value.with_signedness(lhs.signed)
                else:
                    lhs_val = lhs.value

                rhs_val: Union[bool, int, float, ir.Value, cutlass_arith.ArithValue]
                if isinstance(rhs.value, cutlass_arith.ArithValue) and isinstance(
                    rhs, Integer
                ):
                    rhs_val = rhs.value.with_signedness(rhs.signed)
                else:
                    rhs_val = rhs.value
                res = res_type(
                    emitter(lhs_val, rhs_val, loc=loc, ip=ip), loc=loc, ip=ip
                )
        x = res
    else:
        raise DSLNotImplemented(f"{type(args)} is not supported")
    return x


@dsl_user_op
def min(
    *args: Union[Numeric, Vector, int, float, bool],
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Numeric, int, float]:
    """Computes the minimum value from the provided arguments.

    This function differs from Python's built-in min() in that the return type
    is determined by the static types of the inputs, not their dynamic values.

    :param args: One or more values or iterables to find the minimum of
    :type args: tuple
    :param loc: Source location for MLIR operation tracking
    :type loc: object, optional
    :param ip: Insertion point for MLIR operation
    :type ip: object, optional
    :return: The minimum value among all inputs
    :rtype: Numeric
    :raises DSLNotImplemented: If the input type is not supported

    Supports multiple calling patterns:

    - min(a): Returns a
    - min([a, b, c, ...]): Returns minimum of all elements in the iterable
    - min(a, b, c, ...): Returns minimum of all arguments
    - min([x, y], [b]): Returns minimum across all elements in all iterables
    - min(a, (x, y, z)): Returns minimum across all elements

    Examples:

    .. code-block:: python

        # Find minimum of two values
        result = min(x, y)

        # Find minimum of multiple values
        result = min(a, b, c, d)

        # Find minimum of values in a list
        values = [a, b, c, d]
        result = min(values)

        # Find minimum across mixed arguments
        result = min(x, [y, z])

    Difference from Python's built-in min():

    .. code-block:: python

        # In Python, the return type depends on the dynamic values:
        a = 5
        b = 3.14
        result = min(a, b)  # Returns 3.14 (float)

        # In this DSL implementation, the return type is determined statically:
        a = Int32(5)
        b = Float32(3.14)
        result = min(a, b)  # Return type is determined by the type of operands, not values
    """
    return _minmax(min, *args, loc=loc, ip=ip)


@dsl_user_op
def max(
    *args: Union[Numeric, Vector, int, float, bool],
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Numeric, int, float]:
    """Computes the maximum value from the provided arguments.

    This function differs from Python's built-in max() in that the return type
    is determined by the static types of the inputs, not their dynamic values.

    :param args: One or more values or iterables to find the maximum of
    :type args: tuple
    :param loc: Source location for MLIR operation tracking
    :type loc: object, optional
    :param ip: Insertion point for MLIR operation
    :type ip: object, optional
    :return: The maximum value among all inputs
    :rtype: Numeric
    :raises DSLNotImplemented: If the input type is not supported

    Supports multiple calling patterns:

    - max(a): Returns a
    - max([a, b, c, ...]): Returns maximum of all elements in the iterable
    - max(a, b, c, ...): Returns maximum of all arguments
    - max([x, y], [b]): Returns maximum across all elements in all iterables
    - max(a, (x, y, z)): Returns maximum across all elements

    Examples:

    .. code-block:: python

        # Find maximum of two values
        result = max(x, y)

        # Find maximum of multiple values
        result = max(a, b, c, d)

        # Find maximum of values in a list
        values = [a, b, c, d]
        result = max(values)

        # Find maximum across mixed arguments
        result = max(x, [y, z])

    Difference from Python's built-in max():

    .. code-block:: python

        # In Python, the return type depends on the dynamic values:
        a = 5
        b = 3.14
        result = max(a, b)  # Returns 5 (int)

        # In this DSL implementation, the return type is determined statically:
        a = Int32(5)
        b = Float32(3.14)
        result = max(a, b)  # Return type is determined by the type of operands, not values
    """
    return _minmax(max, *args, loc=loc, ip=ip)


def _logical_op(
    lhs: Union[Numeric, ir.Value, int, float, bool],
    rhs: Union[Numeric, ir.Value, int, float, bool],
    *,
    is_and: bool,
    constexpr: bool,
) -> Union[Numeric, int, float, bool]:
    """One step of :func:`and_` (``is_and``) or :func:`or_`: Python's own
    operand selection while the truth of ``lhs`` is a trace-time fact, the
    numeric ``__dsl_and__`` / ``__dsl_or__`` once it is a run-time value."""

    def select(truth: object) -> Union[Numeric, int, float, bool]:
        # Python's rule given the truth of lhs: ``and`` keeps a falsy lhs and
        # ``or`` a truthy one, the rhs otherwise.
        if is_and:
            return rhs if truth else lhs
        return lhs if truth else rhs

    if constexpr:
        # Payload reads witness Numeric sources; keep watched operands
        # intact. Never truth-test an SSA handle as a Python object.
        lhs = lhs.value if isinstance(lhs, Numeric) else lhs
        rhs = rhs.value if isinstance(rhs, Numeric) else rhs
        if isinstance(lhs, ir.Value) or isinstance(rhs, ir.Value):
            raise DSLUserCodeError(
                DiagId.PHASE_REQUIRES_CONSTANT, what="`const_expr()`"
            )
        return select(lhs)

    numeric_types = (Numeric, cutlass_arith.ArithValue, int, float, bool)
    if not isinstance(lhs, numeric_types):
        # Python's own rules on the trace-time truth of lhs.  A DSL object
        # with no truth value is refused by ``truth_of``; a raw scalar SSA
        # value selects below.
        truth = truth_of(lhs)
        if not isinstance(truth, ir.Value):
            return select(truth)
        lhs = truth
    if isinstance(lhs, (int, float, bool)) and isinstance(rhs, (int, float, bool)):
        return select(lhs)
    if not isinstance(rhs, numeric_types):
        # Only a trace-time lhs truth can apply Python's rule to a
        # non-numeric rhs; a run-time lhs would have to select it at
        # run time.
        truth = truth_of(lhs)
        if isinstance(truth, (Numeric, ir.Value)):
            raise DSLUserCodeTypeError(
                DiagId.TYPE_BOOLOP_OPERAND_NOT_NUMERIC,
                op="and" if is_and else "or",
                got=_public_type_name(rhs),
            )
        return select(truth)
    if is_and:
        return as_numeric(lhs).__dsl_and__(as_numeric(rhs))
    return as_numeric(lhs).__dsl_or__(as_numeric(rhs))


def and_(
    *args: Union[Numeric, int, float, bool],
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
    _constexpr: bool = False,
) -> Union[Numeric, int, float, bool]:
    """AND operation for value in DSL numeric types.

    :param *args: One or more numeric values to AND together
    :type *args: Numeric
    :param loc: Source location for MLIR operation tracking
    :type loc: object, optional
    :param ip: Insertion point for MLIR operation
    :type ip: object, optional
    :return: The result of the logical AND operation
    :rtype: Numeric
    :raises ValueError: If no arguments are provided

    Supports multiple calling patterns:

    - and_(a): Returns a
    - and_(a, b, c, ...): if a is truthy, returns and_(b, c, ...), otherwise returns a

    All arguments must be of the same type.

    Examples:

    .. code-block:: python

        # In Python, 'and' returns the second operand if the first is truthy,
        # otherwise it returns the first operand
        a = 5
        b = 3
        result = a and b  # Returns 3

        # In this DSL implementation, the behavior is similar but works with DSL types
        a = Int32(5)
        b = Int32(3)
        result = and_(a, b)  # Returns b
    """
    if len(args) == 0:
        raise ValueError("and_() requires at least one argument")

    if len(args) == 1:
        return args[0]

    step = functools.partial(_logical_op, is_and=True, constexpr=_constexpr)
    return functools.reduce(step, args[1:], args[0])


def or_(
    *args: Union[Numeric, int, float, bool],
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
    _constexpr: bool = False,
) -> Union[Numeric, int, float, bool]:
    """Logical OR operation for DSL numeric types.

    :param *args: One or more numeric values to OR together
    :type *args: Numeric
    :param loc: Source location for MLIR operation tracking
    :type loc: object, optional
    :param ip: Insertion point for MLIR operation
    :type ip: object, optional
    :return: The result of the logical OR operation
    :rtype: Numeric
    :raises ValueError: If no arguments are provided

    Supports multiple calling patterns:

    - or_(a): Returns a
    - or_(a, b, c, ...): if a is truthy, returns a, otherwise returns or_(b, c, ...)

    Examples:

    .. code-block:: python

        # In Python, 'or' returns the first operand if it's truthy,
        # otherwise it returns the second operand
        a = 5
        b = 3
        result = a or b  # Returns 5

        # In this DSL implementation, the behavior is similar but works with DSL types
        a = Int32(5)
        b = Int32(3)
        result = or_(a, b)  # Returns a
    """
    if len(args) == 0:
        raise ValueError("or_() requires at least one argument")

    if len(args) == 1:
        return args[0]

    step = functools.partial(_logical_op, is_and=False, constexpr=_constexpr)
    return functools.reduce(step, args[1:], args[0])


def all_(iterable: Iterable[Union[Numeric, int, float, bool]]) -> Boolean:
    """Logical AND operation for all elements in an iterable.

    Returns True if all elements in the iterable are truthy, otherwise False.
    This is the DSL equivalent of Python's built-in all() function.

    :param iterable: An iterable containing values to check
    :type iterable: Iterable
    :return: True if all elements are truthy, False otherwise
    :rtype: Boolean

    Examples:

    .. code-block:: python

        # Check if all values are non-zero
        values = [Int32(1), Int32(2), Int32(3)]
        result = all_(values)  # Returns True

        # Check if all conditions are met
        conditions = [a > 0, b < 10, c != 0]
        result = all_(conditions)  # Returns True if all conditions are met
    """
    from .._mlir_helpers.vector import Vector, all_ as vector_all_

    if isinstance(iterable, Vector):
        return vector_all_(iterable)

    bool_iterable = [Boolean(i) for i in iterable]
    reducer = lambda lhs, rhs: (
        lhs.__dsl_and__(rhs) if hasattr(lhs, "__dsl_and__") else lhs
    )  # noqa: E731
    return functools.reduce(reducer, bool_iterable, Boolean(True))


def any_(iterable: Iterable[Union[Numeric, int, float, bool]]) -> Boolean:
    """Logical OR operation for any element in an iterable.

    Returns True if any element in the iterable is truthy, otherwise False.
    This is the DSL equivalent of Python's built-in any() function.

    :param iterable: An iterable containing values to check
    :type iterable: Iterable
    :return: True if any element is truthy, False otherwise
    :rtype: Boolean

    Examples:

    .. code-block:: python

        # Check if any value is non-zero
        values = [Int32(0), Int32(0), Int32(3)]
        result = any_(values)  # Returns True

        # Check if any condition is met
        conditions = [a > 10, b < 0, c != 0]
        result = any_(conditions)  # Returns True if any condition is met
    """
    from .._mlir_helpers.vector import Vector, any_ as vector_any_

    if isinstance(iterable, Vector):
        return vector_any_(iterable)

    bool_iterable = [Boolean(i) for i in iterable]
    reducer = lambda lhs, rhs: (
        lhs.__dsl_or__(rhs) if hasattr(lhs, "__dsl_or__") else lhs
    )  # noqa: E731
    return functools.reduce(reducer, bool_iterable, Boolean(False))


# =============================================================================
# Conditional Expression
# =============================================================================


def select_(
    cond: Union[Boolean, Vector, ir.Value, bool],
    if_value: Union[Numeric, Vector, ir.Value, int, float, bool],
    else_value: Union[Numeric, Vector, ir.Value, int, float, bool],
) -> Union[Numeric, Vector, ir.Value]:
    """Select ``if_value`` where ``cond`` holds, otherwise ``else_value``.

    A scalar integer or float result is returned as a ``Numeric``: the operands'
    type, an unsigned type when the operands differ only in signedness, or the type
    matching the MLIR result when neither operand is a ``Numeric``. Vector
    operands must have matching shapes. A ``TensorSSA`` operand preserves the
    fragment wrapper and nested shape. Flat vectors remain ``Vector`` and retain
    unsigned dtype when either operand is unsigned. Pointer results keep
    their existing raw MLIR form.

    :raises DSLUserCodeError: If vector operand shapes differ.
    """

    def _as_scalar(
        value: Union[Numeric, ir.Value, int, float, List[ir.Value]],
    ) -> Union[ir.Value, Numeric]:
        if isinstance(value, list):
            if len(value) == 1:
                return value[0]
            else:
                raise DSLUserCodeError(
                    DiagId.TYPE_CONDITIONAL_VALUE_COUNT,
                )
        return value

    if not is_dynamic_expression(cond):
        raise DSLUserCodeError(DiagId.PHASE_CONDITIONAL_NOT_DYNAMIC)

    vector_operands = [
        value for value in (if_value, else_value) if isinstance(value, Vector)
    ]
    if (
        len(vector_operands) == 2
        and vector_operands[0].shape != vector_operands[1].shape
    ):
        raise DSLUserCodeError("select_ requires vector operands with matching shapes")

    operand_types = [
        type(value) for value in (if_value, else_value) if isinstance(value, Numeric)
    ]

    # Extract MLIR values
    cond = extract_mlir_values(cond)
    if is_dynamic_expression(if_value):
        if_value = extract_mlir_values(if_value)
    else:
        if_value = const(if_value)
    if is_dynamic_expression(else_value):
        else_value = extract_mlir_values(else_value)
    else:
        else_value = const(else_value)

    result = arith.SelectOp(
        _as_scalar(cond), _as_scalar(if_value), _as_scalar(else_value)
    ).result
    if vector_operands and isinstance(result.type, ir.VectorType):
        ref = vector_operands[0]
        if len(vector_operands) == 2 and isinstance(vector_operands[1], type(ref)):
            ref = vector_operands[1]
        dtype = next(
            (
                v.dtype
                for v in vector_operands
                if getattr(v.dtype, "signed", True) is False
            ),
            ref.dtype,
        )
        return ref._wrap_result(result, dtype=dtype)
    if not isinstance(result.type, (ir.IntegerType, ir.FloatType)):
        return result
    if not operand_types:
        return Numeric.from_mlir_type(result.type)(result)
    unsigned_types = [t for t in operand_types if getattr(t, "signed", True) is False]
    return (unsigned_types or operand_types)[0](result)


# =============================================================================
# Terminator
# =============================================================================


def yield_out(
    args: List[Numeric] = [],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> None:
    """
    Generate a yield operation. It it used to return values from a loop, if-else, or while region.
    """
    scf.yield_(extract_mlir_values(args), loc=loc, ip=ip)


# =============================================================================
# For Loop
# =============================================================================


def for_generate(
    start: Union[Int32, int],
    stop: Optional[Union[Int32, int]] = None,
    step: Optional[Union[Int32, int]] = None,
    iter_args: Optional[Sequence[Numeric]] = None,
    *,
    unroll: Optional[LoopUnroll] = None,
    prefetch_stages: Optional[int] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Generator:
    """
    scf.for with yield support

    An integer induction variable is yielded as the ``Numeric`` of its type
    (``Int32`` for ``int`` bounds), like the induction variable of a preprocessed
    ``for`` loop.
    """

    if step is None:
        step = 1
    if stop is None:
        stop = start
        start = 0
    start = const(start)
    params = [start, stop, step]
    for i, p in enumerate(params):
        if isinstance(p, int):
            p = const(p)
        elif isinstance(p, float):
            raise DSLUserCodeError(DiagId.TYPE_LOOP_PARAM_NOT_INT)
        elif isinstance(p, Integer):
            p = p.ir_value()
        params[i] = p

    start, stop, step = params

    def _createI32Attr(value: Union[Int32, int]) -> ir.IntegerAttr:
        if not isinstance(value, int):
            raise DSLUserCodeError(DiagId.TYPE_PARAM_NOT_INT)
        return ir.IntegerAttr.get(ir.IntegerType.get_signless(32), value)

    ir_iter_args = extract_mlir_values(iter_args) if iter_args is not None else None
    if not _validate_iter_args_structure(iter_args, ir_iter_args):
        raise DSLUserCodeError(DiagId.TYPE_ITER_ARGS_INVALID)
    for_op = scf.ForOp(start, stop, step, ir_iter_args, loc=loc, ip=ip)
    if unroll is not None:
        for_op.attributes["loop_annotation"] = unroll

    if prefetch_stages is not None:
        for_op.attributes["cutlass.pipelining"] = _createI32Attr(prefetch_stages)

    iv = for_op.induction_variable
    if isinstance(iv.type, ir.IntegerType):
        iv = as_numeric(iv)
    new_results = new_from_mlir_values(iter_args, for_op.results)
    new_iter_args = new_from_mlir_values(iter_args, for_op.inner_iter_args)
    new_iter_args = () if new_iter_args is None else tuple(new_iter_args)

    with ir.InsertionPoint(for_op.body):
        if len(new_iter_args) > 1:
            yield iv, new_iter_args, new_results
        elif len(new_iter_args) == 1:
            yield iv, new_iter_args[0], new_results[0]
        else:
            yield iv


# =============================================================================
# Logical Operators
# =============================================================================


def not_(
    lhs: Union[Numeric, int, float, bool],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[Boolean, bool]:
    """
    Logical Not

    A raw scalar i1 operand gives a ``Boolean``, like a ``Boolean`` operand does.
    """
    res: Union[Boolean, bool, ir.Value]
    # Handle Python bool first to prevent infinite recursion
    if type(lhs) == bool:
        res = lhs ^ True
    elif hasattr(lhs, "__dsl_not__"):
        res = lhs.__dsl_not__(loc=loc, ip=ip)
    else:
        # Only a raw SSA value is negated in IR (xor); a container's truth is
        # its length and a DSL object with no truth value is refused.
        truth = truth_of(lhs)
        if isinstance(truth, ir.Value):
            res = arith.XOrIOp(truth, const(1, truth.type)).result
            if truth.type == Boolean.mlir_type:
                return Boolean(res)
        else:
            res = not truth

    return res


# =============================================================================
# If/Else
# =============================================================================


def if_generate(
    cond: Union[Boolean, bool],
    then_body: Callable,
    else_body: Optional[Callable] = None,
    input_args: Optional[List[Numeric]] = None,
    return_types: Optional[List[DslType]] = None,
    *,
    branch_weights: Optional[Sequence[int]] = None,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Union[List[Numeric], Numeric]:
    """
    Generate an IfOp with optional else branch and return values.

    Args:
        cond: The condition expression
        then_body: Function to execute in then branch
        else_body: Optional function to execute in else branch
        input_args: Arguments to pass to branch bodies
        return_types: Expected return types for the operation
        branch_weights: Optional true/false branch-frequency weights. When set,
            the frontend attaches ``cute.branch_weights`` to the generated
            ``scf.if``. The lowering pipeline converts it to ``cf.cond_br``
            branch weights and PTX frequency pragmas.
        loc: Optional location information
        ip: Optional insertion point

    Returns:
        List of DSL typed results
    """
    input_args = input_args or []

    mlir_return_types = []

    # Validate and collect MLIR return types (if provided).
    if return_types is not None:
        for t in return_types:
            if not isinstance(t, DslType):
                raise DSLUserCodeError(DiagId.TYPE_RETURN_TYPE_NOT_DSL)
            mlir_return_types.append(t.mlir_type)  # type: ignore[attr-defined]

    # Determine whether there's an else branch.
    # When return_types are specified but else_body is None, synthesize a
    # passthrough else that yields the input_args unchanged.  Without this,
    # scf.if with results would lack an else block, which is invalid MLIR.
    if else_body is None and return_types is not None:
        else_body = lambda *args: args if len(args) > 1 else args[0]
    has_else = else_body is not None

    # Create the IfOp.
    if_op = scf.IfOp(
        Boolean(cond).ir_value(), mlir_return_types, has_else=has_else, loc=loc, ip=ip
    )
    _set_cute_branch_weights(if_op, branch_weights)

    def _execute_and_yield_out(body: Callable, input_args: List[Numeric]) -> None:
        yield_vals = body(*input_args)
        if return_types is not None:
            if not isinstance(yield_vals, Iterable):
                # body only return single element
                yield_vals = [yield_vals]

            yield_vals = [t(r) for t, r in zip(return_types, yield_vals)]
        yield_out(yield_vals)

    # Generate the body for 'then'.
    with ir.InsertionPoint(if_op.then_block):
        _execute_and_yield_out(then_body, input_args)

    # Generate the body for 'else' if provided.
    if has_else:
        assert else_body is not None
        with ir.InsertionPoint(if_op.else_block):
            _execute_and_yield_out(else_body, input_args)

    # Collect MLIR results.
    mlir_results = _get_op_result_or_op_results(if_op)

    if not isinstance(mlir_results, list) and not isinstance(
        mlir_results, ir.OpResultList
    ):
        mlir_results = [mlir_results]

    # Wrap the results with their DSL types.
    if return_types is None:
        return []

    vals = [t(r) for t, r in zip(return_types, mlir_results)]

    if len(vals) == 1:
        return vals[0]

    return vals


# =============================================================================
# While Loop
# =============================================================================


class WhileLoopContext:
    """
    Context manager for a dynamic while loop.

    Entering the context yields the loop-carried values as DSL values; after
    the loop, ``results`` holds their final values. ``inputs`` and
    ``condition`` are the arguments given to :func:`while_generate`. The
    underlying MLIR op, regions, blocks and insertion point are private.
    """

    def __init__(
        self,
        inputs: Sequence[Union[ir.Value, Numeric]],
        condition: Callable[..., Union[ir.Value, Numeric]],
        *,
        loc: Optional[ir.Location] = None,
        ip: Optional[ir.InsertionPoint] = None,
    ) -> None:
        # Keep original inputs and allow recover original type information
        self.inputs = inputs

        self._input_ir_values = extract_mlir_values(inputs)

        if not _validate_iter_args_structure(inputs, self._input_ir_values):
            raise DSLUserCodeError(DiagId.TYPE_WHILE_INPUTS_INVALID)

        self.condition = condition
        self._input_ir_types = [i.type for i in self._input_ir_values]
        self._while_op = scf.WhileOp(
            self._input_ir_types, self._input_ir_values, loc=loc, ip=ip
        )

        self._before_region = self._while_op.before
        self._after_region = self._while_op.after

        self._before_region.blocks.append(*self._input_ir_types)
        self._before_block = self._before_region.blocks[0]

        self._after_region.blocks.append(*self._input_ir_types)
        self._after_block = self._after_region.blocks[0]

    def __enter__(self) -> List[Numeric]:
        with ir.InsertionPoint(self._before_block):
            args = new_from_mlir_values(self.inputs, self._before_block.arguments)
            cond = self.condition(*args)
            cond_ir_val = extract_mlir_values(cond)
            scf.ConditionOp(cond_ir_val[0], [*self._before_block.arguments])
        self._ipoint_op = ir.InsertionPoint(self._after_block)
        self._ipoint_op.__enter__()
        return new_from_mlir_values(self.inputs, self._after_block.arguments)

    def __exit__(
        self,
        exc_type: Optional[type],
        exc_value: Optional[BaseException],
        traceback: object,
    ) -> None:
        self._ipoint_op.__exit__(exc_type, exc_value, traceback)

    @property
    def results(self) -> List[Numeric]:
        return new_from_mlir_values(self.inputs, self._while_op.results_)


def while_generate(
    inputs: Sequence[Numeric],
    condition: Callable[..., Numeric],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> WhileLoopContext:
    """
    Generate a WhileLoopContext for a dynamic loop.
    """
    return WhileLoopContext(inputs, condition, loc=loc, ip=ip)


def _holds_staged_value(value: object) -> bool:
    """``is_dynamic_expression`` that also looks through the compared fields
    of nested dataclass instances."""
    if is_dynamic_expression(value):
        return True
    if isinstance(value, (tuple, list)):
        return any(_holds_staged_value(v) for v in value)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return any(
            _holds_staged_value(traced_attr_read(value, f.name))
            for f in dataclasses.fields(value)
            if f.compare
        )
    return False


def _struct_staged_compare_fields(
    lhs: object, rhs: object, method: str
) -> Optional[Tuple[str, Tuple[Tuple[object, object], ...]]]:
    """``(staged_field, ((lhs.f, rhs.f), ...))`` over the fields the
    dataclass-GENERATED ``method`` (``__eq__``, ``__lt__``, ...) of ``lhs``'s
    class compares, when ``rhs`` is of the same class and one of those fields
    -- ``staged_field`` names the first -- holds a staged value.  None keeps
    Python's own semantics: a user-written method, a class mismatch (the
    generated method returns NotImplemented) or all-meta fields.  The
    generated method is source-less (``co_filename == "<string>"``), enabled by
    the decorator's ``eq`` / ``order`` parameter, and belongs to the first class
    in the MRO defining it, whose ``compare=True`` fields it bakes in.  The
    fields are read as the traced frame reads ``obj.field`` (a loop-carried
    holder serves its carried leaf), once per operand."""
    cls = type(lhs)
    if cls is not type(rhs):
        return None
    for klass in cls.__mro__:
        impl = klass.__dict__.get(method)
        if impl is None:
            continue
        code = getattr(impl, "__code__", None)
        params = klass.__dict__.get("__dataclass_params__")
        if (
            code is None
            or code.co_filename != "<string>"
            or params is None
            or not (params.eq if method == "__eq__" else params.order)
        ):
            return None
        names = [f.name for f in dataclasses.fields(klass) if f.compare]
        pairs = tuple(
            (traced_attr_read(lhs, name), traced_attr_read(rhs, name)) for name in names
        )
        for name, (lv, rv) in zip(names, pairs):
            if _holds_staged_value(lv) or _holds_staged_value(rv):
                return name, pairs
        return None
    return None


_STRUCT_ORDER_METHODS = {"<": "__lt__", "<=": "__le__", ">": "__gt__", ">=": "__ge__"}


def equal(
    lhs: Union[Numeric, ir.Value, int, float, bool],
    rhs: Union[Numeric, ir.Value, int, float, bool],
) -> Union[Boolean, bool]:
    # The dataclass-generated __eq__ truth-tests each staged field compare
    # through the tuple compare; one compare per field instead.
    staged_struct = _struct_staged_compare_fields(lhs, rhs, "__eq__")
    if staged_struct is not None:
        _, field_pairs = staged_struct
        return all_(equal(lv, rv) for lv, rv in field_pairs)

    if not is_dynamic_expression(lhs) and not is_dynamic_expression(rhs):
        return lhs == rhs

    # Both sequence
    if isinstance(lhs, Sequence) and isinstance(rhs, Sequence):
        # Short-circuit for unequal length
        if len(lhs) != len(rhs):
            return False
        return all_(equal(l, r) for l, r in zip(lhs, rhs))
    return lhs == rhs


def not_equal(
    lhs: Union[Numeric, ir.Value, int, float, bool],
    rhs: Union[Numeric, ir.Value, int, float, bool],
) -> Union[Boolean, bool]:
    # Python's `!=` on a dataclass without its own __ne__ negates the generated
    # __eq__.
    if type(lhs).__ne__ is object.__ne__:
        staged_struct = _struct_staged_compare_fields(lhs, rhs, "__eq__")
        if staged_struct is not None:
            _, field_pairs = staged_struct
            return not_(all_(equal(lv, rv) for lv, rv in field_pairs))

    if not is_dynamic_expression(lhs) and not is_dynamic_expression(rhs):
        return lhs != rhs

    # Both sequence
    if isinstance(lhs, Sequence) and isinstance(rhs, Sequence):
        # Short-circuit for unequal length
        if len(lhs) != len(rhs):
            return True
        return any_(not_equal(l, r) for l, r in zip(lhs, rhs))

    if hasattr(lhs, "__ne__"):
        return lhs != rhs
    elif hasattr(rhs, "__ne__"):
        return rhs != lhs
    else:
        return not_(equal(lhs, rhs))


def _set_member_order_key(member: Any) -> tuple[int, Any]:
    """Deterministic order for the members of a set operand of ``in``: a set
    iterates in hash order and a Staged ``Numeric`` hashes by IR-handle
    identity, so the compares of a staged membership chain would otherwise be
    emitted in a different order on every run (a different module, hence a
    compile-cache miss).  A tuple or frozenset sorts by its members' keys (two
    tuples of different Staged values share one ``repr``); a Meta ``Numeric``
    is recognised by its payload so that the ordering never calls
    ``ir_value()`` and bakes a constant."""
    if isinstance(member, tuple):
        return (2, tuple(_set_member_order_key(m) for m in member))
    if isinstance(member, frozenset):
        return (3, tuple(sorted(_set_member_order_key(m) for m in member)))
    payload = member.__dict__.get("value") if isinstance(member, Numeric) else member
    if isinstance(payload, ir.Value):
        return (1, payload.get_name())
    return (0, repr(member))


def in_(lhs: object, rhs: Any) -> Union[bool, Boolean]:
    # ``is_dynamic_expression`` does not look inside a set: a set holding Staged
    # values must not fall to CPython's identity-keyed lookup.
    rhs_is_set = isinstance(rhs, (set, frozenset))
    if rhs_is_set or isinstance(rhs, (tuple, list)):
        rhs_dyn = any(_is_staged_membership_operand(r) for r in rhs)
    else:
        rhs_dyn = is_dynamic_expression(rhs)
    if not _is_staged_membership_operand(lhs) and not rhs_dyn:
        return lhs in rhs

    if rhs_is_set:
        rhs = sorted(rhs, key=_set_member_order_key)
    elif not isinstance(rhs, Sequence):
        raise DSLUserCodeError(DiagId.UNSUP_IN_OPERATOR)

    # Membership is an OR of ``==`` over the members (order-insensitive), the
    # zero-cost Python-parity lowering for a tuple, list, set or frozenset.
    return any_(equal(lhs, r) for r in rhs)


def _lte_gte(
    lhs: Union[Numeric, ir.Value, int, float, bool],
    rhs: Union[Numeric, ir.Value, int, float, bool],
    op: str,
) -> Union[Boolean, bool]:
    def native_lte_gte(
        lhs: Union[Numeric, ir.Value, int, float, bool],
        rhs: Union[Numeric, ir.Value, int, float, bool],
        op: str,
    ) -> Union[Boolean, bool]:
        if op == "<":
            return lhs < rhs
        elif op == "<=":
            if hasattr(lhs, "__le__"):
                return lhs <= rhs
            else:
                return not_(lhs > rhs)
        elif op == ">":
            return lhs > rhs
        elif op == ">=":
            if hasattr(lhs, "__ge__"):
                return lhs >= rhs
            else:
                return not_(lhs < rhs)
        else:
            raise DSLUserCodeError(DiagId.UNSUP_COMPARISON_OPERATOR, op=op)

    # The dataclass-generated ordering is lexicographic over the fields and
    # truth-tests each staged field compare; it is not staged field-wise.
    staged_struct = _struct_staged_compare_fields(lhs, rhs, _STRUCT_ORDER_METHODS[op])
    if staged_struct is not None:
        staged_field, _ = staged_struct
        raise DSLUserCodeError(
            DiagId.TYPE_STRUCT_ORDER_STAGED,
            op=op,
            cls=type(lhs).__name__,
            field=staged_field,
        )

    if not is_dynamic_expression(lhs) and not is_dynamic_expression(rhs):
        return native_lte_gte(lhs, rhs, op)

    # Both sequence, comparisons other than == and != do not allow mixing different types of sequences
    if (
        isinstance(lhs, Sequence)
        and isinstance(rhs, Sequence)
        and type(lhs) == type(rhs)
    ):
        unequal_found: Union[Numeric, bool] = False
        comp_results = []
        mask = []
        for l, r in zip(lhs, rhs):
            is_equal = equal(l, r)
            mask.append(not_(or_(is_equal, unequal_found)))
            unequal_found = typing_cast(
                Union[Numeric, bool], or_(unequal_found, not_(is_equal))
            )
            comp_results.append(_lte_gte(l, r, op))

        result = any_(and_(r, m) for r, m in zip(comp_results, mask))

        if len(lhs) != len(rhs):
            # Ref https://docs.python.org/3/tutorial/datastructures.html#comparing-sequences-and-other-types
            # If one sequence is an initial sub-sequence of the other, the shorter sequence is the smaller (lesser) one
            has_valid_mask = any_(mask)
            if op == "<":
                length_result = len(lhs) < len(rhs)
            elif op == ">":
                length_result = len(lhs) > len(rhs)
            elif op == "<=":
                length_result = len(lhs) <= len(rhs)
            elif op == ">=":
                length_result = len(lhs) >= len(rhs)
            if type(has_valid_mask) == bool:
                return result if has_valid_mask else length_result
            else:
                return typing_cast(
                    Boolean, select_(has_valid_mask, result, length_result)
                )
        else:
            if op in {"<=", ">="}:
                # If no unequal, return True
                return typing_cast(Boolean, select_(unequal_found, result, True))
            else:
                return result
    else:
        return native_lte_gte(lhs, rhs, op)


def greater_than(
    lhs: Union[Numeric, ir.Value, int, float, bool],
    rhs: Union[Numeric, ir.Value, int, float, bool],
) -> Union[Boolean, bool]:
    return _lte_gte(lhs, rhs, ">")


def greater_equal(
    lhs: Union[Numeric, ir.Value, int, float, bool],
    rhs: Union[Numeric, ir.Value, int, float, bool],
) -> Union[Boolean, bool]:
    return _lte_gte(lhs, rhs, ">=")


def less_than(
    lhs: Union[Numeric, ir.Value, int, float, bool],
    rhs: Union[Numeric, ir.Value, int, float, bool],
) -> Union[Boolean, bool]:
    return _lte_gte(lhs, rhs, "<")


def less_equal(
    lhs: Union[Numeric, ir.Value, int, float, bool],
    rhs: Union[Numeric, ir.Value, int, float, bool],
) -> Union[Boolean, bool]:
    return _lte_gte(lhs, rhs, "<=")


def _compare_dispatch(
    lhs: Union[Numeric, ir.Value, int, float, bool],
    rhs: Union[Numeric, ir.Value, int, float, bool],
    op: str,
) -> Union[Boolean, bool]:
    """
    Dispatches the comparison operation between lhs and rhs based on the given operator.

    :param lhs: The left-hand side operand for the comparison.
    :param rhs: The right-hand side operand for the comparison.
    :param op: The comparison operator as a string. Supported operators are:
        - "is", "is not": Python identity comparisons.
        - "in", "not in": Membership tests.
        - "==", "!=": Equality and inequality.
        - "<", ">", "<=", ">=": Relational comparisons.
    :return: The result of the comparison, which may be a boolean or a DSL-specific type.
    :raises DSLRuntimeError: If the operator is not supported.
    """
    # 'is' and 'is not' are pure python operators
    if op == "is":
        return lhs is rhs
    elif op == "is not":
        return lhs is not rhs
    elif op == "in":
        return in_(lhs, rhs)
    elif op == "not in":
        return not_(in_(lhs, rhs))
    elif op == "==":
        return equal(lhs, rhs)
    elif op == "!=":
        return not_equal(lhs, rhs)
    elif op == "<":
        return less_than(lhs, rhs)
    elif op == ">":
        return greater_than(lhs, rhs)
    elif op == ">=":
        return greater_equal(lhs, rhs)
    elif op == "<=":
        return less_equal(lhs, rhs)
    else:
        raise DSLUserCodeError(DiagId.UNSUP_COMPARISON_OPERATOR, op=op)


def _compare_executor(
    left: Union[Numeric, ir.Value, int, float, bool],
    comparators: List[Union[Numeric, ir.Value, int, float, bool]],
    ops: List[str],
) -> Union[Numeric, int, float, bool]:
    # Fast path for single comparison
    if len(comparators) == 1:
        return _compare_dispatch(left, comparators[0], ops[0])

    # Chain comparison, dispatch in a loop
    result: Union[Numeric, int, float, bool] = True
    current = left
    for comparator, op in zip(comparators, ops):
        cmp_result = _compare_dispatch(current, comparator, op)
        result = and_(result, cmp_result)
        current = comparator

    return result


def _builtin_redirector(fcn: Callable[..., object]) -> Callable[..., object]:
    def builtin_wrapper(fcn: Any, *args: Any, **kwargs: Any) -> Any:
        if is_dynamic_expression(args):
            if kwargs:
                # Redirected built-ins do not support keyword arguments
                raise DSLUserCodeError(
                    DiagId.CALL_BUILTIN_KWARGS_UNSUPPORTED,
                    fcn=fcn,
                )
            if fcn is builtins.max:
                return max(*args)
            elif fcn is builtins.min:
                return min(*args)
            elif fcn is builtins.any:
                return any_(*args)
            elif fcn is builtins.all:
                return all_(*args)
            else:
                raise DSLUserCodeError(DiagId.UNSUP_BUILTIN_FUNCTION, fcn=fcn)
        else:
            return fcn(*args, **kwargs)

    return functools.partial(builtin_wrapper, fcn)


# =============================================================================
# Set the AST decorator
# =============================================================================

# Set the DSL specific functions
executor.set_functions(
    is_dynamic_expression=is_dynamic_expression,
    loop_execute_range_dynamic=_loop_execute_range_dynamic,
    if_dynamic=_if_execute_dynamic,
    while_dynamic=_while_execute_dynamic,
    compare_executor=_compare_executor,
    builtin_redirector=_builtin_redirector,
    ifexp_dynamic=_ifexp_execute_dynamic,
    and_=and_,
    or_=or_,
    not_=not_,
)


class DSLCudaVerNotImplemented(DSLNotImplemented):
    """
    Exception raised when a feature is not supported for DSL with CUDA version less than the required version.
    """

    def __init__(self, feature: str, required_version: str):
        super().__init__(
            message=f"{feature} is not supported for DSL with CUDA version less than {required_version}",
            suggestion=f"Consider upgrading to CUDA version {required_version}+ based DSL",
        )
