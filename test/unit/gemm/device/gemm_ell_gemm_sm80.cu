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
    \brief Tests for device-wide Blocked-ELL GEMM with A-sparse and B-sparse operands
*/

#include <cmath>
#include <type_traits>
#include <vector>

#include "../../common/cutlass_unit_test.h"

#include "cutlass/cutlass.h"
#include "cutlass/gemm/device/ell_gemm.h"

#if (CUTLASS_ARCH_MMA_SM80_SUPPORTED)

////////////////////////////////////////////////////////////////////////////////

namespace {

using EllEpilogue = cutlass::epilogue::thread::LinearCombination<float, 4, float, float>;

template <typename LayoutC, bool IsASparse, int Blocksize>
using EllGemm = cutlass::gemm::device::EllGemm<
    cutlass::half_t, cutlass::layout::RowMajor,
    cutlass::half_t, cutlass::layout::ColumnMajor,
    float, LayoutC, float,
    cutlass::arch::OpClassTensorOp, cutlass::arch::Sm80,
    cutlass::gemm::GemmShape<128, 128, 32>,
    cutlass::gemm::GemmShape<64, 64, 32>,
    cutlass::gemm::GemmShape<16, 8, 16>,
    EllEpilogue,
    cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<1>,
    4, 8, 8, false, cutlass::arch::OpMultiplyAdd, IsASparse>;

constexpr int kM = 256;
constexpr int kN = 256;
constexpr int kK = 256;
constexpr int kEllCols = 128;

/// Number of rows of D that differ from the host reference for a 256x256x256
/// Blocked-ELL GEMM with the given C layout, sparse operand, and block size.
/// A is fully populated; B is blocked-ELL when IsASparse is false and A is
/// blocked-ELL otherwise. Block indices are strictly increasing per row block.
template <typename LayoutC, bool IsASparse, int Blocksize>
int ell_gemm_mismatches() {
  using Gemm = EllGemm<LayoutC, IsASparse, Blocksize>;
  bool const kRowMajorC = std::is_same<LayoutC, cutlass::layout::RowMajor>::value;

  int const ldc = kRowMajorC ? kN : kM;
  int const kb = kK / Blocksize;
  int const cb = kEllCols / Blocksize;
  int const outer_blocks = (IsASparse ? kM : kN) / Blocksize;

  std::vector<int> ell_idx(outer_blocks * cb);
  for (int r = 0; r < outer_blocks; ++r) {
    int start = (r * 3) % (kb - cb + 1);
    for (int c = 0; c < cb; ++c) {
      ell_idx[r * cb + c] = start + c;
    }
  }

  // Compressed sparse operand and dense operand, using the dimensions and
  // leading dimensions expected by EllGemm for each sparse mode.
  int const a_elems = IsASparse ? kM * kEllCols : kM * kK;
  int const b_elems = IsASparse ? kK * kN : kEllCols * kN;
  int const lda = IsASparse ? kEllCols : kK;
  int const ldb = IsASparse ? kK : kEllCols;

  std::vector<cutlass::half_t> hA(a_elems), hB(b_elems);
  for (int m = 0; m < kM; ++m) {
    for (int k = 0; k < (IsASparse ? kEllCols : kK); ++k) {
      hA[m * lda + k] = cutlass::half_t(((m + 3 * k) % 7) - 3) * 0.25f;
    }
  }
  for (int n = 0; n < kN; ++n) {
    for (int k = 0; k < (IsASparse ? kK : kEllCols); ++k) {
      hB[k + n * ldb] = cutlass::half_t(((k + 2 * n) % 5) - 2) * 0.5f;
    }
  }

  cutlass::half_t *dA, *dB;
  float *dD;
  int *dI;
  cudaMalloc(&dA, a_elems * sizeof(cutlass::half_t));
  cudaMalloc(&dB, b_elems * sizeof(cutlass::half_t));
  cudaMalloc(&dD, kM * kN * sizeof(float));
  cudaMalloc(&dI, ell_idx.size() * sizeof(int));
  cudaMemcpy(dA, hA.data(), a_elems * sizeof(cutlass::half_t), cudaMemcpyHostToDevice);
  cudaMemcpy(dB, hB.data(), b_elems * sizeof(cutlass::half_t), cudaMemcpyHostToDevice);
  cudaMemcpy(dI, ell_idx.data(), ell_idx.size() * sizeof(int), cudaMemcpyHostToDevice);
  cudaMemset(dD, 0, kM * kN * sizeof(float));

  typename Gemm::Arguments args(
      {kM, kN, kK}, {dA, lda}, {dB, ldb}, {dD, ldc}, {dD, ldc},
      dI, kEllCols, Blocksize, 0, {1.f, 0.f});

  Gemm gemm;
  cutlass::Status status = Gemm::can_implement(args);
  EXPECT_EQ(status, cutlass::Status::kSuccess);
  status = gemm.initialize(args);
  EXPECT_EQ(status, cutlass::Status::kSuccess);
  if (status == cutlass::Status::kSuccess) {
    status = gemm.run();
    EXPECT_EQ(status, cutlass::Status::kSuccess);
  }
  cudaDeviceSynchronize();

  std::vector<float> d(kM * kN);
  cudaMemcpy(d.data(), dD, kM * kN * sizeof(float), cudaMemcpyDeviceToHost);
  cudaFree(dA);
  cudaFree(dB);
  cudaFree(dD);
  cudaFree(dI);

  int bad = 0;
  for (int m = 0; m < kM; ++m) {
    for (int n = 0; n < kN; ++n) {
      float ref = 0.f;
      if (IsASparse) {
        for (int c = 0; c < cb; ++c) {
          int k0 = ell_idx[(m / Blocksize) * cb + c] * Blocksize;
          for (int j = 0; j < Blocksize; ++j) {
            ref += float(hA[m * lda + c * Blocksize + j]) * float(hB[(k0 + j) + n * ldb]);
          }
        }
      }
      else {
        for (int c = 0; c < cb; ++c) {
          int k0 = ell_idx[(n / Blocksize) * cb + c] * Blocksize;
          for (int j = 0; j < Blocksize; ++j) {
            ref += float(hA[m * lda + (k0 + j)]) * float(hB[n * ldb + c * Blocksize + j]);
          }
        }
      }
      float got = d[kRowMajorC ? m * kN + n : n * kM + m];
      if (!(std::fabs(got - ref) <= 0.05f + 0.002f * std::fabs(ref))) {
        ++bad;
      }
    }
  }
  return bad;
}

}  // namespace

