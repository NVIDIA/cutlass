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
Tests emitting a CUTLASS kernel to a PyTorch CUDA extension
"""

import random
import tempfile
import unittest
from pathlib import Path

from cutlass_library import ConvMode, DataType, LayoutType, OpcodeClass

import cutlass_cppgen
from cutlass_cppgen.backend.epilogue import LinearCombination
from cutlass_cppgen.backend.gemm_operation import GemmOperationUniversal
from cutlass_cppgen.backend.library import MathInstruction, TensorDescription, TileDescription

if cutlass_cppgen.utils.datatypes.is_torch_available():
    import torch


def _initialize(dtype, M: int, N: int, K: int):
    """
    Utility function to initialize A, B, C, and D matrices corresponding to dimensions M, N, and K

    :param dtype: data type of tensors
    :param M: M dimension of GEMM problem
    :type M: int
    :param N: N dimension of GEMM problem
    :type N: int
    :param K: N dimension of GEMM problem
    :type K: int

    :return: initialized tensors A, B, C, and D
    :rtype: list
    """
    sizes = [(M, K), (K, N), (M, N), (M, N)]
    return [torch.randint(-3, 3, size, device='cuda').to(dtype) for size in sizes]


def _generate_problems(dtype, num):
    """
    Utility function to generate `num` GEMMs of random sizes

    :param dtype: data type of tensors
    :param num: number of GEMMs to generate
    :type num: int

    :return: lists of A, B, C, and D tensors
    :rtype: list
    """
    valid_sizes = [128, 256, 512, 1024]
    As, Bs, Cs, Ds = [], [], [], []
    for _ in range(num):
        M, N, K = [random.choice(valid_sizes) for _ in range(3)]
        A, B, C, D = _initialize(dtype, M, N, K)
        As.append(A)
        Bs.append(B)
        Cs.append(C)
        Ds.append(D)
    return As, Bs, Cs, Ds

def _generate_conv2d_problem(conv_kind, dtype, ps):
    """
    Utility function to generate conv2d inputs

    :param conv_kind: kind of convolution
    :type conv_kind: str
    :param dtype: data type of tensors
    :param problem_size: the conv2d problem size
    :type problem_size: cutlass_cppgen.shape.Conv2DProblemSize

    :return: initialized tensors A, B, C, and D
    :rtype: list
    """
    if conv_kind == "fprop":
        tensor_A_size = (ps.N, ps.C, ps.H, ps.W)
        tensor_B_size = (ps.K, ps.C, ps.R, ps.S)
        tensor_C_size = (ps.N, ps.K, ps.P, ps.Q)
    elif conv_kind == "dgrad":
        tensor_A_size = (ps.N, ps.K, ps.P, ps.Q)
        tensor_B_size = (ps.K, ps.C, ps.R, ps.S)
        tensor_C_size = (ps.N, ps.C, ps.H, ps.W)
    else:
        tensor_A_size = (ps.N, ps.K, ps.P, ps.Q)
        tensor_B_size = (ps.N, ps.C, ps.H, ps.W)
        tensor_C_size = (ps.K, ps.C, ps.R, ps.S)
    sizes = [tensor_A_size, tensor_B_size, tensor_C_size]
    return [torch.ceil(torch.empty(size, dtype=dtype, device='cuda').uniform_(-4.5, 3.5)).to(memory_format=torch.channels_last) for size in sizes]


class PyTorchGemmSourceTest(unittest.TestCase):
    def test_gemm_3x_output_types(self):
        # Build an SM90 operation directly so source generation also runs on pre-Hopper hosts.
        cases = [
            (DataType.e4m3, DataType.f32, "torch::kF32"),
            (DataType.s8, DataType.s32, "torch::kI32"),
            (DataType.bf16, DataType.f32, "torch::kF32"),
            (DataType.void, DataType.bf16, "torch::kBFloat16"),
            (DataType.f32, DataType.e4m3, "torch::kFloat8_e4m3fn"),
            (DataType.f32, DataType.e5m2, "torch::kFloat8_e5m2"),
            (DataType.s32, DataType.s8, "torch::kI8"),
            (DataType.s32, DataType.u8, "torch::kU8"),
        ]
        for element_c, element_d, torch_type in cases:
            with self.subTest(c=element_c, d=element_d), tempfile.TemporaryDirectory() as tmpdir:
                integer = element_c in (DataType.s8, DataType.s32)
                ab = DataType.s8 if integer else DataType.e4m3
                acc = DataType.s32 if integer else DataType.f32
                instruction = MathInstruction([64, 128, 32], ab, ab, acc, OpcodeClass.TensorOp)
                op = GemmOperationUniversal(
                    90, TileDescription([128, 128, 128], None, [4, 1, 1], instruction),
                    TensorDescription(ab, LayoutType.RowMajor, 16),
                    TensorDescription(ab, LayoutType.ColumnMajor, 16),
                    TensorDescription(element_c, LayoutType.RowMajor, 16),
                    LinearCombination(element_d, 4, acc, acc),
                )
                cutlass_cppgen.emit.pytorch(op, "gemm", 90, sourcedir=tmpdir)
                source = (Path(tmpdir) / "gemm_kernel.cu").read_text()
                self.assertIn("const DeviceKernel::ElementC* C, DeviceKernel::ElementD* D", source)
                self.assertIn("DeviceKernel::ElementC* ptrC", source)
                self.assertIn(f"D = B.new_empty({{M, N}}, {torch_type})", source)
                self.assertIn("reinterpret_cast<typename DeviceKernel::ElementD*>(D.", source)


@unittest.skipIf(not cutlass_cppgen.utils.datatypes.is_torch_available(), 'PyTorch must be available to run PyTorch extension tests')
class PyTorchExtensionTest(unittest.TestCase):

    def test_gemm(self):
        random.seed(2023)

        dtype = torch.float16
        plan = cutlass_cppgen.op.Gemm(element=dtype, layout=cutlass_cppgen.LayoutType.RowMajor)
        op = plan.construct()

        with tempfile.TemporaryDirectory() as tmpdir:
            mod = cutlass_cppgen.emit.pytorch(op, name='gemm_mod', cc=plan.cc, sourcedir=tmpdir, jit=True)

        A, B, C, _ = _initialize(dtype, 1024, 256, 512)

        D_ref = A @ B
        D = mod.run(A, B)
        assert torch.allclose(D, D_ref)

        D = mod.run(A, B, C)
        assert torch.allclose(D, D_ref)

        D = mod.run(A, B, C, 1.0)
        assert torch.allclose(D, D_ref)

        D = mod.run(A, B, C, 1.0, 0.0)
        assert torch.allclose(D, D_ref)

        alpha = 2.0
        beta = -1.0
        D_ref = (A @ B) * alpha + (beta * C)
        D = mod.run(A, B, C, alpha, beta)
        assert torch.allclose(D, D_ref)

    def test_gemm_mixed_output(self):
        cc = cutlass_cppgen.device_cc()
        if cc < 80:
            self.skipTest("BF16 GEMM requires SM80 or later")
        torch.manual_seed(1663)
        cases = [
            (torch.float16, torch.float32),
            (torch.bfloat16, torch.float32),
            (torch.int8, torch.int32),
        ]
        if cc >= 89 and hasattr(torch, "float8_e4m3fn"):
            cases.append((torch.float8_e4m3fn, torch.float32))

        for dtype, output in cases:
            with self.subTest(dtype=dtype), tempfile.TemporaryDirectory() as tmpdir:
                plan = cutlass_cppgen.op.Gemm(
                    element=dtype, element_D=output, element_accumulator=output,
                    layout=LayoutType.RowMajor,
                )
                op = plan.construct()
                mod = cutlass_cppgen.emit.pytorch(
                    op, name=f"gemm_{op.A.element.name}", cc=cc, sourcedir=tmpdir, jit=True
                )
                self.assertEqual(op.C.element, op.A.element)
                A, B, C, _ = _initialize(dtype, 128, 256, 64)
                if output == torch.int32:
                    ref = (A.cpu().int() @ B.cpu().int()).cuda()
                else:
                    ref = A.float() @ B.float()

                for result, expected in [
                    (mod.run(A, B), ref),
                    (mod.run(A, B, C, 2.0, -1.0), 2 * ref - C.to(output)),
                ]:
                    self.assertEqual(result.dtype, output)
                    if output == torch.int32:
                        self.assertTrue(torch.equal(result, expected))
                    else:
                        self.assertTrue(torch.allclose(result, expected))

    def test_grouped_gemm(self):
        random.seed(2023)

        dtype = torch.float16
        plan = cutlass_cppgen.op.GroupedGemm(element=dtype, layout=cutlass_cppgen.LayoutType.RowMajor)
        op = plan.construct()

        with tempfile.TemporaryDirectory() as tmpdir:
            mod = cutlass_cppgen.emit.pytorch(op, name='grouped_gemm_mod', cc=plan.cc, sourcedir=tmpdir, jit=True)

        As, Bs, Cs, _ = _generate_problems(dtype, 50)

        def check_all(X, Y):
            for x, y in zip(X, Y):
                assert torch.allclose(x, y)

        Ds_ref = [a @ b for a, b in zip(As, Bs)]
        Ds = mod.run(As, Bs)
        check_all(Ds, Ds_ref)

        Ds = mod.run(As, Bs, Cs)
        check_all(Ds, Ds_ref)

        Ds = mod.run(As, Bs, Cs, 1.0)
        check_all(Ds, Ds_ref)

        Ds = mod.run(As, Bs, Cs, 1.0, 0.0)
        check_all(Ds, Ds_ref)

        alpha = 2.0
        beta = -1.0
        Ds_ref = [(a @ b) * alpha + (beta * c) for a, b, c in zip(As, Bs, Cs)]
        Ds = mod.run(As, Bs, Cs, alpha, beta)
        check_all(Ds, Ds_ref)

    def test_conv2d_fprop(self):
        torch.manual_seed(2023)

        dtype = torch.float16
        plan = cutlass_cppgen.op.Conv2d(kind="fprop", element=dtype, element_accumulator=torch.float32)
        plan.activation = "relu"

        op = plan.construct()
        with tempfile.TemporaryDirectory() as tmpdir:
            mod = cutlass_cppgen.emit.pytorch(op, name="conv2d_mod", cc=plan.cc, sourcedir=tmpdir, jit=True)

        problem_size = cutlass_cppgen.shape.Conv2DProblemSize(
            1, 4, 4, 16,
            8, 3, 3, 16,
            0, 0,
            3, 3,
            1, 1
        )

        A, B, C = _generate_conv2d_problem("fprop", dtype, problem_size)
        stride = (problem_size.stride_h, problem_size.stride_w)
        padding = (problem_size.pad_h, problem_size.pad_w)

        alpha = 1.0
        beta = 0.5

        D_ref = alpha * torch.ops.aten.conv2d(
            A, B, stride=stride, padding=padding
        ) + beta * C
        D_ref = torch.nn.functional.relu(D_ref)
        D = mod.run(A, B, C, stride, padding, alpha=alpha, beta=beta)

        assert torch.allclose(D, D_ref)

        # Test serial split-K
        D_serial_split_k = mod.run(A, B, C, stride, padding, alpha=alpha, beta=beta, split_k_mode="serial", split_k_slices=3)
        assert torch.allclose(D, D_serial_split_k)

        # Test parallel split-K
        D_parallel_split_k = mod.run(A, B, C, stride, padding, alpha=alpha, beta=beta, split_k_mode="parallel", split_k_slices=7)
        assert torch.allclose(D, D_parallel_split_k)


    def test_conv2d_mixed_output(self):
        plan = cutlass_cppgen.op.Conv2d(
            kind="fprop", element=torch.float16, element_D=torch.float32,
            element_accumulator=torch.float32,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            mod = cutlass_cppgen.emit.pytorch(
                plan.construct(), name="mixed_fprop", cc=plan.cc, sourcedir=tmpdir, jit=True
            )

        # A nontrivial spatial extent distinguishes channels-last from contiguous NCHW.
        A, B, C = [
            torch.randint(-3, 4, size, device="cuda").half().to(memory_format=torch.channels_last)
            for size in [(1, 16, 6, 6), (16, 16, 3, 3), (1, 16, 4, 4)]
        ]
        D = mod.run(A, B, C, padding=(0, 0), beta=1.0)
        self.assertEqual(D.dtype, torch.float32)
        self.assertTrue(D.is_contiguous(memory_format=torch.channels_last))
        self.assertTrue(torch.allclose(D, torch.nn.functional.conv2d(A.float(), B.float()) + C.float()))

    def test_conv2d_dgrad(self):
        torch.manual_seed(2023)
        dtype = torch.float16
        plan = cutlass_cppgen.op.Conv2d(kind="dgrad", element=dtype, element_accumulator=torch.float32)

        op = plan.construct()
        with tempfile.TemporaryDirectory() as tmpdir:
            mod = cutlass_cppgen.emit.pytorch(op, name="conv2d_dgrad_mod", cc=plan.cc, sourcedir=tmpdir, jit=True)

        problem_size = cutlass_cppgen.shape.Conv2DProblemSize(
            1, 4, 4, 16,
            8, 3, 3, 16,
            0, 0,
            3, 3,
            1, 1,
            ConvMode.CrossCorrelation,
            1, 1
        )

        A, B, C = _generate_conv2d_problem("dgrad", dtype, problem_size)
        stride = (problem_size.stride_h, problem_size.stride_w)
        padding = (problem_size.pad_h, problem_size.pad_w)

        alpha = 1.0
        beta = 0.5
        input_size = (problem_size.N, problem_size.C, problem_size.H, problem_size.W)
        D_ref = alpha * torch.nn.grad.conv2d_input(
            input_size, B, A,
            stride=stride, padding=padding
        ) + beta * C
        D = mod.run(input_size, A, B, C, stride, padding, alpha=alpha, beta=beta, )

        assert torch.allclose(D, D_ref)

    def test_conv2d_wgrad(self):
        torch.manual_seed(2023)
        dtype = torch.float16
        plan = cutlass_cppgen.op.Conv2d(kind="wgrad", element=dtype, element_accumulator=torch.float32)

        op = plan.construct()
        with tempfile.TemporaryDirectory() as tmpdir:
            mod = cutlass_cppgen.emit.pytorch(op, name="conv2d_wgrad_mod", cc=plan.cc, sourcedir=tmpdir, jit=True)

        problem_size = cutlass_cppgen.shape.Conv2DProblemSize(
            1, 4, 4, 16,
            8, 3, 3, 16,
            0, 0,
            3, 3,
            1, 1,
            ConvMode.CrossCorrelation,
            1, 1
        )

        A, B, C = _generate_conv2d_problem("wgrad", dtype, problem_size)
        stride = (problem_size.stride_h, problem_size.stride_w)
        padding = (problem_size.pad_h, problem_size.pad_w)

        alpha = 1.0
        beta = 0.5
        weight_size = (problem_size.K, problem_size.C, problem_size.R, problem_size.S)
        D_ref = alpha * torch.nn.grad.conv2d_weight(
            B, weight_size, A,
            stride=stride, padding=padding
        ) + beta * C
        D = mod.run(weight_size, A, B, C, stride, padding, alpha=alpha, beta=beta)

        assert torch.allclose(D, D_ref)

        # Test serial split-K
        D_serial_split_k = mod.run(weight_size, A, B, C, stride, padding, alpha=alpha, beta=beta, split_k_mode="serial", split_k_slices=3)
        assert torch.allclose(D, D_serial_split_k)

        # Test parallel split-K
        D_parallel_split_k = mod.run(weight_size, A, B, C, stride, padding, alpha=alpha, beta=beta, split_k_mode="parallel", split_k_slices=7)
        assert torch.allclose(D, D_parallel_split_k)


if __name__ == '__main__':
    unittest.main()
