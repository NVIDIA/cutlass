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
    \brief Tests alignment of cutlass::transform::threadblock::PredicatedTileIterator::Fragment
           and PredicatedTileIterator2dThreadTile::Fragment against AccessType.
*/

#include <cstddef>
#include <cstdint>
#include <type_traits>
#include <vector>

#include "../../common/cutlass_unit_test.h"

#include "cutlass/cutlass.h"
#include "cutlass/array.h"
#include "cutlass/half.h"
#include "cutlass/integer_subbyte.h"
#include "cutlass/layout/matrix.h"
#include "cutlass/layout/pitch_linear.h"
#include "cutlass/matrix_shape.h"
#include "cutlass/transform/pitch_linear_thread_map.h"
#include "cutlass/transform/threadblock/predicated_tile_iterator.h"
#include "cutlass/transform/threadblock/predicated_tile_iterator_2dthreadtile.h"

#include "cutlass/util/device_memory.h"
#include "cutlass/util/host_tensor.h"
#include "cutlass/util/reference/host/tensor_fill.h"

/////////////////////////////////////////////////////////////////////////////////////////////////

namespace test {
namespace transform {
namespace threadblock {

namespace {

template <typename Iterator>
void verify_fragment_alignment() {
  using Fragment = typename Iterator::Fragment;
  using AccessType = typename Iterator::AccessType;
  using BaseArray = cutlass::Array<typename Iterator::Element, Fragment::kElements>;

  static_assert(
      alignof(Fragment) >= alignof(AccessType),
      "PredicatedTileIterator::Fragment must be at least as aligned as AccessType");
  static_assert(
      sizeof(Fragment) == sizeof(BaseArray),
      "Aligned Fragment must not add unexpected size overhead beyond cutlass::Array");
  static_assert(
      std::is_base_of<BaseArray, Fragment>::value,
      "Fragment must derive publicly from cutlass::Array");
  static_assert(
      std::is_trivially_copyable<Fragment>::value,
      "Fragment must remain trivially copyable");

  EXPECT_GE(alignof(Fragment), alignof(AccessType));
  EXPECT_EQ(sizeof(Fragment), sizeof(BaseArray));
}

template <typename PadType, typename Fragment>
struct LocalFragmentFrame {
  PadType pad;
  Fragment frag;
};

template <typename PadType>
__device__ __noinline__ void escape_pad(PadType *p) {
  *p = static_cast<PadType>(*p ^ PadType(1));
}

template <typename Fragment>
__device__ __noinline__ void escape_fragment(Fragment const &frag, uint32_t *sink) {
  unsigned char const *bytes = reinterpret_cast<unsigned char const *>(&frag);
  uint32_t acc = 0;
  CUTLASS_PRAGMA_NO_UNROLL
  for (size_t i = 0; i < sizeof(Fragment); ++i) {
    acc = (acc * 33u) ^ static_cast<uint32_t>(bytes[i]);
  }
  *sink = acc;
}

template <typename Iterator, typename PadType>
__global__ void local_memory_roundtrip_kernel(
    typename Iterator::Params dst_params,
    typename Iterator::Element *dst_pointer,
    typename Iterator::Params src_params,
    typename Iterator::Element *src_pointer,
    typename Iterator::TensorCoord extent,
    uint32_t *sink,
    uintptr_t *frag_addrs) {
  int tid = threadIdx.x;

  // Place a narrow field before frag and escape both addresses to __noinline__
  // callees so the compiler homes frame in addressable local memory. An
  // under-aligned Fragment would land misaligned relative to AccessType and
  // fault on vectorized local-memory accesses (e.g. STL.128).
  LocalFragmentFrame<PadType, typename Iterator::Fragment> frame;
  frame.pad = static_cast<PadType>(tid);
  escape_pad(&frame.pad);

  frame.frag.clear();

  Iterator src_iterator(src_params, src_pointer, extent, tid);
  Iterator dst_iterator(dst_params, dst_pointer, extent, tid);

  src_iterator.load(frame.frag);
  escape_fragment(frame.frag, sink + tid);
  dst_iterator.store(frame.frag);

  frag_addrs[tid] = reinterpret_cast<uintptr_t>(&frame.frag);
  sink[tid] ^= static_cast<uint32_t>(frame.pad);
}

template <typename Iterator, typename PadType, int kThreads>
void run_local_memory_roundtrip(typename Iterator::TensorCoord extent) {
  using Element = typename Iterator::Element;
  using Layout = typename Iterator::Layout;
  using Frame = LocalFragmentFrame<PadType, typename Iterator::Fragment>;

  verify_fragment_alignment<Iterator>();
  static_assert(
      offsetof(Frame, frag) % alignof(typename Iterator::AccessType) == 0,
      "Fragment member offset in struct must satisfy AccessType alignment");

  cutlass::HostTensor<Element, Layout> src_tensor(extent);
  cutlass::HostTensor<Element, Layout> dst_tensor(extent);

  cutlass::reference::host::BlockFillSequential(
      src_tensor.host_data(), src_tensor.capacity());
  cutlass::reference::host::TensorFill(dst_tensor.host_view(), Element(0));

  src_tensor.sync_device();
  dst_tensor.sync_device();

  cutlass::DeviceAllocation<uint32_t> d_sink(kThreads);
  cutlass::DeviceAllocation<uintptr_t> d_addrs(kThreads);

  typename Iterator::Params src_params(src_tensor.layout());
  typename Iterator::Params dst_params(dst_tensor.layout());

  local_memory_roundtrip_kernel<Iterator, PadType><<<dim3(1, 1), dim3(kThreads, 1)>>>(
      dst_params,
      dst_tensor.device_data(),
      src_params,
      src_tensor.device_data(),
      extent,
      d_sink.get(),
      d_addrs.get());

  cudaError_t err = cudaDeviceSynchronize();
  ASSERT_EQ(err, cudaSuccess) << "CUDA error: " << cudaGetErrorString(err);

  std::vector<uintptr_t> h_addrs(kThreads, 0);
  d_addrs.copy_to_host(h_addrs.data());
  for (int t = 0; t < kThreads; ++t) {
    EXPECT_EQ(h_addrs[t] % alignof(typename Iterator::AccessType), size_t(0))
        << "Thread " << t << " local-memory Fragment address 0x"
        << std::hex << h_addrs[t] << std::dec
        << " is not aligned to alignof(AccessType)="
        << alignof(typename Iterator::AccessType);
  }

  dst_tensor.sync_host();
  for (size_t i = 0; i < src_tensor.capacity(); ++i) {
    ASSERT_EQ(dst_tensor.host_data()[i], src_tensor.host_data()[i])
        << "Mismatch at flat index " << i;
  }
}

}  // namespace

}  // namespace threadblock
}  // namespace transform
}  // namespace test

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(Transform_threadblock_PredicatedTileIterator, FragmentAlignment_AllSpecializations) {
  namespace tb = cutlass::transform::threadblock;
  using test::transform::threadblock::verify_fragment_alignment;

  // PitchLinear: half_t across 16B, 8B, 4B, and 2B accesses (including AccessSize=1
  // where natural alignof(Array<half_t, N>) == 4 > alignof(AccessType) == 2).
  {
    using Shape = cutlass::layout::PitchLinearShape<64, 32>;
    using WarpRakedMap8 = cutlass::transform::PitchLinearWarpRakedThreadMap<
        Shape, 32, cutlass::layout::PitchLinearShape<8, 4>, 8>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, cutlass::half_t, cutlass::layout::PitchLinear, 1, WarpRakedMap8, 8>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, cutlass::half_t, cutlass::layout::PitchLinear, 1, WarpRakedMap8, 4>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, cutlass::half_t, cutlass::layout::PitchLinear, 1, WarpRakedMap8, 2>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, cutlass::half_t, cutlass::layout::PitchLinear, 1, WarpRakedMap8, 1>>();
  }

  // PitchLinear: float across 16B, 8B, and 4B accesses.
  {
    using Shape = cutlass::layout::PitchLinearShape<64, 16>;
    using StripMap4 = cutlass::transform::PitchLinearStripminedThreadMap<Shape, 32, 4>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, float, cutlass::layout::PitchLinear, 1, StripMap4, 4>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, float, cutlass::layout::PitchLinear, 1, StripMap4, 2>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, float, cutlass::layout::PitchLinear, 1, StripMap4, 1>>();
  }

  // PitchLinear: int8_t across 16B, 8B, 4B, and 1B accesses.
  {
    using Shape = cutlass::layout::PitchLinearShape<128, 16>;
    using StripMap16 = cutlass::transform::PitchLinearStripminedThreadMap<Shape, 32, 16>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, int8_t, cutlass::layout::PitchLinear, 1, StripMap16, 16>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, int8_t, cutlass::layout::PitchLinear, 1, StripMap16, 8>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, int8_t, cutlass::layout::PitchLinear, 1, StripMap16, 4>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape, int8_t, cutlass::layout::PitchLinear, 1, StripMap16, 1>>();
  }

  // PitchLinear: sub-byte int4b_t (including 1B/2B accesses where Array storage is uint32_t)
  // and uint1b_t (16B access).
  {
    using Shape4b = cutlass::layout::PitchLinearShape<256, 8>;
    using StripMap32 = cutlass::transform::PitchLinearStripminedThreadMap<Shape4b, 32, 32>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape4b, cutlass::int4b_t, cutlass::layout::PitchLinear, 1, StripMap32, 32>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape4b, cutlass::int4b_t, cutlass::layout::PitchLinear, 1, StripMap32, 16>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape4b, cutlass::int4b_t, cutlass::layout::PitchLinear, 1, StripMap32, 8>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape4b, cutlass::int4b_t, cutlass::layout::PitchLinear, 1, StripMap32, 4>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape4b, cutlass::int4b_t, cutlass::layout::PitchLinear, 1, StripMap32, 2>>();

    using Shape1b = cutlass::layout::PitchLinearShape<512, 8>;
    using StripMap128 = cutlass::transform::PitchLinearStripminedThreadMap<Shape1b, 32, 128>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        Shape1b, cutlass::uint1b_t, cutlass::layout::PitchLinear, 1, StripMap128, 128>>();
  }

  // ColumnMajor & RowMajor (including exact 02_dump_reg_shmem configuration).
  {
    using TileShape = cutlass::MatrixShape<64, 32>;
    using ColMap = cutlass::transform::PitchLinearWarpRakedThreadMap<
        cutlass::layout::PitchLinearShape<64, 32>, 32,
        cutlass::layout::PitchLinearShape<8, 4>, 8>;
    using RowMap = cutlass::transform::PitchLinearWarpRakedThreadMap<
        cutlass::layout::PitchLinearShape<32, 64>, 32,
        cutlass::layout::PitchLinearShape<4, 8>, 8>;

    verify_fragment_alignment<tb::PredicatedTileIterator<
        TileShape, cutlass::half_t, cutlass::layout::ColumnMajor, 1, ColMap, 8>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        TileShape, cutlass::half_t, cutlass::layout::RowMajor, 1, RowMap, 8>>();

    using StripCol4 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<64, 32>, 32, 4>;
    using StripRow4 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32, 64>, 32, 4>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        TileShape, float, cutlass::layout::ColumnMajor, 1, StripCol4, 4>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        TileShape, float, cutlass::layout::RowMajor, 1, StripRow4, 4>>();

    using StripCol16 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<64, 32>, 32, 16>;
    using StripRow16 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32, 64>, 32, 16>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        TileShape, int8_t, cutlass::layout::ColumnMajor, 1, StripCol16, 16>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        TileShape, int8_t, cutlass::layout::RowMajor, 1, StripRow16, 16>>();

    using TileShape4b = cutlass::MatrixShape<128, 32>;
    using StripCol32 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<128, 32>, 32, 32>;
    using StripRow32 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32, 128>, 32, 32>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        TileShape4b, cutlass::int4b_t, cutlass::layout::ColumnMajor, 1, StripCol32, 32>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        TileShape4b, cutlass::int4b_t, cutlass::layout::RowMajor, 1, StripRow32, 32>>();
  }

  // AffineRankN<2>, AffineRank2ColumnMajor, AffineRank2RowMajor.
  {
    using PLShape = cutlass::layout::PitchLinearShape<64, 32>;
    using MatShape = cutlass::MatrixShape<64, 32>;
    using ColMap8 = cutlass::transform::PitchLinearStripminedThreadMap<PLShape, 32, 8>;
    using RowMap8 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32, 64>, 32, 8>;

    verify_fragment_alignment<tb::PredicatedTileIterator<
        PLShape, cutlass::half_t, cutlass::layout::AffineRankN<2>, 1, ColMap8, 8>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        MatShape, cutlass::half_t, cutlass::layout::AffineRank2ColumnMajor, 1, ColMap8, 8>>();
    verify_fragment_alignment<tb::PredicatedTileIterator<
        MatShape, cutlass::half_t, cutlass::layout::AffineRank2RowMajor, 1, RowMap8, 8>>();
  }

  // ColumnMajorInterleaved<32> and RowMajorInterleaved<32>.
  {
    using ColInterleavedShape = cutlass::MatrixShape<32, 64>;
    using ColInterleavedMap16 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32 * 32, 64 / 32>, 32, 16>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        ColInterleavedShape, int8_t, cutlass::layout::ColumnMajorInterleaved<32>,
        1, ColInterleavedMap16, 16>>();

    using ColInterleavedMap8 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32 * 32, 64 / 32>, 32, 8>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        ColInterleavedShape, cutlass::half_t, cutlass::layout::ColumnMajorInterleaved<32>,
        1, ColInterleavedMap8, 8>>();

    using RowInterleavedShape = cutlass::MatrixShape<64, 32>;
    using RowInterleavedMap16 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32 * 32, 64 / 32>, 32, 16>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        RowInterleavedShape, int8_t, cutlass::layout::RowMajorInterleaved<32>,
        0, RowInterleavedMap16, 16>>();

    using RowInterleavedMap8 = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32 * 32, 64 / 32>, 32, 8>;
    verify_fragment_alignment<tb::PredicatedTileIterator<
        RowInterleavedShape, cutlass::half_t, cutlass::layout::RowMajorInterleaved<32>,
        0, RowInterleavedMap8, 8>>();
  }

  // PredicatedTileIterator2dThreadTile: PitchLinear, ColumnMajor, RowMajor.
  {
    using PLShape = cutlass::layout::PitchLinearShape<128, 8>;
    using MatShape = cutlass::MatrixShape<128, 8>;
    using RowMatShape = cutlass::MatrixShape<8, 128>;
    using ThreadTileShape = cutlass::layout::PitchLinearShape<4, 4>;
    using Map2D = cutlass::transform::PitchLinear2DThreadTileStripminedThreadMap<
        PLShape, 32, ThreadTileShape>;

    verify_fragment_alignment<tb::PredicatedTileIterator2dThreadTile<
        PLShape, int8_t, cutlass::layout::PitchLinear, 1, Map2D, false>>();
    verify_fragment_alignment<tb::PredicatedTileIterator2dThreadTile<
        PLShape, cutlass::half_t, cutlass::layout::PitchLinear, 1, Map2D, false>>();
    verify_fragment_alignment<tb::PredicatedTileIterator2dThreadTile<
        PLShape, float, cutlass::layout::PitchLinear, 1, Map2D, false>>();

    verify_fragment_alignment<tb::PredicatedTileIterator2dThreadTile<
        MatShape, cutlass::half_t, cutlass::layout::ColumnMajor, 1, Map2D, false>>();
    verify_fragment_alignment<tb::PredicatedTileIterator2dThreadTile<
        MatShape, float, cutlass::layout::ColumnMajor, 1, Map2D, false>>();

    verify_fragment_alignment<tb::PredicatedTileIterator2dThreadTile<
        RowMatShape, cutlass::half_t, cutlass::layout::RowMajor, 0, Map2D, false>>();
    verify_fragment_alignment<tb::PredicatedTileIterator2dThreadTile<
        RowMatShape, float, cutlass::layout::RowMajor, 0, Map2D, false>>();
  }
}

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(Transform_threadblock_PredicatedTileIterator, LocalMemoryAlignedAccess_ColumnMajor_Half) {
  static int const kThreads = 32;
  using Element = cutlass::half_t;
  using Layout = cutlass::layout::ColumnMajor;
  using Shape = cutlass::MatrixShape<64, 32>;
  using ThreadMap = cutlass::transform::PitchLinearWarpRakedThreadMap<
      cutlass::layout::PitchLinearShape<64, 32>, kThreads,
      cutlass::layout::PitchLinearShape<8, 4>, 8>;
  using Iterator = cutlass::transform::threadblock::PredicatedTileIterator<
      Shape, Element, Layout, 1, ThreadMap>;

  test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint16_t, kThreads>(
      cutlass::MatrixCoord(64, 32));
}

