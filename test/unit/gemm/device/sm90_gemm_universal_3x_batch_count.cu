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

#include <gtest/gtest.h>
#include <cstdio>
#include <exception>
#include <random>
#include <type_traits>
#include <vector>

#include "cutlass/gemm/device/gemm_universal_adapter.h"
#include "cutlass/gemm/kernel/gemm_universal.hpp"
#include "cutlass/gemm/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/collective_builder.hpp"
#include "cutlass/util/device_memory.h"
#if defined(CUTLASS_ARCH_MMA_SM90_SUPPORTED)
#include "../../../../tools/library/src/gemm_operation_3x.hpp"

namespace {

namespace epi = cutlass::epilogue::collective;
namespace gemm = cutlass::gemm::collective;
using namespace cutlass::library;
using Mode = cutlass::library::GemmUniversalMode;
using Status = cutlass::Status;
using Element = cutlass::half_t;
using Column = cutlass::layout::ColumnMajor;
using Tile = cute::Shape<cute::_128, cute::_128, cute::_64>;
using Cluster = cute::Shape<cute::_1, cute::_1, cute::_1>;
using Epilogue = epi::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp, Tile, Cluster,
    epi::EpilogueTileAuto, float, float, Element, Column, 8, Element, Column, 8,
    epi::EpilogueScheduleAuto>::CollectiveOp;

template<class Schedule, class Scheduler>
using Kernel = cutlass::gemm::kernel::GemmUniversal<
    cute::Shape<int, int, int, int>,
    typename gemm::CollectiveBuilder<
        cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
        Element, cutlass::layout::RowMajor, 8, Element, Column, 8, float, Tile, Cluster,
        gemm::StageCountAutoCarveout<sizeof(Epilogue::SharedStorage)>, Schedule>::CollectiveOp,
    Epilogue, Scheduler>;

using Default = Kernel<gemm::KernelScheduleAuto, void>;
using StreamK = Kernel<cutlass::gemm::KernelTmaWarpSpecializedCooperative,
                       cutlass::gemm::StreamKScheduler>;

constexpr int m = 128, n = 128, k = 192;
constexpr int batches = 3;
constexpr int matrix_size = m * n;
constexpr int mismatch = 1;
constexpr int test_error = 2;

void check_cuda(cudaError_t status, char const* action) {
  if (status != cudaSuccess) {
    std::fprintf(stderr, "%s failed\n", action);
    throw cutlass::cuda_exception(action, status);
  }
}

struct IncorrectMapping {};

// Check the actual launch arguments. An unsplit GEMM would also pass the numerical check.
template<class K, bool zero_stride, int count>
struct CheckedGemm : cutlass::gemm::device::GemmUniversalAdapter<K> {
  using Base = cutlass::gemm::device::GemmUniversalAdapter<K>;

