# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: LicenseRef-NvidiaProprietary
#
# Use of this software is governed by the terms and conditions of the
# NVIDIA End User License Agreement (EULA), available at:
# https://docs.nvidia.com/cutlass/latest/media/docs/pythonDSL/license.html
#
# Any use, reproduction, disclosure, or distribution of this software
# and related documentation outside the scope permitted by the EULA
# is strictly prohibited.

"""
Unit tests for Swizzle(b, m, s) parameter validation in CuTeDSL.

Matches the invariants enforced by C++ CuTe (`include/cute/swizzle.hpp`) and
PyCuTe (`python/pycute/swizzle.py`):
  - b (BBits) >= 0
  - m (MBase) >= 0
  - abs(s) >= b
  - b, m, s must be int (excluding bool)
"""

import unittest

import cutlass.cute as cute
from cutlass.base_dsl.swizzle import Swizzle


VALID_SWIZZLES = [
    (0, 0, 0),
    (0, 4, 3),
    (1, 4, 3),
    (2, 4, 3),
    (3, 4, 3),
    (2, 5, 2),
    (3, 4, -3),
]

INVALID_SWIZZLES = [
    (4, 3, 3),      # abs(s) < b (swapped B and M)
    (3, 4, 2),      # abs(s) < b
    (3, 4, -2),     # abs(s) < b with negative shift
    (-1, 4, 3),     # b < 0
    (3, -1, 3),     # m < 0
    (0, -1, 3),     # m < 0 even when b == 0
    (True, 4, 3),   # bool is not accepted as int
    (3, False, 3),
    (3, 4, True),
    (3.0, 4, 3),    # float is not accepted as int
]


class TestBaseDslSwizzleValidation(unittest.TestCase):
    def test_valid_params_succeed(self):
        for b, m, s in VALID_SWIZZLES:
            with self.subTest(b=b, m=m, s=s):
                sw = Swizzle(b, m, s)
                self.assertEqual((sw.bbits, sw.mbase, sw.sshift), (b, m, s))

    def test_invalid_params_raise_value_error(self):
        for b, m, s in INVALID_SWIZZLES:
            with self.subTest(b=b, m=m, s=s):
                with self.assertRaises(ValueError):
                    Swizzle(b, m, s)


class TestMakeSwizzleValidation(unittest.TestCase):
    def test_invalid_params_raise_value_error(self):
        for b, m, s in INVALID_SWIZZLES:
            with self.subTest(b=b, m=m, s=s):
                with self.assertRaises(ValueError):
                    cute.make_swizzle(b, m, s)


if __name__ == "__main__":
    unittest.main()
