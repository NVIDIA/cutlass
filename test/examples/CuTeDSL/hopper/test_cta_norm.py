# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:

# 1. Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.

# 2. Redistributions in binary form must reproduce the above copyright notice,
# this list of conditions and the following disclaimer in the documentation
# and/or other materials provided with the distribution.

# 3. Neither the name of the copyright holder nor the names of its
# contributors may be used to endorse or promote products derived from
# this software without specific prior written permission.

# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

"""Unit tests for the Hopper CTA-level LayerNorm / RMSNorm example."""

import pytest
import torch

import cutlass
import cutlass.cute as cute
from cutlass.cute.runtime import from_dlpack

from hopper.kernel.cta_norm.cta_norm import CtaNorm, run_layernorm


class TestCtaNormHeuristic:
    """Test heuristic thread-count selection and explicit validation."""

    @pytest.mark.parametrize(
        "N,expected_threads",
        [
            (256, 64),
            (4096, 128),
            (8192, 256),
            (16384, 512),
            (32768, 1024),
            (33536, 1024),
            (33544, 1024),
            (33792, 1024),
            (65536, 1024),
            (131072, 1024),
        ],
    )
    @pytest.mark.parametrize("norm_type", ["layer", "rms"])
    def test_heuristic_threads_bounded(self, N, expected_threads, norm_type):
        """Default heuristic threads must stay within CUDA's 1024-thread / 32-warp CTA limit."""
        norm = CtaNorm(N=N, norm_type=norm_type, threads_per_cta=None)
        assert norm.threads_per_cta == expected_threads
        assert 0 < norm.threads_per_cta <= 1024
        assert norm.threads_per_cta % 32 == 0
        assert norm.warps_per_cta <= 32

    def test_explicit_threads_preserved(self):
        """Explicit user-specified threads_per_cta must still be respected."""
        norm = CtaNorm(N=65536, norm_type="layer", threads_per_cta=256)
        assert norm.threads_per_cta == 256
        assert norm.warps_per_cta == 8

    @pytest.mark.parametrize("invalid_threads", [0, 48, 1056, 2048])
    def test_explicit_invalid_threads_rejected(self, invalid_threads):
        """Explicit out-of-range or non-warp-aligned threads_per_cta must raise ValueError."""
        with pytest.raises(ValueError, match="Invalid threads_per_cta"):
            run_layernorm(
                M=4,
                N=4096,
                threads_per_cta=invalid_threads,
                norm_type="layer",
                dtype=cutlass.Float16,
                skip_ref_check=True,
                benchmark=False,
            )


class TestCtaNormWideDimensions:
    """Verify wide hidden dimensions launch and match PyTorch with default heuristic threads."""

    @pytest.mark.parametrize("norm_type", ["layer", "rms"])
    @pytest.mark.parametrize("N", [4096, 33792, 65536, 131072])
    def test_run_layernorm_fp16_default_threads(self, norm_type, N):
        """Public run_layernorm entry point launches and verifies FP16 (baseline N=4096 and wide N)."""
        run_layernorm(
            M=4,
            N=N,
            threads_per_cta=None,
            norm_type=norm_type,
            dtype=cutlass.Float16,
            skip_ref_check=False,
            benchmark=False,
        )

    @pytest.mark.parametrize("norm_type", ["layer", "rms"])
    @pytest.mark.parametrize("N", [33792, 65536, 131072])
    def test_wide_n_bf16_default_threads(self, norm_type, N):
        """Wide BF16 inputs compile via run_layernorm and match PyTorch via direct CtaNorm launch."""
        # Exercise public run_layernorm compilation path with threads_per_cta=None
        # (skip_ref_check=True, benchmark=False compiles without launching, because
        # run_layernorm's built-in 1e-3 tolerance is tighter than 1 BF16 ULP).
        run_layernorm(
            M=4,
            N=N,
            threads_per_cta=None,
            norm_type=norm_type,
            dtype=cutlass.BFloat16,
            skip_ref_check=True,
            benchmark=False,
        )

        # Launch CtaNorm directly and verify numerical accuracy with BF16-appropriate tolerance
        M = 4
        eps = 1e-6
        x = torch.randn(M, N, device="cuda", dtype=torch.bfloat16)
        weight = torch.randn(N, device="cuda", dtype=torch.bfloat16)
        bias = (
            torch.randn(N, device="cuda", dtype=torch.bfloat16)
            if norm_type == "layer"
            else None
        )
        y = torch.full_like(x, float("nan"))

        _x = from_dlpack(x, assumed_align=16, enable_tvm_ffi=True)
        _weight = from_dlpack(weight, assumed_align=16, enable_tvm_ffi=True)
        _bias = (
            from_dlpack(bias, assumed_align=16, enable_tvm_ffi=True)
            if bias is not None
            else None
        )
        _y = from_dlpack(y, assumed_align=16, enable_tvm_ffi=True)

        norm = CtaNorm(N=N, norm_type=norm_type, threads_per_cta=None)
        compiled = cute.compile(
            norm, _y, _x, _weight, _bias, options="--enable-tvm-ffi"
        )
        compiled(y, x, weight, bias, eps)
        torch.cuda.synchronize()

        if norm_type == "layer":
            ref = torch.layer_norm(x, (N,), weight, bias, eps)
        else:
            ref = torch.rms_norm(x, (N,), weight, eps)
        torch.testing.assert_close(y, ref)
