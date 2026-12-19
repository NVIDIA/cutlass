/***************************************************************************************************
 * Copyright (c) 2023 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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
// Standalone SM90a regression for per-chunk scales in pointer-array GEMM.
#include <cstdio>
#include <exception>
#include <vector>

#include "cutlass/gemm/group_array_problem_shape.hpp"
#include "cutlass/gemm/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/collective_builder.hpp"
#include "cutlass/gemm/device/gemm_universal_adapter.h"
#include "cutlass/gemm/kernel/gemm_universal.hpp"
#include "cutlass/util/device_memory.h"
#include "cutlass/util/packed_stride.hpp"

namespace {
namespace gemm = cutlass::gemm;
namespace epi = cutlass::epilogue;
using Quant = cutlass::int4b_t;
using Scalar = cutlass::bfloat16_t;
using Tile = cute::Shape<cute::_128, cute::_128, cute::_64>;
using Cluster = cute::Shape<cute::_1, cute::_1, cute::_1>;
using MNK = cute::Shape<int, int, int>;

constexpr int kMismatch = 1;
constexpr int kFailure = 2;

void check_cuda(cudaError_t status, char const* operation) {
  if (status != cudaSuccess) {
    throw cutlass::cuda_exception(operation, status);
  }
}

bool check(cutlass::Status status, char const* operation) {
  if (status != cutlass::Status::kSuccess) {
    std::fprintf(stderr, "%s failed: %s\n", operation, cutlassGetStatusString(status));
    return false;
  }
  return true;
}

template <class T>
cutlass::DeviceAllocation<T> upload(std::vector<T> const& values) {
  cutlass::DeviceAllocation<T> data(values.size());
  data.copy_from_host(values.data());
  return data;
}

template <bool Grouped>
int run_case(cudaDeviceProp const& device, int chunk, int ld_scale, int batches = 1) {
  using Row = cute::conditional_t<Grouped, cutlass::layout::RowMajor*, cutlass::layout::RowMajor>;
  using Col = cute::conditional_t<Grouped, cutlass::layout::ColumnMajor*, cutlass::layout::ColumnMajor>;
  using Problem = cute::conditional_t<Grouped, gemm::GroupProblemShape<MNK>,
                                     gemm::ArrayProblemShape<cute::Shape<int, int, int, int>>>;
  using Epilogue = typename epi::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp, Tile, Cluster,
      epi::collective::EpilogueTileAuto, float, float, float, Row, 4, float, Row, 4,
      epi::PtrArrayTmaWarpSpecializedCooperative>::CollectiveOp;
  using Mainloop = typename gemm::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
      cute::tuple<Quant, Scalar>, Row, 32, Scalar, Col, 8, float, Tile, Cluster,
      gemm::collective::StageCountAutoCarveout<sizeof(typename Epilogue::SharedStorage)>,
      gemm::KernelPtrArrayTmaWarpSpecializedCooperative>::CollectiveOp;
  using Kernel = gemm::kernel::GemmUniversal<Problem, Mainloop, Epilogue>;
  using Gemm = gemm::device::GemmUniversalAdapter<Kernel>;

  if (device.sharedMemPerBlockOptin < Kernel::SharedStorageSize) {
    std::fprintf(stderr, "Insufficient shared memory for GEMM\n");
    return kFailure;
  }

  constexpr int M = 128, N = 128, K = 256;
  int columns = K / chunk;
  int scale_size = columns * ld_scale;
  std::vector<Scalar> scales(batches * scale_size, Scalar(-1.f));
  std::vector<float> output(batches * M * N, 0.f);
  // Both inputs are ones. Each byte of A holds two signed int4 values.
  auto a = upload(std::vector<uint8_t>(batches * M * K / 2, 0x11));
  auto b = upload(std::vector<Scalar>(batches * N * K, Scalar(1.f)));
  auto c = upload(output);
  auto d = upload(output);
  cutlass::DeviceAllocation<Scalar> s(scales.size());
  std::vector<Quant const*> a_ptrs;
  std::vector<Scalar const*> b_ptrs, s_ptrs;
  std::vector<float const*> c_ptrs;
  std::vector<float*> d_ptrs;
  for (int i = 0; i < batches; ++i) {
    for (int col = 0; col < columns; ++col) {
      for (int m = 0; m < M; ++m) {
        scales[i * scale_size + col * ld_scale + m] = Scalar(float(1 + 4 * i + col + m % 3));
      }
    }
    a_ptrs.push_back(reinterpret_cast<Quant const*>(a.get() + i * M * K / 2));
    b_ptrs.push_back(b.get() + i * N * K);
    s_ptrs.push_back(s.get() + i * scale_size);
    c_ptrs.push_back(c.get() + i * M * N);
    d_ptrs.push_back(d.get() + i * M * N);
  }
  s.copy_from_host(scales.data());
  auto ptr_a = upload(a_ptrs);
  auto ptr_b = upload(b_ptrs);
  auto ptr_s = upload(s_ptrs);
  auto ptr_c = upload(c_ptrs);
  auto ptr_d = upload(d_ptrs);
  using StrideScale = typename Mainloop::StrideScale;
  auto ds = upload(std::vector<StrideScale>(batches, StrideScale{cute::_1{}, ld_scale, 0}));
  auto da = cutlass::make_cute_packed_stride(typename Kernel::InternalStrideA{}, {M, K, 1});
  auto db = cutlass::make_cute_packed_stride(typename Kernel::InternalStrideB{}, {N, K, 1});
  auto dc = cutlass::make_cute_packed_stride(typename Kernel::InternalStrideC{}, {M, N, 1});

  typename Gemm::Arguments args{};
  cutlass::DeviceAllocation<MNK> shapes;
  cutlass::DeviceAllocation<decltype(da)> group_da;
  cutlass::DeviceAllocation<decltype(db)> group_db;
  cutlass::DeviceAllocation<decltype(dc)> group_dc;
  if constexpr (Grouped) {
    shapes = upload(std::vector<MNK>(batches, MNK{M, N, K}));
    group_da = upload(std::vector<decltype(da)>(batches, da));
    group_db = upload(std::vector<decltype(db)>(batches, db));
    group_dc = upload(std::vector<decltype(dc)>(batches, dc));
    args.mode = gemm::GemmUniversalMode::kGrouped;
    // Stride arrays reside on device, so use device-only problem shapes.
    args.problem_shape = {batches, shapes.get(), nullptr};
    args.mainloop = {ptr_a.get(), group_da.get(), ptr_b.get(), group_db.get(), ptr_s.get(), ds.get(), chunk};
    args.epilogue = {{1.f, 0.f}, ptr_c.get(), group_dc.get(), ptr_d.get(), group_dc.get()};
  }
  else {
    args.mode = gemm::GemmUniversalMode::kArray;
    args.problem_shape = Problem{{M, N, K, batches}};
    args.mainloop = {ptr_a.get(), da, ptr_b.get(), db, ptr_s.get(), ds.get(), chunk};
    args.epilogue = {{1.f, 0.f}, ptr_c.get(), dc, ptr_d.get(), dc};
  }
  args.hw_info.sm_count = device.multiProcessorCount;
  Gemm op;
  if (!check(op.can_implement(args), "can_implement")) {
    return kFailure;
  }
  cutlass::DeviceAllocation<uint8_t> workspace(Gemm::get_workspace_size(args));
  if (!check(op.initialize(args, workspace.get()), "initialize") || !check(op.run(), "run")) {
    return kFailure;
  }
  check_cuda(cudaDeviceSynchronize(), "GEMM synchronization");
  d.copy_to_host(output.data());

  int mismatches = 0;
  for (int i = 0; i < batches; ++i) {
    for (int m = 0; m < M; ++m) {
      float expected = 0.f;
      for (int k = 0; k < K; ++k) {
        expected += float(scales[i * scale_size + (k / chunk) * ld_scale + m]);
      }
      for (int n = 0; n < N; ++n) {
        float actual = output[(i * M + m) * N + n];
        if (actual != expected && mismatches++ == 0) {
          std::printf("batch %d D[%d,%d] = %g, expected %g\n", i, m, n, actual, expected);
        }
      }
    }
  }
  std::printf("%s batches=%d chunk=%d ld_scale=%d mismatches=%d\n",
              Grouped ? "kGrouped" : "kArray", batches, chunk, ld_scale, mismatches);
  if (mismatches == 0) {
    return 0;
  }
  return Grouped || columns == 1 ? kFailure : kMismatch;
}
} // namespace

int main() try {
  int id;
  cudaDeviceProp device{};
  check_cuda(cudaGetDevice(&id), "cudaGetDevice");
  check_cuda(cudaGetDeviceProperties(&device, id), "cudaGetDeviceProperties");
  if (device.major != 9 || device.minor != 0 || device.multiProcessorCount <= 0) {
    std::fprintf(stderr, "Requires an SM90 device\n");
    return kFailure;
  }

  // A failed control or runtime error takes priority over a numerical regression.
  int result = 0;
  for (int status : {run_case<false>(device, 256, 128),
                     run_case<true>(device, 128, 144),
                     run_case<false>(device, 128, 128),
                     run_case<false>(device, 128, 144),
                     run_case<false>(device, 128, 144, 2)}) {
    if (status > result) {
      result = status;
    }
  }
  return result;
}
catch (cutlass::cuda_exception const& error) {
  std::fprintf(stderr, "CUDA error %d: %s\n", int(error.cudaError()), cudaGetErrorString(error.cudaError()));
  return kFailure;
}
catch (std::exception const& error) {
  std::fprintf(stderr, "Test error: %s\n", error.what());
  return kFailure;
}
