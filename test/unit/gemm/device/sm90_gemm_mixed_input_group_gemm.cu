/***************************************************************************************************
 * Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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
    \brief Regression tests for SM90 grouped mixed-input GEMM with sub-byte weights.
*/

#include <cmath>
#include <cstdint>
#include <random>
#include <vector>

#include <cuda.h>

#include "cutlass/cutlass.h"
#include "cute/tensor.hpp"
#include "cutlass/numeric_types.h"
#include "cutlass/gemm/device/gemm_universal_adapter.h"
#include "cutlass/gemm/kernel/gemm_universal.hpp"
#include "cutlass/gemm/group_array_problem_shape.hpp"
#include "cutlass/gemm/collective/collective_builder.hpp"
#include "cutlass/epilogue/collective/collective_builder.hpp"
#include "cutlass/util/device_memory.h"
#include "cutlass/util/mixed_dtype_utils.hpp"
#include "cutlass/util/packed_stride.hpp"

#include "../../common/cutlass_unit_test.h"

#if defined(CUTLASS_ARCH_MMA_MODIFIABLE_TMA_SM90_SUPPORTED)

using namespace cute;

namespace {

// Allocates a device buffer whose end sits at the boundary of a mapped CUDA VMM granule
// followed by an unmapped reserved granule, so any out-of-bounds TMA read faults.
// Falls back to cudaMalloc if VMM is unavailable.
struct EdgeBuffer {
  void* ptr = nullptr;
  CUdeviceptr va = 0;
  CUmemGenericAllocationHandle handle = 0;
  size_t mapped_size = 0;
  size_t reserved_size = 0;
  bool is_vmm = false;

  bool allocate(size_t bytes, int device_id) {
    CUmemAllocationProp prop = {};
    prop.type = CU_MEM_ALLOCATION_TYPE_PINNED;
    prop.location.type = CU_MEM_LOCATION_TYPE_DEVICE;
    prop.location.id = device_id;

    size_t gran = 0;
    if (cuMemGetAllocationGranularity(&gran, &prop, CU_MEM_ALLOC_GRANULARITY_MINIMUM) == CUDA_SUCCESS && gran > 0) {
      size_t sz = ((bytes + gran - 1) / gran) * gran;
      if (sz == 0) {
        sz = gran;
      }
      if (cuMemAddressReserve(&va, 2 * sz, 0, 0, 0) == CUDA_SUCCESS) {
        if (cuMemCreate(&handle, sz, &prop, 0) == CUDA_SUCCESS) {
          if (cuMemMap(va, sz, 0, handle, 0) == CUDA_SUCCESS) {
            CUmemAccessDesc access = {};
            access.location = prop.location;
            access.flags = CU_MEM_ACCESS_FLAGS_PROT_READWRITE;
            if (cuMemSetAccess(va, sz, &access, 1) == CUDA_SUCCESS) {
              mapped_size = sz;
              reserved_size = 2 * sz;
              ptr = reinterpret_cast<void*>(va + (sz - bytes));
              is_vmm = true;
              return true;
            }
            cuMemUnmap(va, sz);
          }
          cuMemRelease(handle);
          handle = 0;
        }
        cuMemAddressFree(va, 2 * sz);
        va = 0;
      }
    }
    return cudaMalloc(&ptr, bytes ? bytes : 16) == cudaSuccess;
  }

  ~EdgeBuffer() {
    if (is_vmm) {
      cuMemUnmap(va, mapped_size);
      cuMemRelease(handle);
      cuMemAddressFree(va, reserved_size);
    }
    else if (ptr) {
      cudaFree(ptr);
    }
  }

