/***************************************************************************************************
 * Copyright (c) 2025 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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
    \brief Unit tests for SM90 PDL read-only operand prefetch (OperandA / OperandB).
*/

#include <cstdint>
#include <vector>

#include "cutlass/cutlass.h"
#include "cutlass/numeric_types.h"
#include "cutlass/arch/grid_dependency_control.h"
#include "cutlass/gemm/device/gemm_universal_adapter.h"
#include "cutlass/gemm/kernel/gemm_universal.hpp"
#include "cutlass/gemm/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/collective_builder.hpp"
#include "cutlass/util/device_memory.h"
#include "cutlass/util/packed_stride.hpp"

#include "../../common/cutlass_unit_test.h"

using namespace cute;

#if defined(CUTLASS_ARCH_MMA_SM90_SUPPORTED)

namespace test_sm90_pdl_prefetch {

__global__ void sm90_poison_bytes_kernel(uint8_t* ptr, size_t nbytes, uint8_t val) {
  size_t idx = static_cast<size_t>(blockIdx.x) * blockDim.x + threadIdx.x;
  size_t stride = static_cast<size_t>(gridDim.x) * blockDim.x;
  for (size_t i = idx; i < nbytes; i += stride) {
    ptr[i] = val;
  }
}

template <typename ElementT>
__global__ void sm90_produce_matrix_pdl_kernel(
    ElementT* dst, int rows, int cols, int pdl_early_trigger) {
  int r = blockIdx.x;
  if (r >= rows) {
    return;
  }
  if (pdl_early_trigger) {
    cutlass::arch::launch_dependent_grids();
  }
  ElementT* row_ptr = dst + static_cast<size_t>(r) * cols;
  for (int c = threadIdx.x; c < cols; c += blockDim.x) {
    float v = 0.25f * static_cast<float>(((r * 13 + c * 7) % 11) - 5);
    row_ptr[c] = ElementT(v);
  }
}

template <typename GemmT, typename ElementAB>
void verify_sm90_pdl_prefetch(
    int M, int N, int K,
    cutlass::arch::PdlPrefetchOperand operand,
    std::vector<uint32_t> const& stage_configs) {
  using StrideA = typename GemmT::GemmKernel::StrideA;
  using StrideB = typename GemmT::GemmKernel::StrideB;
  using StrideC = typename GemmT::GemmKernel::StrideC;
  using StrideD = typename GemmT::GemmKernel::StrideD;

  cutlass::DeviceAllocation<ElementAB> d_A(static_cast<size_t>(M) * K);
  cutlass::DeviceAllocation<ElementAB> d_B(static_cast<size_t>(N) * K);
  cutlass::DeviceAllocation<cutlass::bfloat16_t> d_C(static_cast<size_t>(M) * N);
  cutlass::DeviceAllocation<cutlass::bfloat16_t> d_D(static_cast<size_t>(M) * N);

  ASSERT_EQ(cudaMemset(d_C.get(), 0, static_cast<size_t>(M) * N * sizeof(cutlass::bfloat16_t)), cudaSuccess);
  sm90_produce_matrix_pdl_kernel<ElementAB><<<M, 128>>>(d_A.get(), M, K, 0);
  sm90_produce_matrix_pdl_kernel<ElementAB><<<N, 128>>>(d_B.get(), N, K, 0);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  StrideA stride_A = cutlass::make_cute_packed_stride(StrideA{}, {M, K, 1});
  StrideB stride_B = cutlass::make_cute_packed_stride(StrideB{}, {N, K, 1});
  StrideC stride_C = cutlass::make_cute_packed_stride(StrideC{}, {M, N, 1});
  StrideD stride_D = cutlass::make_cute_packed_stride(StrideD{}, {M, N, 1});

  cutlass::KernelHardwareInfo hw_info;
  hw_info.device_id = 0;
  hw_info.sm_count = cutlass::KernelHardwareInfo::query_device_multiprocessor_count(0);

  cudaStream_t stream = nullptr;
  ASSERT_EQ(cudaStreamCreate(&stream), cudaSuccess);

  auto run_once = [&](cutlass::arch::PdlPrefetchOperand op, uint32_t stages, bool use_pdl,
                      uint8_t poison_byte, std::vector<uint16_t>& out_bits) {
    typename GemmT::Arguments args{
        cutlass::gemm::GemmUniversalMode::kGemm,
        {M, N, K, 1},
        {d_A.get(), stride_A, d_B.get(), stride_B, 4, op, stages},
        {{1.0f, 0.0f}, d_C.get(), stride_C, d_D.get(), stride_D},
        hw_info};

    GemmT gemm;
    ASSERT_EQ(gemm.can_implement(args), cutlass::Status::kSuccess);
    size_t ws_size = GemmT::get_workspace_size(args);
    cutlass::device_memory::allocation<uint8_t> ws(ws_size);
    ASSERT_EQ(gemm.initialize(args, ws.get(), stream), cutlass::Status::kSuccess);

    // Poison the predecessor-produced operand before launching predecessor + GEMM
    if (operand == cutlass::arch::PdlPrefetchOperand::OperandB) {
      sm90_poison_bytes_kernel<<<64, 256, 0, stream>>>(
          reinterpret_cast<uint8_t*>(d_A.get()), static_cast<size_t>(M) * K * sizeof(ElementAB), poison_byte);
      ASSERT_EQ(cudaMemsetAsync(d_D.get(), 0, static_cast<size_t>(M) * N * sizeof(uint16_t), stream), cudaSuccess);
      sm90_produce_matrix_pdl_kernel<ElementAB><<<M, 128, 0, stream>>>(d_A.get(), M, K, use_pdl ? 1 : 0);
    } else {
      sm90_poison_bytes_kernel<<<64, 256, 0, stream>>>(
          reinterpret_cast<uint8_t*>(d_B.get()), static_cast<size_t>(N) * K * sizeof(ElementAB), poison_byte);
      ASSERT_EQ(cudaMemsetAsync(d_D.get(), 0, static_cast<size_t>(M) * N * sizeof(uint16_t), stream), cudaSuccess);
      sm90_produce_matrix_pdl_kernel<ElementAB><<<N, 128, 0, stream>>>(d_B.get(), N, K, use_pdl ? 1 : 0);
    }

    ASSERT_EQ(gemm.run(stream, nullptr, use_pdl), cutlass::Status::kSuccess);
    ASSERT_EQ(cudaStreamSynchronize(stream), cudaSuccess);

    out_bits.resize(static_cast<size_t>(M) * N);
    ASSERT_EQ(cudaMemcpy(out_bits.data(), d_D.get(), out_bits.size() * sizeof(uint16_t), cudaMemcpyDeviceToHost),
              cudaSuccess);
  };

  std::vector<uint16_t> ref_bits;
  run_once(cutlass::arch::PdlPrefetchOperand::None, 0, false, 0x5Au, ref_bits);

  for (uint32_t stages : stage_configs) {
    std::vector<uint16_t> test_bits;
    run_once(operand, stages, true, 0xA5u, test_bits);
    ASSERT_EQ(ref_bits.size(), test_bits.size());
    for (size_t i = 0; i < ref_bits.size(); ++i) {
      ASSERT_EQ(ref_bits[i], test_bits[i])
          << "Mismatch at index " << i << " for stages=" << stages
          << " M=" << M << " N=" << N << " K=" << K;
    }
  }

  ASSERT_EQ(cudaStreamDestroy(stream), cudaSuccess);
}

using Sm90PingpongFP8Epi = typename cutlass::epilogue::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    Shape<_64, _128, _128>, Shape<_1, _1, _1>,
    cutlass::epilogue::collective::EpilogueTileAuto,
    float, float,
    cutlass::bfloat16_t, cutlass::layout::RowMajor, 8,
    cutlass::bfloat16_t, cutlass::layout::RowMajor, 8,
    cutlass::epilogue::TmaWarpSpecialized>::CollectiveOp;

using Sm90PingpongFP8Main = typename cutlass::gemm::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    cutlass::float_e4m3_t, cutlass::layout::RowMajor, 16,
    cutlass::float_e4m3_t, cutlass::layout::ColumnMajor, 16,
    float, Shape<_64, _128, _128>, Shape<_1, _1, _1>,
    cutlass::gemm::collective::StageCountAutoCarveout<static_cast<int>(sizeof(typename Sm90PingpongFP8Epi::SharedStorage))>,
    cutlass::gemm::KernelTmaWarpSpecializedPingpongFP8FastAccum>::CollectiveOp;

using GemmSm90PingpongFP8 = cutlass::gemm::device::GemmUniversalAdapter<
    cutlass::gemm::kernel::GemmUniversal<Shape<int, int, int, int>, Sm90PingpongFP8Main, Sm90PingpongFP8Epi>>;

using Sm90PingpongBF16Epi = typename cutlass::epilogue::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    Shape<_64, _128, _64>, Shape<_1, _1, _1>,
    cutlass::epilogue::collective::EpilogueTileAuto,
    float, float,
    cutlass::bfloat16_t, cutlass::layout::RowMajor, 8,
    cutlass::bfloat16_t, cutlass::layout::RowMajor, 8,
    cutlass::epilogue::TmaWarpSpecialized>::CollectiveOp;

using Sm90PingpongBF16Main = typename cutlass::gemm::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    cutlass::bfloat16_t, cutlass::layout::RowMajor, 8,
    cutlass::bfloat16_t, cutlass::layout::ColumnMajor, 8,
    float, Shape<_64, _128, _64>, Shape<_1, _1, _1>,
    cutlass::gemm::collective::StageCountAutoCarveout<static_cast<int>(sizeof(typename Sm90PingpongBF16Epi::SharedStorage))>,
    cutlass::gemm::KernelTmaWarpSpecializedPingpong>::CollectiveOp;

using GemmSm90PingpongBF16 = cutlass::gemm::device::GemmUniversalAdapter<
    cutlass::gemm::kernel::GemmUniversal<Shape<int, int, int, int>, Sm90PingpongBF16Main, Sm90PingpongBF16Epi>>;

using Sm90CoopFP8Epi = typename cutlass::epilogue::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    Shape<_128, _128, _128>, Shape<_2, _1, _1>,
    cutlass::epilogue::collective::EpilogueTileAuto,
    float, float,
    cutlass::bfloat16_t, cutlass::layout::RowMajor, 8,
    cutlass::bfloat16_t, cutlass::layout::RowMajor, 8,
    cutlass::epilogue::TmaWarpSpecializedCooperative>::CollectiveOp;

using Sm90CoopFP8Main = typename cutlass::gemm::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    cutlass::float_e4m3_t, cutlass::layout::RowMajor, 16,
    cutlass::float_e4m3_t, cutlass::layout::ColumnMajor, 16,
    float, Shape<_128, _128, _128>, Shape<_2, _1, _1>,
    cutlass::gemm::collective::StageCountAutoCarveout<static_cast<int>(sizeof(typename Sm90CoopFP8Epi::SharedStorage))>,
    cutlass::gemm::KernelTmaWarpSpecializedCooperativeFP8FastAccum>::CollectiveOp;

using GemmSm90CoopFP8 = cutlass::gemm::device::GemmUniversalAdapter<
    cutlass::gemm::kernel::GemmUniversal<Shape<int, int, int, int>, Sm90CoopFP8Main, Sm90CoopFP8Epi>>;

} // namespace test_sm90_pdl_prefetch
using namespace test_sm90_pdl_prefetch;

