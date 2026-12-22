/***************************************************************************************************
 * Copyright (c) 2024 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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
    \brief Unit tests for SM90 Top-K softmax epilogue reducers
*/

#include "../../common/cutlass_unit_test.h"

#include <cfloat>
#include <cmath>

#include "cutlass/numeric_conversion.h"
#include "cutlass/epilogue/fusion/sm90_visitor_topk_softmax.hpp"
#include "cutlass/util/device_memory.h"

/////////////////////////////////////////////////////////////////////////////////////////////////

namespace {

template <int N>
__device__ void sort_desc_ref(float (&vals)[N]) {
  for (int i = 0; i < N; ++i) {
    for (int j = i + 1; j < N; ++j) {
      if (vals[i] < vals[j]) {
        float tmp = vals[i];
        vals[i] = vals[j];
        vals[j] = tmp;
      }
    }
  }
}

__global__ void test_topk_reducers_kernel(int* failures) {
  using namespace cutlass::epilogue::fusion::detail;
  int errs = 0;

  // Exhaustive zero-one principle verification on all sorted descending binary inputs:
  // top_2_reduce_scalar (3 x 2 = 6), top_4_reduce_scalar (5 x 2 = 10), top_4_reduce (5 x 5 = 25).
  for (int ones_a = 0; ones_a <= 2; ++ones_a) {
    cutlass::Array<float, 2> a;
    for (int i = 0; i < 2; ++i) a[i] = (i < ones_a) ? 1.0f : 0.0f;
    for (int s = 0; s <= 1; ++s) {
      auto out = top_2_reduce_scalar(a, float(s));
      for (int i = 0; i < 2; ++i) {
        if (out[i] != ((i < ones_a + s) ? 1.0f : 0.0f)) ++errs;
      }
    }
  }
  for (int ones_a = 0; ones_a <= 4; ++ones_a) {
    cutlass::Array<float, 4> a;
    for (int i = 0; i < 4; ++i) a[i] = (i < ones_a) ? 1.0f : 0.0f;
    for (int s = 0; s <= 1; ++s) {
      auto out = top_4_reduce_scalar(a, float(s));
      for (int i = 0; i < 4; ++i) {
        if (out[i] != ((i < ones_a + s) ? 1.0f : 0.0f)) ++errs;
      }
    }
    for (int ones_b = 0; ones_b <= 4; ++ones_b) {
      cutlass::Array<float, 4> b;
      for (int i = 0; i < 4; ++i) b[i] = (i < ones_b) ? 1.0f : 0.0f;
      auto out = top_4_reduce(a, b);
      for (int i = 0; i < 4; ++i) {
        if (out[i] != ((i < ones_a + ones_b) ? 1.0f : 0.0f)) ++errs;
      }
    }
  }

  // Float edge cases: +/-inf, +/-FLT_MAX, -0.0f/+0.0f, and ties.
  float const vals[] = {INFINITY, FLT_MAX, 1.0f, +0.0f, -0.0f, -1.0f, -FLT_MAX, -INFINITY};
  constexpr int kVals = int(sizeof(vals) / sizeof(vals[0]));
  for (int i = 0; i < kVals; ++i) {
    for (int j = i; j < kVals; ++j) {
      cutlass::Array<float, 2> a2;
      a2[0] = vals[i];
      a2[1] = vals[j];
      cutlass::Array<float, 4> a4;
      a4[0] = vals[i];
      a4[1] = vals[j];
      a4[2] = vals[(j + kVals - 1) / 2];
      a4[3] = vals[kVals - 1];
      for (int s = 0; s < kVals; ++s) {
        float ref3[3] = {a2[0], a2[1], vals[s]};
        sort_desc_ref(ref3);
        auto o2 = top_2_reduce_scalar(a2, vals[s]);
        for (int k = 0; k < 2; ++k) {
          if (o2[k] != ref3[k]) ++errs;
        }
        float ref5[5] = {a4[0], a4[1], a4[2], a4[3], vals[s]};
        sort_desc_ref(ref5);
        auto o4s = top_4_reduce_scalar(a4, vals[s]);
        for (int k = 0; k < 4; ++k) {
          if (o4s[k] != ref5[k]) ++errs;
        }
        cutlass::Array<float, 4> b4;
        b4[0] = vals[s];
        b4[1] = vals[s];
        b4[2] = vals[s < j ? j : s];
        b4[3] = vals[kVals - 1];
        float ref8[8] = {a4[0], a4[1], a4[2], a4[3], b4[0], b4[1], b4[2], b4[3]};
        sort_desc_ref(ref8);
        auto o4 = top_4_reduce(a4, b4);
        for (int k = 0; k < 4; ++k) {
          if (o4[k] != ref8[k]) ++errs;
        }
      }
    }
  }

  *failures = errs;
}

}  // namespace

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(Epilogue_fusion_topk_softmax, reduce_zero_one_and_edge_cases) {
  cutlass::DeviceAllocation<int> d_failures(1);
  test_topk_reducers_kernel<<<1, 1>>>(d_failures.get());
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);
  int failures = -1;
  d_failures.copy_to_host(&failures);
  EXPECT_EQ(failures, 0);
}

/////////////////////////////////////////////////////////////////////////////////////////////////
