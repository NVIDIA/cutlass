/***************************************************************************************************
 * Copyright (c) 2017 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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
    \brief Tests for GemmUniversalStreamkWithBroadcast batched strides and Stream-K reductions.
*/

#include <algorithm>
#include <cstring>
#include <new>
#include <type_traits>

#include "cutlass/cutlass.h"
#include "cutlass/epilogue/thread/activation.h"
#include "cutlass/epilogue/thread/linear_combination_bias_elementwise.h"
#include "cutlass/epilogue/thread/linear_combination_residual_block.h"
#include "cutlass/gemm/device/gemm_universal_streamk_with_broadcast.h"
#include "cutlass/gemm/threadblock/threadblock_swizzle_streamk.h"
#include "cutlass/util/host_tensor.h"
#include "cutlass/util/reference/host/gemm.h"
#include "cutlass/util/reference/host/tensor_fill.h"

#include "../../common/cutlass_unit_test.h"

#if defined(CUTLASS_ARCH_MMA_SM80_SUPPORTED)

namespace {

using cutlass::half_t;
using cutlass::layout::RowMajor;
using cutlass::layout::ColumnMajor;
using cutlass::gemm::GemmShape;
using cutlass::gemm::GemmUniversalMode;

using TileShape = GemmShape<64, 64, 32>;
using WarpShape = GemmShape<32, 32, 32>;
using InstructionShape = GemmShape<16, 8, 16>;

using SingleSourceBiasReluOp = cutlass::epilogue::thread::LinearCombinationBiasElementwise<
    float, float, float, float, float, 4,
    cutlass::epilogue::thread::ReLu<float>,
    cutlass::plus<float>,
    true>;

using TwoSourceResidualOp = cutlass::epilogue::thread::LinearCombinationResidualBlock<
    float, float, float, float, 4,
    cutlass::epilogue::thread::Identity,
    cutlass::plus,
    cutlass::epilogue::thread::Identity,
    cutlass::plus>;

template <typename LayoutC, typename EpilogueOp = SingleSourceBiasReluOp>
using StreamkBroadcastGemm = cutlass::gemm::device::GemmUniversalStreamkWithBroadcast<
    half_t, RowMajor,
    half_t, ColumnMajor,
    float, LayoutC,
    float,
    cutlass::arch::OpClassTensorOp,
    cutlass::arch::Sm80,
    TileShape,
    WarpShape,
    InstructionShape,
    EpilogueOp,
    cutlass::gemm::threadblock::ThreadblockSwizzleStreamK,
    3>;

template <typename Gemm>
void run_streamk_broadcast_case(
    int m,
    int n,
    int k,
    GemmUniversalMode mode,
    int batch_split,
    bool per_tile_bias,
    float beta,
    bool expect_separate_reduction = false) {

  using LayoutC = typename Gemm::LayoutC;
  using Op = typename Gemm::EpilogueOutputOp;
  constexpr bool kRowMajor = std::is_same_v<LayoutC, RowMajor>;

  int const batches = (mode == GemmUniversalMode::kBatched) ? batch_split : 1;
  int const contiguous = kRowMajor ? n : m;
  int const strided = kRowMajor ? m : n;
  int const ldr = per_tile_bias ? (contiguous + 4) : 0;
  int const stride_v = ((strided - 1) / TileShape::kM) * ldr + contiguous + (batches > 1 ? 8 : 0);
  int const stride_c = m * n;
  // Pad D between batches so batch_stride_D differs from stride_c and stride_t.
  int const stride_d = stride_c + contiguous;

  cutlass::gemm::GemmCoord problem(m, n, k);
  SCOPED_TRACE(::testing::Message()
      << (kRowMajor ? "RowMajor " : "ColumnMajor ")
      << (Op::kIsSingleSource ? "SingleSource " : "TwoSource ")
      << m << "x" << n << "x" << k
      << " batch_split=" << batch_split
      << " ldr=" << ldr
      << " beta=" << beta);

  cutlass::HostTensor<half_t, RowMajor> tensor_a({batches * m, k});
  cutlass::HostTensor<half_t, ColumnMajor> tensor_b({k, batches * n});

  cutlass::MatrixCoord extent_c = kRowMajor
      ? cutlass::MatrixCoord(batches * m, n)
      : cutlass::MatrixCoord(m, batches * n);
  cutlass::MatrixCoord extent_d = kRowMajor
      ? cutlass::MatrixCoord(batches * (m + 1), n)
      : cutlass::MatrixCoord(m, batches * (n + 1));

  cutlass::HostTensor<float, LayoutC> tensor_c1(extent_c);
  cutlass::HostTensor<float, LayoutC> tensor_c2(extent_c);
  cutlass::HostTensor<float, LayoutC> tensor_d(extent_d);
  cutlass::HostTensor<float, LayoutC> tensor_t(extent_c);
  cutlass::HostTensor<float, RowMajor> tensor_bias({batches, stride_v});

  // Small integers keep every accumulation and residual sum exact in FP32.
  namespace host = cutlass::reference::host;
  host::TensorFillRandomUniform(tensor_a.host_view(), 11, 2, -2, 0);
  host::TensorFillRandomUniform(tensor_b.host_view(), 17, 2, -2, 0);
  host::TensorFillRandomUniform(tensor_c1.host_view(), 23, 2, -2, 0);
  host::TensorFillRandomUniform(tensor_c2.host_view(), 29, 3, -3, 0);

  for (int batch = 0; batch < batches; ++batch) {
    for (int idx = 0; idx < stride_v; ++idx) {
      // Distinct signed bias values per batch and element exercise ReLU clamping and batch indexing.
      int val = ((idx * 7 + batch * 53) % 31) - 15 + batch * 40;
      tensor_bias.at({batch, idx}) = static_cast<float>(val);
    }
  }

  host::TensorFill(tensor_d.host_view(), -32768.f);
  host::TensorFill(tensor_t.host_view(), -32768.f);

  tensor_a.sync_device();
  tensor_b.sync_device();
  tensor_c1.sync_device();
  tensor_c2.sync_device();
  tensor_bias.sync_device();
  tensor_d.sync_device();
  tensor_t.sync_device();

  typename Gemm::Arguments args;
  if constexpr (Op::kIsSingleSource) {
    args = typename Gemm::Arguments{
        mode,
        problem,
        batch_split,
        {1.f, beta},
        tensor_a.device_data(),
        tensor_b.device_data(),
        tensor_c1.device_data(),
        tensor_d.device_data(),
        tensor_bias.device_data(),
        tensor_t.device_data(),
        m * k,
        k * n,
        stride_c,
        stride_d,
        stride_v,
        stride_c,
        k,
        k,
        contiguous,
        contiguous,
        ldr,
        contiguous};
  } else {
    args = typename Gemm::Arguments{
        mode,
        problem,
        batch_split,
        {1.f, beta},
        tensor_a.device_data(),
        tensor_b.device_data(),
        tensor_c1.device_data(),
        tensor_c2.device_data(),
        tensor_d.device_data(),
        tensor_bias.device_data(),
        nullptr,
        m * k,
        k * n,
        stride_c,
        stride_c,
        stride_d,
        stride_v,
        0,
        k,
        k,
        contiguous,
        contiguous,
        contiguous,
        ldr,
        0};
  }

  ASSERT_EQ(Gemm::can_implement(args), cutlass::Status::kSuccess);

  if (expect_separate_reduction) {
    int device_idx = 0;
    int device_sms = 0;
    ASSERT_EQ(cudaGetDevice(&device_idx), cudaSuccess);
    ASSERT_EQ(cudaDeviceGetAttribute(&device_sms, cudaDevAttrMultiProcessorCount, device_idx), cudaSuccess);
    int sm_occupancy = cutlass::gemm::device::GemmUniversalBase<typename Gemm::GemmKernel>::maximum_active_blocks();
    auto underlying_args = [&]() {
      if constexpr (kRowMajor) {
        return args;
      } else {
        return Gemm::to_underlying_arguments(args);
      }
    }();
    typename Gemm::GemmKernel::Params kernel_params(underlying_args, device_sms, sm_occupancy);
    if (device_sms > 12 && sm_occupancy > 1) {
      ASSERT_GT(kernel_params.block_mapping.reduction_blocks, 0)
          << "Expected Stream-K separate reduction blocks (device_sms=" << device_sms
          << ", sm_occupancy=" << sm_occupancy << ")";
    }
  }

  size_t workspace_size = Gemm::get_workspace_size(args);
  if (mode == GemmUniversalMode::kGemm) {
    ASSERT_GT(workspace_size, 0u);
  }
  cutlass::device_memory::allocation<uint8_t> workspace(workspace_size);

  Gemm gemm;
  ASSERT_EQ(gemm(args, workspace.get()), cutlass::Status::kSuccess);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  tensor_d.sync_host();
  tensor_t.sync_host();

  host::Gemm<half_t, RowMajor, half_t, ColumnMajor, float, LayoutC, float, float> reference;
  cutlass::HostTensor<float, LayoutC> ref({m, n}, false);

  for (int batch = 0; batch < batches; ++batch) {
    reference(
        problem,
        1.f,
        tensor_a.host_ref(batch * m * k),
        tensor_b.host_ref(batch * k * n),
        beta,
        tensor_c1.host_ref(batch * stride_c),
        ref.host_ref());

    auto c2_ref = tensor_c2.host_ref(batch * stride_c);
    auto out_d = tensor_d.host_ref(batch * stride_d);
    auto out_t = tensor_t.host_ref(batch * stride_c);

    for (int i = 0; i < m; ++i) {
      for (int j = 0; j < n; ++j) {
        int const vector_idx = kRowMajor
            ? (i / TileShape::kM) * ldr + j
            : (j / TileShape::kM) * ldr + i;
        float bias_val = tensor_bias.at({batch, vector_idx});

        if constexpr (Op::kIsSingleSource) {
          float expected_t = ref.at({i, j}) + bias_val;
          float expected_d = std::max(expected_t, 0.f);
          ASSERT_EQ(out_d.at({i, j}), expected_d) << "D mismatch batch=" << batch << " at " << i << "," << j;
          ASSERT_EQ(out_t.at({i, j}), expected_t) << "T mismatch batch=" << batch << " at " << i << "," << j;
        } else {
          float expected_d = ref.at({i, j}) + bias_val + beta * c2_ref.at({i, j});
          ASSERT_EQ(out_d.at({i, j}), expected_d) << "D mismatch batch=" << batch << " at " << i << "," << j;
        }
      }
    }
  }
}

template <typename Gemm>
void run_rectangles(
    int k,
    GemmUniversalMode mode,
    int batch_split,
    bool per_tile_bias,
    float beta = 1.f,
    bool expect_separate_reduction = false) {
  run_streamk_broadcast_case<Gemm>(136, 80, k, mode, batch_split, per_tile_bias, beta, expect_separate_reduction);
  run_streamk_broadcast_case<Gemm>(80, 136, k, mode, batch_split, per_tile_bias, beta, expect_separate_reduction);
}

template <typename Arguments>
void expect_default_null_epilogue_ptrs() {
  alignas(Arguments) unsigned char storage[sizeof(Arguments)];
  std::memset(storage, 0x5a, sizeof(storage));
  Arguments *args = new (storage) Arguments;
  EXPECT_EQ(args->ptr_Vector, nullptr);
  EXPECT_EQ(args->ptr_Tensor, nullptr);
  args->~Arguments();
}

TEST(SM80_Device_GemmUniversalStreamkWithBroadcast, default_arguments_null_pointers) {
  expect_default_null_epilogue_ptrs<
      typename StreamkBroadcastGemm<RowMajor, SingleSourceBiasReluOp>::Arguments>();
  expect_default_null_epilogue_ptrs<
      typename StreamkBroadcastGemm<RowMajor, TwoSourceResidualOp>::Arguments>();
}

TEST(SM80_Device_GemmUniversalStreamkWithBroadcast, batched_single_source) {
  run_rectangles<StreamkBroadcastGemm<RowMajor, SingleSourceBiasReluOp>>(128, GemmUniversalMode::kBatched, 3, true);
  run_rectangles<StreamkBroadcastGemm<ColumnMajor, SingleSourceBiasReluOp>>(128, GemmUniversalMode::kBatched, 3, true);
  run_rectangles<StreamkBroadcastGemm<RowMajor, SingleSourceBiasReluOp>>(128, GemmUniversalMode::kBatched, 3, false);
  run_rectangles<StreamkBroadcastGemm<ColumnMajor, SingleSourceBiasReluOp>>(128, GemmUniversalMode::kBatched, 3, false);
}

TEST(SM80_Device_GemmUniversalStreamkWithBroadcast, batched_two_sources) {
  run_rectangles<StreamkBroadcastGemm<RowMajor, TwoSourceResidualOp>>(128, GemmUniversalMode::kBatched, 3, true);
  run_rectangles<StreamkBroadcastGemm<ColumnMajor, TwoSourceResidualOp>>(128, GemmUniversalMode::kBatched, 3, true);
  run_rectangles<StreamkBroadcastGemm<RowMajor, TwoSourceResidualOp>>(128, GemmUniversalMode::kBatched, 3, false);
  run_rectangles<StreamkBroadcastGemm<ColumnMajor, TwoSourceResidualOp>>(128, GemmUniversalMode::kBatched, 3, false);
}

TEST(SM80_Device_GemmUniversalStreamkWithBroadcast, cooperative_reduction) {
  run_rectangles<StreamkBroadcastGemm<RowMajor, SingleSourceBiasReluOp>>(256, GemmUniversalMode::kGemm, 2, false);
  run_rectangles<StreamkBroadcastGemm<ColumnMajor, SingleSourceBiasReluOp>>(256, GemmUniversalMode::kGemm, 2, false);
  run_rectangles<StreamkBroadcastGemm<RowMajor, TwoSourceResidualOp>>(256, GemmUniversalMode::kGemm, 2, false);
  run_rectangles<StreamkBroadcastGemm<ColumnMajor, TwoSourceResidualOp>>(256, GemmUniversalMode::kGemm, 2, false);
}

TEST(SM80_Device_GemmUniversalStreamkWithBroadcast, separate_reduction_single_source) {
  for (float beta : {0.f, 1.f}) {
    run_rectangles<StreamkBroadcastGemm<RowMajor, SingleSourceBiasReluOp>>(
        1024, GemmUniversalMode::kGemm, 1, true, beta, true);
    run_rectangles<StreamkBroadcastGemm<ColumnMajor, SingleSourceBiasReluOp>>(
        1024, GemmUniversalMode::kGemm, 1, true, beta, true);
  }
}

TEST(SM80_Device_GemmUniversalStreamkWithBroadcast, separate_reduction_two_sources) {
  for (float beta : {0.f, 1.f}) {
    run_rectangles<StreamkBroadcastGemm<RowMajor, TwoSourceResidualOp>>(
        1024, GemmUniversalMode::kGemm, 1, true, beta, true);
    run_rectangles<StreamkBroadcastGemm<ColumnMajor, TwoSourceResidualOp>>(
        1024, GemmUniversalMode::kGemm, 1, true, beta, true);
  }
}

} // namespace

#endif
