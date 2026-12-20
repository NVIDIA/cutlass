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
\brief unit tests for the BMM permute layouts
*/

#include "../common/cutlass_unit_test.h"

#include "cutlass/layout/permute.h"

namespace test {
namespace layout {

/////////////////////////////////////////////////////////////////////////////////////////////////

template <typename Layout>
__global__ void bmm_permute_offset_kernel(Layout layout, cutlass::MatrixCoord coord, int64_t* offsets) {
  offsets[blockIdx.z] = layout(coord);
}

/////////////////////////////////////////////////////////////////////////////////////////////////

// The batch stride of the BMM permute layouts is the number of elements spanned by
// one outer batch index. It exceeds INT32_MAX for GEMMs with more than 2^31 output
// elements, so it must be stored and computed in 64-bit.
static constexpr int kD1 = 12;
static constexpr int kExtent = 13440;
static constexpr int64_t kWideBatchStride = int64_t(kExtent) * kExtent * kD1;

TEST(PermuteBMM, Tensor4DPermuteBMM0213RowMajorWideBatchStride) {
  using Layout = cutlass::layout::Tensor4DPermuteBMM0213RowMajor<kD1>;
  Layout layout(cutlass::MatrixCoord(kExtent, kExtent), kExtent);

  int64_t* d_offsets = nullptr;
  ASSERT_EQ(cudaMalloc(&d_offsets, (kD1 + 1) * sizeof(int64_t)), cudaSuccess);
  bmm_permute_offset_kernel<<<dim3(1, 1, kD1 + 1), 1>>>(
      layout, cutlass::MatrixCoord(0, 0), d_offsets);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  int64_t offsets[kD1 + 1] = {};
  ASSERT_EQ(cudaMemcpy(offsets, d_offsets, sizeof(offsets), cudaMemcpyDeviceToHost), cudaSuccess);
  ASSERT_EQ(cudaFree(d_offsets), cudaSuccess);

  ASSERT_GT(kWideBatchStride, int64_t(INT32_MAX));
  EXPECT_EQ(offsets[0], 0);
  EXPECT_EQ(offsets[1], kExtent);
  EXPECT_EQ(offsets[kD1], kWideBatchStride);
}

TEST(PermuteBMM, Tensor4DPermuteBMM0213RowMajorInverseWideBatchStride) {
  int const d3 = kExtent * kD1;
  using Layout = cutlass::layout::Tensor4DPermuteBMM0213RowMajorInverse<kD1>;
  Layout layout(cutlass::MatrixCoord(kExtent, kD1 * d3), kD1 * d3);

  int64_t* d_offset = nullptr;
  ASSERT_EQ(cudaMalloc(&d_offset, sizeof(int64_t)), cudaSuccess);
  bmm_permute_offset_kernel<<<dim3(1, 1, 1), 1>>>(
      layout, cutlass::MatrixCoord(0, d3), d_offset);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  int64_t offset = 0;
  ASSERT_EQ(cudaMemcpy(&offset, d_offset, sizeof(offset), cudaMemcpyDeviceToHost), cudaSuccess);
  ASSERT_EQ(cudaFree(d_offset), cudaSuccess);

  ASSERT_GT(kWideBatchStride, int64_t(INT32_MAX));
  EXPECT_EQ(offset, kWideBatchStride);
}

TEST(PermuteBMM, Tensor4DPermuteBMM0321ColumnMajorWideBatchStride) {
  using Layout = cutlass::layout::Tensor4DPermuteBMM0321ColumnMajor<kD1>;
  Layout layout(cutlass::MatrixCoord(kExtent, kExtent), kExtent);

  int64_t* d_offsets = nullptr;
  ASSERT_EQ(cudaMalloc(&d_offsets, (kD1 + 1) * sizeof(int64_t)), cudaSuccess);
  bmm_permute_offset_kernel<<<dim3(1, 1, kD1 + 1), 1>>>(
      layout, cutlass::MatrixCoord(0, 0), d_offsets);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  int64_t offsets[kD1 + 1] = {};
  ASSERT_EQ(cudaMemcpy(offsets, d_offsets, sizeof(offsets), cudaMemcpyDeviceToHost), cudaSuccess);
  ASSERT_EQ(cudaFree(d_offsets), cudaSuccess);

  ASSERT_GT(kWideBatchStride, int64_t(INT32_MAX));
  EXPECT_EQ(offsets[0], 0);
  EXPECT_EQ(offsets[1], kExtent);
  EXPECT_EQ(offsets[kD1], kWideBatchStride);
}

TEST(PermuteBMM, Tensor4DPermuteBMM0321ColumnMajorInverseWideBatchStride) {
  int const d2 = kExtent * kD1;
  using Layout = cutlass::layout::Tensor4DPermuteBMM0321ColumnMajorInverse<kD1>;
  Layout layout(cutlass::MatrixCoord(kD1 * d2, kExtent), kD1 * d2);

  int64_t* d_offset = nullptr;
  ASSERT_EQ(cudaMalloc(&d_offset, sizeof(int64_t)), cudaSuccess);
  bmm_permute_offset_kernel<<<dim3(1, 1, 1), 1>>>(
      layout, cutlass::MatrixCoord(d2, 0), d_offset);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  int64_t offset = 0;
  ASSERT_EQ(cudaMemcpy(&offset, d_offset, sizeof(offset), cudaMemcpyDeviceToHost), cudaSuccess);
  ASSERT_EQ(cudaFree(d_offset), cudaSuccess);

  ASSERT_GT(kWideBatchStride, int64_t(INT32_MAX));
  EXPECT_EQ(offset, kWideBatchStride);
}

/////////////////////////////////////////////////////////////////////////////////////////////////

} // namespace layout
} // namespace test

/////////////////////////////////////////////////////////////////////////////////////////////////
