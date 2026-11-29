# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: LicenseRef-NvidiaProprietary
#
# Use of this software is governed by the terms and conditions of the
# NVIDIA End User License Agreement (EULA), available at:
# https://docs.nvidia.com/cutlass/latest/media/docs/pythonDSL/license.html
#
# Any use, reproduction, disclosure, or distribution of this software
# and related documentation outside the scope permitted by the EULA
# is strictly prohibited.

"""Boolean conversion regressions using MLIR only; no GPU is required."""

import math

import pytest

import cutlass
from cutlass._mlir import ir, passmanager
from cutlass._mlir.dialects import arith, func
from cutlass._mlir_helpers.vector import Vector
from cutlass.cute.tensor import TensorSSA

INTEGER_TYPES = [
    cutlass.Int8,
    cutlass.Int16,
    cutlass.Int32,
    cutlass.Int64,
    cutlass.Uint8,
    cutlass.Uint16,
    cutlass.Uint32,
    cutlass.Uint64,
]
FLOAT_TYPES = [
    cutlass.Float64,
    cutlass.Float32,
    cutlass.TFloat32,
    cutlass.Float16,
    cutlass.BFloat16,
    cutlass.Float8E5M2,
    cutlass.Float8E4M3FN,
    cutlass.Float8E4M3B11FNUZ,
    cutlass.Float6E3M2FN,
    cutlass.Float6E2M3FN,
    cutlass.Float4E2M1FN,
]
FORMS = ["scalar", "vector", "tensor"]


def _conversion(dtype, form, values=None):
    """Build a returning function so canonicalization keeps the conversion."""
    scalar = form == "scalar"
    shape = (2, 2) if form == "vector" else (4,)
    src_type = dtype.mlir_type
    dst_type = cutlass.Boolean.mlir_type
    if not scalar:
        src_type = ir.VectorType.get(shape, src_type)
        dst_type = ir.VectorType.get(shape, dst_type)

    module = ir.Module.create()
    with ir.InsertionPoint(module.body):
        fn = func.FuncOp(
            "test",
            ir.FunctionType.get([src_type] if values is None else [], [dst_type]),
        )
        with ir.InsertionPoint(fn.add_entry_block()):
            if values is None:
                value = fn.arguments[0]
            else:
                attr_type = ir.FloatAttr if dtype.is_float else ir.IntegerAttr
                attrs = [attr_type.get(dtype.mlir_type, v) for v in values]
                attr = (
                    attrs[0]
                    if scalar
                    else ir.DenseElementsAttr.get(attrs, type=src_type)
                )
                value = arith.ConstantOp(src_type, attr).result

            if scalar:
                source = dtype(value)
            elif form == "vector":
                source = Vector(value, dtype=dtype)
            else:
                source = TensorSSA(value, ((2, 2),), dtype)
            result = source.to(cutlass.Boolean)
            func.ReturnOp([result.ir_value()])
    module.operation.verify()
    return module, fn, source, result


def _canonicalize(module, fn):
    passmanager.PassManager.parse("builtin.module(canonicalize)").run(module.operation)
    module.operation.verify()
    return fn.body.blocks[0].operations[-1].operands[0]


@pytest.mark.parametrize("dtype", INTEGER_TYPES + FLOAT_TYPES, ids=lambda t: t.__name__)
@pytest.mark.parametrize("form", FORMS)
def test_dynamic_boolean_conversion(dtype, form):
    with ir.Context(), ir.Location.unknown():
        module, fn, source, result = _conversion(dtype, form)
        if form == "scalar":
            assert isinstance(result, cutlass.Boolean)
        else:
            assert isinstance(result, type(source))
            assert result.dtype is cutlass.Boolean
            assert result.shape == source.shape
        comparison = _canonicalize(module, fn).owner
        assert comparison.name == ("arith.cmpf" if dtype.is_float else "arith.cmpi")
        predicate = (
            arith.CmpFPredicate.UNE if dtype.is_float else arith.CmpIPredicate.ne
        )
        assert comparison.attributes["predicate"].value == int(predicate)
        zero = comparison.operands[1]
        element_type = zero.type if form == "scalar" else zero.type.element_type
        attr_type = ir.FloatAttr if dtype.is_float else ir.IntegerAttr
        expected = attr_type.get(element_type, 0)
        if form != "scalar":
            expected = ir.DenseElementsAttr.get_splat(zero.type, expected)
        assert zero.owner.attributes["value"] == expected


