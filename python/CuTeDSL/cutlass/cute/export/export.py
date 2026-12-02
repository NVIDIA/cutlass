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

import inspect
import io
import pickle
from typing import Any, Optional, Tuple, Union

import cuda.bindings.driver as cuda

from .. import typing as cute_typing
from ..typing import IntTuple, Shape, Stride, Coord, Tile
from ...base_dsl import typing as base_typing
from inspect import Signature

from cutlass.base_dsl.export import (
    SignatureProcessor,
)

cute_algebra_types_dump = {
    IntTuple: "IntTuple",
    Shape: "Shape",
    Stride: "Stride",
    Coord: "Coord",
    Tile: "Tile",
}
cute_algebra_types_load = {
    "IntTuple": IntTuple,
    "Shape": Shape,
    "Stride": Stride,
    "Coord": Coord,
    "Tile": Tile,
}


def _restore_none_type(*arguments: object) -> type:
    if len(arguments) != 1 or arguments[0] is not None:
        raise pickle.UnpicklingError("AOT signature only supports type(None)")
    return type(None)


_SUPPORTED_ELEMENTS = (
    bool,
    float,
    int,
    list,
    str,
    tuple,
    cute_typing.Pointer,
    cute_typing.Tensor,
    cute_typing.SymBool,
    cute_typing.SymInt,
    cuda.CUstream,
)


def _check_element(annotation: object, kind: str) -> object:
    if not any(annotation is item for item in _SUPPORTED_ELEMENTS) and not isinstance(
        annotation, base_typing.NumericMeta
    ):
        raise pickle.UnpicklingError(f"AOT signature has unsupported {kind} type")
    return annotation


def _restore_subscript(container: object, arguments: object) -> Any:
    # Legacy pickle encodes Optional[T] as getitem(Union, (T, type(None))) and
    # Tuple[...] as getitem(Tuple, (...)). Never invoke an arbitrary object's
    # __getitem__.
    if container is Union:
        if type(arguments) is not tuple or len(arguments) != 2:
            raise pickle.UnpicklingError("AOT signature only supports Optional[T]")
        first, second = arguments
        if first is type(None):
            annotation = second
        elif second is type(None):
            annotation = first
        else:
            raise pickle.UnpicklingError("AOT signature only supports Optional[T]")
        return Optional[_check_element(annotation, "Optional")]
    if container is Tuple:
        elements = arguments if type(arguments) is tuple else (arguments,)
        for element in elements:
            _check_element(element, "Tuple")
        return Tuple[elements]
    raise pickle.UnpicklingError(
        "AOT signature only supports Optional[T] and Tuple[...]"
    )


class _RestrictedSignatureUnpickler(pickle.Unpickler):
    """Unpickle AOT signatures without importing attacker-selected globals."""

    _inspect_globals = {
        name: getattr(inspect, name)
        for name in ("Signature", "Parameter", "_ParameterKind", "_empty")
    }
    _builtin_globals = {
        "bool": bool,
        "float": float,
        "int": int,
        "list": list,
        "str": str,
        "tuple": tuple,
    }

    def find_class(self, module: str, name: str) -> Any:
        if module == "inspect" and name in self._inspect_globals:
            return self._inspect_globals[name]
        if module == "builtins" and name in self._builtin_globals:
            return self._builtin_globals[name]
        if module in {"builtins", "__builtin__"} and name == "type":
            return _restore_none_type
        if module == "typing" and name == "Union":
            return Union
        if module == "typing" and name == "Tuple":
            return Tuple
        if module == "_operator" and name == "getitem":
            return _restore_subscript
        if module == base_typing.__name__:
            annotation = getattr(base_typing, name, None)
            if isinstance(annotation, base_typing.NumericMeta):
                return annotation
        if module == cute_typing.__name__ and name in {
            "Pointer",
            "Tensor",
            "SymBool",
            "SymInt",
        }:
            return getattr(cute_typing, name)
        if module == cuda.__name__ and name == "CUstream":
            return cuda.CUstream
        raise pickle.UnpicklingError(
            f"AOT signature references unsupported global {module}.{name}"
        )


class CuteSignatureProcessor(SignatureProcessor):
    def dumps(self, signature: Signature) -> bytes:
        params = []
        for param in signature.parameters.values():
            arg_type = param.annotation
            if arg_type in cute_algebra_types_dump.keys():
                params.append(
                    param.replace(annotation=cute_algebra_types_dump[arg_type])
                )
            else:
                params.append(param)
        return pickle.dumps(signature.replace(parameters=params))

    def loads(self, signature_bytes: bytes) -> Signature:
        signature = _RestrictedSignatureUnpickler(io.BytesIO(signature_bytes)).load()
        if not isinstance(signature, Signature):
            raise pickle.UnpicklingError("AOT args_spec is not an inspect.Signature")
        params = []
        for param in signature.parameters.values():
            arg_type = param.annotation
            if arg_type in cute_algebra_types_load.keys():
                params.append(
                    param.replace(annotation=cute_algebra_types_load[arg_type])
                )
            else:
                params.append(param)
        return signature.replace(parameters=params)


# This is the version of the object file. It is used to check the version of the object file is compatible with the current dsl version or not.
object_file_version = "1.1"