TEST(SM90_Device_Gemm_PdlPrefetch, PingpongFP8_OperandB_And_EdgeCases) {
  constexpr uint32_t kStages = GemmSm90PingpongFP8::GemmKernel::CollectiveMainloop::DispatchPolicy::Stages;
  // Standard K + edge cases: stages=0 (clamped to 1), stages=2, stages=Stages, stages>Stages
  verify_sm90_pdl_prefetch<GemmSm90PingpongFP8, cutlass::float_e4m3_t>(
      16, 512, 1024, cutlass::arch::PdlPrefetchOperand::OperandB, {0, 1, 2, kStages, kStages + 4});
  // Short K where k_tile_count (2) < pdl_prefetch_stages
  verify_sm90_pdl_prefetch<GemmSm90PingpongFP8, cutlass::float_e4m3_t>(
      16, 512, 256, cutlass::arch::PdlPrefetchOperand::OperandB, {1, 2, kStages});
}

TEST(SM90_Device_Gemm_PdlPrefetch, PingpongFP8_OperandA) {
  verify_sm90_pdl_prefetch<GemmSm90PingpongFP8, cutlass::float_e4m3_t>(
      256, 16, 1024, cutlass::arch::PdlPrefetchOperand::OperandA, {1, 2, 4});
}

TEST(SM90_Device_Gemm_PdlPrefetch, PingpongBF16_OperandB) {
  constexpr uint32_t kStages = GemmSm90PingpongBF16::GemmKernel::CollectiveMainloop::DispatchPolicy::Stages;
  verify_sm90_pdl_prefetch<GemmSm90PingpongBF16, cutlass::bfloat16_t>(
      16, 512, 1024, cutlass::arch::PdlPrefetchOperand::OperandB, {1, 2, kStages});
}

TEST(SM90_Device_Gemm_PdlPrefetch, CooperativeFP8_Cluster2x1_OperandB) {
  constexpr uint32_t kStages = GemmSm90CoopFP8::GemmKernel::CollectiveMainloop::DispatchPolicy::Stages;
  verify_sm90_pdl_prefetch<GemmSm90CoopFP8, cutlass::float_e4m3_t>(
      256, 512, 1024, cutlass::arch::PdlPrefetchOperand::OperandB, {1, 2, kStages});
}

#endif // defined(CUTLASS_ARCH_MMA_SM90_SUPPORTED)
