/***************************************************************************************************
 * Copyright (c) 2023 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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
    \brief Tests for device-wide Ptr-Array GEMM interface
*/

#include <iostream>

#include "cutlass/cutlass.h"
#include "cute/tensor.hpp"
#include "cute/atom/mma_atom.hpp"

#include "cutlass/numeric_types.h"

#include "cutlass/gemm/device/gemm_universal_adapter.h"
#include "cutlass/gemm/kernel/gemm_universal.hpp"
#include "cutlass/gemm/kernel/tile_scheduler.hpp"
#include "cutlass/gemm/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/sm70_epilogue_vectorized.hpp"
#include "cutlass/epilogue/collective/default_epilogue.hpp"
#include "cutlass/epilogue/thread/linear_combination.h"

#include "../../common/cutlass_unit_test.h"

#include "gemm_testbed_3x_ptr_array.hpp"

#if defined(CUTLASS_ARCH_MMA_MODIFIABLE_TMA_SM90_SUPPORTED)

using namespace cute;

TEST(SM90_Device_Gemm_f16t_f16t_f32n_tensor_op_gmma_f32_group_gemm, 128x128x64_2x2x1) {

// A matrix configuration
using         ElementA    = cutlass::half_t;                                // Element type for A matrix operand
using         LayoutA     = cutlass::layout::RowMajor;                      // Layout type for A matrix operand
constexpr int AlignmentA  = 128 / cutlass::sizeof_bits<ElementA>::value;    // Memory access granularity/alignment of A matrix in units of elements (up to 16 bytes)

// B matrix configuration
using         ElementB    = cutlass::half_t;                                // Element type for B matrix operand
using         LayoutB     = cutlass::layout::ColumnMajor;                   // Layout type for B matrix operand
constexpr int AlignmentB  = 128 / cutlass::sizeof_bits<ElementB>::value;    // Memory access granularity/alignment of B matrix in units of elements (up to 16 bytes)

// C/D matrix configuration
using         ElementC    = cutlass::half_t;                                // Element type for C and D matrix operands
using         LayoutC     = cutlass::layout::ColumnMajor;                   // Layout type for C and D matrix operands
constexpr int AlignmentC  = 128 / cutlass::sizeof_bits<ElementC>::value;    // Memory access granularity/alignment of C matrix in units of elements (up to 16 bytes)

// Core kernel configurations
using ElementAccumulator  = float;                                           // Element type for internal accumulation
using ArchTag             = cutlass::arch::Sm90;                             // Tag indicating the minimum SM that supports the intended feature
using OperatorClass       = cutlass::arch::OpClassTensorOp;                  // Operator class tag
using TileShape           = Shape<_128,_128,_64>;                            // Threadblock-level tile size
using ClusterShape        = Shape<_2,_2,_1>;                                 // Shape of the threadblocks in a cluster
using StageCountType = cutlass::gemm::collective::StageCountAuto;            // Stage count maximized based on the tile size
using KernelSchedule   = cutlass::gemm::KernelPtrArrayTmaWarpSpecializedCooperative;   // Kernel to launch
using EpilogueSchedule = cutlass::epilogue::PtrArrayTmaWarpSpecializedCooperative;   // Epilogue to launch

using CollectiveEpilogue = typename cutlass::epilogue::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    TileShape, ClusterShape,
    cutlass::epilogue::collective::EpilogueTileAuto,
    ElementAccumulator, ElementAccumulator,
    ElementC, LayoutC *, AlignmentC,
    ElementC, LayoutC *, AlignmentC,
    EpilogueSchedule
  >::CollectiveOp;

using CollectiveMainloop = typename cutlass::gemm::collective::CollectiveBuilder<
    ArchTag, OperatorClass,
    ElementA, LayoutA *, AlignmentA,
    ElementB, LayoutB *, AlignmentB,
    ElementAccumulator,
    TileShape, ClusterShape,
    cutlass::gemm::collective::StageCountAutoCarveout<
      static_cast<int>(sizeof(typename CollectiveEpilogue::SharedStorage))>,
    KernelSchedule
  >::CollectiveOp;

using GemmKernel = cutlass::gemm::kernel::GemmUniversal<
    cutlass::gemm::GroupProblemShape<Shape<int,int,int>>,
    CollectiveMainloop,
    CollectiveEpilogue
>;

  using namespace test::gemm::device;
  using Gemm = cutlass::gemm::device::GemmUniversalAdapter<GemmKernel>;
  bool result = TestAll<Gemm>(1.0, 1.0);
  EXPECT_TRUE(result);
  result = TestAll<Gemm>(1.0, 0.0);
  EXPECT_TRUE(result);
}

