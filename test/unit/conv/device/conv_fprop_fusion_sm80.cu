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
    \brief Tests for fused scale, bias and ReLU before split-K forward convolution.
*/

#include <algorithm>

#include "../../common/cutlass_unit_test.h"
#include "cutlass/conv/kernel/default_conv2d_fprop_fusion.h"
#include "cutlass/conv/kernel/default_conv3d_fprop_fusion.h"
#include "cutlass/conv/device/implicit_gemm_convolution_fusion.h"
#include "cutlass/util/host_tensor.h"
#include "cutlass/util/reference/host/convolution.h"

#if defined(CUTLASS_ARCH_MMA_SM80_SUPPORTED)

namespace {

using cutlass::conv::IteratorAlgorithm;
using cutlass::half_t;
using Epilogue = cutlass::epilogue::thread::LinearCombination<float, 4, float, float>;
using ThreadblockShape = cutlass::gemm::GemmShape<128, 128, 32>;
using WarpShape = cutlass::gemm::GemmShape<64, 64, 32>;
using InstructionShape = cutlass::gemm::GemmShape<16, 8, 16>;
using Swizzle = cutlass::gemm::threadblock::GemmIdentityThreadblockSwizzle<>;

template <typename Kernel>
void run_fprop(typename Kernel::ConvProblemSize const &problem) {
  using Conv = cutlass::conv::device::ImplicitGemmConvolutionFusion<Kernel>;
  using Layout = typename Kernel::LayoutA;

  cutlass::HostTensor<half_t, Layout> input(problem.activation_extent());
  cutlass::HostTensor<half_t, Layout> transformed(problem.activation_extent(), false);
  cutlass::HostTensor<half_t, Layout> filter(problem.filter_extent());
  cutlass::HostTensor<half_t, cutlass::layout::RowMajor> scale({1, problem.C});
  cutlass::HostTensor<half_t, cutlass::layout::RowMajor> bias({1, problem.C});
  cutlass::HostTensor<float, Layout> output(problem.output_extent());
  cutlass::HostTensor<float, Layout> reference(problem.output_extent(), false);

  // Distinguish every channel tile and keep all products and sums exactly representable.
  for (int c = 0; c < problem.C; ++c) {
    scale.host_data(c) = half_t(c + 1);
    bias.host_data(c) = half_t(c - 128);
  }
  for (int i = 0; i < problem.activation_size(); ++i) {
    int c = i % problem.C;
    input.host_data(i) = half_t(i % 5 - 2);
    float x = float(input.host_data(i)) * float(scale.host_data(c)) + float(bias.host_data(c));
    transformed.host_data(i) = half_t(std::max(0.f, x));
  }
  for (int i = 0; i < problem.filter_size(); ++i) {
    filter.host_data(i) = half_t(i % 7 - 3);
  }
  input.sync_device();
  filter.sync_device();
  scale.sync_device();
  bias.sync_device();

  typename Conv::Arguments args{
    problem, input.device_ref(), filter.device_ref(), scale.device_ref(), bias.device_ref(),
    output.device_ref(), output.device_ref(), {1.f, 0.f}, cutlass::conv::SplitKMode::kSerial
  };
  ASSERT_EQ(Conv::can_implement(args), cutlass::Status::kSuccess);
  cutlass::device_memory::allocation<uint8_t> workspace(Conv::get_workspace_size(args));
  Conv conv;
  ASSERT_EQ(conv(args, workspace.get()), cutlass::Status::kSuccess);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);
  output.sync_host();

  if constexpr (Kernel::kConvDim == 2) {
    cutlass::reference::host::Conv2dFprop(
      problem, transformed.host_ref(), filter.host_ref(), reference.host_ref(), reference.host_ref(), 1.f, 0.f);
  } else {
    cutlass::reference::host::Conv3dFprop(
      problem, transformed.host_ref(), filter.host_ref(), reference.host_ref(), reference.host_ref(), 1.f, 0.f);
  }
  for (int i = 0; i < problem.output_size(); ++i) {
    ASSERT_EQ(output.host_data(i), reference.host_data(i)) << "Output index " << i;
  }
}

template <IteratorAlgorithm Algorithm>
void test_conv2d(int slices) {
  using Layout = cutlass::layout::TensorNHWC;
  using Kernel = typename cutlass::conv::kernel::DefaultConv2dFpropFusion<
    half_t, Layout, half_t, Layout, half_t, cutlass::layout::RowMajor, float, Layout, float,
    cutlass::arch::OpClassTensorOp, cutlass::arch::Sm80, ThreadblockShape, WarpShape,
    InstructionShape, Epilogue, Swizzle, 4, cutlass::arch::OpMultiplyAdd, Algorithm
  >::Kernel;

  run_fprop<Kernel>({{1, 4, 5, 256}, {16, 3, 3, 256}, {0, 0, 0, 0}, {1, 1}, {1, 1},
                     cutlass::conv::Mode::kCrossCorrelation, slices});
}

template <IteratorAlgorithm Algorithm>
void test_conv3d(int slices) {
  using Layout = cutlass::layout::TensorNDHWC;
  using Kernel = typename cutlass::conv::kernel::DefaultConv3dFpropFusion<
    half_t, Layout, half_t, Layout, half_t, cutlass::layout::RowMajor, float, Layout, float,
    cutlass::arch::OpClassTensorOp, cutlass::arch::Sm80, ThreadblockShape, WarpShape,
    InstructionShape, Epilogue, Swizzle, 4, cutlass::arch::OpMultiplyAdd, Algorithm
  >::Kernel;

  run_fprop<Kernel>({{1, 3, 4, 5, 256}, {16, 2, 3, 3, 256}, cutlass::make_Coord(0, 0, 0),
                     cutlass::make_Coord(1, 1, 1), cutlass::make_Coord(1, 1, 1),
                     cutlass::conv::Mode::kCrossCorrelation, slices});
}

class FpropFusion : public ::testing::TestWithParam<int> {};

TEST_P(FpropFusion, Conv2dAnalytic) {
  test_conv2d<IteratorAlgorithm::kAnalytic>(GetParam());
}

TEST_P(FpropFusion, Conv2dOptimized) {
  test_conv2d<IteratorAlgorithm::kOptimized>(GetParam());
}

TEST_P(FpropFusion, Conv3dAnalytic) {
  test_conv3d<IteratorAlgorithm::kAnalytic>(GetParam());
}

TEST_P(FpropFusion, Conv3dOptimized) {
  test_conv3d<IteratorAlgorithm::kOptimized>(GetParam());
}

// Even with four slices, each slice crosses a full R*S or T*R*S boundary (256 / 4 > 32).
INSTANTIATE_TEST_SUITE_P(SM80_Device, FpropFusion, ::testing::Values(1, 2, 4));

} // namespace

#endif // defined(CUTLASS_ARCH_MMA_SM80_SUPPORTED)