  EdgeBuffer() = default;
  EdgeBuffer(EdgeBuffer const&) = delete;
  EdgeBuffer& operator=(EdgeBuffer const&) = delete;
};

template <class T>
cutlass::device_memory::allocation<T> upload_vec(std::vector<T> const& v) {
  cutlass::device_memory::allocation<T> buf(v.size());
  EXPECT_EQ(cudaMemcpy(buf.get(), v.data(), v.size() * sizeof(T), cudaMemcpyHostToDevice), cudaSuccess);
  return buf;
}

template <class MmaType, class ElementScale, class ScaleOp, bool UseScales>
void run_grouped_int4_test(std::vector<int> const& k_values, int M, int N) {
  using QuantType = cutlass::int4b_t;
  using ElementC = float;
  using ElementAcc = float;
  using ProblemShape = cutlass::gemm::GroupProblemShape<Shape<int, int, int>>;
  constexpr int TileK = 128 * 8 / cutlass::sizeof_bits<MmaType>::value;
  using TileShape = Shape<_128, _16, Int<TileK>>;
  using ClusterShape = Shape<_1, _1, _1>;

  using LayoutA_T = cutlass::layout::ColumnMajor;
  using LayoutB_T = cutlass::layout::RowMajor;
  using LayoutC_T = cutlass::layout::ColumnMajor;
  constexpr int AlignQuant = 128 / cutlass::sizeof_bits<QuantType>::value;
  constexpr int AlignAct = 128 / cutlass::sizeof_bits<MmaType>::value;

  using ElementA_Builder = cute::conditional_t<UseScales, cute::tuple<QuantType, ScaleOp>, QuantType>;

  using CollectiveEpilogue = typename cutlass::epilogue::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
      TileShape, ClusterShape,
      cutlass::epilogue::collective::EpilogueTileAuto,
      ElementAcc, ElementAcc,
      ElementC, LayoutC_T*, 4,
      ElementC, LayoutC_T*, 4,
      cutlass::epilogue::PtrArrayTmaWarpSpecializedCooperative>::CollectiveOp;

  using CollectiveMainloop = typename cutlass::gemm::collective::CollectiveBuilder<
      cutlass::arch::Sm90, cutlass::arch::OpClassTensorOp,
      ElementA_Builder, LayoutB_T*, AlignQuant,
      MmaType, LayoutA_T*, AlignAct,
      ElementAcc,
      TileShape, ClusterShape,
      cutlass::gemm::collective::StageCountAutoCarveout<
          static_cast<int>(sizeof(typename CollectiveEpilogue::SharedStorage))>,
      cutlass::gemm::KernelPtrArrayTmaWarpSpecializedCooperative>::CollectiveOp;

  using GemmKernel = cutlass::gemm::kernel::GemmUniversal<
      ProblemShape, CollectiveMainloop, CollectiveEpilogue>;
  using Gemm = cutlass::gemm::device::GemmUniversalAdapter<GemmKernel>;

  using StrideA = typename GemmKernel::InternalStrideA;
  using StrideB = typename GemmKernel::InternalStrideB;
  using StrideC = typename GemmKernel::InternalStrideC;
  using StrideS = typename CollectiveMainloop::StrideScale;

  int device_id = 0;
  ASSERT_EQ(cudaGetDevice(&device_id), cudaSuccess);
  ASSERT_EQ(cudaFree(0), cudaSuccess);

  int G = static_cast<int>(k_values.size());
  std::mt19937 rng(2024);
  float scale_choices[3] = {0.5f, 1.0f, 2.0f};

  std::vector<std::vector<float>> act_host(G);
  std::vector<std::vector<int>> quant_host(G);
  std::vector<std::vector<float>> scale_host(G);

  using NonVoidScaleOp = cute::conditional_t<UseScales, ScaleOp, uint8_t>;
  std::vector<cutlass::device_memory::allocation<MmaType>> act_dev(G);
  std::vector<EdgeBuffer> quant_dev(G);
  std::vector<cutlass::device_memory::allocation<NonVoidScaleOp>> scale_dev(G);
  std::vector<cutlass::device_memory::allocation<ElementC>> out_dev(G);

  std::vector<MmaType const*> ptr_act(G);
  std::vector<QuantType const*> ptr_quant(G);
  std::vector<NonVoidScaleOp const*> ptr_scale(G);
  std::vector<ElementC const*> ptr_C(G);
  std::vector<ElementC*> ptr_D(G);

  std::vector<StrideA> stride_A(G);
  std::vector<StrideB> stride_B(G);
  std::vector<StrideC> stride_C(G);
  std::vector<StrideS> stride_S(G);
  std::vector<typename ProblemShape::UnderlyingProblemShape> probs(G);

  int max_k = 0;
  for (int g = 0; g < G; ++g) {
    int K = k_values[g];
    if (K > max_k) {
      max_k = K;
    }
    int scale_k = 1; // per-column scales (chunk_size >= max_k)
    act_host[g].resize(static_cast<size_t>(M) * K);
    quant_host[g].resize(static_cast<size_t>(N) * K);
    scale_host[g].resize(static_cast<size_t>(N) * scale_k);

    for (auto& x : act_host[g]) x = float(int(rng() % 9) - 4) / 4.0f;
    for (auto& x : quant_host[g]) x = int(rng() % 16) - 8;
    for (auto& x : scale_host[g]) x = UseScales ? scale_choices[rng() % 3] : 1.0f;

    std::vector<MmaType> ah(act_host[g].size());
    for (size_t i = 0; i < ah.size(); ++i) ah[i] = MmaType(act_host[g][i]);

    std::vector<uint8_t> qh((static_cast<size_t>(N) * K + 1) / 2, 0);
    for (size_t i = 0; i < quant_host[g].size(); ++i) {
      qh[i / 2] |= static_cast<uint8_t>((quant_host[g][i] & 0xF) << ((i & 1) * 4));
    }

    act_dev[g] = upload_vec(ah);
    ASSERT_TRUE(quant_dev[g].allocate(qh.size(), device_id));
    out_dev[g].reset(static_cast<size_t>(M) * N);
    ASSERT_EQ(cudaMemset(out_dev[g].get(), 0xFF, static_cast<size_t>(M) * N * sizeof(ElementC)), cudaSuccess);

    if constexpr (cute::is_same_v<MmaType, cutlass::float_e4m3_t>) {
      auto tmp_q = upload_vec(qh);
      cutlass::unified_encode_int4b(
          reinterpret_cast<QuantType const*>(tmp_q.get()),
          reinterpret_cast<QuantType*>(quant_dev[g].ptr),
          static_cast<size_t>(N) * K);
      if constexpr (UseScales) {
        std::vector<ElementScale> sh(scale_host[g].size());
        for (size_t i = 0; i < sh.size(); ++i) sh[i] = ElementScale(scale_host[g][i]);
        scale_dev[g].reset(sh.size());
        auto tmp_s = upload_vec(sh);
        cutlass::pack_scale_fp8(tmp_s.get(), scale_dev[g].get(), sh.size());
      }
      ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);
    }
    else {
      ASSERT_EQ(cudaMemcpy(quant_dev[g].ptr, qh.data(), qh.size(), cudaMemcpyHostToDevice), cudaSuccess);
      if constexpr (UseScales) {
        std::vector<ElementScale> sh(scale_host[g].size());
        for (size_t i = 0; i < sh.size(); ++i) sh[i] = ElementScale(scale_host[g][i]);
        scale_dev[g].reset(sh.size());
        ASSERT_EQ(cudaMemcpy(scale_dev[g].get(), sh.data(), sh.size() * sizeof(ElementScale), cudaMemcpyHostToDevice), cudaSuccess);
      }
    }

    ptr_act[g] = act_dev[g].get();
    ptr_quant[g] = reinterpret_cast<QuantType const*>(quant_dev[g].ptr);
    ptr_scale[g] = UseScales ? scale_dev[g].get() : nullptr;
    ptr_C[g] = out_dev[g].get();
    ptr_D[g] = out_dev[g].get();

    stride_A[g] = cutlass::make_cute_packed_stride(StrideA{}, {N, K, 1});
    stride_B[g] = cutlass::make_cute_packed_stride(StrideB{}, {M, K, 1});
    stride_C[g] = cutlass::make_cute_packed_stride(StrideC{}, {N, M, 1});
    stride_S[g] = cutlass::make_cute_packed_stride(StrideS{}, {N, scale_k, 1});
    probs[g] = {N, M, K};
  }