TEST(SM90_Device_Gemm_f16t_f16t_f32n_tensor_op_gmma_f32_group_gemm, 128x128x64_2x2x1_ReLu) {

// A matrix configuration
using         ElementA    = cutlass::half_t;                                // Element type for A matrix operand
using         LayoutA     = cutlass::layout::RowMajor;                      // Layout type for A matrix operand
constexpr int AlignmentA  = 128 / cutlass::sizeof_bits<ElementA>::value;    // Memory access granularity/alignment of A matrix in units of elements (up to 16 bytes)

// B matrix configuration
using         ElementB    = cutlass::half_t;                                // Element type for B matrix operand
using         LayoutB     = cutlass::layout::ColumnMajor;                   // Layout type for B matrix operand
constexpr int AlignmentB  = 128 / cutlass::sizeof_bits<ElementB>::value;    // Memory access granularity/alignment of B matrix in units of elements (up to 16 bytes)

// C/D matrix configuration
using         ElementC    = cutlass::half_t;                                // Element type for C and D matrix operands
using         LayoutC     = cutlass::layout::ColumnMajor;                   // Layout type for C and D matrix operands
constexpr int AlignmentC  = 128 / cutlass::sizeof_bits<ElementC>::value;    // Memory access granularity/alignment of C matrix in units of elements (up to 16 bytes)

// Core kernel configurations
using ElementAccumulator  = float;                                           // Element type for internal accumulation
using ArchTag             = cutlass::arch::Sm90;                             // Tag indicating the minimum SM that supports the intended feature
using OperatorClass       = cutlass::arch::OpClassTensorOp;                  // Operator class tag
using TileShape           = Shape<_128,_128,_64>;                            // Threadblock-level tile size
using ClusterShape        = Shape<_2,_2,_1>;                                 // Shape of the threadblocks in a cluster
using StageCountType = cutlass::gemm::collective::StageCountAuto;            // Stage count maximized based on the tile size
using KernelSchedule   = cutlass::gemm::KernelPtrArrayTmaWarpSpecializedCooperative;   // Kernel to launch
using EpilogueSchedule = cutlass::epilogue::PtrArrayTmaWarpSpecializedCooperative;   // Epilogue to launch

using CollectiveEpilogue = typename cutlass::epilogue::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    TileShape, ClusterShape,
    cutlass::epilogue::collective::EpilogueTileAuto,
    ElementAccumulator, ElementAccumulator,
    ElementC, LayoutC *, AlignmentC,
    ElementC, LayoutC *, AlignmentC,
    EpilogueSchedule,
    cutlass::epilogue::fusion::LinCombEltAct<cutlass::epilogue::thread::ReLu, ElementC, ElementAccumulator>
  >::CollectiveOp;

using CollectiveMainloop = typename cutlass::gemm::collective::CollectiveBuilder<
    ArchTag, OperatorClass,
    ElementA, LayoutA *, AlignmentA,
    ElementB, LayoutB *, AlignmentB,
    ElementAccumulator,
    TileShape, ClusterShape,
    cutlass::gemm::collective::StageCountAutoCarveout<
      static_cast<int>(sizeof(typename CollectiveEpilogue::SharedStorage))>,
    KernelSchedule
  >::CollectiveOp;

using GemmKernel = cutlass::gemm::kernel::GemmUniversal<
    cutlass::gemm::GroupProblemShape<Shape<int,int,int>>,
    CollectiveMainloop,
    CollectiveEpilogue
>;

  using namespace test::gemm::device;
  using Gemm = cutlass::gemm::device::GemmUniversalAdapter<GemmKernel>;
  bool result = TestAll<Gemm>(1.0, 1.0);
  EXPECT_TRUE(result);
  result = TestAll<Gemm>(1.0, 0.0);
  EXPECT_TRUE(result);
}

