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

"""Correctness, edge-case, and parity tests for the compiled JIT host dispatch fast path."""

from __future__ import annotations

import concurrent.futures
import unittest
from unittest import mock

import cuda.bindings.driver as cuda_driver
import numpy as np
import torch

import cutlass
import cutlass.cute as cute
from cutlass.cute.runtime import from_dlpack
from cutlass.cutlass_dsl import CuTeDSL


@cute.kernel
def _copy_1d_kernel(gA: cute.Tensor, gC: cute.Tensor, n: cutlass.Int32):
    tidx, _, _ = cute.arch.thread_idx()
    bidx, _, _ = cute.arch.block_idx()
    bdim, _, _ = cute.arch.block_dim()
    idx = bidx * bdim + tidx
    if idx < n and idx < cute.size(gA):
        gC[idx] = gA[idx]


@cute.jit
def _launch_copy_1d(
    gA: cute.Tensor,
    gC: cute.Tensor,
    n: cutlass.Int32,
    stream: cuda_driver.CUstream,
):
    threads = 128
    blocks = (n + threads - 1) // threads
    _copy_1d_kernel(gA, gC, n).launch(
        grid=[blocks, 1, 1], block=[threads, 1, 1], stream=stream
    )


@cute.kernel
def _scale_2d_kernel(
    gA: cute.Tensor, gC: cute.Tensor, alpha: cutlass.Float32, flag: cutlass.Boolean
):
    tidx, tidy, _ = cute.arch.thread_idx()
    bidx, bidy, _ = cute.arch.block_idx()
    bdimx, bdimy, _ = cute.arch.block_dim()
    col = bidx * bdimx + tidx
    row = bidy * bdimy + tidy
    if row < cute.size(gA, mode=[0]) and col < cute.size(gA, mode=[1]):
        val = cutlass.Float32(gA[row, col])
        gC[row, col] = gA.element_type(val * alpha if flag else val)


