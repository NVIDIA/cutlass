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
    \brief Tests the mixed TMA/cp.async GEMMs when K is not a multiple of the tile's K

    B is loaded with cp.async. NaNs are placed right after B in memory, so a load that runs past the
    end of B shows up in D: A is zero there, and 0 * NaN = NaN.
*/

#include <cmath>
#include <vector>

#include "cutlass/cutlass.h"
#include "cute/tensor.hpp"

#include "cutlass/numeric_types.h"

#include "cutlass/gemm/device/gemm_universal_adapter.h"
#include "cutlass/gemm/kernel/gemm_universal.hpp"
#include "cutlass/gemm/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/collective_builder.hpp"
#include "cutlass/detail/sm100_blockscaled_layout.hpp"

#include "../../common/cutlass_unit_test.h"

#include "cutlass/util/device_memory.h"
#include "cutlass/util/packed_stride.hpp"

using namespace cute;

#if defined(CUTLASS_ARCH_MMA_SM100_SUPPORTED)

namespace {

template <class T>
void to_device(cutlass::DeviceAllocation<T>& dst, std::vector<T> const& src) {
  dst.reset(src.size());
  ASSERT_EQ(cudaMemcpy(dst.get(), src.data(), src.size() * sizeof(T), cudaMemcpyHostToDevice), cudaSuccess);
}

template <bool IsBlockScaled, class MainloopSchedule, class MmaTileShape>
void test_k_residue(int M, int N, int K) {
  SCOPED_TRACE(::testing::Message() << "M=" << M << " N=" << N << " K=" << K);

  using Element = cutlass::float_e4m3_t;
  using ElementSF = cutlass::float_ue8m0_t;
  using ElementInput = conditional_t<IsBlockScaled, cutlass::mx_float8_t<Element>, Element>;
  using OpClass = conditional_t<IsBlockScaled, cutlass::arch::OpClassBlockScaledTensorOp, cutlass::arch::OpClassTensorOp>;
  using LayoutA = cutlass::layout::RowMajor;
  using LayoutB = cutlass::layout::ColumnMajor;
  using LayoutD = cutlass::layout::ColumnMajor;
  using ClusterShape = Shape<_1,_1,_1>;

  using CollectiveEpilogue = typename cutlass::epilogue::collective::CollectiveBuilder<
      cutlass::arch::Sm100, OpClass,
      MmaTileShape, ClusterShape,
      cutlass::epilogue::collective::EpilogueTileAuto,
      float, float,
      void, LayoutD, 4,
      float, LayoutD, 4,
      cutlass::epilogue::collective::EpilogueScheduleAuto
    >::CollectiveOp;

  using CollectiveMainloop = typename cutlass::gemm::collective::CollectiveBuilder<
      cutlass::arch::Sm100, OpClass,
      ElementInput, LayoutA, 16,
      ElementInput, LayoutB, 16,
      float,
      MmaTileShape, ClusterShape,
      cutlass::gemm::collective::StageCountAutoCarveout<static_cast<int>(sizeof(typename CollectiveEpilogue::SharedStorage))>,
      MainloopSchedule
    >::CollectiveOp;

  using GemmKernel = cutlass::gemm::kernel::GemmUniversal<
      Shape<int,int,int,int>,
      CollectiveMainloop,
      CollectiveEpilogue>;
  using Gemm = cutlass::gemm::device::GemmUniversalAdapter<GemmKernel>;

  // Small integers, so that every result is exact
  std::vector<Element> host_A(size_t(M) * K);
  std::vector<Element> host_B(size_t(N) * K);
  for (size_t i = 0; i < host_A.size(); ++i) { host_A[i] = Element(float(int(i * 7 % 5) - 2)); }
  for (size_t i = 0; i < host_B.size(); ++i) { host_B[i] = Element(float(int(i * 11 % 5) - 2)); }

  std::vector<float> reference(size_t(M) * N, 0.f);
  cutlass::DeviceAllocation<Element> device_A, device_B;
  cutlass::DeviceAllocation<ElementSF> device_SFA, device_SFB;
  cutlass::DeviceAllocation<float> device_D(reference.size());

  // The kernel only takes a packed B
  std::vector<Element> host_B_then_nan = host_B;
  host_B_then_nan.resize(host_B.size() + 256, cutlass::platform::numeric_limits<Element>::quiet_NaN());

  to_device(device_A, host_A);
  to_device(device_B, host_B_then_nan);

  auto stride_D = cutlass::make_cute_packed_stride(typename GemmKernel::StrideD{}, make_shape(M, N, 1));

  typename Gemm::Arguments arguments{};
  arguments.mode = cutlass::gemm::GemmUniversalMode::kGemm;
  arguments.problem_shape = {M, N, K, 1};
  arguments.mainloop.ptr_A = device_A.get();
  arguments.mainloop.ptr_B = device_B.get();
  arguments.epilogue.ptr_D = device_D.get();
  arguments.epilogue.dD = stride_D;

  auto compute_reference = [&](auto const& scale) {
    for (int n = 0; n < N; ++n) {
      for (int m = 0; m < M; ++m) {
        float sum = 0.f;
        for (int k = 0; k < K; ++k) {
          sum += float(host_A[size_t(m) * K + k]) * float(host_B[size_t(n) * K + k]) * scale(m, n, k);
        }
        reference[size_t(n) * M + m] = sum;
      }
    }
  };

  if constexpr (IsBlockScaled) {
    using BlkScaledConfig = typename CollectiveMainloop::Sm1xxBlkScaledConfig;
    auto layout_SFA = BlkScaledConfig::tile_atom_to_shape_SFA(make_shape(M, N, K, 1));
    auto layout_SFB = BlkScaledConfig::tile_atom_to_shape_SFB(make_shape(M, N, K, 1));
    std::vector<ElementSF> host_SFA(size(filter_zeros(layout_SFA)));
    std::vector<ElementSF> host_SFB(size(filter_zeros(layout_SFB)));
    for (size_t i = 0; i < host_SFA.size(); ++i) { host_SFA[i] = ElementSF(float(1 << (i % 3))); }
    for (size_t i = 0; i < host_SFB.size(); ++i) { host_SFB[i] = ElementSF(float(1 << (i % 2))); }
    to_device(device_SFA, host_SFA);
    to_device(device_SFB, host_SFB);
    arguments.mainloop.ptr_SFA = device_SFA.get();
    arguments.mainloop.ptr_SFB = device_SFB.get();
    Tensor sfa = make_tensor(host_SFA.data(), layout_SFA);
    Tensor sfb = make_tensor(host_SFB.data(), layout_SFB);
    compute_reference([&](int m, int n, int k) { return float(sfa(m, k, 0)) * float(sfb(n, k, 0)); });
  }
  else {
    compute_reference([](int, int, int) { return 1.f; });
  }

  Gemm gemm;
  ASSERT_EQ(gemm.can_implement(arguments), cutlass::Status::kSuccess);
  cutlass::DeviceAllocation<uint8_t> workspace(Gemm::get_workspace_size(arguments));
  ASSERT_EQ(gemm.initialize(arguments, workspace.get()), cutlass::Status::kSuccess);
  ASSERT_EQ(gemm.run(), cutlass::Status::kSuccess);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  std::vector<float> host_D(reference.size());
  ASSERT_EQ(cudaMemcpy(host_D.data(), device_D.get(), host_D.size() * sizeof(float), cudaMemcpyDeviceToHost), cudaSuccess);

  int num_nan = 0;
  int num_wrong = 0;
  for (size_t i = 0; i < reference.size(); ++i) {
    if (std::isnan(host_D[i])) { ++num_nan; }
    else if (host_D[i] != reference[i]) { ++num_wrong; }
  }
  EXPECT_EQ(num_nan, 0) << "B was read past its end";
  EXPECT_EQ(num_wrong, 0);
}

} // namespace

TEST(SM100Only_Device_Gemm_e4m3t_e4m3n_f32n_mixed_tma_cpasync_1sm, k_residue) {
  auto run = test_k_residue<false, cutlass::gemm::KernelMixedTmaCpAsyncWarpSpecialized1SmSm100, Shape<_128,_16,_128>>;
  run(128, 32, 256);  // no residue
  run(128, 32, 144);  // residue in the second k tile
  run(128, 24, 272);  // residue in the third k tile
  run(128, 24,  16);  // only a partial k tile
  run(256, 40, 368);  // residue is most of the tile
}

TEST(SM100Only_Device_Gemm_mxe4m3t_mxe4m3n_f32n_mixed_tma_cpasync_1sm, k_residue) {
  auto run = test_k_residue<true, cutlass::gemm::KernelMixedTmaCpAsyncWarpSpecialized1SmBlockScaledSm100, Shape<_128,_128,_128>>;
  run(128, 128, 256);  // no residue
  run(128, 128, 160);  // residue in the second k tile
  run(128,  64,  32);  // only a partial k tile
  run(256, 160, 352);  // residue is most of the tile
}

#endif // defined(CUTLASS_ARCH_MMA_SM100_SUPPORTED)
