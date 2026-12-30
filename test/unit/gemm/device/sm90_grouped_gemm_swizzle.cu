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
// Standalone SM90 grouped GEMM regression. Build with -arch=sm_90a --expt-relaxed-constexpr.
#include <algorithm>
#include <exception>
#include <iostream>
#include <vector>

#include "cutlass/cutlass.h"
#include "cute/tensor.hpp"
#include "cutlass/gemm/group_array_problem_shape.hpp"
#include "cutlass/gemm/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/collective_builder.hpp"
#include "cutlass/gemm/device/gemm_universal_adapter.h"
#include "cutlass/gemm/kernel/gemm_universal.hpp"
#include "cutlass/util/device_memory.h"
#include "cutlass/util/packed_stride.hpp"

namespace {

using Element = cutlass::half_t;
using Row = cutlass::layout::RowMajor;
using Column = cutlass::layout::ColumnMajor;
using Shape = cute::Shape<int, int, int>;
using Tile = cute::Shape<cute::_128, cute::_128, cute::_64>;
using Cluster = cute::Shape<cute::_1, cute::_2, cute::_1>;

using Epilogue = cutlass::epilogue::collective::CollectiveBuilder<
  cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp, Tile, Cluster,
  cutlass::epilogue::collective::EpilogueTileAuto, float, float,
  Element, Column*, 8, Element, Column*, 8,
  cutlass::epilogue::PtrArrayTmaWarpSpecializedCooperative
>::CollectiveOp;

using Mainloop = cutlass::gemm::collective::CollectiveBuilder<
  cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
  Element, Row*, 8, Element, Column*, 8, float, Tile, Cluster,
  cutlass::gemm::collective::StageCountAutoCarveout<sizeof(Epilogue::SharedStorage)>,
  cutlass::gemm::KernelPtrArrayTmaWarpSpecializedCooperative
>::CollectiveOp;

using Kernel = cutlass::gemm::kernel::GemmUniversal<
  cutlass::gemm::GroupProblemShape<Shape>, Mainloop, Epilogue>;
using Gemm = cutlass::gemm::device::GemmUniversalAdapter<Kernel>;
using Raster = Kernel::TileScheduler::RasterOrderOptions;

constexpr int kUnwritten = 1;
constexpr int kFailure = 2;

template <class T>
cutlass::DeviceAllocation<T> upload(std::vector<T> const& values) {
  cutlass::DeviceAllocation<T> buffer(values.size());
  buffer.copy_from_host(values.data());
  return buffer;
}

int check(cutlass::KernelHardwareInfo hw, std::vector<Shape> shapes,
          int first_affected_along_m, int first_affected_along_n) {
  int const groups = int(shapes.size());
  std::vector<Kernel::InternalStrideA> stride_a;
  std::vector<Kernel::InternalStrideB> stride_b;
  std::vector<Kernel::InternalStrideD> stride_d;
  std::vector<Element> input;
  std::vector<Element> output;
  std::vector<int> offsets;
  for (auto const& shape : shapes) {
    auto [m, n, k] = shape;
    stride_a.push_back(cutlass::make_cute_packed_stride(Kernel::InternalStrideA{}, {m, k, 1}));
    stride_b.push_back(cutlass::make_cute_packed_stride(Kernel::InternalStrideB{}, {n, k, 1}));
    stride_d.push_back(cutlass::make_cute_packed_stride(Kernel::InternalStrideD{}, {m, n, 1}));
    input.resize(std::max(input.size(), size_t(std::max(m, n) * k)), Element(1));
    offsets.push_back(int(output.size()));
    output.resize(output.size() + m * n, Element(0));
  }

  // Both read-only operands use the same buffer sized for the largest matrix.
  auto ones = upload(input);
  auto c = upload(output);
  cutlass::DeviceAllocation<Element> d(output.size());
  std::vector<Element const*> sources;
  std::vector<Element*> destinations;
  for (int offset : offsets) {
    sources.push_back(c.get() + offset);
    destinations.push_back(d.get() + offset);
  }
  auto ptr_ab = upload(std::vector<Element const*>(groups, ones.get()));
  auto ptr_c = upload(sources);
  auto ptr_d = upload(destinations);
  auto lda = upload(stride_a);
  auto ldb = upload(stride_b);
  auto ldd = upload(stride_d);
  auto problems = upload(shapes);

  int result = 0;
  for (bool host : {false, true}) {
    for (auto raster : {Raster::AlongM, Raster::AlongN}) {
      int const first_affected = raster == Raster::AlongM ? first_affected_along_m : first_affected_along_n;
      for (int swizzle : {1, 2, 4, 8}) {
        // Reset every element so no previous launch can hide a missed tile.
        std::fill(output.begin(), output.end(), Element(-1));
        d.copy_from_host(output.data());
        Gemm::Arguments args{
          cutlass::gemm::GemmUniversalMode::kGrouped,
          {groups, problems.get(), host ? shapes.data() : nullptr},
          {ptr_ab.get(), lda.get(), ptr_ab.get(), ldb.get()},
          {{1.0f, 0.0f}, ptr_c.get(), ldd.get(), ptr_d.get(), ldd.get()},
          hw, {swizzle, raster}
        };
        Gemm gemm;
        cutlass::DeviceAllocation<uint8_t> workspace(Gemm::get_workspace_size(args));
        if (gemm.can_implement(args) != cutlass::Status::kSuccess ||
            gemm.initialize(args, workspace.get()) != cutlass::Status::kSuccess ||
            gemm.run() != cutlass::Status::kSuccess ||
            cudaDeviceSynchronize() != cudaSuccess) {
          std::cerr << "Grouped GEMM execution failed\n";
          return kFailure;
        }
        d.copy_to_host(output.data());
        for (int g = 0; g < groups; ++g) {
          auto [m, n, k] = shapes[g];
          bool reported = false;
          for (int i = 0; i < m * n; ++i) {
            float value = float(output[offsets[g] + i]);
            if (value == k) {
              continue;
            }
            bool unwritten = host && swizzle >= first_affected && value == -1;
            if (!reported || !unwritten) {
              std::cerr << "first_m=" << cute::get<0>(shapes.front())
                        << " first_n=" << cute::get<1>(shapes.front()) << " group=" << g
                        << " host=" << host << " raster=" << (raster == Raster::AlongM ? 'M' : 'N')
                        << " swizzle=" << swizzle << " D(" << i % m << ',' << i / m
                        << ")=" << value << " expected=" << k << '\n';
              reported = true;
            }
            if (!unwritten) {
              return kFailure;
            }
            result = kUnwritten;
          }
        }
      }
    }
  }
  return result;
}

} // namespace

