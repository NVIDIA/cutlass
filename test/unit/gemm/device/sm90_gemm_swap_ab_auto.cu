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
// Check that SM90 SwapAB preserves the caller's C and D coordinates.
#include <cstdio>
#include <stdexcept>
#include <type_traits>
#include <vector>

#include "cutlass/gemm/device/gemm_universal_adapter.h"
#include "cutlass/gemm/kernel/gemm_universal.hpp"
#include "cutlass/gemm/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/collective_builder.hpp"
#include "cutlass/epilogue/thread/activation.h"
#include "cutlass/util/device_memory.h"
#include "cutlass/util/packed_stride.hpp"

#include "../../common/cutlass_unit_test.h"

#if defined(CUTLASS_ARCH_MMA_SM90_SUPPORTED)
namespace {
namespace gemm = cutlass::gemm;
namespace ep = cutlass::epilogue;
using Row = cutlass::layout::RowMajor;
using Column = cutlass::layout::ColumnMajor;
using Auto = ep::collective::EpilogueScheduleAuto;
using Pingpong = gemm::KernelTmaWarpSpecializedPingpong;
using Cooperative = gemm::KernelTmaWarpSpecializedCooperative;
using Linear = ep::fusion::LinearCombination<float, float>;
using Relu = ep::fusion::LinCombEltAct<ep::thread::ReLu, float, float>;

void require_cuda(cudaError_t result) {
  if (result != cudaSuccess) {
    throw std::runtime_error(cudaGetErrorString(result));
  }
}

void require_success(cutlass::Status status) {
  if (status != cutlass::Status::kSuccess) {
    throw std::runtime_error(cutlassGetStatusString(status));
  }
}

template<class Input, class LayoutB, class Schedule,
         class MainSchedule = gemm::collective::KernelScheduleAuto, class Fusion = Linear>
bool check(int n, cudaDeviceProp const& props, char const* label, float beta = 0, bool in_place = false) {
  constexpr bool cooperative = std::is_same_v<MainSchedule, Cooperative>;
  using Tile = cute::Shape<cute::Int<cooperative ? 128 : 64>, cute::_128, cute::_32>;
  using Cluster = cute::Shape<cute::_1, cute::_1, cute::_1>;
  using Epilogue = typename ep::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp, Tile, Cluster,
      ep::collective::EpilogueTileAuto, float, float, float, Column, 4, float, Column, 4,
      Schedule, Fusion>::CollectiveOp;
  using Mainloop = typename gemm::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
      Input, Row, 4, Input, LayoutB, 4, float, Tile, Cluster,
      gemm::collective::StageCountAutoCarveout<sizeof(typename Epilogue::SharedStorage)>,
      MainSchedule>::CollectiveOp;
  using Kernel = gemm::kernel::GemmUniversal<cute::Shape<int, int, int, int>, Mainloop, Epilogue>;
  using Gemm = gemm::device::GemmUniversalAdapter<Kernel>;

  constexpr int m = 128, k = 64;
  constexpr bool row_b = std::is_same_v<LayoutB, Row>;
  static_assert(gemm::kernel::detail::Has_SwapAB_v<Mainloop> == row_b);
  std::printf("%s B=%s %s %dx%dx%d beta=%g %s\n", std::is_same_v<Input, float> ? "f32" : "tf32",
              row_b ? "row" : "column", label, m, n, k, beta, in_place ? "in-place" : "separate");
  if (Kernel::SharedStorageSize > props.sharedMemPerBlockOptin) {
    throw std::runtime_error("Insufficient per-block shared memory");
  }

  auto offset_b = [=](int p, int j) { return row_b ? p * n + j : j * k + p; };
  std::vector<Input> a(m * k), b(k * n);
  for (int i = 0; i < m * k; ++i) {
    a[i] = Input((i * 11 + i / 13) % 9 - 4);
  }
  for (int p = 0; p < k; ++p) {
    for (int j = 0; j < n; ++j) {
      b[offset_b(p, j)] = Input((p * 7 + j * 3 + j / 5) % 11 - 5);
    }
  }

  // n >= m. Both m x n and n x m accesses fit without aliasing. Use distinct
  // aligned pitches for nonzero beta so substituting D's stride for C's is visible.
  int ldd = n;
  int ldc = in_place || beta == 0 ? ldd : n + 16;
  constexpr float sentinel = -9999.f;
  std::vector<float> c(ldc * n, sentinel), d(ldd * n, sentinel);
  if (beta != 0) {
    for (int j = 0; j < n; ++j) {
      for (int i = 0; i < m; ++i) {
        c[j * ldc + i] = float((i * 13 + j * 7 + j / 3) % 37 - 18);
      }
    }
  }
  cutlass::DeviceAllocation<Input> da(a.size()), db(b.size());
  cutlass::DeviceAllocation<float> dc(c.size()), dd(d.size());
  da.copy_from_host(a.data());
  db.copy_from_host(b.data());
  dc.copy_from_host(c.data());
  dd.copy_from_host(in_place ? c.data() : d.data());

  auto sa = cutlass::make_cute_packed_stride(typename Kernel::StrideA{}, cute::make_shape(m, k, 1));
  auto sb = cutlass::make_cute_packed_stride(typename Kernel::StrideB{}, cute::make_shape(n, k, 1));
  auto sc = cutlass::make_cute_packed_stride(typename Kernel::StrideC{}, cute::make_shape(ldc, n, 1));
  auto sd = cutlass::make_cute_packed_stride(typename Kernel::StrideD{}, cute::make_shape(ldd, n, 1));
  typename Gemm::Arguments args{
      gemm::GemmUniversalMode::kGemm, {m, n, k, 1},
      {da.get(), sa, db.get(), sb}, {{1.f, beta}, in_place ? dd.get() : dc.get(), sc, dd.get(), sd}};
  args.hw_info.sm_count = props.multiProcessorCount;
  require_cuda(cudaGetDevice(&args.hw_info.device_id));
  Gemm op;
  require_success(op.can_implement(args));
  cutlass::DeviceAllocation<uint8_t> workspace;
  if (auto bytes = op.get_workspace_size(args)) {
    workspace.reset(bytes);
  }
  require_success(op.initialize(args, workspace.get()));
  require_success(op.run());
  require_cuda(cudaDeviceSynchronize());
  dd.copy_to_host(d.data());
  if (!in_place) {
    std::vector<float> after(c.size());
    dc.copy_to_host(after.data());
    if (after != c) {
      throw std::runtime_error("Source C or its padding was modified");
    }
  }

  // All integer products and partial sums are exactly representable.
  int errors = 0;
  for (int j = 0; j < n; ++j) {
    for (int i = 0; i < ldd; ++i) {
      float expected = sentinel;
      if (i < m) {
        expected = beta * c[j * ldc + i];
        for (int p = 0; p < k; ++p) {
          expected += float(a[i * k + p]) * float(b[offset_b(p, j)]);
        }
        if constexpr (std::is_same_v<Fusion, Relu>) {
          expected = expected < 0 ? 0 : expected;
        }
      }
      if (d[j * ldd + i] != expected && ++errors == 1) {
        std::printf("D(%d,%d)=%g expected %g ", i, j, d[j * ldd + i], expected);
      }
    }
  }
  std::printf("mismatches=%d\n", errors);
  return errors == 0;
}

template<class Input>
bool run_cases(cudaDeviceProp const& props) {
  bool passed = true;
  for (int n : {128, 256}) {
    for (float beta : {0.f, 2.f}) {
      bool controls = check<Input, Row, gemm::EpilogueTransposed>(n, props, "auto/transposed", beta);
      controls &= check<Input, Column, Auto>(n, props, "auto/auto", beta);
      controls &= check<Input, Row, gemm::EpilogueTransposed, Cooperative>(
          n, props, "cooperative/transposed", beta);
      controls &= check<Input, Column, ep::TmaWarpSpecialized, Pingpong, Relu>(
          n, props, "pingpong/TMA/ReLU", beta);
      if (!controls) {
        throw std::runtime_error("Control GEMM mismatch");
      }

      passed &= check<Input, Row, Auto>(n, props, "auto/auto", beta);
      passed &= check<Input, Row, Auto>(n, props, "auto/auto", beta, true);
      passed &= check<Input, Row, ep::NoSmemWarpSpecialized, Pingpong>(
          n, props, "pingpong/no-smem", beta);
      passed &= check<Input, Row, ep::TmaWarpSpecialized, Pingpong>(n, props, "pingpong/TMA", beta);
      passed &= check<Input, Row, Auto, Cooperative>(n, props, "cooperative/auto", beta);
      passed &= check<Input, Row, ep::TmaWarpSpecializedCooperative, Cooperative>(
          n, props, "cooperative/TMA", beta);
      passed &= check<Input, Row, ep::TmaWarpSpecialized, Pingpong, Relu>(
          n, props, "pingpong/TMA/ReLU", beta);
      passed &= check<Input, Row, ep::TmaWarpSpecializedCooperative, Cooperative, Relu>(
          n, props, "cooperative/TMA/ReLU", beta);
    }
  }
  return passed;
}

int run_regression() {
  try {
    int device;
    cudaDeviceProp props{};
    require_cuda(cudaGetDevice(&device));
    require_cuda(cudaGetDeviceProperties(&props, device));
    if (props.major != 9 || props.minor != 0 || props.multiProcessorCount <= 0) {
      throw std::runtime_error("Requires an SM90a device");
    }
    bool passed = run_cases<float>(props);
    passed &= run_cases<cutlass::tfloat32_t>(props);
    return passed ? 0 : 1;
  }
  catch (cutlass::cuda_exception const& error) {
    std::fprintf(stderr, "CUDA failure: %s\n", cudaGetErrorString(error.cudaError()));
  }
  catch (std::exception const& error) {
    std::fprintf(stderr, "Test failure: %s\n", error.what());
  }
  return 2;
}
} // namespace

TEST(SM90_Device_Gemm_SwapAB, FP32_TF32) {
  EXPECT_EQ(0, run_regression());
}

#endif // CUTLASS_ARCH_MMA_SM90_SUPPORTED
