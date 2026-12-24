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


def _run_gpu_copy(dtype, ctype, host_src_vals, sentinel, launch_builder):
    """Allocate device buffers, run ``launch_builder(p_src, p_dst)``, and return host dst."""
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
        run_fn = launch_builder()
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


class TestUniversalCopyNestedVMode(unittest.TestCase):
    def test_nested_nonunit_leading_stride_falls_back_to_scalar(self):
        cases = [
            (cutlass.Float32, "b32", "+256"),
            (cutlass.Float16, "b16", "+128"),
            (cutlass.Float64, "b64", "+512"),
            (cutlass.Float8E4M3FN, "b8", "+64"),
            (cutlass.Int8, "b8", "+64"),
        ]
        for dtype, scalar_type, row1_offset in cases:
            with self.subTest(dtype=dtype.__name__):

                @cute.kernel
                def kernel(src: cute.Tensor, dst: cute.Tensor, dt: cutlass.Constexpr = dtype):
                    layout = cute.make_layout(((4, 4),), stride=((_N, 1),))
                    s = cute.make_tensor(src.iterator, layout)
                    d = cute.make_tensor(dst.iterator, layout)
                    frg = cute.make_rmem_tensor(layout.shape, dt)
                    atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), dt)
                    cute.copy(atom, s, frg)
                    cute.copy(atom, frg, d)

                @cute.jit
                def run(src: cute.Tensor, dst: cute.Tensor):
                    kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

                fa, fc = _make_fake_pair(dtype)
                ptx = _compile_and_get_ptx(run, fa, fc)
                loads = _LD_GLOBAL_RE.findall(ptx)
                stores = _ST_GLOBAL_RE.findall(ptx)
                self.assertEqual(_VEC_MEM_RE.findall(ptx), [], ptx)
                self.assertEqual(len(loads), 16, loads)
                self.assertEqual(len(stores), 16, stores)
                for line in loads:
                    self.assertIn(f"ld.global.{scalar_type}", line)
                self.assertTrue(
                    any(row1_offset in line for line in loads),
                    f"Expected row-1 offset {row1_offset} in loads: {loads}",
                )

    def test_nested_unit_leading_stride_vectorizes(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor):
            layout = cute.make_layout(((4, 4),), stride=((1, _N),))
            s = cute.make_tensor(src.iterator, layout)
            d = cute.make_tensor(dst.iterator, layout)
            frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            cute.copy(atom, s, frg)
            cute.copy(atom, frg, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor):
            kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa, fc)
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(len(loads), 4, loads)
        for line in loads:
            self.assertRegex(line, _VEC128_LD_RE)

    def test_nested_partial_contiguous_vectorizes_to_legal_width(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor):
            layout = cute.make_layout((((2, 2), 4),), stride=(((1, _N), 2),))
            s = cute.make_tensor(src.iterator, layout)
            d = cute.make_tensor(dst.iterator, layout)
            frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            cute.copy(atom, s, frg)
            cute.copy(atom, frg, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor):
            kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa, fc)
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(_VEC128_LD_RE.findall(ptx), [], loads)
        self.assertEqual(len(loads), 8, loads)
        for line in loads:
            self.assertRegex(line, _VEC64_LD_RE)
        self.assertTrue(any("+256" in line for line in loads), loads)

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
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(_VEC_MEM_RE.findall(ptx), [], ptx)
        self.assertEqual(len(loads), 16, loads)
        for line in loads:
            self.assertIn("ld.global.b32", line)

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
        loads = _LD_GLOBAL_RE.findall(ptx)
        stores = _ST_GLOBAL_RE.findall(ptx)
        self.assertEqual(_VEC_MEM_RE.findall(ptx), [], ptx)
        self.assertEqual(len(loads), 16, loads)
        self.assertEqual(len(stores), 16, stores)
        for line in loads:
            self.assertIn("ld.global.b32", line)
        for line in stores:
            self.assertIn("st.global.b32", line)

    def test_nested_broadcast_stride_zero(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor):
            layout = cute.make_layout(((4, 4),), stride=((0, 1),))
            s = cute.make_tensor(src.iterator, layout)
            d = cute.make_tensor(dst.iterator, layout)
            frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            cute.copy(atom, s, frg)
            cute.copy(atom, frg, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor):
            kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa, fc)
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(_VEC128_LD_RE.findall(ptx), [], loads)
        self.assertEqual(_VEC_MEM_RE.findall(ptx), [], ptx)
        self.assertGreater(len(loads), 0, ptx)
        for line in loads:
            self.assertIn("ld.global.b32", line)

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
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(_VEC_MEM_RE.findall(ptx), [], ptx)
        self.assertEqual(len(loads), 16, loads)
        for line in loads:
            self.assertIn("ld.global.b32", line)

    def test_nested_with_rest_mode_and_unroll_factor(self):
        for unroll_factor, expected_loads in ((None, 32), (1, 16)):
            with self.subTest(unroll_factor=unroll_factor):

                @cute.kernel
                def kernel(
                    src: cute.Tensor,
                    dst: cute.Tensor,
                    uf: cutlass.Constexpr = unroll_factor,
                ):
                    layout = cute.make_layout(((4, 4), 2), stride=((_N, 1), 4))
                    s = cute.make_tensor(src.iterator, layout)
                    d = cute.make_tensor(dst.iterator, layout)
                    frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
                    atom = cute.make_copy_atom(
                        cute.nvgpu.CopyUniversalOp(), cutlass.Float32
                    )
                    cute.copy(atom, s, frg, unroll_factor=uf)
                    cute.copy(atom, frg, d, unroll_factor=uf)

                @cute.jit
                def run(src: cute.Tensor, dst: cute.Tensor):
                    kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

                fa, fc = _make_fake_pair(cutlass.Float32)
                ptx = _compile_and_get_ptx(run, fa, fc)
                loads = _LD_GLOBAL_RE.findall(ptx)
                self.assertEqual(_VEC_MEM_RE.findall(ptx), [], ptx)
                self.assertEqual(len(loads), expected_loads, loads)
                for line in loads:
                    self.assertIn("ld.global.b32", line)

    def test_nested_rest_mode_alignment_respected(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor):
            layout = cute.make_layout(((4, 4), 2), stride=((1, _N), 6))
            s = cute.make_tensor(src.iterator, layout)
            d = cute.make_tensor(dst.iterator, layout)
            frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            cute.copy(atom, s, frg)
            cute.copy(atom, frg, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor):
            kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa, fc)
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(_VEC128_LD_RE.findall(ptx), [], loads)
        self.assertEqual(len(loads), 16, loads)
        for line in loads:
            self.assertRegex(line, _VEC64_LD_RE)

    def test_copy_atom_call_nested_nonunit_leading_stride(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor):
            layout = cute.make_layout(((4, 4),), stride=((_N, 1),))
            s = cute.make_tensor(src.iterator, layout)
            d = cute.make_tensor(dst.iterator, layout)
            frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            cute.copy_atom_call(atom, s, frg)
            cute.copy_atom_call(atom, frg, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor):
            kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa, fc)
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(_VEC_MEM_RE.findall(ptx), [], ptx)
        self.assertEqual(len(loads), 16, loads)
        for line in loads:
            self.assertIn("ld.global.b32", line)

    def test_tiled_copy_nested_nonunit_leading_stride(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor):
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            tiled = cute.make_tiled_copy_tv(
                atom,
                cute.make_layout((4, 32), stride=(32, 1)),
                cute.make_layout((4, 4), stride=(1, 4)),
            )
            layout = cute.make_layout(((4, 4),), stride=((_N, 1),))
            s = cute.make_tensor(src.iterator, layout)
            d = cute.make_tensor(dst.iterator, layout)
            frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
            cute.copy(tiled, s, frg)
            cute.copy(tiled, frg, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor):
            kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32)
        ptx = _compile_and_get_ptx(run, fa, fc)
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(_VEC_MEM_RE.findall(ptx), [], ptx)
        self.assertEqual(len(loads), 16, loads)
        for line in loads:
            self.assertIn("ld.global.b32", line)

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
        scalar_loads = [l for l in loads if "ld.global.b32" in l]
        vec128_loads = [l for l in loads if _VEC128_LD_RE.search(l)]
        self.assertEqual(len(scalar_loads), 16, loads)
        self.assertEqual(len(vec128_loads), 4, loads)

    def test_sm100_256b_vectorization_preserved(self):
        @cute.kernel
        def kernel(src: cute.Tensor, dst: cute.Tensor):
            layout = cute.make_layout(((8, 4),), stride=((1, _N),))
            s = cute.make_tensor(src.iterator, layout)
            d = cute.make_tensor(dst.iterator, layout)
            frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
            atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), cutlass.Float32)
            cute.copy(atom, s, frg)
            cute.copy(atom, frg, d)

        @cute.jit
        def run(src: cute.Tensor, dst: cute.Tensor):
            kernel(src, dst).launch(grid=[1, 1, 1], block=[1, 1, 1])

        fa, fc = _make_fake_pair(cutlass.Float32, assumed_align=32)
        ptx = _compile_and_get_ptx(run, fa, fc, arch="sm_100a")
        loads = _LD_GLOBAL_RE.findall(ptx)
        self.assertEqual(len(loads), 4, loads)
        for line in loads:
            self.assertRegex(line, _VEC256_LD_RE)

    @unittest.skipUnless(_HAS_CUDA, "requires a CUDA device")
    def test_gpu_repro_variants(self):
        n_elems = 4 * _N
        src_vals = [float(i) for i in range(n_elems)]
        expected_indices = {r * _N + c for r in range(4) for c in range(4)}
        for variant in ("nested_bad", "nested_good", "flat"):
            with self.subTest(variant=variant):

                def make_launcher(v=variant):
                    @cute.kernel
                    def kernel(
                        ps: cute.Pointer, pd: cute.Pointer, var: cutlass.Constexpr = v
                    ):
                        if cutlass.const_expr(var == "nested_bad"):
                            layout = cute.make_layout(((4, 4),), stride=((_N, 1),))
                        elif cutlass.const_expr(var == "nested_good"):
                            layout = cute.make_layout(((4, 4),), stride=((1, _N),))
                        else:
                            layout = cute.make_layout((4, 4), stride=(_N, 1))
                        s = cute.make_tensor(ps, layout)
                        d = cute.make_tensor(pd, layout)
                        frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
                        atom = cute.make_copy_atom(
                            cute.nvgpu.CopyUniversalOp(), cutlass.Float32
                        )
                        cute.copy(atom, s, frg)
                        cute.copy(atom, frg, d)

                    @cute.jit
                    def run(ps: cute.Pointer, pd: cute.Pointer):
                        kernel(ps, pd).launch(grid=[1, 1, 1], block=[1, 1, 1])

                    return run

                dst_vals = _run_gpu_copy(
                    cutlass.Float32, ctypes.c_float, src_vals, -1.0, make_launcher
                )
                for idx in range(n_elems):
                    expected = src_vals[idx] if idx in expected_indices else -1.0
                    self.assertEqual(dst_vals[idx], expected, f"{variant}[{idx}]")

    @unittest.skipUnless(_HAS_CUDA, "requires a CUDA device")
    def test_gpu_nested_partial_contiguous(self):
        n_elems = 4 * _N
        src_vals = [float(i) for i in range(n_elems)]
        expected_indices = {
            i0 + i1 * _N + i2 * 2
            for i0 in range(2)
            for i1 in range(2)
            for i2 in range(4)
        }

        def make_launcher():
            @cute.kernel
            def kernel(ps: cute.Pointer, pd: cute.Pointer):
                layout = cute.make_layout((((2, 2), 4),), stride=(((1, _N), 2),))
                s = cute.make_tensor(ps, layout)
                d = cute.make_tensor(pd, layout)
                frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
                atom = cute.make_copy_atom(
                    cute.nvgpu.CopyUniversalOp(), cutlass.Float32
                )
                cute.copy(atom, s, frg)
                cute.copy(atom, frg, d)

            @cute.jit
            def run(ps: cute.Pointer, pd: cute.Pointer):
                kernel(ps, pd).launch(grid=[1, 1, 1], block=[1, 1, 1])

            return run

        dst_vals = _run_gpu_copy(
            cutlass.Float32, ctypes.c_float, src_vals, -1.0, make_launcher
        )
        for idx in range(n_elems):
            expected = src_vals[idx] if idx in expected_indices else -1.0
            self.assertEqual(dst_vals[idx], expected, f"partial[{idx}]")

    @unittest.skipUnless(_HAS_CUDA, "requires a CUDA device")
    def test_gpu_nested_bad_multiple_dtypes(self):
        n_elems = 4 * _N
        expected_indices = {r * _N + c for r in range(4) for c in range(4)}
        cases = [
            (cutlass.Float16, ctypes.c_uint16, list(range(n_elems)), 0xBC00),
            (cutlass.Float64, ctypes.c_double, [float(i) for i in range(n_elems)], -1.0),
            (cutlass.Int8, ctypes.c_int8, [(i % 126) + 1 for i in range(n_elems)], -1),
        ]
        for dtype, ctype, src_vals, sentinel in cases:
            with self.subTest(dtype=dtype.__name__):

                def make_launcher(dt=dtype):
                    @cute.kernel
                    def kernel(
                        ps: cute.Pointer, pd: cute.Pointer, dty: cutlass.Constexpr = dt
                    ):
                        layout = cute.make_layout(((4, 4),), stride=((_N, 1),))
                        s = cute.make_tensor(ps, layout)
                        d = cute.make_tensor(pd, layout)
                        frg = cute.make_rmem_tensor(layout.shape, dty)
                        atom = cute.make_copy_atom(cute.nvgpu.CopyUniversalOp(), dty)
                        cute.copy(atom, s, frg)
                        cute.copy(atom, frg, d)

                    @cute.jit
                    def run(ps: cute.Pointer, pd: cute.Pointer):
                        kernel(ps, pd).launch(grid=[1, 1, 1], block=[1, 1, 1])

                    return run

                dst_vals = _run_gpu_copy(dtype, ctype, src_vals, sentinel, make_launcher)
                for idx in range(n_elems):
                    expected = src_vals[idx] if idx in expected_indices else sentinel
                    self.assertEqual(
                        dst_vals[idx], expected, f"{dtype.__name__}[{idx}]"
                    )

    @unittest.skipUnless(_HAS_CUDA, "requires a CUDA device")
    def test_gpu_copy_atom_call_and_tiled_copy(self):
        n_elems = 4 * _N
        src_vals = [float(i) for i in range(n_elems)]
        expected_indices = {r * _N + c for r in range(4) for c in range(4)}

        for mode in ("copy_atom_call", "tiled_copy"):
            with self.subTest(mode=mode):

                def make_launcher(m=mode):
                    @cute.kernel
                    def kernel(
                        ps: cute.Pointer, pd: cute.Pointer, use_mode: cutlass.Constexpr = m
                    ):
                        layout = cute.make_layout(((4, 4),), stride=((_N, 1),))
                        s = cute.make_tensor(ps, layout)
                        d = cute.make_tensor(pd, layout)
                        frg = cute.make_rmem_tensor(layout.shape, cutlass.Float32)
                        atom = cute.make_copy_atom(
                            cute.nvgpu.CopyUniversalOp(), cutlass.Float32
                        )
                        if cutlass.const_expr(use_mode == "copy_atom_call"):
                            cute.copy_atom_call(atom, s, frg)
                            cute.copy_atom_call(atom, frg, d)
                        else:
                            tiled = cute.make_tiled_copy_tv(
                                atom,
                                cute.make_layout((4, 32), stride=(32, 1)),
                                cute.make_layout((4, 4), stride=(1, 4)),
                            )
                            cute.copy(tiled, s, frg)
                            cute.copy(tiled, frg, d)

                    @cute.jit
                    def run(ps: cute.Pointer, pd: cute.Pointer):
                        kernel(ps, pd).launch(grid=[1, 1, 1], block=[1, 1, 1])

                    return run

                dst_vals = _run_gpu_copy(
                    cutlass.Float32, ctypes.c_float, src_vals, -1.0, make_launcher
                )
                for idx in range(n_elems):
                    expected = src_vals[idx] if idx in expected_indices else -1.0
                    self.assertEqual(dst_vals[idx], expected, f"{mode}[{idx}]")


if __name__ == "__main__":
    unittest.main()
