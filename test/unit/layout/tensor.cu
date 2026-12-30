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
\brief unit tests for tensor layout
*/

#include "../common/cutlass_unit_test.h"

#include "cutlass/layout/tensor.h"
#include "cutlass/tensor_coord.h"
#include "cutlass/tensor_view.h"
#include "cutlass/util/device_memory.h"

/////////////////////////////////////////////////////////////////////////////////////////////////
namespace test {
namespace layout {
  void test_NHWC_layout(int n_size, int h_size, int w_size, int c_size) {
    int ldc = c_size + 1;
    int ldw = ldc * (w_size + 2);
    int ldh = ldw * (h_size + 3);

    cutlass::layout::TensorNHWC::Stride tensor_stride({ ldc, ldw, ldh });

    cutlass::layout::TensorNHWC tensor_nhwc(tensor_stride);

    // test pointer offset
    for (int n_idx = 0; n_idx < n_size; n_idx++) {
      for (int h_idx = 0; h_idx < h_size; h_idx++) {
        for (int w_idx = 0; w_idx < w_size; w_idx++) {
          for (int c_idx = 0; c_idx < c_size; c_idx++) {
            cutlass::Tensor4DCoord tensor_coord(n_idx, h_idx, w_idx, c_idx);
            auto ptr_offset = tensor_nhwc(tensor_coord);
            decltype(ptr_offset) reference_offset = c_idx +
              w_idx * ldc +
              h_idx * ldw +
              n_idx * ldh;
            EXPECT_EQ(ptr_offset, reference_offset);
          }
        }
      }
    }

    // test stride
    auto stride = tensor_nhwc.stride();
    EXPECT_EQ(stride, tensor_stride);

    // test capacity
    auto capacity = tensor_nhwc.capacity(cutlass::Tensor4DCoord(n_size, h_size, w_size, c_size));
    decltype(capacity) reference_capacity = ldh * n_size;
    EXPECT_EQ(capacity, reference_capacity);

    // test packed
    auto packed_tensor_layout = tensor_nhwc.packed(cutlass::Tensor4DCoord(n_size, h_size, w_size, c_size));
    auto packed_stride = packed_tensor_layout.stride();
    EXPECT_EQ(packed_stride, cutlass::layout::TensorNHWC::Stride({ c_size, w_size * c_size, h_size * w_size * c_size }));
  }


  void test_NCHW_layout(int n_size, int c_size, int h_size, int w_size) {
    int ldw = w_size + 1;
    int ldh = ldw * (h_size + 2);
    int ldc = ldh * (c_size + 1);

    cutlass::layout::TensorNCHW::Stride tensor_stride({ ldw, ldh, ldc });

    cutlass::layout::TensorNCHW tensor_nchw(tensor_stride);

    // test pointer offset
    for (int n_idx = 0; n_idx < n_size; n_idx++) {
      for (int c_idx = 0; c_idx < c_size; c_idx++) {
        for (int h_idx = 0; h_idx < w_size; h_idx++) {
          for (int w_idx = 0; w_idx < c_size; w_idx++) {
            // tensor4DCoord is always created in nhwc order
            cutlass::Tensor4DCoord tensor_coord(n_idx, h_idx, w_idx, c_idx);
            auto ptr_offset = tensor_nchw(tensor_coord);
            decltype(ptr_offset) reference_offset = w_idx +
              h_idx * ldw +
              c_idx * ldh +
              n_idx * ldc;
            EXPECT_EQ(ptr_offset, reference_offset);
          }
        }
      }
    }

    // test stride
    auto stride = tensor_nchw.stride();
    EXPECT_EQ(stride, tensor_stride);

    // test capacity
    auto capacity = tensor_nchw.capacity(cutlass::Tensor4DCoord(n_size, h_size, w_size, c_size));
    decltype(capacity) reference_capacity = ldc * n_size;
    EXPECT_EQ(capacity, reference_capacity);

    // test packed
    auto packed_tensor_layout = tensor_nchw.packed(cutlass::Tensor4DCoord(n_size, h_size, w_size, c_size));
    auto packed_stride = packed_tensor_layout.stride();
    EXPECT_EQ(packed_stride, cutlass::layout::TensorNHWC::Stride({ w_size, w_size * h_size, w_size * h_size * c_size }));
  }
} // namespace layout
} // namespace test

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(Layout_Tensor, NHWC_32_12_10_14) {
  int n_size = 32;
  int h_size = 12;
  int w_size = 10;
  int c_size = 14;
  test::layout::test_NHWC_layout(n_size, h_size, w_size, c_size);

}


