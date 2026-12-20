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
    \brief Tests cutlass::transform::threadblock::PredicatedScaleBiasVectorAccessIterator
*/

#include "../../common/cutlass_unit_test.h"

#include "cutlass/cutlass.h"
#include "cutlass/half.h"
#include "cutlass/layout/matrix.h"
#include "cutlass/transform/threadblock/predicated_scale_bias_vector_access_iterator.h"

////////////////////////////////////////////////////////////////////////////////

namespace {

using ScaleBiasVectorAccessIterator =
    cutlass::transform::threadblock::PredicatedScaleBiasVectorAccessIterator<
        cutlass::MatrixShape<1, 32>,
        cutlass::half_t,
        cutlass::layout::RowMajor>;

static int const kThreads = 32;

__global__ void advance_tile_kernel(int problem_size_k, int* valid_after_advance) {
  __shared__ cutlass::half_t gamma[32];
  __shared__ cutlass::half_t beta[32];

  ScaleBiasVectorAccessIterator iterator(
      problem_size_k, gamma, beta, int(threadIdx.x), cutlass::MatrixCoord(0, 0));
  iterator.add_tile_offset({0, 1});
  valid_after_advance[threadIdx.x] = iterator.valid() ? 1 : 0;
}

__global__ void clear_then_advance_tile_kernel(int problem_size_k, int* results) {
  __shared__ cutlass::half_t gamma[32];
  __shared__ cutlass::half_t beta[32];

  ScaleBiasVectorAccessIterator iterator(
      problem_size_k, gamma, beta, int(threadIdx.x), cutlass::MatrixCoord(0, 0));
  iterator.add_tile_offset({0, 1});
  results[threadIdx.x * 3 + 0] = iterator.valid() ? 1 : 0;
  iterator.clear_mask(true);
  results[threadIdx.x * 3 + 1] = iterator.valid() ? 1 : 0;
  iterator.add_tile_offset({0, 1});
  results[threadIdx.x * 3 + 2] = iterator.valid() ? 1 : 0;
}

}  // namespace

////////////////////////////////////////////////////////////////////////////////

// Advancing from the residue tile to the steady-state tiles activates every
// participating thread (scale threads 0-3 and bias threads 4-7).
TEST(PredicatedScaleBiasVectorAccessIterator, AdvanceEnablesSteadyStateThreads) {
  int* d_valid;
  cudaMalloc(&d_valid, kThreads * sizeof(int));
  cudaMemset(d_valid, 0, kThreads * sizeof(int));

  advance_tile_kernel<<<1, kThreads>>>(768, d_valid);
  int valid[kThreads];
  cudaMemcpy(valid, d_valid, sizeof(valid), cudaMemcpyDeviceToHost);

  for (int thread = 0; thread < kThreads; ++thread) {
    EXPECT_EQ(valid[thread], thread < 8 ? 1 : 0) << "thread " << thread;
  }

  // A partial first tile (650 % 32 == 10) still widens to all 8 threads.
  advance_tile_kernel<<<1, kThreads>>>(650, d_valid);
  cudaMemcpy(valid, d_valid, sizeof(valid), cudaMemcpyDeviceToHost);

  for (int thread = 0; thread < kThreads; ++thread) {
    EXPECT_EQ(valid[thread], thread < 8 ? 1 : 0) << "thread " << thread;
  }

  cudaFree(d_valid);
}

// Once the iterator has entered the steady-state tiles and clear_mask(true)
// has disabled it (no K iterations left), later add_tile_offset calls must not
// re-enable it.
TEST(PredicatedScaleBiasVectorAccessIterator, ClearedMaskStaysClearedAfterTileOffset) {
  int* d_results;
  cudaMalloc(&d_results, kThreads * 3 * sizeof(int));
  cudaMemset(d_results, 0, kThreads * 3 * sizeof(int));

  clear_then_advance_tile_kernel<<<1, kThreads>>>(768, d_results);
  int results[kThreads * 3];
  cudaMemcpy(results, d_results, sizeof(results), cudaMemcpyDeviceToHost);

  for (int thread = 0; thread < kThreads; ++thread) {
    EXPECT_EQ(results[thread * 3 + 0], thread < 8 ? 1 : 0) << "thread " << thread;
    EXPECT_EQ(results[thread * 3 + 1], 0) << "thread " << thread;
    EXPECT_EQ(results[thread * 3 + 2], 0) << "thread " << thread;
  }

  cudaFree(d_results);
}

////////////////////////////////////////////////////////////////////////////////