  auto d_probs = upload_vec(probs);
  auto d_act = upload_vec(ptr_act);
  auto d_quant = upload_vec(ptr_quant);
  auto d_scale = upload_vec(ptr_scale);
  auto d_C = upload_vec(ptr_C);
  auto d_D = upload_vec(ptr_D);
  auto d_stride_A = upload_vec(stride_A);
  auto d_stride_B = upload_vec(stride_B);
  auto d_stride_C = upload_vec(stride_C);
  auto d_stride_S = upload_vec(stride_S);

  cutlass::KernelHardwareInfo hw;
  hw.device_id = device_id;
  hw.sm_count = cutlass::KernelHardwareInfo::query_device_multiprocessor_count(device_id);

  typename Gemm::Arguments args;
  decltype(args.epilogue.thread) fusion_args;
  fusion_args.alpha = 1.0f;
  fusion_args.beta = 0.0f;
  fusion_args.alpha_ptr = nullptr;
  fusion_args.beta_ptr = nullptr;
  fusion_args.alpha_ptr_array = nullptr;
  fusion_args.beta_ptr_array = nullptr;
  fusion_args.dAlpha = {cute::_0{}, cute::_0{}, 0};
  fusion_args.dBeta = {cute::_0{}, cute::_0{}, 0};

  if constexpr (UseScales) {
    // chunk_size >= K across all groups when problem shapes are device-side only
    int chunk_size = max_k;
    args = typename Gemm::Arguments{
        cutlass::gemm::GemmUniversalMode::kGrouped,
        {G, d_probs.get(), nullptr},
        {d_quant.get(), d_stride_A.get(), d_act.get(), d_stride_B.get(), d_scale.get(), d_stride_S.get(), chunk_size},
        {fusion_args, d_C.get(), d_stride_C.get(), d_D.get(), d_stride_C.get()},
        hw};
  }
  else {
    args = typename Gemm::Arguments{
        cutlass::gemm::GemmUniversalMode::kGrouped,
        {G, d_probs.get(), nullptr},
        {d_quant.get(), d_stride_A.get(), d_act.get(), d_stride_B.get()},
        {fusion_args, d_C.get(), d_stride_C.get(), d_D.get(), d_stride_C.get()},
        hw};
  }

