# Copyright (c) 2025 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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

import cutlass
from blackwell.kernel.attention.mixed_input_fmha import mixed_input_fmha_decode
from blackwell.kernel.attention.mla import mla_decode_fp16, mla_decode_fp8


@pytest.mark.parametrize("seqlen", [256, 512, 2048])
def test_decode_pipeline_warmup_and_wrap(seqlen):
    # One step per split needs no return signal. With two steps, KQ can
    # signal twice during warmup. A longer split also wraps the K/V ring.
    mixed_input_fmha_decode.run(
        seqlen=seqlen, kv_splits=2, benchmark="none", skip_ref_check=False
    )


@pytest.mark.parametrize(
    "implementation,dtype,persistent",
    [
        (mla_decode_fp16, cutlass.Float16, True),
        (mla_decode_fp8, cutlass.Float8E4M3FN, False),
    ],
)
def test_mla_exchange_reuse(implementation, dtype, persistent):
    # Each split processes two K tiles using the same exchange buffer.
    implementation.run(
        batch_size=1,
        seq_len_q=1,
        seq_len_k=512,
        num_heads=128,
        latent_dim=512,
        rope_dim=64,
        in_dtype=dtype,
        out_dtype=dtype,
        acc_dtype=cutlass.Float32,
        lse_dtype=cutlass.Float32,
        mma_qk_tiler_mn=(128, 128),
        mma_pv_tiler_mn=(128, 256),
        split_kv=2,
        is_persistent=persistent,
        is_var_seq=False,
        is_var_split_kv=False,
        page_size=128,
        softmax_scale=0.0416,
        output_scale=1.0,
        skip_correction_threshold=0.0,
        tolerance=0.01,
        warmup_iterations=0,
        iterations=1,
        skip_ref_check=False,
        use_cold_l2=False,
    )
