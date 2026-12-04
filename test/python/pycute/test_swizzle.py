#################################################################################################
#
# Copyright (c) 2023 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# 1. Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.
#
# 2. Redistributions in binary form must reproduce the above copyright notice,
# this list of conditions and the following disclaimer in the documentation
# and/or other materials provided with the distribution.
#
# 3. Neither the name of the copyright holder nor the names of its
# contributors may be used to endorse or promote products derived from
# this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
#
#################################################################################################

"""
Unit tests for pycute.swizzle
"""

import unittest
from pycute import *
from pycute.swizzle import shiftl, shiftr


class TestSwizzle(unittest.TestCase):
    def test_shift_zero(self):
        for a in (0, 1, 7, 42, 0xABCD):
            self.assertEqual(shiftr(a, 0), a)
            self.assertEqual(shiftl(a, 0), a)

    def test_shift_signed(self):
        for a in (0, 1, 0xFF, 0x1234):
            for s in (1, 2, 3, 5):
                self.assertEqual(shiftr(a, s), a >> s)
                self.assertEqual(shiftl(a, s), a << s)
                self.assertEqual(shiftr(a, -s), a << s)
                self.assertEqual(shiftl(a, -s), a >> s)

    def test_swizzle_zero_shift_identity(self):
        for base in (0, 1, 4):
            sw = Swizzle(0, base, 0)
            for x in range(64):
                self.assertEqual(sw(x), x)

    def test_swizzle_involution(self):
        for bits, base, shift in [
            (0, 4, 0),
            (0, 4, 3),
            (1, 4, 3),
            (2, 4, 3),
            (3, 4, 3),
            (2, 5, 2),
            (3, 3, -3),
            (2, 2, -4),
        ]:
            sw = Swizzle(bits, base, shift)
            for x in range(min(sw.size(), 512)):
                self.assertEqual(sw(sw(x)), x)


if __name__ == '__main__':
    unittest.main()