/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(Layout_Tensor, NCHW_32_12_10_14) {
  int n_size = 32;
  int c_size = 12;
  int h_size = 10;
  int w_size = 14;
  test::layout::test_NCHW_layout(n_size, c_size, h_size, w_size);

}

/////////////////////////////////////////////////////////////////////////////////////////////////

namespace {

template <typename Layout, typename Coord>
__global__ void evaluate_layout(
    Layout layout, typename Layout::TensorCoord extent, Coord coord, int64_t *result) {
  result[0] = layout.capacity(extent);
  result[1] = layout(coord);
}

template <typename Layout, typename Coord>
void check_large_layout(
    typename Layout::TensorCoord extent, Coord coord, int64_t expected_capacity, int64_t expected_offset) {
  Layout layout = Layout::packed(extent);
  EXPECT_EQ(expected_capacity, layout.capacity(extent));
  EXPECT_EQ(expected_offset, layout(coord));

  // Only the capacity and offset need storage, even for multi-billion element tensors.
  cutlass::device_memory::allocation<int64_t> device_result(2);
  evaluate_layout<<<1, 1>>>(layout, extent, coord, device_result.get());
  ASSERT_EQ(cudaSuccess, cudaGetLastError());

  int64_t result[2];
  device_result.copy_to_host(result);
  EXPECT_EQ(expected_capacity, result[0]);
  EXPECT_EQ(expected_offset, result[1]);
}

} // namespace

TEST(Layout_Tensor, NHWC_LongIndex) {
  using Layout = cutlass::layout::TensorNHWC;
  cutlass::Tensor4DCoord extent(32, 512, 512, 1024);
  cutlass::Tensor4DCoord coord(17, 1, 2, 3);
  int const hwc = (1 * 512 + 2) * 1024 + 3;
  int64_t const offset = 17LL * 512 * 512 * 1024 + hwc;

  check_large_layout<Layout>(extent, coord, 8589934592LL, offset);
  check_large_layout<Layout>(extent, cutlass::PitchLinearCoord(hwc, 17), 8589934592LL, offset);

  // Check the large offset without forming a pointer outside the backing array.
  cutlass::half_t data[4];
  auto view = cutlass::make_TensorView(data, Layout::packed(extent), extent);
  EXPECT_EQ(8589934592LL, view.capacity());
  EXPECT_EQ(offset, view.offset(coord));
  EXPECT_EQ(data + 3, &view.at({0, 0, 0, 3}));
}

TEST(Layout_Tensor, NHWC_LongIndex_SignBit) {
  check_large_layout<cutlass::layout::TensorNHWC>(
      {9, 512, 512, 1024}, cutlass::Tensor4DCoord(8, 511, 511, 1023), 2415919104LL, 2415919103LL);
}

TEST(Layout_Tensor, NCHW_LongIndex) {
  check_large_layout<cutlass::layout::TensorNCHW>(
      {32, 512, 512, 1024}, cutlass::Tensor4DCoord(31, 511, 511, 1023), 8589934592LL, 8589934591LL);
}

TEST(Layout_Tensor, NCxHWx_LongIndex) {
  check_large_layout<cutlass::layout::TensorNCxHWx<32>>(
      {32, 512, 512, 1024}, cutlass::Tensor4DCoord(31, 511, 511, 1023), 8589934592LL, 8589934591LL);
}

TEST(Layout_Tensor, CxRSKx_LongIndex) {
  using Layout = cutlass::layout::TensorCxRSKx<32>;
  cutlass::Tensor4DCoord extent(32, 512, 512, 1024);
  cutlass::Tensor4DCoord coord(3, 1, 2, 17 * 32 + 5);
  int const rsk = (1 * 512 + 2) * 32 + 3;
  int64_t const offset = 17LL * 512 * 512 * 32 * 32 + rsk * 32 + 5;

  check_large_layout<Layout>(extent, coord, 8589934592LL, offset);
  check_large_layout<Layout>(extent, cutlass::PitchLinearCoord(coord.c(), rsk), 8589934592LL, offset);
}

TEST(Layout_Tensor, NDHWC_LongIndex) {
  using Layout = cutlass::layout::TensorNDHWC;
  cutlass::Tensor5DCoord extent(32, 4, 128, 512, 1024);
  cutlass::Tensor5DCoord coord(31, 3, 127, 511, 1023);
  cutlass::PitchLinearCoord pitch(4 * 128 * 512 * 1024 - 1, 31);

  check_large_layout<Layout>(extent, coord, 8589934592LL, 8589934591LL);
  check_large_layout<Layout>(extent, pitch, 8589934592LL, 8589934591LL);
}