@pytest.mark.parametrize("dtype", INTEGER_TYPES, ids=lambda t: t.__name__)
@pytest.mark.parametrize("form", FORMS)
def test_integer_boolean_values(dtype, form):
    values = [0, 1, 2, -2 if dtype.signed else 4]
    with ir.Context(), ir.Location.unknown():
        for value in values if form == "scalar" else [None]:
            inputs = [value] if form == "scalar" else values
            module, fn, _, _ = _conversion(dtype, form, inputs)
            result = _canonicalize(module, fn)
            assert result.owner.name == "arith.constant"
            attrs = [
                ir.IntegerAttr.get(cutlass.Boolean.mlir_type, bool(v)) for v in inputs
            ]
            expected = (
                attrs[0]
                if form == "scalar"
                else ir.DenseElementsAttr.get(attrs, type=result.type)
            )
            assert result.owner.attributes["value"] == expected


@pytest.mark.parametrize("dtype", FLOAT_TYPES, ids=lambda t: t.__name__)
@pytest.mark.parametrize("value", [0.0, -0.0, 0.5, -0.5, 1.0, -1.0, 2.0, -2.0])
def test_scalar_float_boolean_values(dtype, value):
    with ir.Context(), ir.Location.unknown():
        module, fn, _, _ = _conversion(dtype, "scalar", [value])
        result = _canonicalize(module, fn)
        assert result.owner.name == "arith.constant"
        assert result.owner.attributes["value"].value == bool(value)


@pytest.mark.parametrize("dtype", FLOAT_TYPES, ids=lambda t: t.__name__)
@pytest.mark.parametrize("form", ["vector", "tensor"])
def test_float_boolean_comparison(dtype, form):
    # Vector cmpf is not constant-folded by all supported MLIR versions.
    # Check UNE against zero explicitly, including fractional and signed-zero lanes.
    with ir.Context(), ir.Location.unknown():
        module, fn, _, _ = _conversion(dtype, form, [0.0, -0.0, 0.5, -0.5])
        comparison = _canonicalize(module, fn).owner
        assert comparison.name == "arith.cmpf"
        assert comparison.attributes["predicate"].value == int(arith.CmpFPredicate.UNE)
        zero = comparison.operands[1]
        assert zero.owner.attributes["value"] == ir.DenseElementsAttr.get_splat(
            zero.type, ir.FloatAttr.get(zero.type.element_type, 0.0)
        )


@pytest.mark.parametrize(
    "dtype",
    [
        cutlass.Float64,
        cutlass.Float32,
        cutlass.TFloat32,
        cutlass.Float16,
        cutlass.BFloat16,
        cutlass.Float8E5M2,
    ],
    ids=lambda t: t.__name__,
)
@pytest.mark.parametrize("form", FORMS)
def test_nonfinite_boolean_values(dtype, form):
    # These formats represent both NaN and infinity; finite-only FP4/FP6 do not.
    values = [math.nan, math.inf, -math.inf, 0.0]
    with ir.Context(), ir.Location.unknown():
        for value in values if form == "scalar" else [None]:
            inputs = [value] if form == "scalar" else values
            module, fn, _, _ = _conversion(dtype, form, inputs)
            result = _canonicalize(module, fn)
            if form == "scalar":
                assert result.owner.name == "arith.constant"
                assert result.owner.attributes["value"].value == bool(value)
            else:
                assert result.owner.name == "arith.cmpf"
                assert result.owner.attributes["predicate"].value == int(
                    arith.CmpFPredicate.UNE
                )


@pytest.mark.parametrize("form", FORMS)
def test_boolean_conversion_identity(form):
    with ir.Context(), ir.Location.unknown():
        _, _, source, result = _conversion(cutlass.Boolean, form)
        assert result is source
