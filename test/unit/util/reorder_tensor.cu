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

#include <algorithm>
#include <cstdint>
#include <vector>

#include "../common/cutlass_unit_test.h"

#include "cute/tensor.hpp"
#include "cutlass/detail/layout.hpp"
#include "cutlass/util/device_memory.h"
#include "cutlass/util/mixed_dtype_utils.hpp"

namespace {

using namespace cute;

template <class Element>
size_t alloc_elements(size_t logical_elements) {
  constexpr size_t bits = cutlass::sizeof_bits<Element>::value;
  if constexpr (bits < 8) {
    constexpr size_t elems_per_byte = 8 / bits;
    return ((logical_elements + elems_per_byte - 1) / elems_per_byte) * elems_per_byte;
  } else {
    return logical_elements;
  }
}

template <class Element>
size_t byte_size(size_t elements) {
  constexpr size_t bits = cutlass::sizeof_bits<Element>::value;
  if constexpr (bits < 8) {
    return (elements * bits + 7) / 8;
  } else {
    return elements * (bits / 8);
  }
}

template <class Element>
uint32_t read_elem(std::vector<uint8_t> const& buf, size_t idx) {
  constexpr size_t bits = cutlass::sizeof_bits<Element>::value;
  if constexpr (bits == 4) {
    return (buf[idx >> 1] >> ((idx & 1) * 4)) & 0xFu;
  } else if constexpr (bits == 8) {
    return buf[idx];
  } else if constexpr (bits == 16) {
    return static_cast<uint32_t>(buf[2 * idx]) | (static_cast<uint32_t>(buf[2 * idx + 1]) << 8);
  } else {
    static_assert(bits == 4 || bits == 8 || bits == 16, "Unsupported test element width");
    return 0;
  }
}

void fill_deterministic(std::vector<uint8_t>& buf, uint32_t seed = 12345u) {
  uint32_t s = seed;
  for (auto& b : buf) {
    s = s * 1664525u + 1013904223u;
    b = static_cast<uint8_t>(s >> 24);
  }
}

struct RowMajorSrc {};
struct ColMajorSrc {};
struct LayoutRightSrc {};

template <class SrcOrder>
auto make_src_layout(int n, int k, int l) {
  auto shape = make_shape(n, k, l);
  if constexpr (cute::is_same_v<SrcOrder, RowMajorSrc>) {
    return make_layout(shape, make_stride(k, _1{}, int64_t(n) * k));
  } else if constexpr (cute::is_same_v<SrcOrder, ColMajorSrc>) {
    return make_layout(shape, make_stride(_1{}, n, int64_t(n) * k));
  } else {
    return make_layout(shape, LayoutRight{});
  }
}

template <class Element, class LayoutAtom, class SrcOrder = RowMajorSrc>
void test_reorder_inplace(int n, int k, int l, bool expect_exact_cosize = true) {
  auto shape = make_shape(n, k, l);
  auto layout_src = make_src_layout<SrcOrder>(n, k, l);
  auto layout_dst = tile_to_shape(LayoutAtom{}, shape);

  size_t src_cosize = static_cast<size_t>(cosize(layout_src));
  size_t dst_cosize = static_cast<size_t>(cosize(layout_dst));
  if (expect_exact_cosize) {
    EXPECT_EQ(dst_cosize, static_cast<size_t>(size(layout_src)));
  }

  size_t buf_elems = alloc_elements<Element>(std::max(src_cosize, dst_cosize));
  size_t buf_bytes = byte_size<Element>(buf_elems);

  std::vector<uint8_t> h_src(buf_bytes, 0);
  std::vector<uint8_t> h_dst(buf_bytes, 0);
  fill_deterministic(h_src);

  cutlass::DeviceAllocation<Element> d_buf(buf_elems);
  ASSERT_EQ(cudaMemcpy(d_buf.get(), h_src.data(), buf_bytes, cudaMemcpyHostToDevice), cudaSuccess);

  cutlass::reorder_tensor(d_buf.get(), layout_src, layout_dst);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);
  ASSERT_EQ(cudaMemcpy(h_dst.data(), d_buf.get(), buf_bytes, cudaMemcpyDeviceToHost), cudaSuccess);

