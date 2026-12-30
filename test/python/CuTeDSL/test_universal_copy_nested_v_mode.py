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
Unit tests for auto-vectorized CopyUniversalOp on nested V-modes.

When ``CopyUniversalOp()`` is created without ``num_bits_per_copy``, forwarding
the ``0 b`` atom directly on a nested V-mode whose leading sub-mode does not
have static unit stride (e.g. ``((4, 4),):((64, 1),)``) emits misaligned
vector memory instructions (NVIDIA/cutlass#3936). These tests verify that
``cute.copy``, ``cute.copy_atom_call``, and ``TiledCopy`` fall back to the
largest legal leading vector width (or scalar) while preserving full
vectorization (including 256-bit loads on SM100) when legal.
"""

import ctypes
import os
import re
import tempfile
import unittest

import cuda.bindings.runtime as cudart

import cutlass
import cutlass.cute as cute
import cutlass.cute.runtime as crt
from cutlass.base_dsl.common import DSLRuntimeError


def _has_cuda() -> bool:
    try:
        err, count = cudart.cudaGetDeviceCount()
        return err == cudart.cudaError_t.cudaSuccess and count > 0
    except Exception:
        return False


_HAS_CUDA = _has_cuda()
_N = 64

_LD_GLOBAL_RE = re.compile(r"^\s*ld\.global\b.*$", re.MULTILINE)
_ST_GLOBAL_RE = re.compile(r"^\s*st\.global\b.*$", re.MULTILINE)
_VEC_MEM_RE = re.compile(r"\b(?:ld|st)\.global\.v[24]\.")
_VEC128_LD_RE = re.compile(r"\bld\.global\.(?:v4\.b32|v2\.b64)\b")
_VEC64_LD_RE = re.compile(r"\bld\.global\.(?:v2\.b32|b64)\b")
_VEC256_LD_RE = re.compile(r"\bld\.global\.v4\.b64\b")


def _compile_and_get_ptx(fn, *args, arch: str | None = None) -> str:
    with tempfile.TemporaryDirectory() as dump_dir:
        options = f"--keep-ptx --dump-dir {dump_dir}"
        if arch is not None:
            options += f" --gpu-arch {arch}"
        cute.compile(fn, *args, options=options)
        ptx_files = sorted(f for f in os.listdir(dump_dir) if f.endswith(".ptx"))
        if not ptx_files:
            raise AssertionError("Expected --keep-ptx to emit at least one .ptx file")
        with open(os.path.join(dump_dir, ptx_files[0]), encoding="utf-8") as fh:
            return fh.read()


def _make_fake_pair(dtype, shape=(16, _N), assumed_align=16):
    return (
        crt.make_fake_compact_tensor(
            dtype, shape, stride_order=(1, 0), assumed_align=assumed_align
        ),
        crt.make_fake_compact_tensor(
            dtype, shape, stride_order=(1, 0), assumed_align=assumed_align
        ),
    )


def _run_gpu_copy(dtype, ctype, host_src_vals, sentinel, run_fn):
    """Allocate device buffers, run ``run_fn(p_src, p_dst)``, and return host dst."""
    n_elems = len(host_src_vals)
    nbytes = n_elems * ctypes.sizeof(ctype)
    err, d_src = cudart.cudaMalloc(nbytes)
    if err != cudart.cudaError_t.cudaSuccess:
        raise RuntimeError(f"cudaMalloc(src) failed: {err}")
    d_dst = None
    try:
        err, d_dst = cudart.cudaMalloc(nbytes)
        if err != cudart.cudaError_t.cudaSuccess:
            raise RuntimeError(f"cudaMalloc(dst) failed: {err}")
        h_src = (ctype * n_elems)(*host_src_vals)
        h_dst = (ctype * n_elems)(*([sentinel] * n_elems))
        (err,) = cudart.cudaMemcpy(
            d_src,
            ctypes.addressof(h_src),
            nbytes,
            cudart.cudaMemcpyKind.cudaMemcpyHostToDevice,
        )
        if err != cudart.cudaError_t.cudaSuccess:
            raise RuntimeError(f"cudaMemcpy H2D(src) failed: {err}")
        (err,) = cudart.cudaMemcpy(
            d_dst,
            ctypes.addressof(h_dst),
            nbytes,
            cudart.cudaMemcpyKind.cudaMemcpyHostToDevice,
        )
        if err != cudart.cudaError_t.cudaSuccess:
            raise RuntimeError(f"cudaMemcpy H2D(dst) failed: {err}")

        p_src = crt.make_ptr(dtype, d_src, cutlass.AddressSpace.gmem, assumed_align=16)
        p_dst = crt.make_ptr(dtype, d_dst, cutlass.AddressSpace.gmem, assumed_align=16)
        run_fn(p_src, p_dst)
        (sync_err,) = cudart.cudaDeviceSynchronize()
        if sync_err != cudart.cudaError_t.cudaSuccess:
            raise AssertionError(f"CUDA kernel execution failed: {sync_err}")

        (err,) = cudart.cudaMemcpy(
            ctypes.addressof(h_dst),
            d_dst,
            nbytes,
            cudart.cudaMemcpyKind.cudaMemcpyDeviceToHost,
        )
        if err != cudart.cudaError_t.cudaSuccess:
            raise RuntimeError(f"cudaMemcpy D2H(dst) failed: {err}")
        return list(h_dst)
    finally:
        if d_dst is not None:
            cudart.cudaFree(d_dst)
        cudart.cudaFree(d_src)


_BAD = (((4, 4),), ((_N, 1),))
_GOOD = (((4, 4),), ((1, _N),))
_PARTIAL = ((((2, 2), 4),), (((1, _N), 2),))


@cute.kernel
def _roundtrip(
    src: cute.Tensor,
    dst: cute.Tensor,
    dtype: cutlass.Constexpr,
    spec: cutlass.Constexpr,
    mode: cutlass.Constexpr,
    bits: cutlass.Constexpr,
    unroll: cutlass.Constexpr,
):
    layout = cute.make_layout(spec[0], stride=spec[1])
    s = cute.make_tensor(src.iterator, layout)
    d = cute.make_tensor(dst.iterator, layout)
    frg = cute.make_rmem_tensor(layout.shape, dtype)
    if cutlass.const_expr(bits is None):
        atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), dtype)
    else:
        atom = cute.make_copy_atom(
            cute.nvgpu.CopyUniversalOp(), dtype, num_bits_per_copy=bits
        )
    if cutlass.const_expr(mode == "tiled"):
        atom = cute.make_tiled_copy_tv(
            atom,
            cute.make_layout((4, 32), stride=(32, 1)),
            cute.make_layout((4, 4), stride=(1, 4)),
        )
    if cutlass.const_expr(mode == "atom_call"):
        cute.copy_atom_call(atom, s, frg)
        cute.copy_atom_call(atom, frg, d)
    else:
        cute.copy(atom, s, frg, unroll_factor=unroll)
        cute.copy(atom, frg, d, unroll_factor=unroll)


def _ptx(
    spec, dtype=cutlass.Float32, *, mode="copy", bits=None, unroll=None,
    align=16, arch=None,
):
    @cute.jit
    def run(src: cute.Tensor, dst: cute.Tensor):
        _roundtrip(src, dst, dtype, spec, mode, bits, unroll).launch(
            grid=[1, 1, 1], block=[1, 1, 1]
        )

    pair = _make_fake_pair(dtype, assumed_align=align)
    return _compile_and_get_ptx(run, *pair, arch=arch)


class TestUniversalCopyNestedVMode(unittest.TestCase):
    def _check_scalar(self, ptx, count=16, scalar="b32"):
        self.assertEqual(_VEC_MEM_RE.findall(ptx), [])
        for op, pattern in (("ld", _LD_GLOBAL_RE), ("st", _ST_GLOBAL_RE)):
            lines = pattern.findall(ptx)
            self.assertEqual(len(lines), count, lines)
            for line in lines:
                self.assertIn(f"{op}.global.{scalar}", line)

    def _check_loads(self, ptx, count, pattern):
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(len(loads), count, loads)
        for line in loads:
            self.assertRegex(line, pattern)

    def test_explicit_width_is_preserved(self):
        # Auto would use 128 bits here. Narrower requests must stay narrow.
        for mode in ("copy", "atom_call", "tiled"):
            with self.subTest(mode=mode, bits=32):
                self._check_scalar(_ptx(_GOOD, mode=mode, bits=32))
            with self.subTest(mode=mode, bits=64):
                self._check_loads(_ptx(_GOOD, mode=mode, bits=64), 8, _VEC64_LD_RE)

    def test_illegal_explicit_width_is_rejected(self):
        # Scalar fallback is only valid for automatic width selection.
        for mode in ("copy", "tiled"):
            with self.subTest(mode=mode):
                with self.assertRaisesRegex(DSLRuntimeError, "cannot vectorize"):
                    _ptx(_BAD, mode=mode, bits=128)

    def test_nested_nonunit_leading_stride_falls_back_to_scalar(self):
        for dtype in (
            cutlass.Float32, cutlass.Float16, cutlass.Float64,
            cutlass.Float8E4M3FN, cutlass.Int8,
        ):
            with self.subTest(dtype=dtype.__name__):
                ptx = _ptx(_BAD, dtype)
                self._check_scalar(ptx, scalar=f"b{dtype.width}")
                offset = _N * dtype.width // 8
                loads = _LD_GLOBAL_RE.findall(ptx)
                self.assertTrue(any(f"+{offset}]" in line for line in loads), loads)

    def test_nested_unit_leading_stride_vectorizes(self):
        self._check_loads(_ptx(_GOOD), 4, _VEC128_LD_RE)

    def test_nested_partial_contiguous_vectorizes_to_legal_width(self):
        ptx = _ptx(_PARTIAL)
        self._check_loads(ptx, 8, _VEC64_LD_RE)
        self.assertTrue(any("+256]" in line for line in _LD_GLOBAL_RE.findall(ptx)))

    def test_nested_both_src_and_dst_nonunit_leading_stride(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor):
            src_layout = cute.make_layout(((4, 4),), stride=((_N, 1),))
            frg_layout = cute.make_layout(((4, 4),), stride=((4, 1),))
            s = cute.make_tensor(src.iterator, src_layout)
            d = cute.make_tensor(dst.iterator, src_layout)
            frg = cute.make_rmem_tensor(frg_layout, cutlass.Float32)
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            cute.copy(atom, s, frg)
            cute.copy(atom, frg, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor):
            kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa, fc)
        self._check_scalar(ptx)

    def test_nested_dst_nonunit_leading_stride_g2g(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor):
            src_layout = cute.make_layout(((4, 4),), stride=((1, _N),))
            dst_layout = cute.make_layout(((4, 4),), stride=((_N, 1),))
            s = cute.make_tensor(src.iterator, src_layout)
            d = cute.make_tensor(dst.iterator, dst_layout)
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            cute.copy(atom, s, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor):
            kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa, fc)
        self._check_scalar(ptx)

    def test_nested_dynamic_leading_stride(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor, d_stride: cutlass.Int32):
            layout = cute.make_layout(((4, 4),), stride=((d_stride, 1),))
            s = cute.make_tensor(src.iterator, layout)
            d = cute.make_tensor(dst.iterator, layout)
            frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            cute.copy(atom, s, frg)
            cute.copy(atom, frg, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor, d_stride: cutlass.Int32):
            kernel(src, dst, d_stride).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa, fc, cutlass.Int32(_N))
        self._check_scalar(ptx)

    def test_nested_broadcast_stride_zero(self):
        ptx = _ptx((((4, 4),), ((0, 1),)))
        self.assertEqual(_VEC_MEM_RE.findall(ptx), [])
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertTrue(loads)
        for line in loads:
            self.assertIn("ld.global.b32", line)

    def test_nested_with_rest_mode_and_unroll_factor(self):
        spec = (((4, 4), 2), ((_N, 1), 4))
        for unroll, count in ((None, 32), (1, 16)):
            with self.subTest(unroll=unroll):
                self._check_scalar(_ptx(spec, unroll=unroll), count)

    def test_nested_rest_mode_alignment_respected(self):
        self._check_loads(_ptx((((4, 4), 2), ((1, _N), 6))), 16, _VEC64_LD_RE)

    def test_copy_atom_call_nested_nonunit_leading_stride(self):
        self._check_scalar(_ptx(_BAD, mode="atom_call"))

    def test_tiled_copy_nested_nonunit_leading_stride(self):
        self._check_scalar(_ptx(_BAD, mode="tiled"))

    def test_reused_atom_handles_bad_and_good_independently(self):
        @cute.kernel
        def kernel(
            src_bad: cute.Tensor,
            dst_bad: cute.Tensor,
            src_good: cute.Tensor,
            dst_good: cute.Tensor,
        ):
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            bad_layout = cute.make_layout(((4, 4),), stride=((_N, 1),))
            good_layout = cute.make_layout(((4, 4),), stride=((1, _N),))

            sb = cute.make_tensor(src_bad.iterator, bad_layout)
            db = cute.make_tensor(dst_bad.iterator, bad_layout)
            fb = cute.make_rmem_tensor(bad_layout.shape, cutlass.Float32)
            cute.copy(atom, sb, fb)
            cute.copy(atom, fb, db)

            sg = cute.make_tensor(src_good.iterator, good_layout)
            dg = cute.make_tensor(dst_good.iterator, good_layout)
            fg = cute.make_rmem_tensor(good_layout.shape, cutlass.Float32)
            cute.copy(atom, sg, fg)
            cute.copy(atom, fg, dg)

        @cute.jit
        def run(
            src_bad: cute.Tensor,
            dst_bad: cute.Tensor,
            src_good: cute.Tensor,
            dst_good: cute.Tensor,
        ):
            kernel(src_bad, dst_bad, src_good, dst_good).launch(
                grid=[1, 1, 1], block=[1, 1, 1]
            )

        fa1, fc1 = _make_fake_pair(cutlass.Float32)
        fa2, fc2 = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa1, fc1, fa2, fc2)
        loads = _LD_GLOBAL_RE.findall(ptx)
        scalar_loads = [line for line in loads if "ld.global.b32" in line]
        vec128_loads = [line for line in loads if _VEC128_LD_RE.search(line)]
        self.assertEqual(len(scalar_loads), 16, loads)
        self.assertEqual(len(vec128_loads), 4, loads)

    def test_sm100_256b_vectorization_preserved(self):
        ptx = _ptx((((8, 4),), ((1, _N),)), align=32, arch="sm_100a")
        self._check_loads(ptx, 4, _VEC256_LD_RE)


@unittest.skipUnless(_HAS_CUDA, "requires a CUDA device")
class TestUniversalCopyGPU(unittest.TestCase):
    def _check_copy(
        self, spec, mode="copy", dtype=cutlass.Float32, ctype=ctypes.c_float, sentinel=-1
    ):
        @cute.jit
        def run(ps: cute.Pointer, pd: cute.Pointer):
            layout = cute.make_layout((4, _N), stride=(_N, 1))
            src = cute.make_tensor(ps, layout)
            dst = cute.make_tensor(pd, layout)
            _roundtrip(src, dst, dtype, spec, mode, None, None).launch(
                grid=[1, 1, 1], block=[1, 1, 1]
            )

        values = list(range(4 * _N))
        if dtype == cutlass.Int8:
            values = [i % 126 + 1 for i in values]
        result = _run_gpu_copy(dtype, ctype, values, sentinel, run)
        rows, cols = (2, 8) if spec == _PARTIAL else (4, 4)
        for idx, actual in enumerate(result):
            row, col = divmod(idx, _N)
            expected = values[idx] if row < rows and col < cols else sentinel
            self.assertEqual(actual, expected, f"dst[{idx}]")

    def test_gpu_repro_variants(self):
        for spec in (_BAD, _GOOD, ((4, 4), (_N, 1))):
            with self.subTest(spec=spec):
                self._check_copy(spec)

    def test_gpu_nested_partial_contiguous(self):
        self._check_copy(_PARTIAL)

    def test_gpu_nested_bad_multiple_dtypes(self):
        for dtype, ctype, sentinel in (
            (cutlass.Float16, ctypes.c_uint16, 0xBC00),
            (cutlass.Float64, ctypes.c_double, -1),
            (cutlass.Int8, ctypes.c_int8, -1),
        ):
            with self.subTest(dtype=dtype.__name__):
                self._check_copy(_BAD, dtype=dtype, ctype=ctype, sentinel=sentinel)

    def test_gpu_copy_atom_call_and_tiled_copy(self):
        for mode in ("atom_call", "tiled"):
            with self.subTest(mode=mode):
                self._check_copy(_BAD, mode=mode)


if __name__ == "__main__":
    unittest.main()
