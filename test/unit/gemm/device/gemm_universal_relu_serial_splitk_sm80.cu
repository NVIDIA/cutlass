/***************************************************************************************************
 * Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-License-Identifier: BSD-3-Clause
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are met:
 *
 * 1. Redistributions of source code must retain the above copyright notice, this
 * list of conditions and the following disclaimer.
 *
 * 2. Redistributions in binary form must reproduce the above copyright notice,
 * this list of conditions and the following disclaimer in the documentation
 * and/or other materials provided with the distribution.
 *
 * 3. Neither the name of the copyright holder nor the names of its
 * contributors may be used to endorse or promote products derived from
 * this software without specific prior written permission.
 *
 * THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
 * AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 * IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
 * DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
 * FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
 * DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
 * SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
 * CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
 * OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
 * OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 *
 **************************************************************************************************/
/*! \file
    \brief Regression tests for serial split-K GemmUniversal with LinearCombinationRelu.
*/

#include <cmath>
#include <cstdint>
#include <random>
#include <vector>

#include "../../common/cutlass_unit_test.h"
#include "cutlass/cutlass.h"
#include "cutlass/epilogue/thread/linear_combination_relu.h"
#include "cutlass/gemm/device/gemm_universal.h"
#include "cutlass/util/device_memory.h"

#if defined(CUTLASS_ARCH_MMA_SM80_SUPPORTED)

namespace {

template <typename ElementOutput>
void run_serial_splitk_relu_test(int M, int N, int K, int split_k_slices) {
  constexpr int kVec = 128 / cutlass::sizeof_bits<ElementOutput>::value;
  using EpilogueOp = cutlass::epilogue::thread::LinearCombinationRelu<ElementOutput, kVec, float, float>;
  using Gemm = cutlass::gemm::device::GemmUniversal<
      cutlass::half_t, cutlass::layout::RowMajor,
      cutlass::half_t, cutlass::layout::ColumnMajor,
      ElementOutput, cutlass::layout::RowMajor,
      float, cutlass::arch::OpClassTensorOp, cutlass::arch::Sm80,
      cutlass::gemm::GemmShape<128, 128, 32>,
      cutlass::gemm::GemmShape<64, 64, 32>,
      cutlass::gemm::GemmShape<16, 8, 16>,
      EpilogueOp,
      cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
      3, 8, 8>;

  std::mt19937 rng(1);
  std::vector<int8_t> a(static_cast<size_t>(M) * K);
  std::vector<int8_t> b(static_cast<size_t>(N) * K);
  std::vector<cutlass::half_t> ha(a.size());
  std::vector<cutlass::half_t> hb(b.size());
  for (size_t i = 0; i < a.size(); ++i) {
    a[i] = static_cast<int8_t>(int(rng() % 3) - 1);
    ha[i] = cutlass::half_t(float(a[i]));
  }
  for (size_t i = 0; i < b.size(); ++i) {
    b[i] = static_cast<int8_t>(int(rng() % 3) - 1);
    hb[i] = cutlass::half_t(float(b[i]));
  }

  cutlass::device_memory::allocation<cutlass::half_t> dA(ha.size());
  cutlass::device_memory::allocation<cutlass::half_t> dB(hb.size());
  cutlass::device_memory::allocation<ElementOutput> dC(static_cast<size_t>(M) * N);
  cutlass::device_memory::allocation<ElementOutput> dD(static_cast<size_t>(M) * N);
  ASSERT_EQ(cudaMemcpy(dA.get(), ha.data(), ha.size() * sizeof(cutlass::half_t), cudaMemcpyHostToDevice), cudaSuccess);
  ASSERT_EQ(cudaMemcpy(dB.get(), hb.data(), hb.size() * sizeof(cutlass::half_t), cudaMemcpyHostToDevice), cudaSuccess);
  ASSERT_EQ(cudaMemset(dC.get(), 0, static_cast<size_t>(M) * N * sizeof(ElementOutput)), cudaSuccess);
  ASSERT_EQ(cudaMemset(dD.get(), 0, static_cast<size_t>(M) * N * sizeof(ElementOutput)), cudaSuccess);

  typename Gemm::Arguments args(
      cutlass::gemm::GemmUniversalMode::kGemm,
      {M, N, K},
      split_k_slices,
      {1.0f, 0.0f},
      dA.get(), dB.get(), dC.get(), dD.get(),
      static_cast<int64_t>(M) * K,
      static_cast<int64_t>(N) * K,
      static_cast<int64_t>(M) * N,
      static_cast<int64_t>(M) * N,
      K, K, N, N);

  Gemm gemm;
  ASSERT_EQ(gemm.can_implement(args), cutlass::Status::kSuccess);
  size_t ws_bytes = Gemm::get_workspace_size(args);
  cutlass::device_memory::allocation<uint8_t> workspace(ws_bytes ? ws_bytes : 1);
  ASSERT_EQ(gemm.initialize(args, workspace.get()), cutlass::Status::kSuccess);
  ASSERT_EQ(gemm.run(), cutlass::Status::kSuccess);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  std::vector<ElementOutput> hd(static_cast<size_t>(M) * N);
  ASSERT_EQ(cudaMemcpy(hd.data(), dD.get(), hd.size() * sizeof(ElementOutput), cudaMemcpyDeviceToHost), cudaSuccess);

  for (int m = 0; m < M; ++m) {
    for (int n = 0; n < N; ++n) {
      int acc = 0;
      for (int k = 0; k < K; ++k) {
        acc += a[static_cast<size_t>(m) * K + k] * b[static_cast<size_t>(n) * K + k];
      }
      double ref = acc < 0 ? 0.0 : double(acc);
      double got = double(float(hd[static_cast<size_t>(m) * N + n]));
      EXPECT_FALSE(std::isnan(got)) << "m=" << m << " n=" << n;
      EXPECT_EQ(got, ref) << "m=" << m << " n=" << n;
    }
  }
}

} // namespace

TEST(SM80_Device_GemmUniversal_f16t_f16n_f32t_relu_serial_splitk, 128x128x32_64x64x32) {
  run_serial_splitk_relu_test<float>(8, 256, 512, 2);
  run_serial_splitk_relu_test<float>(8, 256, 512, 3);
  run_serial_splitk_relu_test<float>(8, 256, 512, 4);
}

TEST(SM80_Device_GemmUniversal_f16t_f16n_f16t_relu_serial_splitk, 128x128x32_64x64x32) {
  run_serial_splitk_relu_test<cutlass::half_t>(8, 256, 512, 4);
}

#endif // defined(CUTLASS_ARCH_MMA_SM80_SUPPORTED)