int main() {
  int device;
  cudaDeviceProp props{};
  cudaError_t status = cudaGetDevice(&device);
  if (status == cudaSuccess) {
    status = cudaGetDeviceProperties(&props, device);
  }
  if (status != cudaSuccess) {
    std::cerr << "Device query failed: " << cudaGetErrorString(status) << '\n';
    return kFailure;
  }
  if (props.major != 9 || props.minor != 0 || !props.clusterLaunch) {
    std::cerr << "Requires compute capability 9.0 with cluster launch support\n";
    return kFailure;
  }

  try {
    auto hw = cutlass::KernelHardwareInfo::make_kernel_hardware_info<Kernel>(device);
    if (hw.sm_count <= 0 || hw.max_active_clusters <= 0) {
      std::cerr << "Unable to determine SM count or cluster occupancy\n";
      return kFailure;
    }
    // At swizzle 2, tile (2, 2) reaches the host cutoff of 12 only for AlongN.
    int result = check(hw, {{384, 384, 64}}, 4, 2);
    if (result == kFailure) {
      return result;
    }
    result = std::max(result, check(hw, {{768, 384, 256}, {256, 512, 128}}, 4, 4));
    if (result == kFailure) {
      return result;
    }
    // Six CTAs per axis enable swizzle 8. Even swizzle 2 pads N from six to eight.
    return std::max(result, check(hw, {{768, 768, 64}, {256, 512, 128}}, 2, 2));
  }
  catch (cutlass::cuda_exception const& error) {
    std::cerr << "CUDA allocation or copy failed: " << cudaGetErrorString(error.cudaError()) << '\n';
    return kFailure;
  }
  catch (std::exception const& error) {
    std::cerr << "Grouped GEMM test failed: " << error.what() << '\n';
    return kFailure;
  }
}