TEST(Transform_threadblock_PredicatedTileIterator, LocalMemoryAlignedAccess_RowMajor_Half) {
  static int const kThreads = 32;
  using Element = cutlass::half_t;
  using Layout = cutlass::layout::RowMajor;
  using Shape = cutlass::MatrixShape<32, 64>;
  using ThreadMap = cutlass::transform::PitchLinearWarpRakedThreadMap<
      cutlass::layout::PitchLinearShape<64, 32>, kThreads,
      cutlass::layout::PitchLinearShape<8, 4>, 8>;
  using Iterator = cutlass::transform::threadblock::PredicatedTileIterator<
      Shape, Element, Layout, 0, ThreadMap>;

  test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint16_t, kThreads>(
      cutlass::MatrixCoord(32, 64));
}

TEST(Transform_threadblock_PredicatedTileIterator, LocalMemoryAlignedAccess_PitchLinear_Float_Int8) {
  static int const kThreads = 32;

  {
    using Shape = cutlass::layout::PitchLinearShape<64, 16>;
    using ThreadMap = cutlass::transform::PitchLinearStripminedThreadMap<Shape, kThreads, 4>;
    using Iterator = cutlass::transform::threadblock::PredicatedTileIterator<
        Shape, float, cutlass::layout::PitchLinear, 1, ThreadMap>;
    test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint16_t, kThreads>(
        cutlass::layout::PitchLinearCoord(64, 16));
  }

  {
    using Shape = cutlass::layout::PitchLinearShape<128, 16>;
    using ThreadMap = cutlass::transform::PitchLinearStripminedThreadMap<Shape, kThreads, 16>;
    using Iterator = cutlass::transform::threadblock::PredicatedTileIterator<
        Shape, int8_t, cutlass::layout::PitchLinear, 1, ThreadMap>;
    test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint8_t, kThreads>(
        cutlass::layout::PitchLinearCoord(128, 16));
  }
}

