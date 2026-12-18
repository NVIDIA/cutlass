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

from typing import Optional, Type

from cutlass import base_dsl
from cutlass.base_dsl.common import DSLRuntimeError
from cutlass.cutlass_dsl import BaseDSL, dsl_user_op, target_version

from cutlass._mlir import ir
from cutlass._mlir.dialects import arith, vector
from cutlass._mlir_helpers.vector import Vector

from .nvvm_wrappers import (
    cvt_i8_bf16,
    cvt_i8x2_to_bf16x2,
    cvt_i8x4_to_bf16x4,
    cvt_f32x2_bf16x2,
    cvt_i8x4_to_f32x4,
    cvt_i8x2_to_f32x2,
    cvt_i4x8_to_bf16x8,
    cvt_i4x4_to_bf16x4,
    cvt_i4x2_to_bf16x2,
    cvt_i4_bf16,
    cvt_f32_bf16,
    cvt_i4x8_to_mxf8x8,
    sext_unpacked_i4x4_to_i8x4,
    nvvm,
)
from ..typing import (
    Int4,
    Int8,
    Float32,
    BFloat16,
    Int32,
    Float8E4M3FN,
    Float8E5M2,
    Numeric,
)


@dsl_user_op
def cvt_f32_to_fp8_intrinsic(
    src_f32: ir.Value,
    length: int,
    dst_type: Type[Numeric],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> ir.Value:
    """Convert f32 lanes with packed NVVM ops, padding an odd tail with zero."""
    assert dst_type in (Float8E4M3FN, Float8E5M2)

    vec_dst_type = ir.VectorType.get([length], dst_type.mlir_type, loc=loc)
    vec_dst_type_i8 = ir.VectorType.get([length], Int8.mlir_type, loc=loc)
    zero_attr = ir.IntegerAttr.get(Int8.mlir_type, 0)
    vec_dst = arith.ConstantOp(
        vec_dst_type_i8,
        ir.DenseElementsAttr.get_splat(vec_dst_type_i8, zero_attr),
        loc=loc,
        ip=ip,
    ).result

    vec_i8x2_type = ir.VectorType.get([2], Int8.mlir_type, loc=loc)
    for src_pos in range(0, length, 2):
        src_lo = vector.extract(src_f32, [], [src_pos], loc=loc, ip=ip)
        src_hi = (
            vector.extract(src_f32, [], [src_pos + 1], loc=loc, ip=ip)
            if src_pos + 1 < length
            else Float32(0).ir_value(loc=loc, ip=ip)
        )
        converted = nvvm.convert_f32x2_to_f8x2(
            vec_i8x2_type,
            src_hi,
            src_lo,
            ir.TypeAttr.get(dst_type.mlir_type),
            rnd=nvvm.FPRoundingMode.RN,
            sat=nvvm.SaturationMode.SATFINITE,
            loc=loc,
            ip=ip,
        )
        if src_pos + 1 < length:
            vec_dst = vector.insert_strided_slice(
                converted, vec_dst, [src_pos], [1], loc=loc, ip=ip
            )
        else:
            src_lo_i8 = vector.extract(converted, [], [0], loc=loc, ip=ip)
            vec_dst = vector.insert(
                src_lo_i8, vec_dst, [], [src_pos], loc=loc, ip=ip
            )

    return vector.bitcast(vec_dst_type, vec_dst, loc=loc, ip=ip)


@dsl_user_op
def cvt_i8_bf16_intrinsic(
    vec_i8: Vector,
    length: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    """
    Fast conversion from int8 to bfloat16. It converts a vector of int8 to a vector of bfloat16.

    :param vec_i8: The input vector of int8.
    :type vec_i8: 1D vector of int8
    :param length: The length of the input vector.
    :type length: int
    :return: The output 1D vector of bfloat16 with the same length as the input vector.
    :rtype: 1D vector of bfloat16
    """
    arch = BaseDSL._get_dsl().get_arch_enum()
    if arch not in cvt_i8_bf16_intrinsic.supported_archs:  # type: ignore[attr-defined]
        raise DSLRuntimeError(f"cvt_i8_bf16_intrinsic is not supported on {arch}")
    src_pos = 0
    vec_i8x4_type = ir.VectorType.get([4], Int8.mlir_type, loc=loc)
    vec_i8x2_type = ir.VectorType.get([2], Int8.mlir_type, loc=loc)
    vec_f32x2_type = ir.VectorType.get([2], Float32.mlir_type, loc=loc)
    vec_dst_type = ir.VectorType.get([length], BFloat16.mlir_type, loc=loc)
    zero_attr = ir.FloatAttr.get(BFloat16.mlir_type, 0.0)
    vec_dst = arith.ConstantOp(
        vec_dst_type,
        ir.DenseElementsAttr.get_splat(vec_dst_type, zero_attr),
        loc=loc,
        ip=ip,
    ).result
    arch = BaseDSL._get_dsl().get_arch_enum()
    is_ptx9_or_higher = target_version(min_version="13.1")
    # try to use vectorized version
    if length >= 4:
        num_vec4 = length // 4
        for _ in range(num_vec4):
            vec_i8x4 = vector.extract_strided_slice(
                vec_i8x4_type, vec_i8, [src_pos], [4], [1], loc=loc, ip=ip
            )
            if (
                is_ptx9_or_higher
                and arch in cvt_i8_bf16_intrinsic.s26_bf16_supported_archs  # type: ignore[attr-defined]
            ):
                vec_bf16x4 = cvt_i8x4_to_bf16x4(vec_i8x4, loc=loc, ip=ip)
                vec_dst = vector.insert_strided_slice(
                    vec_bf16x4, vec_dst, [src_pos], [1], loc=loc, ip=ip
                )
            else:
                vec_f32x4 = cvt_i8x4_to_f32x4(vec_i8x4, loc=loc, ip=ip)
                vec_f32x2_lo = vector.extract_strided_slice(
                    vec_f32x2_type, vec_f32x4, [0], [2], [1], loc=loc, ip=ip
                )
                vec_f32x2_hi = vector.extract_strided_slice(
                    vec_f32x2_type, vec_f32x4, [2], [2], [1], loc=loc, ip=ip
                )
                vec_bf16x2_lo = cvt_f32x2_bf16x2(vec_f32x2_lo, loc=loc, ip=ip)
                vec_bf16x2_hi = cvt_f32x2_bf16x2(vec_f32x2_hi, loc=loc, ip=ip)
                vec_dst = vector.insert_strided_slice(
                    vec_bf16x2_lo, vec_dst, [src_pos], [1], loc=loc, ip=ip
                )
                vec_dst = vector.insert_strided_slice(
                    vec_bf16x2_hi, vec_dst, [src_pos + 2], [1], loc=loc, ip=ip
                )

            src_pos += 4
            length -= 4
    if length >= 2:
        vec_i8x2 = vector.extract_strided_slice(
            vec_i8x2_type, vec_i8, [src_pos], [2], [1], loc=loc, ip=ip
        )
        if is_ptx9_or_higher and arch in cvt_i8_bf16_intrinsic.s26_bf16_supported_archs:  # type: ignore[attr-defined]
            vec_bf16x2 = cvt_i8x2_to_bf16x2(vec_i8x2, loc=loc, ip=ip)
        else:
            vec_f32x2 = cvt_i8x2_to_f32x2(vec_i8x2, loc=loc, ip=ip)
            vec_bf16x2 = cvt_f32x2_bf16x2(vec_f32x2, loc=loc, ip=ip)
        vec_dst = vector.insert_strided_slice(
            vec_bf16x2, vec_dst, [src_pos], [1], loc=loc, ip=ip
        )
        src_pos += 2
        length -= 2
    if length >= 1:
        if arch in cvt_i8_bf16_intrinsic.s26_bf16_supported_archs:  # type: ignore[attr-defined]
            val_bf16 = cvt_i8_bf16(
                vector.extract(
                    vec_i8,
                    [],
                    [src_pos],
                    loc=loc,
                    ip=ip,
                ),
                loc=loc,
                ip=ip,
            )
        else:
            src_i8 = vector.extract(
                vec_i8,
                [],
                [src_pos],
                loc=loc,
                ip=ip,
            )
            src_i32 = arith.ExtSIOp(Int32.mlir_type, src_i8, loc=loc, ip=ip)
            src_f32 = arith.SIToFPOp(Float32.mlir_type, src_i32, loc=loc, ip=ip)
            val_bf16 = cvt_f32_bf16(src_f32, loc=loc, ip=ip)
        vec_dst = vector.insert(
            val_bf16,
            vec_dst,
            [],
            [src_pos],
            loc=loc,
            ip=ip,
        )
    return vec_dst


@dsl_user_op
def cvt_i4_bf16_intrinsic(
    vec_i4: Vector,
    length: int,
    *,
    with_shuffle: bool = False,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    """
    Fast conversion from int4 to bfloat16. It converts a vector of int4 to a vector of bfloat16.

    :param vec_i4: The input vector of int4.
    :type vec_i4: 1D vector of int4
    :param length: The length of the input vector.
    :type length: int
    :param with_shuffle: Whether the input vec_i4 follows a specific shuffle pattern.
        If True, for consecutive 8 int4 values with indices of (0, 1, 2, 3, 4, 5, 6, 7),
        the input elements are shuffled to (0, 2, 1, 3, 4, 6, 5, 7). For tailing elements less than 8,
        the shuffle pattern is (0, 2, 1, 3) for 4 elements. No shuffle is needed for less than 4 elements.
        Shuffle could help to produce converted bf16 values in the natural order of (0, 1, 2 ,3 ,4 ,5 ,6 ,7)
        without extra prmt instructions and thus better performance.
    :type with_shuffle: bool
    :return: The output 1D vector of bfloat16 with the same length as the input vector.
    :rtype: 1D vector of bfloat16
    """
    arch = BaseDSL._get_dsl().get_arch_enum()
    if arch not in cvt_i4_bf16_intrinsic.supported_archs:  # type: ignore[attr-defined]
        raise DSLRuntimeError(f"cvt_i4_bf16_intrinsic is not supported on {arch}")
    src_pos = 0
    vec_i4x8_type = ir.VectorType.get([8], Int4.mlir_type, loc=loc)
    vec_i4x4_type = ir.VectorType.get([4], Int4.mlir_type, loc=loc)
    vec_i4x2_type = ir.VectorType.get([2], Int4.mlir_type, loc=loc)
    vec_dst_type = ir.VectorType.get([length], BFloat16.mlir_type, loc=loc)
    zero_attr = ir.FloatAttr.get(BFloat16.mlir_type, 0.0)
    vec_dst = arith.ConstantOp(
        vec_dst_type,
        ir.DenseElementsAttr.get_splat(vec_dst_type, zero_attr),
        loc=loc,
        ip=ip,
    ).result

    # try to use vectorized version
    if length >= 8:
        num_vec8 = length // 8
        for _ in range(num_vec8):
            vec_i4x8 = vector.extract_strided_slice(
                vec_i4x8_type, vec_i4, [src_pos], [8], [1], loc=loc, ip=ip
            )
            vec_bf16x8 = cvt_i4x8_to_bf16x8(
                vec_i4x8, with_shuffle=with_shuffle, loc=loc, ip=ip
            )
            vec_dst = vector.insert_strided_slice(
                vec_bf16x8, vec_dst, [src_pos], [1], loc=loc, ip=ip
            )
            src_pos += 8
            length -= 8
    if length >= 4:
        vec_i4x4 = vector.extract_strided_slice(
            vec_i4x4_type, vec_i4, [src_pos], [4], [1], loc=loc, ip=ip
        )
        vec_bf16x4 = cvt_i4x4_to_bf16x4(
            vec_i4x4, with_shuffle=with_shuffle, loc=loc, ip=ip
        )
        vec_dst = vector.insert_strided_slice(
            vec_bf16x4, vec_dst, [src_pos], [1], loc=loc, ip=ip
        )
        src_pos += 4
        length -= 4
    if length >= 2:
        vec_i4x2 = vector.extract_strided_slice(
            vec_i4x2_type, vec_i4, [src_pos], [2], [1], loc=loc, ip=ip
        )
        vec_bf16x2 = cvt_i4x2_to_bf16x2(
            vec_i4x2, with_shuffle=with_shuffle, loc=loc, ip=ip
        )
        vec_dst = vector.insert_strided_slice(
            vec_bf16x2, vec_dst, [src_pos], [1], loc=loc, ip=ip
        )
        src_pos += 2
        length -= 2
    if length >= 1:
        val_bf16 = cvt_i4_bf16(
            vector.extract(
                vec_i4,
                [],
                [src_pos],
                loc=loc,
                ip=ip,
            ),
            loc=loc,
            ip=ip,
        )
        vec_dst = vector.insert(
            val_bf16,
            vec_dst,
            [],
            [src_pos],
            loc=loc,
            ip=ip,
        )
    return vec_dst


@dsl_user_op
def cvt_i4_mxf8_intrinsic(
    vec_i4: Vector,
    length: int,
    dst_type: Type[Numeric],
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    """Convert an int4 vector to FP8 operand bytes for MXF8 MMA.

    This helper is used by mixed-input kernels that stage int4 weights as FP8
    values before issuing ``tcgen05.mma``. It processes the input in 8-element
    chunks via :func:`cvt_i4x8_to_mxf8x8` and returns a vector with the same
    logical length as ``vec_i4``.

    :param vec_i4: Input 1D vector of int4 values.
    :type vec_i4: vector of int4
    :param length: Number of int4 elements in ``vec_i4``. Must be a multiple of 8.
    :type length: int
    :param dst_type: FP8 destination numeric type, typically ``cutlass.Float8E4M3FN``.
    :type dst_type: type
    :return: Output 1D vector with ``length`` FP8 elements.
    :rtype: vector
    """
    # n.b. Build the intermediate vector as int8 bytes because LLVM conversion
    # can fail when materializing MXFP8 vector constants directly.
    assert length % 8 == 0, f"Invalid {length=}"
    dst_mlir_type = dst_type.mlir_type
    src_pos = 0
    vec_i4x8_type = ir.VectorType.get([8], Int4.mlir_type, loc=loc)
    vec_dst_type = ir.VectorType.get([length], dst_mlir_type, loc=loc)
    vec_dst_type_i8 = ir.VectorType.get([length], Int8.mlir_type, loc=loc)
    zero_attr = ir.IntegerAttr.get(Int8.mlir_type, 0)

    vec_dst = arith.ConstantOp(
        vec_dst_type_i8,
        ir.DenseElementsAttr.get_splat(vec_dst_type_i8, zero_attr),
        loc=loc,
        ip=ip,
    ).result

    # try to use vectorized version
    if length >= 8:
        num_vec8 = length // 8
        for _ in range(num_vec8):
            vec_i4x8 = vector.extract_strided_slice(
                vec_i4x8_type, vec_i4, [src_pos], [8], [1], loc=loc, ip=ip
            )
            vec_mxf8x8 = cvt_i4x8_to_mxf8x8(
                vec_i4x8, dst_type=Int8.mlir_type, loc=loc, ip=ip
            )
            vec_dst = vector.insert_strided_slice(
                vec_mxf8x8, vec_dst, [src_pos], [1], loc=loc, ip=ip
            )
            src_pos += 8
            length -= 8

    if dst_mlir_type != Int8.mlir_type:
        vec_dst = vector.bitcast(vec_dst_type, vec_dst, loc=loc, ip=ip)
    return vec_dst


@dsl_user_op
def sext_unpacked_i4_i8_intrinsic(
    vec_unpacked_i4: Vector,
    length: int,
    *,
    loc: Optional[ir.Location] = None,
    ip: Optional[ir.InsertionPoint] = None,
) -> Vector:
    """
    Sign extend vector of int4 unpacked in 8b containers to packed int8

    :param vec_unpacked_i4: The input vector of unpacked int4.
    :type vec_unpacked_i4: 1D vector of unpacked int4
    :param length: The length of the input vector.
    :type length: int
    :return: The output 1D vector of int8 with the same length as the input vector.
    :rtype: 1D vector of int8
    """
    assert length % 4 == 0, "unsupported length"

    vec_i8x4_type = ir.VectorType.get([4], Int8.mlir_type, loc=loc)
    vec_i8_type = ir.VectorType.get([length], Int8.mlir_type, loc=loc)
    zero_attr = ir.IntegerAttr.get(Int8.mlir_type, 0)
    vec_i8 = arith.ConstantOp(
        vec_i8_type,
        ir.DenseElementsAttr.get_splat(vec_i8_type, zero_attr),
        loc=loc,
        ip=ip,
    ).result

    for pos in range(0, length, 4):
        vec_unpacked_i4x4 = vector.extract_strided_slice(
            vec_i8x4_type, vec_unpacked_i4, [pos], [4], [1], loc=loc, ip=ip
        )
        vec_i8x4 = sext_unpacked_i4x4_to_i8x4(vec_unpacked_i4x4, loc=loc, ip=ip)
        vec_i8 = vector.insert_strided_slice(
            vec_i8x4, vec_i8, [pos], [1], loc=loc, ip=ip
        )

    return vec_i8


# Expose supported architectures via the intrinsic symbol
cvt_i8_bf16_intrinsic.supported_archs = (  # type: ignore[attr-defined]
    *base_dsl.Arch.AmpereArchs(),
    *base_dsl.Arch.AdaArchs(),
    *base_dsl.Arch.HopperArchs(),
    *base_dsl.Arch.BlackwellArchs(),
)
cvt_i8_bf16_intrinsic.s26_bf16_supported_archs = (  # type: ignore[attr-defined]
    base_dsl.Arch.sm_100a,
    base_dsl.Arch.sm_103a,
    base_dsl.Arch.sm_107a,
    base_dsl.Arch.sm_110a,
    base_dsl.Arch.sm_120a,
    base_dsl.Arch.sm_121a,
)
cvt_i4_bf16_intrinsic.supported_archs = (  # type: ignore[attr-defined]
    base_dsl.Arch.sm_100a,
    base_dsl.Arch.sm_103a,
    base_dsl.Arch.sm_107a,
    base_dsl.Arch.sm_110a,
    base_dsl.Arch.sm_120a,
    base_dsl.Arch.sm_121a,
)
