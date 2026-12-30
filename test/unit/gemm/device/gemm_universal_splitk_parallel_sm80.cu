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
    \brief Regression tests for GemmUniversal kGemmSplitKParallel partition count and workspace size.
*/

#include <cmath>
#include <cstdint>
#include <random>
#include <vector>

#include "../../common/cutlass_unit_test.h"
#include "cutlass/cutlass.h"
#include "cutlass/epilogue/thread/linear_combination.h"
#include "cutlass/gemm/device/gemm_universal.h"
#include "cutlass/reduction/device/reduce_split_k.h"
#include "cutlass/reduction/kernel/reduce_split_k.h"
#include "cutlass/reduction/thread/reduction_operators.h"
#include "cutlass/util/device_memory.h"

#if defined(CUTLASS_ARCH_MMA_SM80_SUPPORTED)

namespace {

void run_splitk_parallel_test(int M, int N, int K, int split_k_slices) {
  using ElementIn = cutlass::half_t;
  using ElementAcc = float;
  using ElementOut = float;

  using Gemm = cutlass::gemm::device::GemmUniversal<
      ElementIn, cutlass::layout::RowMajor,
      ElementIn, cutlass::layout::ColumnMajor,
      ElementOut, cutlass::layout::RowMajor,
      ElementAcc, cutlass::arch::OpClassTensorOp, cutlass::arch::Sm80,
      cutlass::gemm::GemmShape<128, 128, 32>,
      cutlass::gemm::GemmShape<64, 64, 32>,
      cutlass::gemm::GemmShape<16, 8, 16>,
      cutlass::epilogue::thread::LinearCombination<ElementOut, 4, ElementAcc, ElementAcc>,
      cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
      3, 8, 8>;

  using Reduce = cutlass::reduction::device::ReduceSplitK<cutlass::reduction::kernel::ReduceSplitK<
      cutlass::MatrixShape<4, 32 * 4>,
      cutlass::epilogue::thread::LinearCombination<ElementOut, 4, ElementAcc, ElementAcc>,
      cutlass::reduction::thread::ReduceAdd<ElementAcc, ElementAcc, 4>>>;

  std::mt19937 rng(7);
  std::vector<int> a(static_cast<size_t>(M) * K);
  std::vector<int> b(static_cast<size_t>(K) * N);
  std::vector<ElementIn> hA(a.size());
  std::vector<ElementIn> hB(b.size());
  for (size_t i = 0; i < a.size(); ++i) {
    a[i] = int(rng() % 7) - 3;
    hA[i] = ElementIn(float(a[i]));
  }
  for (size_t i = 0; i < b.size(); ++i) {
    b[i] = int(rng() % 7) - 3;
    hB[i] = ElementIn(float(b[i]));
  }

  cutlass::device_memory::allocation<ElementIn> dA(hA.size());
  cutlass::device_memory::allocation<ElementIn> dB(hB.size());
  cutlass::device_memory::allocation<ElementOut> dC(static_cast<size_t>(M) * N);
  cutlass::device_memory::allocation<ElementOut> dD(static_cast<size_t>(M) * N);
  ASSERT_EQ(cudaMemcpy(dA.get(), hA.data(), hA.size() * sizeof(ElementIn), cudaMemcpyHostToDevice), cudaSuccess);
  ASSERT_EQ(cudaMemcpy(dB.get(), hB.data(), hB.size() * sizeof(ElementIn), cudaMemcpyHostToDevice), cudaSuccess);
  ASSERT_EQ(cudaMemset(dC.get(), 0, static_cast<size_t>(M) * N * sizeof(ElementOut)), cudaSuccess);
  ASSERT_EQ(cudaMemset(dD.get(), 0, static_cast<size_t>(M) * N * sizeof(ElementOut)), cudaSuccess);

  int64_t mn = static_cast<int64_t>(M) * N;
  typename Gemm::Arguments args(
      cutlass::gemm::GemmUniversalMode::kGemmSplitKParallel,
      {M, N, K},
      split_k_slices,
      {1.0f, 0.0f},
      dA.get(), dB.get(), nullptr, nullptr,
      static_cast<int64_t>(M) * K,
      static_cast<int64_t>(K) * N,
      mn, mn,
      K, K, N, N);

  size_t ws_bytes = Gemm::get_workspace_size(args);
  dim3 grid = Gemm::get_grid_shape(args);
  EXPECT_EQ(grid.z, static_cast<unsigned>(split_k_slices));
  EXPECT_EQ(ws_bytes, static_cast<size_t>(split_k_slices) * mn * sizeof(ElementAcc));

  cutlass::device_memory::allocation<uint8_t> partials(ws_bytes);
  // Fill partials with NaN sentinel so unwritten partitions trigger test failure.
  ASSERT_EQ(cudaMemset(partials.get(), 0xFF, ws_bytes), cudaSuccess);
  args.ptr_C = dC.get();
  args.ptr_D = partials.get();

  Gemm gemm;
  ASSERT_EQ(gemm.can_implement(args), cutlass::Status::kSuccess);
  ASSERT_EQ(gemm.initialize(args, partials.get()), cutlass::Status::kSuccess);
  ASSERT_EQ(gemm.run(), cutlass::Status::kSuccess);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  typename Reduce::Arguments rargs(
      cutlass::MatrixCoord(M, N),
      split_k_slices,
      static_cast<size_t>(mn),
      {reinterpret_cast<ElementAcc*>(partials.get()), N},
      {dD.get(), N},
      {dC.get(), N},
      {1.0f, 0.0f});

  Reduce reduce;
  ASSERT_EQ(Reduce::can_implement(rargs), cutlass::Status::kSuccess);
  ASSERT_EQ(reduce.initialize(rargs), cutlass::Status::kSuccess);
  ASSERT_EQ(reduce.run(), cutlass::Status::kSuccess);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  std::vector<float> hD(static_cast<size_t>(mn));
  ASSERT_EQ(cudaMemcpy(hD.data(), dD.get(), hD.size() * sizeof(float), cudaMemcpyDeviceToHost), cudaSuccess);
  for (int m = 0; m < M; ++m) {
    for (int n = 0; n < N; ++n) {
      long ref = 0;
      for (int k = 0; k < K; ++k) {
        ref += static_cast<long>(a[static_cast<size_t>(m) * K + k]) *
               static_cast<long>(b[static_cast<size_t>(n) * K + k]);
      }
      double got = static_cast<double>(hD[static_cast<size_t>(m) * N + n]);
      EXPECT_FALSE(std::isnan(got)) << "m=" << m << " n=" << n;
      EXPECT_EQ(got, static_cast<double>(ref)) << "m=" << m << " n=" << n;
    }
  }
}

} // namespace

TEST(SM80_Device_GemmUniversal_f16t_f16n_f32t_splitk_parallel, non_divisible_partitions) {
  run_splitk_parallel_test(8, 256, 4096, 12);
  run_splitk_parallel_test(8, 256, 4096, 9);
  run_splitk_parallel_test(1, 256, 1024, 5);
  run_splitk_parallel_test(128, 256, 4096, 20);
  // Short and empty trailing partitions when K < split_k_slices * kAlignK.
  run_splitk_parallel_test(8, 256, 128, 16);
  // Control cases.
  run_splitk_parallel_test(8, 256, 4096, 16);
  run_splitk_parallel_test(8, 256, 4096, 1);
}

#endif // defined(CUTLASS_ARCH_MMA_SM80_SUPPORTED)
