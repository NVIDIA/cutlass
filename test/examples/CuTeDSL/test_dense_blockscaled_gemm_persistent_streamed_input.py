#################################################################################################
#
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# 1. Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.
#
# 2. Redistributions in binary form must reproduce the above copyright notice,
# this list of conditions and the following disclaimer in the documentation
# and/or other materials provided with the distribution.
#
# 3. Neither the name of the copyright holder nor the names of its
# contributors may be used to endorse or promote products derived from
# this software without specific prior written permission.
#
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
#
#################################################################################################

"""Byte-identity test for the streamed blockscaled A/B input builder.

Guards ``construct_ab_cute_pointers_emulated_streamed`` against the sub-byte
packing-offset hazard: for ``l>1`` and sub-byte dtypes the per-batch read
offset is ``rows*cols*width//8`` bytes, not the uint8 element stride
``rows*cols``.
"""

import pytest
import torch

import cutlass
import cutlass.torch as cutlass_torch

from rubin.kernel.blockscaled_gemm.dense_blockscaled_gemm_persistent import (
    construct_ab_cute_pointers_emulated_streamed,
)


def _streamed_storage_bytes(torch_tensor, nbytes):
    """The first nbytes of a buffer's storage, in storage order -- i.e. the
    bytes the kernel reads once element_type is set, independent of the logical
    (possibly column-major) torch strides."""
    flat = torch.empty(0, dtype=torch.uint8, device=torch_tensor.device)
    flat.set_(
        torch_tensor.untyped_storage(),
        0,
        (torch_tensor.untyped_storage().nbytes(),),
        (1,),
    )
    return flat[:nbytes].clone()


@pytest.mark.L0(True)
@pytest.mark.L1(True)
@pytest.mark.parametrize("ab_dtype", [cutlass.Float8E4M3FN, cutlass.Float4E2M1FN])
@pytest.mark.parametrize("major", ["k", "mn"])
def test_streamed_ab_construction_byte_identity_to_nonstreamed(ab_dtype, major):
    """The streamed builder must be byte-identical to the non-streamed
    cute_tensor_like packing for l>1.

    For sub-byte dtypes (FP4) the per-batch read offset is rows*cols*width//8
    bytes, not the uint8 element stride rows*cols, so a whole-slice copy would
    corrupt batches 1..l-1. Drive the streamed builder and an equivalent
    whole-operand cute_tensor_like on the same per-slice draws (RNG replayed;
    packing consumes no RNG) and compare the bytes the kernel reads. Covers FP4
    (where the bug bites) and FP8 (regression guard) in both k- and mn-major.
    """
    # Sub-byte (FP4 E2M1) materialization in cute_tensor_like lowers to
    # cvt.e2m1x2.f32, which ptxas only accepts on sm_100+; skip FP4 on
    # pre-Blackwell targets. FP8 runs on every architecture.
    if ab_dtype.width < 8 and torch.cuda.get_device_capability()[0] < 10:
        pytest.skip("FP4 cute_tensor_like conversion requires sm_100+ (Blackwell)")
    m, n, k, l = 256, 384, 256, 4
    a_major = "m" if major == "mn" else "k"
    b_major = "n" if major == "mn" else "k"
    seed = 20261028

    def _full_f32(rows, cols, mn_major):
        # Same layout create_and_init_tensors_emulated produces for the operand.
        if mn_major:
            return torch.empty(
                (l, cols, rows), dtype=torch.float32, device="cuda"
            ).permute(2, 1, 0)
        return torch.empty(
            (l, rows, cols), dtype=torch.float32, device="cuda"
        ).permute(1, 2, 0)

    def _nonstreamed_oracle(rows, cols, mn_major, dtype):
        full = _full_f32(rows, cols, mn_major)
        for li in range(l):
            full[:, :, li].copy_(
                torch.randint(
                    -2, 2, (rows, cols), dtype=torch.float32, device="cuda"
                )
            )
        _cute, packed = cutlass_torch.cute_tensor_like(
            full, dtype, is_dynamic_layout=True, assumed_align=16
        )
        return packed

    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    _a_cute, a_torch, _b_cute, b_torch = construct_ab_cute_pointers_emulated_streamed(
        (m, n, k, l), ab_dtype, ab_dtype, a_major, b_major
    )
    torch.cuda.synchronize()

    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    oracle_a = _nonstreamed_oracle(m, k, a_major == "m", ab_dtype)
    oracle_b = _nonstreamed_oracle(n, k, b_major == "n", ab_dtype)
    torch.cuda.synchronize()

    a_bytes = l * (m * k * ab_dtype.width // 8)
    b_bytes = l * (n * k * ab_dtype.width // 8)
    assert torch.equal(
        _streamed_storage_bytes(a_torch, a_bytes),
        _streamed_storage_bytes(oracle_a, a_bytes),
    ), f"streamed A != non-streamed oracle: {ab_dtype} {major}-major l={l}"
    assert torch.equal(
        _streamed_storage_bytes(b_torch, b_bytes),
        _streamed_storage_bytes(oracle_b, b_bytes),
    ), f"streamed B != non-streamed oracle: {ab_dtype} {major}-major l={l}"
