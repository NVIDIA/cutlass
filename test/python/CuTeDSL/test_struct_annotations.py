# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

"""Tests for PEP 563 (``from __future__ import annotations``) and local-scope
type annotation resolution in ``@cute.struct``, ``@cute.union``,
``@native_struct``, and ``B32PayloadCodec.from_struct``.
"""

import json
import os
import subprocess
import sys
from typing import Annotated, Optional

import pytest
import torch

import cutlass
import cutlass.cute as cute
from cutlass.base_dsl.native_struct import make_native_struct, native_struct
from cutlass.cute.dsmem import B32PayloadCodec as DsmemCodec
from cutlass.cute.experimental.cluster_mailbox import (
    B32PayloadCodec as MailboxCodec,
)
from cutlass.cute.runtime import from_dlpack


PEP563_GPU_SCRIPT = """
from __future__ import annotations

import json
import sys
from typing import Annotated, Optional

import torch
import cutlass
import cutlass.cute as cute
from cutlass.base_dsl.native_struct import make_native_struct, native_struct
from cutlass.cute.dsmem import B32PayloadCodec as DsmemCodec
from cutlass.cute.experimental.cluster_mailbox import (
    B32PayloadCodec as MailboxCodec,
)
from cutlass.cute.runtime import from_dlpack


@cute.struct
class ModInnerStruct:
    a: cutlass.Int32
    b: cutlass.Float32


@cute.struct
class ModOuterStruct:
    inner: ModInnerStruct
    buf: cute.struct.MemRange[cutlass.Float32, 4]
    aligned: cute.struct.Align[cutlass.Int32, 16]


@cute.union
class ModUnion:
    i: cutlass.Int32
    f: cutlass.Float32
    inner: ModInnerStruct


@native_struct(packed=True)
class ModNativePair:
    x: cutlass.Int32
    y: cutlass.Float32
    tag: cutlass.Constexpr[int] = 7


@native_struct
class ModNativeNested:
    p: ModNativePair
    z: cutlass.Int32
    ann: Annotated[cutlass.Float32, "meta"]


class ModPlainPayload:
    flag: cutlass.Int32
    value: cutlass.Float32


def define_local_structs_and_run_gpu():
    @cute.struct
    class LocalInner:
        a: cutlass.Int32
        b: cutlass.Float32

    @cute.struct
    class LocalOuter:
        inner: LocalInner
        buf: cute.struct.MemRange[cutlass.Float32, 4]
        aligned: cute.struct.Align[cutlass.Int32, 16]

    @cute.union
    class LocalUnion:
        i: cutlass.Int32
        f: cutlass.Float32

    @native_struct(packed=True)
    class LocalNativeInner:
        x: cutlass.Int32
        y: cutlass.Float32

    @native_struct
    class LocalNativeOuter:
        inner: LocalNativeInner
        z: cutlass.Int32
        tag: cutlass.Constexpr[int] = 3

    @cute.kernel
    def struct_kernel(out: cute.Tensor):
        tid, _, _ = cute.arch.thread_idx()
        if tid == 0:
            smem = cutlass.memory.SmemAllocator()
            s = smem.allocate(LocalOuter)
            s.inner.a = cutlass.Int32(42)
            s.inner.b = cutlass.Float32(3.5)
            s.aligned = cutlass.Int32(99)
            for i in cutlass.range_constexpr(4):
                s.buf[i] = cutlass.Float32(i + 1)
            u = smem.allocate(LocalUnion)
            u.f = cutlass.Float32(7.25)

            ns = LocalNativeOuter(
                inner=LocalNativeInner(
                    x=cutlass.Int32(11), y=cutlass.Float32(2.5)
                ),
                z=cutlass.Int32(17),
            )
            out[0] = cutlass.Float32(s.inner.a.ptr.load())
            out[1] = s.inner.b.ptr.load()
            out[2] = cutlass.Float32(s.aligned.ptr.load())
            out[3] = s.buf[0] + s.buf[1] + s.buf[2] + s.buf[3]
            out[4] = u.f.ptr.load()
            out[5] = cutlass.Float32(ns.inner.x) + ns.inner.y + cutlass.Float32(ns.z)

    @cute.jit
    def launch_struct_kernel(out: cute.Tensor):
        struct_kernel(out).launch(grid=[1, 1, 1], block=[32, 1, 1])

    out_t = torch.zeros(6, device="cuda", dtype=torch.float32)
    compiled = cute.compile(launch_struct_kernel, from_dlpack(out_t))
    compiled(out_t)
    torch.cuda.synchronize()
    return out_t.cpu().tolist(), LocalOuter.__sizeof__(), LocalUnion.__sizeof__()


def main():
    gpu_vals, local_outer_sz, local_union_sz = define_local_structs_and_run_gpu()

    @native_struct
    class LocalNativeOnly:
        a: cutlass.Int32
        b: cutlass.Float32

    dsmem_plain = DsmemCodec.from_struct(ModPlainPayload)
    dsmem_struct = DsmemCodec.from_struct(ModInnerStruct)
    mailbox_plain = MailboxCodec.from_struct(ModPlainPayload)
    mailbox_struct = MailboxCodec.from_struct(ModInnerStruct)

    # Verify invalid member in @cute.union raises TypeError (not AttributeError).
    union_invalid_is_type_error = False
    try:
        @cute.union
        class BadUnion:
            x: int
    except TypeError:
        union_invalid_is_type_error = True

    # Verify undefined name in string annotation raises NameError.
    undef_raises_name_error = False
    try:
        @cute.struct
        class BadUndefStruct:
            x: DefinitelyUndefinedTypeName
    except NameError:
        undef_raises_name_error = True

    out = {
        "gpu_vals": gpu_vals,
        "mod_outer_size": ModOuterStruct.__sizeof__(),
        "mod_outer_align": ModOuterStruct.__alignof__(),
        "mod_union_size": ModUnion.__sizeof__(),
        "local_outer_size": local_outer_sz,
        "local_union_size": local_union_sz,
        "mod_native_annotations_resolved": all(
            not isinstance(v, str) for v in ModNativeNested.__annotations__.values()
        ),
        "local_native_annotations_resolved": all(
            not isinstance(v, str) for v in LocalNativeOnly.__annotations__.values()
        ),
        "dsmem_plain_fields": dsmem_plain.field_names,
        "dsmem_struct_fields": dsmem_struct.field_names,
        "mailbox_plain_fields": mailbox_plain.field_names,
        "mailbox_struct_fields": mailbox_struct.field_names,
        "union_invalid_is_type_error": union_invalid_is_type_error,
        "undef_raises_name_error": undef_raises_name_error,
    }
    print(json.dumps(out))


if __name__ == "__main__":
    main()
"""