////////////////////////////////////////////////////////////////////////////////

TEST(SM80_Device_EllGemm_B_Sparse, RowMajorC_Blocksize128) {
  int const mismatches = ell_gemm_mismatches<cutlass::layout::RowMajor, false, 128>();
  EXPECT_EQ(mismatches, 0);
}

TEST(SM80_Device_EllGemm_B_Sparse, RowMajorC_Blocksize32) {
  int const mismatches = ell_gemm_mismatches<cutlass::layout::RowMajor, false, 32>();
  EXPECT_EQ(mismatches, 0);
}

TEST(SM80_Device_EllGemm_B_Sparse, ColumnMajorC_Blocksize128) {
  int const mismatches = ell_gemm_mismatches<cutlass::layout::ColumnMajor, false, 128>();
  EXPECT_EQ(mismatches, 0);
}

TEST(SM80_Device_EllGemm_B_Sparse, ColumnMajorC_Blocksize32) {
  int const mismatches = ell_gemm_mismatches<cutlass::layout::ColumnMajor, false, 32>();
  EXPECT_EQ(mismatches, 0);
}

TEST(SM80_Device_EllGemm_A_Sparse, RowMajorC_Blocksize128) {
  int const mismatches = ell_gemm_mismatches<cutlass::layout::RowMajor, true, 128>();
  EXPECT_EQ(mismatches, 0);
}

TEST(SM80_Device_EllGemm_A_Sparse, RowMajorC_Blocksize32) {
  int const mismatches = ell_gemm_mismatches<cutlass::layout::RowMajor, true, 32>();
  EXPECT_EQ(mismatches, 0);
}

TEST(SM80_Device_EllGemm_A_Sparse, ColumnMajorC_Blocksize128) {
  int const mismatches = ell_gemm_mismatches<cutlass::layout::ColumnMajor, true, 128>();
  EXPECT_EQ(mismatches, 0);
}

TEST(SM80_Device_EllGemm_A_Sparse, ColumnMajorC_Blocksize32) {
  int const mismatches = ell_gemm_mismatches<cutlass::layout::ColumnMajor, true, 32>();
  EXPECT_EQ(mismatches, 0);
}

////////////////////////////////////////////////////////////////////////////////

#endif  // CUTLASS_ARCH_MMA_SM80_SUPPORTED