TEST(Transform_threadblock_PredicatedTileIterator, LocalMemoryAlignedAccess_Interleaved_And_Affine) {
  static int const kThreads = 32;

  {
    using Layout = cutlass::layout::ColumnMajorInterleaved<32>;
    using Shape = cutlass::MatrixShape<32, 64>;
    using ThreadMap = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32 * 32, 64 / 32>, kThreads, 16>;
    using Iterator = cutlass::transform::threadblock::PredicatedTileIterator<
        Shape, int8_t, Layout, 1, ThreadMap>;
    test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint8_t, kThreads>(
        cutlass::MatrixCoord(32, 64));
  }

  {
    using Layout = cutlass::layout::RowMajorInterleaved<32>;
    using Shape = cutlass::MatrixShape<64, 32>;
    using ThreadMap = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<32 * 32, 64 / 32>, kThreads, 16>;
    using Iterator = cutlass::transform::threadblock::PredicatedTileIterator<
        Shape, int8_t, Layout, 0, ThreadMap>;
    test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint8_t, kThreads>(
        cutlass::MatrixCoord(64, 32));
  }

  {
    using Layout = cutlass::layout::AffineRank2ColumnMajor;
    using Shape = cutlass::MatrixShape<64, 32>;
    using ThreadMap = cutlass::transform::PitchLinearStripminedThreadMap<
        cutlass::layout::PitchLinearShape<64, 32>, kThreads, 8>;
    using Iterator = cutlass::transform::threadblock::PredicatedTileIterator<
        Shape, cutlass::half_t, Layout, 1, ThreadMap>;
    test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint16_t, kThreads>(
        cutlass::MatrixCoord(64, 32));
  }
}

