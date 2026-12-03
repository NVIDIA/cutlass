# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

"""Regression tests for online softmax after fully masked causal tiles."""

import importlib.util
from pathlib import Path
import unittest

import torch
import cuda.bindings.driver as cuda

import cutlass
import cutlass.cute as cute
from cutlass.cute.runtime import from_dlpack

_EXAMPLE = (
    Path(__file__).resolve().parents[3]
    / "examples/python/CuTeDSL/cute/ampere/kernel/attention/flash_attention_v2.py"
)
_SPEC = importlib.util.spec_from_file_location("ampere_flash_attention_v2", _EXAMPLE)
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
FlashAttentionForwardAmpere = _MODULE.FlashAttentionForwardAmpere


@unittest.skipUnless(torch.cuda.is_available(), "needs a CUDA GPU")
class TestAmpereFlashAttention(unittest.TestCase):
    def run_attention(self, seq_len, n_block_size, is_causal, dtype, q_value):
        shape = (1, seq_len, 1, 64)
        q = torch.full(shape, q_value, dtype=dtype, device="cuda")
        k = torch.full(shape, -q_value, dtype=dtype, device="cuda")
        v = torch.ones(shape, dtype=dtype, device="cuda")
        output = torch.empty_like(q)
        args = [
            from_dlpack(t, assumed_align=16)
            .mark_layout_dynamic(leading_dim=3)
            .mark_compact_shape_dynamic(
                mode=3, stride_order=t.dim_order(), divisibility=8
            )
            for t in (q, k, v, output)
        ]
        stream = cuda.CUstream(torch.cuda.current_stream().cuda_stream)
        dsl_dtype = cutlass.Float16 if dtype == torch.float16 else cutlass.BFloat16
        self.assertTrue(
            FlashAttentionForwardAmpere.can_implement(
                dsl_dtype, 64, 128, n_block_size, 128, is_causal
            )
        )
        kernel = FlashAttentionForwardAmpere(64, 128, n_block_size, 128, is_causal)
        compiled = cute.compile(kernel, *args, 0.125, stream)
        compiled(*args, 0.125, stream)
        torch.cuda.synchronize()
        return output

    def test_fully_masked_initial_tile(self):
        # QK^T = -144, hence exp(-18) rounds to zero in FP16 if an empty
        # tile leaves a spurious running maximum of zero. Every row must
        # still return one because every visible V is one.
        output = self.run_attention(128, 64, True, torch.float16, 1.5)
        torch.testing.assert_close(
            output, torch.ones_like(output), atol=1e-3, rtol=1e-3
        )

    def test_empty_tile_controls(self):
        cases = [
            (256, 32, True, torch.float16, 1.5),  # consecutive empty tiles
            (128, 64, True, torch.bfloat16, 1.5),
            (128, 64, True, torch.float16, 0.0),
            (128, 64, False, torch.float16, 1.5),
            (128, 128, True, torch.float16, 1.5),  # no empty initial tile
        ]
        for args in cases:
            with self.subTest(args=args):
                output = self.run_attention(*args)
                torch.testing.assert_close(
                    output, torch.ones_like(output), atol=1e-3, rtol=1e-3
                )


if __name__ == "__main__":
    unittest.main()
