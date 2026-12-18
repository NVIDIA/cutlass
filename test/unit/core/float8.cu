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
    \brief Tests for basic float8 functionality
*/

#include "../common/cutlass_unit_test.h"

#include "cutlass/numeric_types.h"
#include "cutlass/numeric_conversion.h"
#include <bitset>
#include <limits>

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(float_e4m3_t, host_conversion) {
  using FP8 = cutlass::float_e4m3_t;
  using Base = typename FP8::Base;

  for (int i = -8; i < 8; ++i) {
    float f = static_cast<float>(i);

    cutlass::int4b_t s = static_cast<cutlass::int4b_t>(i);
    FP8 w = static_cast<FP8>(s);
    FP8 x = static_cast<FP8>(i);
    FP8 y = static_cast<FP8>(f);

    EXPECT_TRUE(static_cast<cutlass::int4b_t>(w) == s);
    EXPECT_TRUE(static_cast<int>(x) == i);
    EXPECT_TRUE(static_cast<float>(y) == f);

    if (i >= 0) {
      cutlass::uint4b_t u = static_cast<cutlass::uint4b_t>(i);
      FP8 z = static_cast<FP8>(u);
      EXPECT_TRUE(static_cast<unsigned>(z) == u);
    }
  }

  // Try out default-ctor (zero initialization of primitive proxy type)
  EXPECT_TRUE(FP8() == 0.0_fe4m3);

  // Try out user-defined literals
  EXPECT_TRUE(FP8(7) == 7_fe4m3);
  EXPECT_TRUE(7 == static_cast<int>(7_fe4m3));
}

TEST(float_e5m2_t, host_conversion) {
  using FP8 = cutlass::float_e5m2_t;
  using Base = typename FP8::Base;

  for (int i = -8; i < 8; ++i) {
    float f = static_cast<float>(i);

    cutlass::int4b_t s = static_cast<cutlass::int4b_t>(i);
    FP8 w = static_cast<FP8>(s);
    FP8 x = static_cast<FP8>(i);
    FP8 y = static_cast<FP8>(f);

    EXPECT_TRUE(static_cast<cutlass::int4b_t>(w) == s);
    EXPECT_TRUE(static_cast<int>(x) == i);
    EXPECT_TRUE(static_cast<float>(y) == f);

    if (i >= 0) {
      cutlass::uint4b_t u = static_cast<cutlass::uint4b_t>(i);
      FP8 z = static_cast<FP8>(u);
      EXPECT_TRUE(static_cast<cutlass::uint4b_t>(z) == u);
    }
  }

  // Try out default-ctor (zero initialization of primitive proxy type)
  EXPECT_TRUE(FP8() == 0.0_fe5m2);

  // Try out user-defined literals
  EXPECT_TRUE(FP8(7) == 7_fe5m2);
  EXPECT_TRUE(7 == static_cast<int>(7_fe5m2));
}

TEST(float_e4m3_t, host_arithmetic) {
  for (int i = -4; i < 4; ++i) {
    for (int j = -4; j < 4; ++j) {

      cutlass::float_e4m3_t x = static_cast<cutlass::float_e4m3_t>(i);
      cutlass::float_e4m3_t y = static_cast<cutlass::float_e4m3_t>(j);

      EXPECT_TRUE(static_cast<int>(x + y) == (i + j));
    }
  }
}

TEST(float_e5m2_t, host_arithmetic) {
  for (int i = -4; i < 4; ++i) {
    for (int j = -4; j < 4; ++j) {

      cutlass::float_e5m2_t x = static_cast<cutlass::float_e5m2_t>(i);
      cutlass::float_e5m2_t y = static_cast<cutlass::float_e5m2_t>(j);

      EXPECT_TRUE(static_cast<int>(x + y) == (i + j));
    }
  }
}

/////////////////////////////////////////////////////////////////////////////////////////////////

TEST(float_ue8m0_t, host_conversion_matches_satfinite) {
  // Expected encodings are those of cvt.rp.satfinite.ue8m0x2.f32, which the
  // device path uses: +-inf saturates to 0xFE (2^127), only NaN is 0xFF.
  struct Case {
    float value;
    uint8_t bits;
  };
  Case const cases[] = {
    {0.0f, 0x00},
    {-0.0f, 0x00},
    {1.40129846e-45f, 0x00},   // 2^-149
    {5.87747175e-39f, 0x00},   // 2^-127
    {1.17549421e-38f, 0x01},   // largest subnormal
    {1.17549435e-38f, 0x01},   // 2^-126
    {1.0f, 0x7f},
    {-1.0f, 0x7f},
    {1.5f, 0x80},
    {-1.5f, 0x80},
    {3.40282347e38f, 0xfe},    // FLT_MAX
    {std::numeric_limits<float>::infinity(), 0xfe},
    {-std::numeric_limits<float>::infinity(), 0xfe},
    {std::numeric_limits<float>::quiet_NaN(), 0xff},
  };

  for (Case const &c : cases) {
    EXPECT_EQ(cutlass::float_ue8m0_t(c.value).storage, c.bits) << "value " << c.value;
  }
}

/////////////////////////////////////////////////////////////////////////////////////////////////