  cutlass::Status run(
      typename Base::Arguments const& args, void* workspace, cudaStream_t stream,
      cutlass::CudaHostAdapter* adapter, bool use_pdl) {
    int const outputs = cute::get<3>(args.problem_shape);
    if constexpr (std::is_same_v<K, StreamK>) {
      if (outputs != 1 || args.scheduler.splits != count) {
        std::fprintf(stderr, "Expected L=1 splits=%d, got L=%d splits=%d\n",
                     count, outputs, args.scheduler.splits);
        throw IncorrectMapping{};
      }
    }
    // Never launch overlapping in-place writes. With distinct strides the guard
    // matrices can safely expose extra writes by the default scheduler.
    if (outputs < 1 || outputs > batches || (zero_stride && outputs != 1)) {
      std::fprintf(stderr, "Blocked unsafe output count %d before launch\n", outputs);
      throw IncorrectMapping{};
    }
    return Base::run(args, workspace, stream, adapter, use_pdl);
  }
};

template<class K>
bool eligible(cudaDeviceProp const& props) {
  return props.sharedMemPerBlockOptin >= K::SharedStorageSize &&
         props.maxThreadsPerBlock >= K::MaxThreadsPerBlock;
}

template<class K, bool zero_stride, Mode mode = Mode::kGemm, int count = batches>
int check(int sm_count, bool varied) {
  constexpr bool batched = mode == Mode::kBatched;
  constexpr bool split = !batched && count > 1;
  static_assert(!batched || !zero_stride);
  using Operator = std::conditional_t<batched, cutlass::gemm::device::GemmUniversalAdapter<K>,
                                      CheckedGemm<K, zero_stride, count>>;
  constexpr int repeats = split && zero_stride ? 20 : 1;
  std::printf("%s %s %s count=%d stride=%d\n", varied ? "varied" : "ones",
              std::is_same_v<K, StreamK> ? "Stream-K" : "default",
              batched ? "kBatched" : "kGemm", count, zero_stride ? 0 : matrix_size);

  // Allocate all three matrices for each operand even when the stride is zero.
  std::vector<Element> host_a(batches * m * k, Element(1));
  std::vector<Element> host_b(batches * n * k, Element(1));
  std::vector<Element> initial(batches * matrix_size), result(initial.size());
  std::mt19937 rng(4100);
  auto next = [&]() { return Element(int(rng() % 5) - 2); };
  if (varied) {
    for (auto& x : host_a) x = next();
    for (auto& x : host_b) x = next();
  }
  for (int i = 0; i < int(initial.size()); ++i) {
    initial[i] = varied ? next() : Element(1 + i / matrix_size);
  }

  // Compute A (row major) times B (column major) plus the original C.
  // All sums, including partial reductions, are exact in half (4 * 192 + 3 < 2048).
  // For kGemm the two trailing matrices are guards and must retain their initial values.
  std::vector<Element> reference = initial;
  for (int batch = 0; batch < (batched ? batches : 1); ++batch) {
    for (int col = 0; col < n; ++col) {
      for (int row = 0; row < m; ++row) {
        int idx = batch * matrix_size + col * m + row;
        float sum = float(initial[idx]);
        for (int p = 0; p < k; ++p) {
          sum += float(host_a[(batch * m + row) * k + p]) *
                 float(host_b[(batch * n + col) * k + p]);
        }
        reference[idx] = Element(sum);
      }
    }
  }
  cutlass::DeviceAllocation<Element> a(host_a.size()), b(host_b.size()), cd(initial.size());
  a.copy_from_host(host_a.data());
  b.copy_from_host(host_b.data());

  float alpha = 1, beta = 1;
  GemmUniversalConfiguration config{};
  GemmUniversalArguments args{};
  config.mode = mode;
  config.problem_size = args.problem_size = {m, n, k};
  config.cluster_shape = args.cluster_shape = {1, 1, 1};
  config.cluster_shape_fallback = args.cluster_shape_fallback = {1, 1, 1};
  config.batch_count = args.batch_count = count;
  config.lda = config.ldb = args.lda = args.ldb = k;
  config.ldc = config.ldd = args.ldc = args.ldd = m;
  args.split_k_slices = 1;
  args.sm_count = sm_count;
  args.A = a.get();
  args.B = b.get();
  args.C = args.D = cd.get();
  args.alpha = &alpha;
  args.beta = &beta;
  args.batch_stride_A = args.batch_stride_B = zero_stride ? 0 : m * k;
  args.batch_stride_C = args.batch_stride_D = zero_stride ? 0 : matrix_size;

  GemmUniversal3xOperation<Operator> op("sm90_batch_count");
  auto status = op.can_implement(&config, &args);
  if constexpr (split && std::is_same_v<K, Default>) {
    if (status == Status::kErrorNotSupported) {
      std::printf("Explicit split-K rejection\n");
      return 0;
    }
    // The old adapter accepts the request. Keep the guarded execution below to
    // expose extra output matrices, without launching overlapping writes.
    std::fprintf(stderr, "Expected kErrorNotSupported for default split-K\n");
  }
  if (status != Status::kSuccess) {
    std::fprintf(stderr, "can_implement returned %s\n", cutlass::cutlassGetStatusString(status));
    return test_error;
  }

  alignas(Operator) unsigned char host[sizeof(Operator)];
  if (op.get_host_workspace_size(&config) > sizeof(host)) {
    std::fprintf(stderr, "Insufficient host workspace\n");
    return test_error;
  }
  cutlass::DeviceAllocation<unsigned char> workspace;
  auto bytes = op.get_device_workspace_size(&config, &args);
  if (bytes) {
    workspace.reset(bytes);
  }
  status = op.initialize(&config, host, workspace.get());
  if (status != Status::kSuccess) {
    std::fprintf(stderr, "initialize failed with %s\n", cutlass::cutlassGetStatusString(status));
    return test_error;
  }

  int failures = 0;
  for (int run = 1; run <= repeats; ++run) {
    cd.copy_from_host(initial.data());
    try {
      status = op.run(&args, host, workspace.get());
    }
    catch (IncorrectMapping const&) {
      return split ? mismatch : test_error;
    }
    if (status != Status::kSuccess) {
      std::fprintf(stderr, "run failed with %s\n", cutlass::cutlassGetStatusString(status));
      return test_error;
    }
    check_cuda(cudaDeviceSynchronize(), "GEMM synchronization");
    cd.copy_to_host(result.data());

    bool failed = false;
    for (int i = 0; i < int(result.size()); ++i) {
      int const matrix = i / matrix_size;
      int const expected = int(float(reference[i]));
      if (float(result[i]) != expected) {
        if (!failed) {
          std::fprintf(stderr, "run=%d matrix=%d index=%d expected=%d got=%g\n",
                       run, matrix, i % matrix_size, expected, float(result[i]));
        }
        failed = true;
      }
    }
    failures += failed;
  }
  std::printf("%d of %d runs mismatched\n", failures, repeats);
  if constexpr (split && std::is_same_v<K, Default>) {
    return mismatch;  // Successful execution is itself a contract violation.
  }
  return failures ? (split ? mismatch : test_error) : 0;
}

template<class K>
bool controls_pass(int sms, bool varied) {
  return check<K, true, Mode::kGemm, 1>(sms, varied) == 0 &&
         check<K, false, Mode::kBatched>(sms, varied) == 0;
}

int run_batch_count_checks() {
  try {
    int device = 0;
    cudaDeviceProp props{};
    check_cuda(cudaGetDevice(&device), "cudaGetDevice");
    check_cuda(cudaGetDeviceProperties(&props, device), "cudaGetDeviceProperties");
    int const sms = props.multiProcessorCount;
    if (props.major != 9 || props.minor != 0 || sms <= 0 ||
        !eligible<Default>(props) || !eligible<StreamK>(props)) {
      std::fprintf(stderr, "Device does not meet SM90 kernel requirements\n");
      return test_error;
    }

    int result = 0;
    for (bool varied : {false, true}) {
      if (!controls_pass<Default>(sms, varied) || !controls_pass<StreamK>(sms, varied)) {
        return test_error;
      }
      for (int code : {check<Default, false>(sms, varied), check<StreamK, false>(sms, varied),
                       check<Default, true>(sms, varied), check<StreamK, true>(sms, varied)}) {
        if (code == test_error) {
          return test_error;
        }
        result |= code;
      }
    }
    check_cuda(cudaGetLastError(), "CUDA status");
    return result;
  }
  catch (cutlass::cuda_exception const& error) {
    std::fprintf(stderr, "CUDA failure: %s\n", cudaGetErrorString(error.cudaError()));
  }
  catch (std::exception const& error) {
    std::fprintf(stderr, "Host failure: %s\n", error.what());
  }
  return test_error;
}

TEST(SM90_Device_Gemm_Universal_3x, batch_count_and_split_k) {
  ASSERT_EQ(run_batch_count_checks(), 0);
}

} // namespace

#endif // defined(CUTLASS_ARCH_MMA_SM90_SUPPORTED)