  size_t mismatches = 0;
  for (int b = 0; b < l; ++b) {
    for (int i = 0; i < n; ++i) {
      for (int j = 0; j < k; ++j) {
        size_t s_idx = static_cast<size_t>(layout_src(i, j, b));
        size_t d_idx = static_cast<size_t>(layout_dst(i, j, b));
        if (d_idx >= buf_elems || read_elem<Element>(h_dst, d_idx) != read_elem<Element>(h_src, s_idx)) {
          ++mismatches;
        }
      }
    }
  }
  EXPECT_EQ(mismatches, 0u) << "n=" << n << " k=" << k << " l=" << l;
}

template <class Element, class LayoutAtom, class SrcOrder = RowMajorSrc>
void test_reorder_out_of_place(
    int n, int k, int l, bool test_roundtrip = false, bool zero_init_dst = true) {
  auto shape = make_shape(n, k, l);
  auto layout_src = make_src_layout<SrcOrder>(n, k, l);
  auto layout_dst = tile_to_shape(LayoutAtom{}, shape);

  size_t src_elems = alloc_elements<Element>(static_cast<size_t>(cosize(layout_src)));
  size_t dst_elems = alloc_elements<Element>(static_cast<size_t>(cosize(layout_dst)));
  size_t src_bytes = byte_size<Element>(src_elems);
  size_t dst_bytes = byte_size<Element>(dst_elems);

  std::vector<uint8_t> h_src(src_bytes, 0);
  std::vector<uint8_t> h_dst(dst_bytes, 0);
  fill_deterministic(h_src, 67890u);

  cutlass::DeviceAllocation<Element> d_src(src_elems);
  cutlass::DeviceAllocation<Element> d_dst(dst_elems);
  ASSERT_EQ(cudaMemcpy(d_src.get(), h_src.data(), src_bytes, cudaMemcpyHostToDevice), cudaSuccess);
  if (zero_init_dst) {
    ASSERT_EQ(cudaMemset(d_dst.get(), 0, dst_bytes), cudaSuccess);
  }

  cutlass::reorder_tensor(d_src.get(), layout_src, d_dst.get(), layout_dst);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);
  ASSERT_EQ(cudaMemcpy(h_dst.data(), d_dst.get(), dst_bytes, cudaMemcpyDeviceToHost), cudaSuccess);

  size_t mismatches = 0;
  for (int b = 0; b < l; ++b) {
    for (int i = 0; i < n; ++i) {
      for (int j = 0; j < k; ++j) {
        size_t s_idx = static_cast<size_t>(layout_src(i, j, b));
        size_t d_idx = static_cast<size_t>(layout_dst(i, j, b));
        if (d_idx >= dst_elems || read_elem<Element>(h_dst, d_idx) != read_elem<Element>(h_src, s_idx)) {
          ++mismatches;
        }
      }
    }
  }
  EXPECT_EQ(mismatches, 0u) << "n=" << n << " k=" << k << " l=" << l;

  if (test_roundtrip) {
    cutlass::DeviceAllocation<Element> d_restored(src_elems);
    if (zero_init_dst) {
      ASSERT_EQ(cudaMemset(d_restored.get(), 0, src_bytes), cudaSuccess);
    }
    cutlass::reorder_tensor(d_dst.get(), layout_dst, d_restored.get(), layout_src);
    ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);

    std::vector<uint8_t> h_restored(src_bytes, 0);
    ASSERT_EQ(cudaMemcpy(h_restored.data(), d_restored.get(), src_bytes, cudaMemcpyDeviceToHost), cudaSuccess);
    size_t rt_mismatches = 0;
    for (int b = 0; b < l; ++b) {
      for (int i = 0; i < n; ++i) {
        for (int j = 0; j < k; ++j) {
          size_t s_idx = static_cast<size_t>(layout_src(i, j, b));
          if (read_elem<Element>(h_restored, s_idx) != read_elem<Element>(h_src, s_idx)) {
            ++rt_mismatches;
          }
        }
      }
    }
    EXPECT_EQ(rt_mismatches, 0u) << "roundtrip n=" << n << " k=" << k << " l=" << l;
  }
}

using AtomFP8 = decltype(cutlass::compute_memory_reordering_atom<cutlass::float_e4m3_t>());
using AtomBF16 = decltype(cutlass::compute_memory_reordering_atom<cutlass::bfloat16_t>());
using ValueShuffleBF16 = Layout<Shape<_2, _4>, Stride<_4, _1>>;
using MmaAtomShape1 = Layout<Shape<_1, _1>>;
using AtomBF16Shuf = decltype(cutlass::compute_memory_reordering_atom<
    cutlass::bfloat16_t, MmaAtomShape1, ValueShuffleBF16>());

}  // namespace