  Gemm gemm;
  size_t ws_size = Gemm::get_workspace_size(args);
  cutlass::device_memory::allocation<uint8_t> workspace(ws_size);
  ASSERT_EQ(gemm.can_implement(args), cutlass::Status::kSuccess);
  ASSERT_EQ(gemm.initialize(args, workspace.get()), cutlass::Status::kSuccess);
  ASSERT_EQ(gemm.run(), cutlass::Status::kSuccess);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

  for (int g = 0; g < G; ++g) {
    int K = k_values[g];
    std::vector<float> host_D(static_cast<size_t>(M) * N);
    ASSERT_EQ(cudaMemcpy(host_D.data(), out_dev[g].get(), host_D.size() * sizeof(float), cudaMemcpyDeviceToHost), cudaSuccess);
    for (int m = 0; m < M; ++m) {
      for (int n = 0; n < N; ++n) {
        double acc = 0.0;
        double sum_abs = 0.0;
        for (int k = 0; k < K; ++k) {
          double t = double(act_host[g][static_cast<size_t>(m) * K + k]) *
                     double(quant_host[g][static_cast<size_t>(n) * K + k]) *
                     double(scale_host[g][n]);
          acc += t;
          sum_abs += std::fabs(t);
        }
        double got = double(host_D[static_cast<size_t>(m) * N + n]);
        double tol = cute::is_same_v<MmaType, cutlass::float_e4m3_t> ? std::ldexp(sum_abs, -10) : 0.0;
        EXPECT_LE(std::fabs(got - acc), tol) << "group=" << g << " m=" << m << " n=" << n << " K=" << K;
      }
    }
  }
}

} // namespace

TEST(SM90_Device_Gemm_s4_f8_f32_tensor_op_gmma_f32_group_gemm, non_tilek_multiple_k) {
  for (int K : {128, 160, 192, 320}) {
    run_grouped_int4_test<cutlass::float_e4m3_t, cutlass::float_e4m3_t, cutlass::Array<cutlass::float_e4m3_t, 8>, true>(
        std::vector<int>(4, K), /*M=*/7, /*N=*/256);
  }
  run_grouped_int4_test<cutlass::float_e4m3_t, cutlass::float_e4m3_t, cutlass::Array<cutlass::float_e4m3_t, 8>, true>(
      {128, 160, 192, 320}, /*M=*/7, /*N=*/256);
}

TEST(SM90_Device_Gemm_s4_bf16_f32_tensor_op_gmma_f32_group_gemm, non_tilek_multiple_k) {
  for (int K : {128, 160, 192}) {
    run_grouped_int4_test<cutlass::bfloat16_t, cutlass::bfloat16_t, cutlass::bfloat16_t, true>(
        std::vector<int>(4, K), /*M=*/7, /*N=*/256);
  }
  run_grouped_int4_test<cutlass::bfloat16_t, cutlass::bfloat16_t, cutlass::bfloat16_t, true>(
      {64, 160, 192, 224}, /*M=*/7, /*N=*/256);
}

TEST(SM90_Device_Gemm_s4_bf16_f32_tensor_op_gmma_f32_group_gemm, direct_convert_non_tilek_multiple_k) {
  run_grouped_int4_test<cutlass::bfloat16_t, void, void, false>(
      {128, 160, 192, 256}, /*M=*/7, /*N=*/256);
}

#endif // defined(CUTLASS_ARCH_MMA_MODIFIABLE_TMA_SM90_SUPPORTED)