TEST(Transform_threadblock_PredicatedTileIterator, LocalMemoryAlignedAccess_2dThreadTile) {
  static int const kThreads = 32;
  using PLShape = cutlass::layout::PitchLinearShape<128, 8>;
  using ThreadTileShape = cutlass::layout::PitchLinearShape<4, 4>;
  using ThreadMap = cutlass::transform::PitchLinear2DThreadTileStripminedThreadMap<
      PLShape, kThreads, ThreadTileShape>;

  {
    using Iterator = cutlass::transform::threadblock::PredicatedTileIterator2dThreadTile<
        PLShape, int8_t, cutlass::layout::PitchLinear, 1, ThreadMap, false>;
    test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint8_t, kThreads>(
        cutlass::layout::PitchLinearCoord(128, 8));
  }

  {
    using Iterator = cutlass::transform::threadblock::PredicatedTileIterator2dThreadTile<
        cutlass::MatrixShape<128, 8>, int8_t, cutlass::layout::ColumnMajor, 1, ThreadMap, false>;
    test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint8_t, kThreads>(
        cutlass::MatrixCoord(128, 8));
  }

  {
    using Iterator = cutlass::transform::threadblock::PredicatedTileIterator2dThreadTile<
        cutlass::MatrixShape<8, 128>, int8_t, cutlass::layout::RowMajor, 0, ThreadMap, false>;
    test::transform::threadblock::run_local_memory_roundtrip<Iterator, uint8_t, kThreads>(
        cutlass::MatrixCoord(8, 128));
  }
}

/////////////////////////////////////////////////////////////////////////////////////////////////
