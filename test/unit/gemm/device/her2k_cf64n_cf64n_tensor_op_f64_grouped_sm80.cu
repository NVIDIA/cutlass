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
    \brief Tests for grouped Rank2K interface
*/

#include <iostream>

#include "../../common/cutlass_unit_test.h"
#include "cutlass/cutlass.h"

#include "cutlass/blas3.h"
#include "cutlass/gemm/gemm.h"
#include "cutlass/gemm/kernel/rank_2k_grouped.h"
#include "cutlass/gemm/kernel/default_rank_2k_grouped.h"
#include "cutlass/gemm/device/rank_2k_grouped.h"

#include "cutlass/util/host_tensor.h"
#include "cutlass/util/reference/host/gemm.h"
#include "cutlass/util/reference/host/tensor_compare.h"
#include "cutlass/util/reference/host/tensor_copy.h"
#include "cutlass/util/reference/host/tensor_fill.h"
#include "cutlass/util/tensor_view_io.h"

#include "testbed_grouped_rank_2k.h"

/////////////////////////////////////////////////////////////////////////////////////////////////

#if defined(CUTLASS_ARCH_MMA_SM80_SUPPORTED)

// NOTE: HER2K requires that LayoutA == LayoutB, and that LayoutC == ColumnMajor

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(SM80_Device_Her2KGrouped_cf64n_cf64n_l_tensor_op_f64, 32x32x16_16x16x16) {

  using ElementA = cutlass::complex<double>;
  using LayoutA = cutlass::layout::ColumnMajor;
  using ElementB = cutlass::complex<double>;
  using LayoutB = cutlass::layout::ColumnMajor;
  using ElementC = cutlass::complex<double>;
  using LayoutC = cutlass::layout::ColumnMajor;
  using ElementAccumulator = cutlass::complex<double>;

  using Rank2Kkernel = typename cutlass::gemm::kernel::DefaultRank2KGrouped<
    ElementA, LayoutA, cutlass::ComplexTransform::kNone, 1,
    ElementB, LayoutB, cutlass::ComplexTransform::kNone, 1,
    ElementC, LayoutC, cutlass::FillMode::kLower,
    ElementAccumulator,
    cutlass::arch::OpClassTensorOp,
    cutlass::arch::Sm80,
    cutlass::gemm::GemmShape<32, 32, 16>,
    cutlass::gemm::GemmShape<16, 16, 16>,
    cutlass::gemm::GemmShape<8, 8, 4>,
    cutlass::epilogue::thread::LinearCombination<ElementC, 1, ElementAccumulator, ElementAccumulator>,
    cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
    3, // kStages
    cutlass::arch::OpMultiplyAddComplex,
    cutlass::BlasMode::kHermitian>::Rank2Kkernel;

  using Rank2K = cutlass::gemm::device::Rank2KGrouped<Rank2Kkernel>;

  test::gemm::device::TestbedGrouped<Rank2K> testbed;
  bool passed = testbed.run(24);
  EXPECT_TRUE(passed);
}

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(SM80_Device_Her2KGrouped_cf64n_cf64n_l_tensor_op_f64, 64x64x16_32x32x16) {

  using ElementA = cutlass::complex<double>;
  using LayoutA = cutlass::layout::ColumnMajor;
  using ElementB = cutlass::complex<double>;
  using LayoutB = cutlass::layout::ColumnMajor;
  using ElementC = cutlass::complex<double>;
  using LayoutC = cutlass::layout::ColumnMajor;
  using ElementAccumulator = cutlass::complex<double>;

  using Rank2Kkernel = typename cutlass::gemm::kernel::DefaultRank2KGrouped<
    ElementA, LayoutA, cutlass::ComplexTransform::kNone, 1,
    ElementB, LayoutB, cutlass::ComplexTransform::kNone, 1,
    ElementC, LayoutC, cutlass::FillMode::kLower,
    ElementAccumulator,
    cutlass::arch::OpClassTensorOp,
    cutlass::arch::Sm80,
    cutlass::gemm::GemmShape<64, 64, 16>,
    cutlass::gemm::GemmShape<32, 32, 16>,
    cutlass::gemm::GemmShape<8, 8, 4>,
    cutlass::epilogue::thread::LinearCombination<ElementC, 1, ElementAccumulator, ElementAccumulator>,
    cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
    3, // kStages
    cutlass::arch::OpMultiplyAddComplex,
    cutlass::BlasMode::kHermitian>::Rank2Kkernel;

  using Rank2K = cutlass::gemm::device::Rank2KGrouped<Rank2Kkernel>;

  test::gemm::device::TestbedGrouped<Rank2K> testbed;
  bool passed = testbed.run(24);
  EXPECT_TRUE(passed);
}

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(SM80_Device_Her2KGrouped_cf64n_cf64n_l_tensor_op_f64, 64x32x16_32x32x16) {

  using ElementA = cutlass::complex<double>;
  using LayoutA = cutlass::layout::ColumnMajor;
  using ElementB = cutlass::complex<double>;
  using LayoutB = cutlass::layout::ColumnMajor;
  using ElementC = cutlass::complex<double>;
  using LayoutC = cutlass::layout::ColumnMajor;
  using ElementAccumulator = cutlass::complex<double>;

  using Rank2Kkernel = typename cutlass::gemm::kernel::DefaultRank2KGrouped<
    ElementA, LayoutA, cutlass::ComplexTransform::kNone, 1,
    ElementB, LayoutB, cutlass::ComplexTransform::kNone, 1,
    ElementC, LayoutC, cutlass::FillMode::kLower,
    ElementAccumulator,
    cutlass::arch::OpClassTensorOp,
    cutlass::arch::Sm80,
    cutlass::gemm::GemmShape<64, 32, 16>,
    cutlass::gemm::GemmShape<32, 32, 16>,
    cutlass::gemm::GemmShape<8, 8, 4>,
    cutlass::epilogue::thread::LinearCombination<ElementC, 1, ElementAccumulator, ElementAccumulator>,
    cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
    3, // kStages
    cutlass::arch::OpMultiplyAddComplex,
    cutlass::BlasMode::kHermitian>::Rank2Kkernel;

  using Rank2K = cutlass::gemm::device::Rank2KGrouped<Rank2Kkernel>;

  test::gemm::device::TestbedGrouped<Rank2K> testbed;
  bool passed = testbed.run(24);
  EXPECT_TRUE(passed);
}

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(SM80_Device_Her2KGrouped_cf64n_cf64n_l_tensor_op_f64, 32x64x16_32x32x16) {

  using ElementA = cutlass::complex<double>;
  using LayoutA = cutlass::layout::ColumnMajor;
  using ElementB = cutlass::complex<double>;
  using LayoutB = cutlass::layout::ColumnMajor;
  using ElementC = cutlass::complex<double>;
  using LayoutC = cutlass::layout::ColumnMajor;
  using ElementAccumulator = cutlass::complex<double>;

  using Rank2Kkernel = typename cutlass::gemm::kernel::DefaultRank2KGrouped<
    ElementA, LayoutA, cutlass::ComplexTransform::kNone, 1,
    ElementB, LayoutB, cutlass::ComplexTransform::kNone, 1,
    ElementC, LayoutC, cutlass::FillMode::kLower,
    ElementAccumulator,
    cutlass::arch::OpClassTensorOp,
    cutlass::arch::Sm80,
    cutlass::gemm::GemmShape<32, 64, 16>,
    cutlass::gemm::GemmShape<32, 32, 16>,
    cutlass::gemm::GemmShape<8, 8, 4>,
    cutlass::epilogue::thread::LinearCombination<ElementC, 1, ElementAccumulator, ElementAccumulator>,
    cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
    3, // kStages
    cutlass::arch::OpMultiplyAddComplex,
    cutlass::BlasMode::kHermitian>::Rank2Kkernel;

  using Rank2K = cutlass::gemm::device::Rank2KGrouped<Rank2Kkernel>;

  test::gemm::device::TestbedGrouped<Rank2K> testbed;
  bool passed = testbed.run(24);
  EXPECT_TRUE(passed);
}

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(SM80_Device_Her2KGrouped_cf64n_cf64n_u_tensor_op_f64, 32x32x16_16x16x16) {

  using ElementA = cutlass::complex<double>;
  using LayoutA = cutlass::layout::ColumnMajor;
  using ElementB = cutlass::complex<double>;
  using LayoutB = cutlass::layout::ColumnMajor;
  using ElementC = cutlass::complex<double>;
  using LayoutC = cutlass::layout::ColumnMajor;
  using ElementAccumulator = cutlass::complex<double>;

  using Rank2Kkernel = typename cutlass::gemm::kernel::DefaultRank2KGrouped<
    ElementA, LayoutA, cutlass::ComplexTransform::kNone, 1,
    ElementB, LayoutB, cutlass::ComplexTransform::kNone, 1,
    ElementC, LayoutC, cutlass::FillMode::kUpper,
    ElementAccumulator,
    cutlass::arch::OpClassTensorOp,
    cutlass::arch::Sm80,
    cutlass::gemm::GemmShape<32, 32, 16>,
    cutlass::gemm::GemmShape<16, 16, 16>,
    cutlass::gemm::GemmShape<8, 8, 4>,
    cutlass::epilogue::thread::LinearCombination<ElementC, 1, ElementAccumulator, ElementAccumulator>,
    cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
    3, // kStages
    cutlass::arch::OpMultiplyAddComplex,
    cutlass::BlasMode::kHermitian>::Rank2Kkernel;

  using Rank2K = cutlass::gemm::device::Rank2KGrouped<Rank2Kkernel>;

  test::gemm::device::TestbedGrouped<Rank2K> testbed;
  bool passed = testbed.run(24);
  EXPECT_TRUE(passed);
}

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(SM80_Device_Her2KGrouped_cf64n_cf64n_u_tensor_op_f64, 64x32x16_32x32x16) {

  using ElementA = cutlass::complex<double>;
  using LayoutA = cutlass::layout::ColumnMajor;
  using ElementB = cutlass::complex<double>;
  using LayoutB = cutlass::layout::ColumnMajor;
  using ElementC = cutlass::complex<double>;
  using LayoutC = cutlass::layout::ColumnMajor;
  using ElementAccumulator = cutlass::complex<double>;

  using Rank2Kkernel = typename cutlass::gemm::kernel::DefaultRank2KGrouped<
    ElementA, LayoutA, cutlass::ComplexTransform::kNone, 1,
    ElementB, LayoutB, cutlass::ComplexTransform::kNone, 1,
    ElementC, LayoutC, cutlass::FillMode::kUpper,
    ElementAccumulator,
    cutlass::arch::OpClassTensorOp,
    cutlass::arch::Sm80,
    cutlass::gemm::GemmShape<64, 32, 16>,
    cutlass::gemm::GemmShape<32, 32, 16>,
    cutlass::gemm::GemmShape<8, 8, 4>,
    cutlass::epilogue::thread::LinearCombination<ElementC, 1, ElementAccumulator, ElementAccumulator>,
    cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
    3, // kStages
    cutlass::arch::OpMultiplyAddComplex,
    cutlass::BlasMode::kHermitian>::Rank2Kkernel;

  using Rank2K = cutlass::gemm::device::Rank2KGrouped<Rank2Kkernel>;

  test::gemm::device::TestbedGrouped<Rank2K> testbed;
  bool passed = testbed.run(24);
  EXPECT_TRUE(passed);
}

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(SM80_Device_Her2KGrouped_cf64n_cf64n_u_tensor_op_f64, 32x64x16_32x32x16) {

  using ElementA = cutlass::complex<double>;
  using LayoutA = cutlass::layout::ColumnMajor;
  using ElementB = cutlass::complex<double>;
  using LayoutB = cutlass::layout::ColumnMajor;
  using ElementC = cutlass::complex<double>;
  using LayoutC = cutlass::layout::ColumnMajor;
  using ElementAccumulator = cutlass::complex<double>;

  using Rank2Kkernel = typename cutlass::gemm::kernel::DefaultRank2KGrouped<
    ElementA, LayoutA, cutlass::ComplexTransform::kNone, 1,
    ElementB, LayoutB, cutlass::ComplexTransform::kNone, 1,
    ElementC, LayoutC, cutlass::FillMode::kUpper,
    ElementAccumulator,
    cutlass::arch::OpClassTensorOp,
    cutlass::arch::Sm80,
    cutlass::gemm::GemmShape<32, 64, 16>,
    cutlass::gemm::GemmShape<32, 32, 16>,
    cutlass::gemm::GemmShape<8, 8, 4>,
    cutlass::epilogue::thread::LinearCombination<ElementC, 1, ElementAccumulator, ElementAccumulator>,
    cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
    3, // kStages
    cutlass::arch::OpMultiplyAddComplex,
    cutlass::BlasMode::kHermitian>::Rank2Kkernel;

  using Rank2K = cutlass::gemm::device::Rank2KGrouped<Rank2Kkernel>;

  test::gemm::device::TestbedGrouped<Rank2K> testbed;
  bool passed = testbed.run(24);
  EXPECT_TRUE(passed);
}

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(SM80_Device_Her2KGrouped_cf64n_cf64n_u_tensor_op_f64, 32x32x16_16x16x16_ldd_neq_ldc) {

  using ElementA = cutlass::complex<double>;
  using LayoutA = cutlass::layout::ColumnMajor;
  using ElementB = cutlass::complex<double>;
  using LayoutB = cutlass::layout::ColumnMajor;
  using ElementC = cutlass::complex<double>;
  using LayoutC = cutlass::layout::ColumnMajor;
  using ElementAccumulator = cutlass::complex<double>;

  using Rank2Kkernel = typename cutlass::gemm::kernel::DefaultRank2KGrouped<
    ElementA, LayoutA, cutlass::ComplexTransform::kNone, 1,
    ElementB, LayoutB, cutlass::ComplexTransform::kNone, 1,
    ElementC, LayoutC, cutlass::FillMode::kUpper,
    ElementAccumulator,
    cutlass::arch::OpClassTensorOp,
    cutlass::arch::Sm80,
    cutlass::gemm::GemmShape<32, 32, 16>,
    cutlass::gemm::GemmShape<16, 16, 16>,
    cutlass::gemm::GemmShape<8, 8, 4>,
    cutlass::epilogue::thread::LinearCombination<ElementC, 1, ElementAccumulator, ElementAccumulator>,
    cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>,
    3, // kStages
    cutlass::arch::OpMultiplyAddComplex,
    cutlass::BlasMode::kHermitian>::Rank2Kkernel;

  using Rank2K = cutlass::gemm::device::Rank2KGrouped<Rank2Kkernel>;

  int const problem_count = 2;
  int const n = 64;
  int const k = 32;
  int const ldc = n;
  int const ldd = n + 7;

  std::vector<cutlass::gemm::GemmCoord> host_problems(problem_count, {n, n, k});
  std::vector<int64_t> host_lda(problem_count, n);
  std::vector<int64_t> host_ldb(problem_count, n);
  std::vector<int64_t> host_ldc(problem_count, ldc);
  std::vector<int64_t> host_ldd(problem_count, ldd);

  std::vector<ElementA> host_A(problem_count * n * k);
  std::vector<ElementB> host_B(problem_count * n * k, ElementB(1.0, 0.0));
  std::vector<ElementC> host_C(problem_count * ldc * n, ElementC(0.0, 0.0));
  std::vector<ElementC> host_D(problem_count * ldd * n, ElementC(0.0, 0.0));
  for (int g = 0; g < problem_count; ++g) {
    for (int p = 0; p < k; ++p) {
      for (int i = 0; i < n; ++i) {
        host_A[g * n * k + p * n + i] = ElementA(double(i + 1 + g), 0.0);
      }
    }
  }

  cutlass::device_memory::allocation<ElementA> dev_A(host_A.size());
  cutlass::device_memory::allocation<ElementB> dev_B(host_B.size());
  cutlass::device_memory::allocation<ElementC> dev_C(host_C.size());
  cutlass::device_memory::allocation<ElementC> dev_D(host_D.size());
  dev_A.copy_from_host(host_A.data());
  dev_B.copy_from_host(host_B.data());
  dev_C.copy_from_host(host_C.data());
  dev_D.copy_from_host(host_D.data());

  std::vector<ElementA *> h_ptr_A(problem_count);
  std::vector<ElementB *> h_ptr_B(problem_count);
  std::vector<ElementC *> h_ptr_C(problem_count);
  std::vector<ElementC *> h_ptr_D(problem_count);
  for (int g = 0; g < problem_count; ++g) {
    h_ptr_A[g] = dev_A.get() + g * n * k;
    h_ptr_B[g] = dev_B.get() + g * n * k;
    h_ptr_C[g] = dev_C.get() + g * ldc * n;
    h_ptr_D[g] = dev_D.get() + g * ldd * n;
  }

  cutlass::device_memory::allocation<cutlass::gemm::GemmCoord> d_problems(problem_count);
  cutlass::device_memory::allocation<int64_t> d_lda(problem_count), d_ldb(problem_count);
  cutlass::device_memory::allocation<int64_t> d_ldc(problem_count), d_ldd(problem_count);
  cutlass::device_memory::allocation<ElementA *> d_ptr_A(problem_count);
  cutlass::device_memory::allocation<ElementB *> d_ptr_B(problem_count);
  cutlass::device_memory::allocation<ElementC *> d_ptr_C(problem_count);
  cutlass::device_memory::allocation<ElementC *> d_ptr_D(problem_count);

  d_problems.copy_from_host(host_problems.data());
  d_lda.copy_from_host(host_lda.data());
  d_ldb.copy_from_host(host_ldb.data());
  d_ldc.copy_from_host(host_ldc.data());
  d_ldd.copy_from_host(host_ldd.data());
  d_ptr_A.copy_from_host(h_ptr_A.data());
  d_ptr_B.copy_from_host(h_ptr_B.data());
  d_ptr_C.copy_from_host(h_ptr_C.data());
  d_ptr_D.copy_from_host(h_ptr_D.data());

  int threadblock_count = Rank2K::sufficient(host_problems.data(), problem_count);
  typename Rank2K::Arguments args(
    cutlass::gemm::GemmUniversalMode::kGemm,
    d_problems.get(),
    problem_count,
    threadblock_count,
    {ElementAccumulator(1.0, 0.0), ElementAccumulator(0.0, 0.0)},
    d_ptr_A.get(), d_ptr_B.get(), d_ptr_C.get(), d_ptr_D.get(),
    d_lda.get(), d_ldb.get(), d_ldc.get(), d_ldd.get(),
    host_problems.data()
  );

  Rank2K op;
  size_t workspace_size = op.get_workspace_size(args);
  cutlass::device_memory::allocation<uint8_t> workspace(workspace_size);
  ASSERT_EQ(op.can_implement(args), cutlass::Status::kSuccess);
  ASSERT_EQ(op.initialize(args, workspace.get()), cutlass::Status::kSuccess);
  ASSERT_EQ(op(), cutlass::Status::kSuccess);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  std::vector<ElementC> out_D(problem_count * ldd * n);
  dev_D.copy_to_host(out_D.data());
  for (int g = 0; g < problem_count; ++g) {
    for (int j = 0; j < n; ++j) {
      for (int i = 0; i <= j; ++i) {
        ElementC got = out_D[g * ldd * n + j * ldd + i];
        ElementC want(double(k * (i + j + 2 + 2 * g)), 0.0);
        EXPECT_NEAR(got.real(), want.real(), 1e-9);
        EXPECT_NEAR(got.imag(), want.imag(), 1e-9);
      }
    }
  }
}

/////////////////////////////////////////////////////////////////////////////////////////////////

#endif // #if defined(CUTLASS_ARCH_MMA_SM80_SUPPORTED)

/////////////////////////////////////////////////////////////////////////////////////////////////