TEST(SM90_Device_Gemm_f16t_f16t_f32n_tensor_op_gmma_f32_group_gemm, 128x128x64_2x2x1_silu) {

// A matrix configuration
using         ElementA    = cutlass::half_t;                                // Element type for A matrix operand
using         LayoutA     = cutlass::layout::RowMajor;                      // Layout type for A matrix operand
constexpr int AlignmentA  = 128 / cutlass::sizeof_bits<ElementA>::value;    // Memory access granularity/alignment of A matrix in units of elements (up to 16 bytes)

// B matrix configuration
using         ElementB    = cutlass::half_t;                                // Element type for B matrix operand
using         LayoutB     = cutlass::layout::ColumnMajor;                   // Layout type for B matrix operand
constexpr int AlignmentB  = 128 / cutlass::sizeof_bits<ElementB>::value;    // Memory access granularity/alignment of B matrix in units of elements (up to 16 bytes)

// C/D matrix configuration
using         ElementC    = cutlass::half_t;                                // Element type for C and D matrix operands
using         LayoutC     = cutlass::layout::ColumnMajor;                   // Layout type for C and D matrix operands
constexpr int AlignmentC  = 128 / cutlass::sizeof_bits<ElementC>::value;    // Memory access granularity/alignment of C matrix in units of elements (up to 16 bytes)

// Core kernel configurations
using ElementAccumulator  = float;                                           // Element type for internal accumulation
using ArchTag             = cutlass::arch::Sm90;                             // Tag indicating the minimum SM that supports the intended feature
using OperatorClass       = cutlass::arch::OpClassTensorOp;                  // Operator class tag
using TileShape           = Shape<_128,_128,_64>;                            // Threadblock-level tile size
using ClusterShape        = Shape<_2,_2,_1>;                                 // Shape of the threadblocks in a cluster
using StageCountType = cutlass::gemm::collective::StageCountAuto;            // Stage count maximized based on the tile size
using KernelSchedule   = cutlass::gemm::KernelPtrArrayTmaWarpSpecializedCooperative;   // Kernel to launch
using EpilogueSchedule = cutlass::epilogue::PtrArrayTmaWarpSpecializedCooperative;   // Epilogue to launch

using CollectiveEpilogue = typename cutlass::epilogue::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    TileShape, ClusterShape,
    cutlass::epilogue::collective::EpilogueTileAuto,
    ElementAccumulator, ElementAccumulator,
    ElementC, LayoutC *, AlignmentC,
    ElementC, LayoutC *, AlignmentC,
    EpilogueSchedule,
    cutlass::epilogue::fusion::LinCombEltAct<cutlass::epilogue::thread::SiLu, ElementC, ElementAccumulator>
  >::CollectiveOp;

using CollectiveMainloop = typename cutlass::gemm::collective::CollectiveBuilder<
    ArchTag, OperatorClass,
    ElementA, LayoutA *, AlignmentA,
    ElementB, LayoutB *, AlignmentB,
    ElementAccumulator,
    TileShape, ClusterShape,
    cutlass::gemm::collective::StageCountAutoCarveout<
      static_cast<int>(sizeof(typename CollectiveEpilogue::SharedStorage))>,
    KernelSchedule
  >::CollectiveOp;

using GemmKernel = cutlass::gemm::kernel::GemmUniversal<
    cutlass::gemm::GroupProblemShape<Shape<int,int,int>>,
    CollectiveMainloop,
    CollectiveEpilogue
>;

  using namespace test::gemm::device;
  using Gemm = cutlass::gemm::device::GemmUniversalAdapter<GemmKernel>;
  bool result = TestAll<Gemm>(1.0, 1.0);
  EXPECT_TRUE(result);
  result = TestAll<Gemm>(1.0, 0.0);
  EXPECT_TRUE(result);
}