def test_pep563_struct_union_native_struct_and_codecs_on_gpu(tmp_path):
    script_path = tmp_path / "pep563_worker.py"
    script_path.write_text(PEP563_GPU_SCRIPT, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(script_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    lines = [line for line in proc.stdout.strip().splitlines() if line.strip()]
    data = json.loads(lines[-1])

    expected_vals = [42.0, 3.5, 99.0, 10.0, 7.25, 30.5]
    assert data["gpu_vals"] == pytest.approx(expected_vals)
    # ModOuterStruct and LocalOuter have identical layouts:
    # inner (8B, align 4), buf (16B, align 4), aligned (4B, align 16 -> offset 32, total align 16 -> 48B)
    assert data["mod_outer_size"] == 48
    assert data["mod_outer_align"] == 16
    assert data["mod_union_size"] == 8
    assert data["local_outer_size"] == 48
    assert data["local_union_size"] == 4
    assert data["mod_native_annotations_resolved"] is True
    assert data["local_native_annotations_resolved"] is True
    assert data["dsmem_plain_fields"] == ["flag", "value"]
    assert data["dsmem_struct_fields"] == ["a", "b"]
    assert data["mailbox_plain_fields"] == ["flag", "value"]
    assert data["mailbox_struct_fields"] == ["a", "b"]
    assert data["union_invalid_is_type_error"] is True
    assert data["undef_raises_name_error"] is True


def test_local_scope_without_pep563_on_gpu():
    """Local-scope @cute.struct and @native_struct work even without PEP 563."""

    @native_struct
    class LocalNativeInner:
        x: cutlass.Int32
        y: cutlass.Float32

    @native_struct
    class LocalNativeOuter:
        inner: LocalNativeInner
        tag: cutlass.Constexpr[int] = 5

    @cute.struct
    class LocalCuteInner:
        a: cutlass.Int32
        b: cutlass.Float32

    @cute.struct
    class LocalCuteOuter:
        inner: LocalCuteInner
        arr: cute.struct.MemRange[cutlass.Int32, 2]

    @cute.kernel
    def k(out: cute.Tensor):
        tid, _, _ = cute.arch.thread_idx()
        if tid == 0:
            smem = cutlass.memory.SmemAllocator()
            s = smem.allocate(LocalCuteOuter)
            s.inner.a = cutlass.Int32(10)
            s.inner.b = cutlass.Float32(1.5)
            s.arr[0] = cutlass.Int32(3)
            s.arr[1] = cutlass.Int32(4)
            ns = LocalNativeOuter(
                inner=LocalNativeInner(x=cutlass.Int32(20), y=cutlass.Float32(2.5))
            )
            out[0] = (
                cutlass.Float32(s.inner.a.ptr.load())
                + s.inner.b.ptr.load()
                + cutlass.Float32(s.arr[0] + s.arr[1])
            )
            out[1] = cutlass.Float32(ns.inner.x) + ns.inner.y

    @cute.jit
    def launch(out: cute.Tensor):
        k(out).launch(grid=[1, 1, 1], block=[32, 1, 1])

    out_t = torch.zeros(2, device="cuda", dtype=torch.float32)
    compiled = cute.compile(launch, from_dlpack(out_t))
    compiled(out_t)
    torch.cuda.synchronize()
    assert out_t.cpu().tolist() == pytest.approx([18.5, 22.5])


def test_local_scope_pep563_nested_helper_and_native_struct_ir_type():
    """PEP 563 annotations resolve through a wrapper helper and support ir.Type fields."""
    from cutlass._mlir import ir

    def run_in_local_scope():
        Pair = make_native_struct(
            "Pair",
            a=cutlass.Int32,
            b=cutlass.Float32,
        )

        @native_struct
        class Wrapper:
            pair: Pair
            extra: cutlass.Int32

        @cute.struct
        class CutePair:
            a: cutlass.Int32
            b: cutlass.Float32

        @cute.struct
        class CuteOuter:
            pair: CutePair

        return Wrapper, CuteOuter

    Wrapper, CuteOuter = run_in_local_scope()
    assert set(Wrapper.__annotations__.keys()) == {"pair", "extra"}
    assert CuteOuter.__sizeof__() == 8
    assert CuteOuter.__alignof__() == 4

    # Verify non-type ir.Type field in PEP 563 string annotations resolves via fallback.
    with ir.Context():
        i32_ty = ir.IntegerType.get_signless(32)
        ns: dict[str, object] = {"native_struct": native_struct, "i32_ty": i32_ty}
        exec(
            "from __future__ import annotations\n"
            "@native_struct\n"
            "class WithIrType:\n"
            "    v: i32_ty\n",
            ns,
        )
        WithIrType = ns["WithIrType"]
        assert WithIrType.__annotations__["v"] == i32_ty