@cute.jit
def _launch_scale_2d(
    gA: cute.Tensor,
    gC: cute.Tensor,
    alpha: cutlass.Float32,
    flag: cutlass.Boolean,
    stream: cuda_driver.CUstream,
):
    nx = cute.size(gA, mode=[1])
    ny = cute.size(gA, mode=[0])
    _scale_2d_kernel(gA, gC, alpha, flag).launch(
        grid=[(nx + 15) // 16, (ny + 15) // 16, 1],
        block=[16, 16, 1],
        stream=stream,
    )


@cute.kernel
def _copy_4d_kernel(gA: cute.Tensor, gB: cute.Tensor, gC: cute.Tensor):
    tidx, _, _ = cute.arch.thread_idx()
    bidx, _, _ = cute.arch.block_idx()
    bdim, _, _ = cute.arch.block_dim()
    idx = bidx * bdim + tidx
    d3 = cute.size(gA, mode=[3])
    d2 = cute.size(gA, mode=[2])
    d1 = cute.size(gA, mode=[1])
    d0 = cute.size(gA, mode=[0])
    total = d0 * d1 * d2 * d3
    if idx < total:
        i3 = idx % d3
        t = idx // d3
        i2 = t % d2
        t = t // d2
        i1 = t % d1
        i0 = t // d1
        gC[i0, i1, i2, i3] = gA[i0, i1, i2, i3] + gB[i0, i1, i2, i3]


@cute.jit
def _launch_copy_4d(
    gA: cute.Tensor,
    gB: cute.Tensor,
    gC: cute.Tensor,
    stream: cuda_driver.CUstream,
):
    n = cute.size(gA)
    threads = 128
    blocks = (n + threads - 1) // threads
    _copy_4d_kernel(gA, gB, gC).launch(
        grid=[blocks, 1, 1], block=[threads, 1, 1], stream=stream
    )


@unittest.skipUnless(torch.cuda.is_available(), "needs a CUDA GPU")
class TestJitDispatchFastPath(unittest.TestCase):
    def setUp(self):
        self.stream = cuda_driver.CUstream(torch.cuda.current_stream().cuda_stream)

    def test_dynamic_shapes_strides_and_storage_offset(self):
        """Fast path must read live data_ptr, shape, and stride across changing views."""
        a0 = torch.arange(64 * 128, device="cuda", dtype=torch.float32).view(64, 128)
        c0 = torch.zeros(64, 128, device="cuda", dtype=torch.float32)
        compiled = cute.compile(
            _launch_scale_2d,
            from_dlpack(a0).mark_layout_dynamic(),
            from_dlpack(c0).mark_layout_dynamic(),
            cutlass.Float32(1.0),
            cutlass.Boolean(True),
            self.stream,
        )
        # First call initializes _default_executor and its _fast_launch closure.
        compiled(a0, c0, 1.0, True, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c0, a0)
        self.assertIsNotNone(compiled._default_executor)
        self.assertIsNotNone(compiled._default_executor._fast_launch)

        # Same shape, direct torch.Tensor call
        compiled(a0, c0, 2.0, True, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c0, a0 * 2.0)

        # Different shape, sliced with non-zero storage_offset
        a1 = torch.arange(100 * 64, device="cuda", dtype=torch.float32).view(100, 64)[
            7:55, :
        ]
        c1 = torch.zeros(100, 64, device="cuda", dtype=torch.float32)[7:55, :]
        self.assertGreater(a1.storage_offset(), 0)
        compiled(a1, c1, 3.0, True, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c1, a1 * 3.0)

        # Float16 tensors on the same Float32-compiled handle (fast path rejects dtype, falls back cleanly)
        a2 = torch.randn(32, 48, device="cuda", dtype=torch.float16)
        c2 = torch.zeros(32, 48, device="cuda", dtype=torch.float16)
        compiled(a2, c2, 5.0, False, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c2, a2)

        # Pre-wrapped from_dlpack input on the same compiled handle
        a3 = torch.randn(16, 24, device="cuda", dtype=torch.float32)
        c3 = torch.zeros_like(a3)
        compiled(
            from_dlpack(a3).mark_layout_dynamic(),
            from_dlpack(c3).mark_layout_dynamic(),
            2.0,
            True,
            self.stream,
        )
        torch.cuda.synchronize()
        torch.testing.assert_close(c3, a3 * 2.0)

        # Bound executor via compiled.to(None) also uses fast path
        bound = compiled.to(None)
        self.assertIsNotNone(bound._fast_launch)
        c4 = torch.zeros_like(a0)
        bound(a0, c4, 3.0, True, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c4, a0 * 3.0)

    def test_static_layout_and_32bit_stride_and_explicit_leading_dim(self):
        """Static from_dlpack, use_32bit_stride=True, and explicit leading_dim all work via fast path."""
        # Static layout
        a = torch.arange(1024, device="cuda", dtype=torch.float32)
        c = torch.zeros_like(a)
        compiled_static = cute.compile(
            _launch_copy_1d,
            from_dlpack(a),
            from_dlpack(c),
            cutlass.Int32(1024),
            self.stream,
        )
        compiled_static(a, c, 1024, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c, a)
        self.assertIsNotNone(compiled_static._default_executor._fast_launch)

        a_new = torch.arange(1024, device="cuda", dtype=torch.float32) + 7.0
        c_new = torch.zeros_like(a_new)
        compiled_static(a_new, c_new, 1024, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c_new, a_new)

        # 32-bit stride + explicit leading_dim=0 (col-major)
        a_col = torch.randn(64, 32, device="cuda", dtype=torch.float32).t()
        c_col = torch.zeros(64, 32, device="cuda", dtype=torch.float32).t()
        compiled_col = cute.compile(
            _launch_scale_2d,
            from_dlpack(a_col, use_32bit_stride=True).mark_layout_dynamic(
                leading_dim=0
            ),
            from_dlpack(c_col, use_32bit_stride=True).mark_layout_dynamic(
                leading_dim=0
            ),
            cutlass.Float32(1.0),
            cutlass.Boolean(True),
            self.stream,
        )
        compiled_col(a_col, c_col, 2.0, True, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c_col, a_col * 2.0)
        self.assertIsNotNone(compiled_col._default_executor._fast_launch)

        a_col2 = torch.randn(128, 48, device="cuda", dtype=torch.float32).t()
        c_col2 = torch.zeros(128, 48, device="cuda", dtype=torch.float32).t()
        compiled_col(a_col2, c_col2, 3.0, True, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c_col2, a_col2 * 3.0)

    def test_compact_shape_dynamic_and_debug_disables_fastpath(self):
        """mark_compact_shape_dynamic works across divisible sizes and debug=True disables fast launch."""
        a = torch.randn(32, 64, device="cuda", dtype=torch.float16)
        c = torch.zeros_like(a)
        compiled = cute.compile(
            _launch_scale_2d,
            from_dlpack(a).mark_compact_shape_dynamic(mode=0, divisibility=8),
            from_dlpack(c).mark_compact_shape_dynamic(mode=0, divisibility=8),
            cutlass.Float32(1.0),
            cutlass.Boolean(True),
            self.stream,
        )
        compiled(a, c, 1.0, True, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c, a)
        self.assertIsNotNone(compiled._default_executor._fast_launch)

        a_ok = torch.randn(48, 64, device="cuda", dtype=torch.float16)
        c_ok = torch.zeros_like(a_ok)
        compiled(a_ok, c_ok, 2.0, True, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c_ok, a_ok * 2.0)

        with mock.patch.object(CuTeDSL._get_dsl().envar, "debug", True):
            compiled_dbg = cute.compile(
                _launch_scale_2d,
                from_dlpack(a).mark_layout_dynamic(),
                from_dlpack(c).mark_layout_dynamic(),
                cutlass.Float32(1.0),
                cutlass.Boolean(True),
                self.stream,
            )
            compiled_dbg(a, c, 2.0, True, self.stream)
            torch.cuda.synchronize()
            torch.testing.assert_close(c, a * 2.0)
            self.assertIsNone(compiled_dbg._default_executor._fast_launch)

    def test_4d_dynamic_permuted_and_size_one_dims(self):
        """4D dynamic fast path matches reference across permutations and size-1 dims."""
        a = torch.randn(2, 4, 8, 16, device="cuda", dtype=torch.float32)
        b = torch.randn(2, 4, 8, 16, device="cuda", dtype=torch.float32)
        c = torch.zeros_like(a)
        compiled = cute.compile(
            _launch_copy_4d,
            from_dlpack(a).mark_layout_dynamic(),
            from_dlpack(b).mark_layout_dynamic(),
            from_dlpack(c).mark_layout_dynamic(),
            self.stream,
        )
        compiled(a, b, c, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c, a + b)
        self.assertIsNotNone(compiled._default_executor._fast_launch)

        # Permuted non-contiguous 4D (leading dim stays mode 3)
        ap = torch.randn(3, 10, 6, 12, device="cuda", dtype=torch.float32).permute(
            0, 2, 1, 3
        )
        bp = torch.randn(3, 10, 6, 12, device="cuda", dtype=torch.float32).permute(
            0, 2, 1, 3
        )
        cp = torch.zeros(3, 10, 6, 12, device="cuda", dtype=torch.float32).permute(
            0, 2, 1, 3
        )
        compiled(ap, bp, cp, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(cp, ap + bp)

        # Size-1 outer dim (shape=(1, 4, 8, 16), stride=(512, 128, 16, 1))
        a1 = torch.randn(1, 4, 8, 16, device="cuda", dtype=torch.float32)
        b1 = torch.randn(1, 4, 8, 16, device="cuda", dtype=torch.float32)
        c1 = torch.zeros_like(a1)
        compiled(a1, b1, c1, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c1, a1 + b1)

        # Multiple unit-stride dims with unique size > 1 (shape=(2, 4, 8, 1), stride=(32, 8, 1, 1))
        as1 = torch.randn(2, 4, 8, device="cuda", dtype=torch.float32).unsqueeze(3)
        bs1 = torch.randn(2, 4, 8, device="cuda", dtype=torch.float32).unsqueeze(3)
        cs1 = torch.zeros_like(as1)
        compiled(as1, bs1, cs1, self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(cs1, as1 + bs1)

    def test_numpy_fallback_and_kwargs_and_multithread(self):
        """Non-torch inputs, keyword arguments, and concurrent threads all produce exact results."""
        a = torch.randn(32, 64, device="cuda", dtype=torch.float32)
        c = torch.zeros_like(a)
        compiled = cute.compile(
            _launch_scale_2d,
            from_dlpack(a).mark_layout_dynamic(),
            from_dlpack(c).mark_layout_dynamic(),
            cutlass.Float32(1.0),
            cutlass.Boolean(True),
            self.stream,
        )

        # NumPy CPU arrays fall back cleanly through TensorAdapter
        np_a = np.arange(32 * 64, dtype=np.float32).reshape(32, 64)
        np_c = np.zeros_like(np_a)
        compiled(np_a, np_c, 2.0, True, self.stream)
        torch.cuda.synchronize()
        np.testing.assert_allclose(np_c, np_a * 2.0)

        # Keyword argument call falls back cleanly
        c_kw = torch.zeros_like(a)
        compiled(gA=a, gC=c_kw, alpha=4.0, flag=True, stream=self.stream)
        torch.cuda.synchronize()
        torch.testing.assert_close(c_kw, a * 4.0)

        # Concurrent threads on the same compiled handle have isolated thread-local buffers
        def _worker(tid: int):
            scale = float(tid + 1)
            in_t = torch.full((16, 32), float(tid), device="cuda", dtype=torch.float32)
            out_t = torch.zeros_like(in_t)
            s = cuda_driver.CUstream(torch.cuda.current_stream().cuda_stream)
            for _ in range(20):
                compiled(in_t, out_t, scale, True, s)
            torch.cuda.synchronize()
            torch.testing.assert_close(out_t, in_t * scale)

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futs = [pool.submit(_worker, i) for i in range(4)]
            for f in futs:
                f.result()


if __name__ == "__main__":
    unittest.main()
