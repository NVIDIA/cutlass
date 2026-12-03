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

import pytest
import torch

import cutlass
import cutlass.cute as cute
import cutlass.torch as cutlass_torch
from cutlass.cute.runtime import from_dlpack
from blackwell_geforce.kernel.blockscaled_gemm import (
    dense_blockscaled_gemm_persistent_cooperative as cooperative,
    dense_blockscaled_gemm_persistent_pingpong as pingpong,
)


def _view(t, dtype=None, **kwargs):
    v = from_dlpack(t, assumed_align=16).mark_layout_dynamic(**kwargs)
    if dtype is not None:
        v.element_type = dtype
    return v


@pytest.mark.L0
@pytest.mark.parametrize(
    "example", [pingpong, cooperative], ids=["pingpong", "cooperative"]
)
def test_dense_blockscaled_gemm_stage_release_under_load(example):
    """A copy on another stream must not change the result.

    The math warps read each operand stage with ldmatrix and the scale-factor
    loads (generic proxy) and TMA refills it (async proxy) once it is released:
    without a proxy fence before the release, the refill can land before the
    last k-block's reads, which happens when other work runs on the GPU.
    """
    if torch.cuda.get_device_capability() != (12, 0):
        pytest.skip("This test requires an SM120 GPU")

    m, n, k = 32768, 3072, 768  # 6 k-tiles; MXFP8 with all scale factors 1.0
    a = torch.randn(m, k, 1, device="cuda").to(torch.float8_e4m3fn)
    b = torch.randn(n, k, 1, device="cuda").to(torch.float8_e4m3fn)
    sfa = torch.full((m * k // 32,), 127, dtype=torch.uint8, device="cuda")
    sfb = torch.full((n * k // 32,), 127, dtype=torch.uint8, device="cuda")
    c = torch.zeros(m, n, 1, dtype=torch.bfloat16, device="cuda")
    args = (
        _view(a.view(torch.uint8), cutlass.Float8E4M3FN, leading_dim=1),
        _view(b.view(torch.uint8), cutlass.Float8E4M3FN, leading_dim=1),
        _view(sfa, cutlass.Float8E8M0FNU),
        _view(sfb, cutlass.Float8E8M0FNU),
        _view(c, leading_dim=1),
    )
    stream = cutlass_torch.default_stream()
    max_active_clusters = cutlass.utils.HardwareInfo().get_max_active_clusters(1)
    gemm = example.Sm120BlockScaledGemmKernel(
        cutlass.Float32, 32, (128, 128, 128), (64, 32)
    )
    compiled = cute.compile(gemm, *args, max_active_clusters, stream)

    compiled(*args, stream)
    torch.cuda.synchronize()
    reference = a[..., 0].float() @ b[..., 0].float().T
    torch.testing.assert_close(c[..., 0].float(), reference, rtol=1e-2, atol=1e-2)
    quiet = c.clone()

    src, dst = torch.empty(2, 256 << 20, dtype=torch.uint8, device="cuda")
    side = torch.cuda.Stream()
    for run in range(16):
        c.zero_()
        side.wait_stream(torch.cuda.current_stream())  # start the copy with the GEMM
        with torch.cuda.stream(side):
            dst.copy_(src)
        compiled(*args, stream)
        torch.cuda.synchronize()
        differ = int((c.view(torch.int16) != quiet.view(torch.int16)).sum())
        assert differ == 0, f"run {run}: {differ} elements differ from the quiet run"
