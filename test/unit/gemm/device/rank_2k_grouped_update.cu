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
#include "cutlass/cutlass.h"
#include "cutlass/epilogue/thread/linear_combination.h"
#include "cutlass/gemm/threadblock/threadblock_swizzle.h"
#include "cutlass/gemm/kernel/rank_2k_grouped.h"
#include "cutlass/gemm/kernel/default_rank_2k_grouped.h"

using namespace cutlass;
using namespace cutlass::gemm;
using namespace cutlass::gemm::kernel;

using Layout = layout::ColumnMajor;
using Epilogue = epilogue::thread::LinearCombination<
    double, 1, double, double>;

template <GroupScheduleMode Mode>
using Kernel = typename DefaultRank2KGrouped<
    double, Layout, ComplexTransform::kNone, 1,
    double, Layout, ComplexTransform::kNone, 1,
    double, Layout, FillMode::kLower,
    double,
    arch::OpClassTensorOp,
    arch::Sm80,
    GemmShape<32, 32, 16>,
    GemmShape<16, 16, 16>,
    GemmShape<8, 8, 4>,
    Epilogue,
    threadblock::GemmIdentityThreadblockSwizzle<>,
    4,
    arch::OpMultiplyAdd,
    BlasMode::kSymmetric,
    Mode
>::Rank2Kkernel;

template <GroupScheduleMode Mode>
void test_update() {
    using K = Kernel<Mode>;
    using Index = Layout::Stride::LongIndex;

    Index old_ld[] = {32, 32, 32, 32};
    Index new_ld[] = {64, 64, 64, 64};

    typename K::Arguments old_args{};
    old_args.lda = &old_ld[0];
    old_args.ldb = &old_ld[1];
    old_args.ldc = &old_ld[2];
    old_args.ldd = &old_ld[3];
    old_args.allow_early_exit = false;

    typename K::Arguments new_args = old_args;
    new_args.lda = &new_ld[0];
    new_args.ldb = &new_ld[1];
    new_args.ldc = &new_ld[2];
    new_args.ldd = &new_ld[3];
    new_args.epilogue = Epilogue::Params(2.0, 3.0);
    new_args.allow_early_exit = true;

    typename K::Params actual(old_args);
    actual.update(new_args);

    typename K::Params expected(new_args);

    EXPECT_EQ(actual.lda, expected.lda);
    EXPECT_EQ(actual.ldb, expected.ldb);
    EXPECT_EQ(actual.ldc, expected.ldc);
    EXPECT_EQ(actual.ldd, expected.ldd);
    EXPECT_EQ(actual.allow_early_exit,
            expected.allow_early_exit);
    EXPECT_EQ(actual.output_op.alpha,
            expected.output_op.alpha);
    EXPECT_EQ(actual.output_op.beta,
            expected.output_op.beta);
}

TEST(Rank2KGroupedParamsUpdate, DeviceOnly) {
    test_update<GroupScheduleMode::kDeviceOnly>();
}

TEST(Rank2KGroupedParamsUpdate, HostPrecompute) {
    test_update<GroupScheduleMode::kHostPrecompute>();
}

int main(int argc, char **argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