TEST(SM90_Device_Gemm_f16t_f16t_f32n_tensor_op_gmma_f32_group_gemm, 128x128x64_2x2x1_direct_store) {

// A matrix configuration
using         ElementA    = cutlass::half_t;                                // Element type for A matrix operand
using         LayoutA     = cutlass::layout::RowMajor;                      // Layout type for A matrix operand
constexpr int AlignmentA  = 128 / cutlass::sizeof_bits<ElementA>::value;    // Memory access granularity/alignment of A matrix in units of elements (up to 16 bytes)

// B matrix configuration
using         ElementB    = cutlass::half_t;                                // Element type for B matrix operand
using         LayoutB     = cutlass::layout::ColumnMajor;                   // Layout type for B matrix operand
constexpr int AlignmentB  = 128 / cutlass::sizeof_bits<ElementB>::value;    // Memory access granularity/alignment of B matrix in units of elements (up to 16 bytes)

// C/D matrix configuration
using         ElementC    = cutlass::half_t;                                // Element type for C and D matrix operands
using         LayoutC     = cutlass::layout::ColumnMajor;                   // Layout type for C and D matrix operands
constexpr int AlignmentC  = 128 / cutlass::sizeof_bits<ElementC>::value;    // Memory access granularity/alignment of C matrix in units of elements (up to 16 bytes)

// Core kernel configurations
using ElementAccumulator  = float;                                           // Element type for internal accumulation
using ArchTag             = cutlass::arch::Sm90;                             // Tag indicating the minimum SM that supports the intended feature
using OperatorClass       = cutlass::arch::OpClassTensorOp;                  // Operator class tag
using TileShape           = Shape<_128,_128,_64>;                            // Threadblock-level tile size
using ClusterShape        = Shape<_2,_2,_1>;                                 // Shape of the threadblocks in a cluster
using StageCountType = cutlass::gemm::collective::StageCountAuto;            // Stage count maximized based on the tile size
using KernelSchedule   = cutlass::gemm::KernelPtrArrayTmaWarpSpecializedCooperative;   // Kernel to launch
using EpilogueSchedule = cutlass::epilogue::PtrArrayNoSmemWarpSpecialized;             // Epilogue to launch

using CollectiveEpilogue = typename cutlass::epilogue::collective::CollectiveBuilder<
    cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
    TileShape, ClusterShape,
    cutlass::epilogue::collective::EpilogueTileAuto,
    ElementAccumulator, ElementAccumulator,
    ElementC, LayoutC *, AlignmentC,
    ElementC, LayoutC *, AlignmentC,
    EpilogueSchedule
  >::CollectiveOp;

using CollectiveMainloop = typename cutlass::gemm::collective::CollectiveBuilder<
    ArchTag, OperatorClass,
    ElementA, LayoutA *, AlignmentA,
    ElementB, LayoutB *, AlignmentB,
    ElementAccumulator,
    TileShape, ClusterShape,
    cutlass::gemm::collective::StageCountAutoCarveout<
      static_cast<int>(sizeof(typename CollectiveEpilogue::SharedStorage))>,
    KernelSchedule
  >::CollectiveOp;

using GemmKernel = cutlass::gemm::kernel::GemmUniversal<
    cutlass::gemm::GroupProblemShape<Shape<int,int,int>>,
    CollectiveMainloop,
    CollectiveEpilogue
>;

  using namespace test::gemm::device;
  using Gemm = cutlass::gemm::device::GemmUniversalAdapter<GemmKernel>;
  bool result = TestAll<Gemm>(1.0, 1.0);
  EXPECT_TRUE(result);
  result = TestAll<Gemm>(1.0, 0.0);
  EXPECT_TRUE(result);
}


