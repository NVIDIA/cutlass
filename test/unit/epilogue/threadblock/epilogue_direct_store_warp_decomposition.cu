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
    \brief Warp coordinates for the direct store epilogue.
*/

#include "../../common/cutlass_unit_test.h"

#include "cutlass/gemm/warp/default_mma_tensor_op.h"
#include "cutlass/epilogue/thread/linear_combination.h"
#include "cutlass/epilogue/threadblock/default_epilogue_tensor_op.h"
#include "cutlass/epilogue/threadblock/default_epilogue_direct_store.h"
#include "cutlass/util/host_tensor.h"
#include "cutlass/util/reference/host/tensor_compare.h"
#include "cutlass/util/reference/host/tensor_fill.h"

namespace {

template <typename Epilogue>
__global__ void direct_store(float *output, float beta) {
  using Shape = typename Epilogue::Shape;
  using WarpCount = typename Epilogue::WarpCount;
  using Iterator = typename Epilogue::OutputTileIterator;

  __shared__ typename Epilogue::SharedStorage shared_storage;
  int warp_idx = threadIdx.x / cutlass::NumThreadsPerWarp;
  Epilogue epilogue(shared_storage, threadIdx.x, warp_idx, threadIdx.x % cutlass::NumThreadsPerWarp);

  // Give each K partition its own output tile to test coordinates without a reduction.
  int warp_k = warp_idx / WarpCount::kMN;
  typename Iterator::Params params(cutlass::layout::RowMajor(Shape::kN));
  Iterator tile(params, output + warp_k * Shape::kMN, {Shape::kM, Shape::kN}, threadIdx.x);

  typename Epilogue::AccumulatorTile accumulators;
  accumulators.fill(float(warp_idx + 1));
  typename Epilogue::OutputOp output_op({1.0f, beta});

  // Keep the result deterministic even if two warps map to the same tile.
  for (int i = 0; i < WarpCount::kCount; ++i) {
    if (warp_idx == i) {
      epilogue(output_op, tile, accumulators, tile);
    }
    __syncthreads();
  }
}

template <typename Shape, typename WarpShape>
void check_warp_coordinates(float beta) {
  using WarpMma = typename cutlass::gemm::warp::DefaultMmaTensorOp<
    WarpShape, cutlass::gemm::GemmShape<16, 8, 16>,
    cutlass::half_t, cutlass::layout::RowMajorTensorOpMultiplicandCrosswise<16, 16>,
    cutlass::half_t, cutlass::layout::ColumnMajorTensorOpMultiplicandCrosswise<16, 16>,
    float, cutlass::layout::RowMajor>::Type;
  using OutputOp = cutlass::epilogue::thread::LinearCombination<float, 2, float, float>;
  using TensorOp = typename cutlass::epilogue::threadblock::DefaultEpilogueTensorOp<
    Shape, WarpMma, Shape::kK / WarpShape::kK, OutputOp, OutputOp::kCount>::Epilogue;
  using Epilogue = typename cutlass::epilogue::threadblock::DefaultEpilogueDirectStore<TensorOp>::Epilogue;
  using WarpCount = typename Epilogue::WarpCount;

  using Tensor = cutlass::HostTensor<float, cutlass::layout::RowMajor>;
  Tensor output({Shape::kM * WarpCount::kK, Shape::kN});
  cutlass::reference::host::TensorFill(output.host_view(), -1.0f);
  output.sync_device();

  int const kThreads = cutlass::NumThreadsPerWarp * WarpCount::kCount;
  direct_store<Epilogue><<<1, kThreads>>>(output.device_data(), beta);
  ASSERT_EQ(cudaSuccess, cudaGetLastError());
  ASSERT_EQ(cudaSuccess, cudaDeviceSynchronize());
  output.sync_host();

  // The M coordinate advances first, then N, then K. The source is the initial output.
  Tensor reference({WarpShape::kM, WarpShape::kN}, false);
  int warp = 0;
  for (int k = 0; k < WarpCount::kK; ++k) {
    for (int n = 0; n < Shape::kN; n += WarpShape::kN) {
      for (int m = 0; m < Shape::kM; m += WarpShape::kM, ++warp) {
        float expected = float(warp + 1) - beta;
        cutlass::reference::host::TensorFill(reference.host_view(), expected);
        auto tile = output.host_view().subview(reference.extent(), {k * Shape::kM + m, n});
        EXPECT_TRUE(cutlass::reference::host::TensorEquals(reference.host_view(), tile))
          << "warp " << warp << " at (" << m << ", " << n << ") in partition " << k
          << ": expected " << expected << ", first element " << tile.at({0, 0});
      }
    }
  }
}

TEST(SM80_EpilogueDirectStore, warp_count_n_exceeds_warp_shape_n) {
  // Sixteen warps cover N, each storing eight columns.
  using Shape = cutlass::gemm::GemmShape<16, 128, 16>;
  using WarpShape = cutlass::gemm::GemmShape<16, 8, 16>;
  check_warp_coordinates<Shape, WarpShape>(0.0f);
}

TEST(SM80_EpilogueDirectStore, multiple_k_partitions) {
  using Shape = cutlass::gemm::GemmShape<32, 64, 32>;
  using WarpShape = cutlass::gemm::GemmShape<16, 16, 16>;
  check_warp_coordinates<Shape, WarpShape>(1.0f);
}

} // namespace
