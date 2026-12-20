"""Host-side regression tests for mixed BFloat16 arithmetic."""

import math
import unittest

from cutlass import BFloat16, Float16, Float32, Int8, Int16, Int32, Uint16


class TestBFloat16Promotion(unittest.TestCase):
    def test_mixed_addition(self):
        for other, expected in (
            (Int8, BFloat16),
            (Int16, BFloat16),
            (Uint16, BFloat16),
            (Int32, Float32),
            (Float16, Float16),
        ):
            # 999424 is representable in BFloat16 but overflows Float16.
            x = BFloat16(2.0 if other is Float16 else 999424.0)
            y = other(1)
            for left, right in ((x, y), (y, x)):
                with self.subTest(left=left.dtype, right=right.dtype):
                    result = left + right
                    self.assertIs(result.dtype, expected)
                    self.assertTrue(math.isfinite(result.value))