////////////////////////////////////////////////////////////////////////////////////////////////////

TEST(ReorderTensor, FP8Atom_Int4_NonMultipleOf256) {
  // Regression shapes from issue #4015 (K % 256 == 128) and controls (K % 256 == 0)
  // Using LayoutRight{} to match vLLM's W4A8 invocation verbatim
  test_reorder_inplace<cutlass::int4b_t, AtomFP8, LayoutRightSrc>(5120, 3200, 1);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8, LayoutRightSrc>(5120, 2176, 1);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8, LayoutRightSrc>(5120, 6400, 1);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8, LayoutRightSrc>(5120, 4352, 1);
}

TEST(ReorderTensor, FP8Atom_Int4_SmallAndBatchedShapes) {
  test_reorder_inplace<cutlass::int4b_t, AtomFP8>(16, 32, 1);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8>(16, 128, 1);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8>(16, 384, 2);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8>(32, 160, 3);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8, ColMajorSrc>(64, 160, 1);
  // Out-of-place into uninitialized destination buffers (no cudaMemset) to ensure full-byte writes without RMW
  test_reorder_out_of_place<cutlass::int4b_t, AtomFP8>(
      64, 320, 1, /*test_roundtrip=*/true, /*zero_init_dst=*/false);
  test_reorder_out_of_place<cutlass::int4b_t, AtomFP8>(
      32, 160, 2, /*test_roundtrip=*/true, /*zero_init_dst=*/false);
}

TEST(ReorderTensor, FP8Atom_Int4_PaddedDstLayout) {
  // K or N not divisible by AtomFP8 shape (16, 32) -> cosize(layout_dst) > size(layout_src)
  test_reorder_out_of_place<cutlass::int4b_t, AtomFP8>(16, 48, 1, /*test_roundtrip=*/true);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8>(16, 48, 1, /*expect_exact_cosize=*/false);
  test_reorder_out_of_place<cutlass::int4b_t, AtomFP8>(20, 32, 1, /*test_roundtrip=*/true);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8>(20, 32, 1, /*expect_exact_cosize=*/false);
  // Odd K / N exercising sub-byte boundary predication
  test_reorder_out_of_place<cutlass::int4b_t, AtomFP8>(16, 33, 1);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8>(16, 33, 1, /*expect_exact_cosize=*/false);
  test_reorder_out_of_place<cutlass::int4b_t, AtomFP8>(17, 33, 1);
  test_reorder_out_of_place<cutlass::int4b_t, AtomFP8>(16, 257, 1);
  test_reorder_inplace<cutlass::int4b_t, AtomFP8>(16, 257, 1, /*expect_exact_cosize=*/false);
}

TEST(ReorderTensor, BF16Atom_Int4_Mode0AndMode1Major) {
  // Mode-1 stride-1 (without ValueShuffle), including uninitialized out-of-place dst
  test_reorder_inplace<cutlass::int4b_t, AtomBF16>(32, 48, 1);
  test_reorder_inplace<cutlass::int4b_t, AtomBF16>(48, 144, 2);
  test_reorder_out_of_place<cutlass::int4b_t, AtomBF16>(
      32, 48, 1, /*test_roundtrip=*/true, /*zero_init_dst=*/false);
  test_reorder_out_of_place<cutlass::int4b_t, AtomBF16>(20, 48, 1, /*test_roundtrip=*/true);

  // Mode-0 stride-1 (with ValueShuffle)
  test_reorder_inplace<cutlass::int4b_t, AtomBF16Shuf>(32, 48, 1);
  test_reorder_inplace<cutlass::int4b_t, AtomBF16Shuf>(32, 192, 2);
  test_reorder_out_of_place<cutlass::int4b_t, AtomBF16Shuf>(17, 32, 1);
  test_reorder_out_of_place<cutlass::int4b_t, AtomBF16Shuf>(17, 33, 1);
}

