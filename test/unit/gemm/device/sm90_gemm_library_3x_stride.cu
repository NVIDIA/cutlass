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

// Standalone SM90a regression for independent C and D strides in the library adapter.
#include <cstdio>
#include <exception>
#include <vector>

#include "cutlass/gemm/device/gemm_universal_adapter.h"
#include "cutlass/gemm/kernel/gemm_universal.hpp"
#include "cutlass/gemm/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/collective_builder.hpp"
#include "cutlass/util/device_memory.h"
#include "../../../../tools/library/src/gemm_operation_3x.hpp"

namespace {

namespace epi = cutlass::epilogue::collective;
namespace mainloop = cutlass::gemm::collective;
using Element = cutlass::half_t;
using Row = cutlass::layout::RowMajor;
using Tile = cute::Shape<cute::_128, cute::_128, cute::_64>;
using Cluster = cute::Shape<cute::_1, cute::_1, cute::_1>;
using Epilogue = epi::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp, Tile, Cluster,
    epi::EpilogueTileAuto, float, float, Element, Row, 8, Element, Row, 8,
    epi::EpilogueScheduleAuto>::CollectiveOp;
using Mainloop = mainloop::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    Element, Row, 8, Element, cutlass::layout::ColumnMajor, 8, float, Tile, Cluster,
    mainloop::StageCountAutoCarveout<sizeof(Epilogue::SharedStorage)>,
    mainloop::KernelScheduleAuto>::CollectiveOp;
using Gemm = cutlass::gemm::device::GemmUniversalAdapter<
    cutlass::gemm::kernel::GemmUniversal<cute::Shape<int, int, int, int>, Mainloop, Epilogue>>;

enum Result { kPass = 0, kStrideMismatch = 1, kFailure = 2 };

constexpr int m = 64, n = 128, k = 64;
constexpr int ldc = n, batch_stride_c = m * ldc;

void check_cuda(cudaError_t status, char const* operation) {
  if (status != cudaSuccess) {
    std::fprintf(stderr, "%s failed\n", operation);
    throw cutlass::cuda_exception(operation, status);
  }
}

Result check(int batches, int ldd, int batch_stride_d, int sm_count) {
  std::printf("batches=%d ldd=%d batch_stride_D=%d\n", batches, ldd, batch_stride_d);
  // D includes the full final pitch and covers both possible write layouts.
  if (ldd < ldc || batch_stride_d < m * ldd) {
    std::fprintf(stderr, "Invalid test dimensions\n");
    return kFailure;
  }
  Element const sentinel(-1);
  std::vector<Element> a(batches * m * k, Element(2));
  std::vector<Element> b(batches * n * k, Element(1));
  std::vector<Element> c(batches * batch_stride_c);
  std::vector<Element> expected(batches * batch_stride_d, sentinel);
  std::vector<Element> packed(expected.size(), sentinel);
  std::vector<Element> actual(expected.size(), sentinel);

  // A * B contributes 2*k. C distinguishes rows and batches with exact FP16 integers.
  for (int l = 0; l < batches; ++l) {
    for (int i = 0; i < m; ++i) {
      int value = l * m + i;
      for (int j = 0; j < n; ++j) {
        int offset = l * batch_stride_c + i * ldc + j;
        c[offset] = Element(value);
        packed[offset] = Element(2 * k + value);
        expected[l * batch_stride_d + i * ldd + j] = Element(2 * k + value);
      }
    }
  }

  cutlass::DeviceAllocation<Element> da(a.size()), db(b.size()), dc(c.size()), dd(actual.size());
  da.copy_from_host(a.data());
  db.copy_from_host(b.data());
  dc.copy_from_host(c.data());
  dd.copy_from_host(actual.data());

  float one = 1;
  cutlass::library::GemmUniversalConfiguration config{};
  cutlass::library::GemmUniversalArguments args{};
  if (batches > 1) {
    config.mode = cutlass::gemm::GemmUniversalMode::kBatched;
  }
  config.problem_size = args.problem_size = {m, n, k};
  config.batch_count = args.batch_count = batches;
  config.lda = args.lda = k;
  config.ldb = args.ldb = k;
  config.ldc = args.ldc = ldc;
  config.ldd = args.ldd = ldd;
  args.A = da.get();
  args.B = db.get();
  args.C = dc.get();
  args.D = dd.get();
  args.alpha = args.beta = &one;
  args.pointer_mode = cutlass::library::ScalarPointerMode::kHost;
  args.batch_stride_A = m * k;
  args.batch_stride_B = n * k;
  args.batch_stride_C = batch_stride_c;
  args.batch_stride_D = batch_stride_d;
  args.sm_count = sm_count;

  cutlass::library::GemmUniversal3xOperation<Gemm> op("sm90_stride_d");
  alignas(Gemm) unsigned char host[sizeof(Gemm)];
  if (op.can_implement(&config, &args) != cutlass::Status::kSuccess) {
    std::fprintf(stderr, "can_implement failed\n");
    return kFailure;
  }
  auto bytes = op.get_device_workspace_size(&config, &args);
  cutlass::DeviceAllocation<unsigned char> workspace(bytes ? bytes : 1);
  if (op.initialize(&config, host, workspace.get()) != cutlass::Status::kSuccess ||
      op.run(&args, host, workspace.get()) != cutlass::Status::kSuccess) {
    std::fprintf(stderr, "GEMM initialization or execution failed\n");
    return kFailure;
  }
  check_cuda(cudaDeviceSynchronize(), "cudaDeviceSynchronize");
  dd.copy_to_host(actual.data());

  int wrong = 0, padding = 0;
  for (size_t p = 0; p < actual.size(); ++p) {
    if (actual[p] != expected[p]) {
      if (expected[p] == sentinel) {
        ++padding;
      } else {
        ++wrong;
      }
    }
  }
  std::printf("wrong outputs=%d modified padding=%d\n", wrong, padding);
  if (wrong == 0 && padding == 0) {
    return kPass;
  }
  // For equal strides packed == expected, so a failed control always returns kFailure.
  if (actual == packed) {
    std::fprintf(stderr, "D matches the C strides instead of the requested D strides\n");
    return kStrideMismatch;
  }
  std::fprintf(stderr, "Unexpected GEMM result\n");
  return kFailure;
}

} // namespace

int main() {
  try {
    int device;
    cudaDeviceProp properties{};
    check_cuda(cudaGetDevice(&device), "cudaGetDevice");
    check_cuda(cudaGetDeviceProperties(&properties, device), "cudaGetDeviceProperties");
    if (properties.major != 9 || properties.minor != 0) {
      std::fprintf(stderr, "Requires SM90a Hopper, got SM %d.%d\n",
                   properties.major, properties.minor);
      return kFailure;
    }
    int sms = properties.multiProcessorCount;
    Result control = check(1, n, batch_stride_c, sms);
    Result batch_control = check(2, n, batch_stride_c, sms);
    Result leading = check(1, n + 16, m * (n + 16), sms);
    Result batch = check(2, n, batch_stride_c + 256, sms);
    if (control != kPass || batch_control != kPass || leading == kFailure || batch == kFailure) {
      return kFailure;
    }
    return leading == kPass && batch == kPass ? kPass : kStrideMismatch;
  }
  catch (cutlass::cuda_exception const& error) {
    std::fprintf(stderr, "CUDA error: %s\n", cudaGetErrorString(error.cudaError()));
  }
  catch (std::exception const& error) {
    std::fprintf(stderr, "Test error: %s\n", error.what());
  }
  catch (...) {
    std::fprintf(stderr, "Unknown test exception\n");
  }
  return kFailure;
}
