#################################################################################################
#
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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
Unit tests for Conv2DProblemSize output dimension calculations.
"""

import unittest

from cutlass_library import ConvKind, ConvMode
from cutlass_cppgen.op.conv import Conv2d
from cutlass_cppgen.shape import Conv2DProblemSize
import cutlass_cppgen.utils.datatypes as datatypes

try:
    import numpy as np
except ImportError:
    np = None

try:
    import torch
    import torch.nn.functional as F
except ImportError:
    torch = None
    F = None


class Conv2DProblemSizeTest(unittest.TestCase):
    def test_dilated_output_sizes(self):
        # Standard output-size formula:
        #   P = ((H + 2 * pad_h - ((R - 1) * dilation_h + 1)) // stride_h) + 1
        #   Q = ((W + 2 * pad_w - ((S - 1) * dilation_w + 1)) // stride_w) + 1
        cases = [
            # (H, W, R, S, pad_h, pad_w, stride_h, stride_w, dilation_h, dilation_w, expected_P, expected_Q)
            (10, 10, 3, 3, 0, 0, 1, 1, 2, 2, 6, 6),
            (11, 11, 3, 3, 0, 0, 2, 2, 2, 2, 4, 4),
            (14, 14, 3, 3, 2, 2, 1, 1, 3, 3, 12, 12),
            # Asymmetric spatial, filter, padding, stride, and dilation
            (18, 21, 3, 4, 1, 2, 2, 3, 2, 3, 8, 6),
            (9, 13, 5, 3, 2, 1, 1, 2, 2, 4, 5, 4),
        ]
        for h, w, r, s, ph, pw, sh, sw, dh, dw, exp_p, exp_q in cases:
            with self.subTest(
                h=h, w=w, r=r, s=s, pad=(ph, pw), stride=(sh, sw), dilation=(dh, dw)
            ):
                ps = Conv2DProblemSize(
                    1, h, w, 4,
                    8, r, s, 4,
                    ph, pw, sh, sw, dh, dw,
                    ConvMode.CrossCorrelation,
                    1, 1,
                )
                self.assertEqual((ps.P, ps.Q), (exp_p, exp_q))

    def test_unit_filter_unaffected_by_dilation(self):
        ps = Conv2DProblemSize(
            2, 7, 11, 4,
            16, 1, 1, 4,
            0, 0, 2, 3, 5, 7,
            ConvMode.CrossCorrelation,
            1, 1,
        )
        self.assertEqual((ps.P, ps.Q), (4, 4))

    def test_output_size_ctype_and_implicit_gemm_size(self):
        input_size = (2, 10, 14, 4)
        weight_size = (8, 3, 3, 4)
        padding = (0, 2)
        stride = (1, 1)
        dilation = (2, 3)

        expected_p, expected_q = 6, 12
        self.assertEqual(
            Conv2d.output_size(input_size, weight_size, padding, stride, dilation),
            (2, expected_p, expected_q, 8),
        )

        ps = Conv2DProblemSize(
            *input_size,
            *weight_size,
            padding[0], padding[1],
            stride[0], stride[1],
            dilation[0], dilation[1],
            ConvMode.CrossCorrelation,
            1, 1,
        )
        c_ps = ps.ctype
        self.assertEqual((c_ps.P, c_ps.Q), (expected_p, expected_q))
        self.assertEqual((c_ps.dilation_h, c_ps.dilation_w), dilation)

        fprop_gemm = ps.implicit_gemm_size(ConvKind.Fprop)
        self.assertEqual(fprop_gemm.m, 2 * expected_p * expected_q)
        wgrad_gemm = ps.implicit_gemm_size(ConvKind.Wgrad)
        self.assertEqual(wgrad_gemm.k, 2 * expected_p * expected_q)

    @unittest.skipUnless(np is not None and datatypes.is_numpy_available(), "NumPy is required")
    def test_verify_conv_problem_size_with_dilation(self):
        x = np.zeros((1, 10, 10, 4), dtype=np.float16)
        w = np.zeros((8, 3, 3, 4), dtype=np.float16)
        y_correct = np.zeros((1, 6, 6, 8), dtype=np.float16)
        y_wrong = np.zeros((1, 5, 5, 8), dtype=np.float16)

        for conv_kind, a_ok, b_ok, c_ok, a_bad, b_bad, c_bad in [
            (ConvKind.Fprop, x, w, y_correct, x, w, y_wrong),
            (ConvKind.Dgrad, y_correct, w, x, y_wrong, w, x),
            (ConvKind.Wgrad, y_correct, x, w, y_wrong, x, w),
        ]:
            with self.subTest(conv_kind=conv_kind):
                plan = Conv2d.__new__(Conv2d)
                plan.conv_kind = conv_kind
                ps = plan._get_and_verify_conv_problem_size(
                    a_ok, b_ok, c_ok, stride=(1, 1), padding=(0, 0), dilation=(2, 2)
                )
                self.assertEqual((ps.P, ps.Q), (6, 6))

                with self.assertRaises(Exception):
                    plan._get_and_verify_conv_problem_size(
                        a_bad, b_bad, c_bad, stride=(1, 1), padding=(0, 0), dilation=(2, 2)
                    )

    def test_grid_matches_standard_formula_and_torch(self):
        for h, w in [(8, 9), (11, 14), (17, 15)]:
            for r, s in [(1, 1), (2, 3), (3, 3), (5, 2)]:
                for ph, pw in [(0, 0), (1, 2), (2, 3)]:
                    for sh, sw in [(1, 1), (2, 1), (2, 3)]:
                        for dh, dw in [(1, 1), (1, 2), (2, 2), (3, 2), (4, 3)]:
                            eff_r = (r - 1) * dh + 1
                            eff_s = (s - 1) * dw + 1
                            if h + 2 * ph < eff_r or w + 2 * pw < eff_s:
                                continue

                            expected_p = ((h + 2 * ph - eff_r) // sh) + 1
                            expected_q = ((w + 2 * pw - eff_s) // sw) + 1

                            ps = Conv2DProblemSize(
                                1, h, w, 2,
                                4, r, s, 2,
                                ph, pw, sh, sw, dh, dw,
                                ConvMode.CrossCorrelation,
                                1, 1,
                            )
                            self.assertEqual((ps.P, ps.Q), (expected_p, expected_q))

                            if torch is not None:
                                x = torch.empty(1, 2, h, w)
                                wt = torch.empty(4, 2, r, s)
                                out = F.conv2d(x, wt, stride=(sh, sw), padding=(ph, pw), dilation=(dh, dw))
                                self.assertEqual((ps.P, ps.Q), (out.shape[2], out.shape[3]))


if __name__ == "__main__":
    unittest.main()