TEST(ReorderTensor, ByteAndHalfTypes_And_StaticShape) {
  test_reorder_inplace<int8_t, AtomFP8>(32, 256, 1);
  test_reorder_inplace<int8_t, AtomFP8>(32, 192, 1);
  test_reorder_out_of_place<int8_t, AtomFP8>(32, 256, 1, /*test_roundtrip=*/true, /*zero_init_dst=*/false);
  test_reorder_out_of_place<int8_t, AtomFP8>(20, 48, 2, /*test_roundtrip=*/true);
  test_reorder_inplace<cutlass::half_t, AtomBF16>(32, 256, 1);
  test_reorder_out_of_place<cutlass::half_t, AtomBF16>(32, 256, 1, /*test_roundtrip=*/true, /*zero_init_dst=*/false);
  test_reorder_inplace<cutlass::half_t, AtomBF16Shuf>(32, 160, 1);
  test_reorder_out_of_place<cutlass::half_t, AtomBF16Shuf>(17, 33, 1, /*test_roundtrip=*/true);
  test_reorder_out_of_place<cutlass::int4b_t, AtomFP8>(32, 256, 2, /*test_roundtrip=*/true, /*zero_init_dst=*/false);

  // Static shape smaller than copy tiler (256)
  auto static_shape = make_shape(_16{}, _32{}, _1{});
  auto layout_src = make_layout(static_shape, LayoutRight{});
  auto layout_dst = tile_to_shape(AtomFP8{}, static_shape);
  constexpr size_t ne = 16 * 32;
  std::vector<uint8_t> h_src(ne / 2, 0), h_dst(ne / 2, 0);
  fill_deterministic(h_src, 54321u);
  cutlass::DeviceAllocation<cutlass::int4b_t> d_buf(ne);
  ASSERT_EQ(cudaMemcpy(d_buf.get(), h_src.data(), ne / 2, cudaMemcpyHostToDevice), cudaSuccess);
  cutlass::reorder_tensor(d_buf.get(), layout_src, layout_dst);
  ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);
  ASSERT_EQ(cudaMemcpy(h_dst.data(), d_buf.get(), ne / 2, cudaMemcpyDeviceToHost), cudaSuccess);
  size_t mismatches = 0;
  for (int i = 0; i < 16; ++i) {
    for (int j = 0; j < 32; ++j) {
      size_t s_idx = static_cast<size_t>(layout_src(i, j, 0));
      size_t d_idx = static_cast<size_t>(layout_dst(i, j, 0));
      if (read_elem<cutlass::int4b_t>(h_dst, d_idx) != read_elem<cutlass::int4b_t>(h_src, s_idx)) {
        ++mismatches;
      }
    }
  }
  EXPECT_EQ(mismatches, 0u);

  // In-place sub-byte reorder with odd cosize(layout_dst) (verifies byte-rounded temp/copy)
  {
    int const n = 1, k = 33;
    auto shape_odd = make_shape(n, k, 1);
    auto layout_odd_src = make_layout(shape_odd, make_stride(_1{}, n, n * k));
    auto layout_odd_dst = make_layout(shape_odd, make_stride(k, _1{}, n * k));
    EXPECT_EQ(cosize(layout_odd_dst), 33);
    size_t const buf_elems = alloc_elements<cutlass::int4b_t>(static_cast<size_t>(n * k));
    size_t const buf_bytes = byte_size<cutlass::int4b_t>(buf_elems);
    std::vector<uint8_t> h_in(buf_bytes, 0), h_out(buf_bytes, 0);
    fill_deterministic(h_in, 99999u);
    cutlass::DeviceAllocation<cutlass::int4b_t> d_odd(buf_elems);
    ASSERT_EQ(cudaMemcpy(d_odd.get(), h_in.data(), buf_bytes, cudaMemcpyHostToDevice), cudaSuccess);
    cutlass::reorder_tensor(d_odd.get(), layout_odd_src, layout_odd_dst);
    ASSERT_EQ(cudaDeviceSynchronize(), cudaSuccess);
    ASSERT_EQ(cudaMemcpy(h_out.data(), d_odd.get(), buf_bytes, cudaMemcpyDeviceToHost), cudaSuccess);
    size_t odd_mismatches = 0;
    for (int i = 0; i < n; ++i) {
      for (int j = 0; j < k; ++j) {
        size_t s_idx = static_cast<size_t>(layout_odd_src(i, j, 0));
        size_t d_idx = static_cast<size_t>(layout_odd_dst(i, j, 0));
        if (read_elem<cutlass::int4b_t>(h_out, d_idx) != read_elem<cutlass::int4b_t>(h_in, s_idx)) {
          ++odd_mismatches;
        }
      }
    }
    EXPECT_EQ(odd_mismatches, 0u);
  }
}

////////////////////////////////////////////////////////////////////////////////////////////////////