TEST(SM90_Device_Gemm_f16t_f16t_f32n_tensor_op_gmma_f32_group_gemm, CanImplementPerGroupStrideAlignment) {
  using EA = cutlass::bfloat16_t;
  using EC = cutlass::half_t;
  using TileShape = Shape<_128, _128, _64>;
  using ClusterShape = Shape<_1, _1, _1>;

  using GroupedProblemShape = cutlass::gemm::GroupProblemShape<Shape<int, int, int>>;
  using GroupedEpilogue = typename cutlass::epilogue::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
      TileShape, ClusterShape, cutlass::epilogue::collective::EpilogueTileAuto,
      float, float,
      EC, cutlass::layout::RowMajor*, 8,
      EC, cutlass::layout::RowMajor*, 8,
      cutlass::epilogue::PtrArrayTmaWarpSpecializedCooperative>::CollectiveOp;
  using GroupedMainloop = typename cutlass::gemm::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
      EA, cutlass::layout::RowMajor*, 8,
      EA, cutlass::layout::ColumnMajor*, 8,
      float, TileShape, ClusterShape,
      cutlass::gemm::collective::StageCountAutoCarveout<static_cast<int>(sizeof(typename GroupedEpilogue::SharedStorage))>,
      cutlass::gemm::KernelPtrArrayTmaWarpSpecializedCooperative>::CollectiveOp;
  using GroupedKernel = cutlass::gemm::kernel::GemmUniversal<GroupedProblemShape, GroupedMainloop, GroupedEpilogue>;
  using GroupedGemm = cutlass::gemm::device::GemmUniversalAdapter<GroupedKernel>;

  using StrideA = typename GroupedKernel::InternalStrideA;
  using StrideB = typename GroupedKernel::InternalStrideB;
  using StrideC = typename GroupedKernel::InternalStrideC;
  using StrideD = typename GroupedKernel::InternalStrideD;
  using UPS = typename GroupedProblemShape::UnderlyingProblemShape;

  cutlass::KernelHardwareInfo hw{};
  hw.device_id = 0;
  hw.sm_count = 16;

  auto check_grouped = [&](bool use_device_strides, int padA, int padB, int padC, int padD, int pad_group, bool null_c = false) {
    constexpr int G = 4;
    int const Ms[G] = {64, 200, 16, 128};
    constexpr int N = 256, K = 512;
    std::vector<UPS> shapes;
    std::vector<StrideA> sA;
    std::vector<StrideB> sB;
    std::vector<StrideC> sC;
    std::vector<StrideD> sD;
    for (int g = 0; g < G; ++g) {
      shapes.push_back({Ms[g], N, K});
      auto a = cutlass::make_cute_packed_stride(StrideA{}, {Ms[g], K, 1});
      if (g == pad_group) get<0>(a) += padA;
      sA.push_back(a);
      auto b = cutlass::make_cute_packed_stride(StrideB{}, {N, K, 1});
      if (g == pad_group) get<0>(b) += padB;
      sB.push_back(b);
      auto c = cutlass::make_cute_packed_stride(StrideC{}, {Ms[g], N, 1});
      if (g == pad_group) get<0>(c) += padC;
      sC.push_back(c);
      auto d = cutlass::make_cute_packed_stride(StrideD{}, {Ms[g], N, 1});
      if (g == pad_group) get<0>(d) += padD;
      sD.push_back(d);
    }

    cutlass::DeviceAllocation<StrideA> d_sA;
    cutlass::DeviceAllocation<StrideB> d_sB;
    cutlass::DeviceAllocation<StrideC> d_sC;
    cutlass::DeviceAllocation<StrideD> d_sD;
    if (use_device_strides) {
      d_sA.reset(G); d_sA.copy_from_host(sA.data());
      d_sB.reset(G); d_sB.copy_from_host(sB.data());
      if (!null_c) { d_sC.reset(G); d_sC.copy_from_host(sC.data()); }
      d_sD.reset(G); d_sD.copy_from_host(sD.data());
    }

    EC const* dummy_c_ptr = nullptr;
    typename GroupedGemm::Arguments args{
        cutlass::gemm::GemmUniversalMode::kGrouped,
        {G, nullptr, shapes.data()},
        {nullptr, use_device_strides ? d_sA.get() : sA.data(),
         nullptr, use_device_strides ? d_sB.get() : sB.data()},
        {{1.f, null_c ? 0.f : 1.f},
         null_c ? nullptr : &dummy_c_ptr,
         null_c ? nullptr : (use_device_strides ? d_sC.get() : sC.data()),
         nullptr, use_device_strides ? d_sD.get() : sD.data()},
        hw};
    return GroupedGemm::can_implement(args);
  };

  // Device-resident per-group strides
  EXPECT_EQ(check_grouped(true, 0, 0, 0, 0, 1), cutlass::Status::kSuccess);
  EXPECT_EQ(check_grouped(true, 8, 0, 0, 0, 1), cutlass::Status::kSuccess);
  EXPECT_EQ(check_grouped(true, 16, 0, 0, 0, 0), cutlass::Status::kSuccess);
  EXPECT_EQ(check_grouped(true, 0, 0, 0, 0, 1, true), cutlass::Status::kSuccess);
  EXPECT_EQ(check_grouped(true, 4, 0, 0, 0, 0), cutlass::Status::kInvalid);
  EXPECT_EQ(check_grouped(true, 4, 0, 0, 0, 1), cutlass::Status::kInvalid);
  EXPECT_EQ(check_grouped(true, 4, 0, 0, 0, 3), cutlass::Status::kInvalid);
  EXPECT_EQ(check_grouped(true, 2, 0, 0, 0, 1), cutlass::Status::kInvalid);
  EXPECT_EQ(check_grouped(true, 12, 0, 0, 0, 1), cutlass::Status::kInvalid);
  EXPECT_EQ(check_grouped(true, 1, 0, 0, 0, 2), cutlass::Status::kInvalid);
  EXPECT_EQ(check_grouped(true, 0, 4, 0, 0, 1), cutlass::Status::kInvalid);
  EXPECT_EQ(check_grouped(true, 0, 0, 4, 0, 1), cutlass::Status::kInvalid);
  EXPECT_EQ(check_grouped(true, 0, 0, 0, 4, 1), cutlass::Status::kInvalid);

  // Host-resident per-group strides
  EXPECT_EQ(check_grouped(false, 8, 8, 8, 8, 2), cutlass::Status::kSuccess);
  EXPECT_EQ(check_grouped(false, 4, 0, 0, 0, 1), cutlass::Status::kInvalid);
  EXPECT_EQ(check_grouped(false, 0, 0, 0, 4, 2), cutlass::Status::kInvalid);

  // Empty groups (num_groups == 0 and zero-sized M == 0 group) and null stride pointers
  {
    std::vector<UPS> shapes_with_empty = {{0, 256, 512}, {64, 256, 512}};
    std::vector<StrideA> sA = {
        StrideA{3, _1{}, _0{}}, // arbitrary stride on 0-row group
        cutlass::make_cute_packed_stride(StrideA{}, {64, 512, 1})};
    std::vector<StrideB> sB(2, cutlass::make_cute_packed_stride(StrideB{}, {256, 512, 1}));
    std::vector<StrideD> sD = {
        StrideD{3, _1{}, _0{}}, // arbitrary stride on 0-row group
        cutlass::make_cute_packed_stride(StrideD{}, {64, 256, 1})};
    typename GroupedGemm::Arguments args_empty_grp{
        cutlass::gemm::GemmUniversalMode::kGrouped,
        {2, nullptr, shapes_with_empty.data()},
        {nullptr, sA.data(), nullptr, sB.data()},
        {{1.f, 0.f}, nullptr, nullptr, nullptr, sD.data()},
        hw};
    EXPECT_EQ(GroupedGemm::can_implement(args_empty_grp), cutlass::Status::kSuccess);

    typename GroupedGemm::Arguments args_zero_groups{
        cutlass::gemm::GemmUniversalMode::kGrouped,
        {0, nullptr, shapes_with_empty.data()},
        {},
        {{1.f, 0.f}},
        hw};
    EXPECT_EQ(GroupedGemm::can_implement(args_zero_groups), cutlass::Status::kSuccess);
  }

  // Ptr-Array GEMM (kArray, value strides)
  using ArrayProblemShape = cutlass::gemm::ArrayProblemShape<Shape<int, int, int, int>>;
  using ArrayEpilogue = typename cutlass::epilogue::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
      TileShape, ClusterShape, cutlass::epilogue::collective::EpilogueTileAuto,
      float, float,
      EC, cutlass::layout::RowMajor, 8,
      EC, cutlass::layout::RowMajor, 8,
      cutlass::epilogue::PtrArrayTmaWarpSpecializedCooperative>::CollectiveOp;
  using ArrayMainloop = typename cutlass::gemm::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
      EA, cutlass::layout::RowMajor, 8,
      EA, cutlass::layout::ColumnMajor, 8,
      float, TileShape, ClusterShape,
      cutlass::gemm::collective::StageCountAutoCarveout<static_cast<int>(sizeof(typename ArrayEpilogue::SharedStorage))>,
      cutlass::gemm::KernelPtrArrayTmaWarpSpecializedCooperative>::CollectiveOp;
  using ArrayKernel = cutlass::gemm::kernel::GemmUniversal<ArrayProblemShape, ArrayMainloop, ArrayEpilogue>;
  using ArrayGemm = cutlass::gemm::device::GemmUniversalAdapter<ArrayKernel>;

  {
    int M = 128, N = 256, K = 512, L = 4;
    auto sA_ok = cutlass::make_cute_packed_stride(typename ArrayKernel::InternalStrideA{}, {M, K, 1});
    auto sA_bad = sA_ok; get<0>(sA_bad) += 4;
    auto sB = cutlass::make_cute_packed_stride(typename ArrayKernel::InternalStrideB{}, {N, K, 1});
    auto sC = cutlass::make_cute_packed_stride(typename ArrayKernel::InternalStrideC{}, {M, N, 1});
    auto sD_ok = sC;
    auto sD_bad = sD_ok; get<0>(sD_bad) += 4;

    typename ArrayGemm::Arguments args_ok{
        cutlass::gemm::GemmUniversalMode::kArray, {{M, N, K, L}},
        {nullptr, sA_ok, nullptr, sB}, {{1.f, 0.f}, nullptr, sC, nullptr, sD_ok}, hw};
    typename ArrayGemm::Arguments args_badA{
        cutlass::gemm::GemmUniversalMode::kArray, {{M, N, K, L}},
        {nullptr, sA_bad, nullptr, sB}, {{1.f, 0.f}, nullptr, sC, nullptr, sD_ok}, hw};
    typename ArrayGemm::Arguments args_badD{
        cutlass::gemm::GemmUniversalMode::kArray, {{M, N, K, L}},
        {nullptr, sA_ok, nullptr, sB}, {{1.f, 0.f}, nullptr, sC, nullptr, sD_bad}, hw};

    EXPECT_EQ(ArrayGemm::can_implement(args_ok), cutlass::Status::kSuccess);
    EXPECT_EQ(ArrayGemm::can_implement(args_badA), cutlass::Status::kInvalid);
    EXPECT_EQ(ArrayGemm::can_implement(args_badD), cutlass::Status::kInvalid);
  }
}

#endif // defined(CUTLASS_ARCH_MMA_MODIFIABLE_TMA_SM90_SUPPORTED)
