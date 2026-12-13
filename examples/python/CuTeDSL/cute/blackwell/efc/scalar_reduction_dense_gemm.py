# Copyright (c) 2025 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:

# 1. Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.

# 2. Redistributions in binary form must reproduce the above copyright notice,
# this list of conditions and the following disclaimer in the documentation
# and/or other materials provided with the distribution.

# 3. Neither the name of the copyright holder nor the names of its
# contributors may be used to endorse or promote products derived from
# this software without specific prior written permission.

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

"""Minimal EFC scalar-reduction example for the NVIDIA Blackwell SM100.

Demonstrates the ``Tensor.reduce`` API: a single-element tensor
``sum_sq`` accumulates the sum of squares of the GEMM accumulator
across the whole output tile, on top of any pre-existing value the user
placed in the buffer before the kernel launch.

Epilogue:

    D          = A @ B                  (regular store)
    sum_sq += sum(acc * acc)        (cross-tile, cross-CTA atomic add)

The "+=" semantics matter: the kernel does *not* zero ``sum_sq``
before accumulating, so the destination's pre-launch value is folded
into the result.  This lets the user accumulate across multiple GEMMs
into the same buffer, start from a non-zero bias, or just initialise
to zero for a fresh per-launch reduction.

Example usage::

    python scalar_reduction_dense_gemm.py \\
      --ab_dtype Float16 --d_dtype Float32 --acc_dtype Float32 --epi_dtype Float32 \\
      --mma_tiler_mn 128,128 --cluster_shape_mn 2,1 \\
      --mnkl 256,256,256,1 --use_2cta_instrs

Constraints (inherited from ``DenseGemmEFC``):

* A/B input dtypes: fp16, bf16, tf32, int8, uint8, fp8 (e4m3fn, e5m2)
* MMA tiler M/N within Blackwell-supported ranges (see other EFC examples)
* The reduce destination must be a single-element ``cute.Tensor``
  (rank 0).  Built with ``is_dynamic_layout=False`` because
  ``mark_layout_dynamic`` rejects empty stride tuples.
"""

import os
import sys
import traceback
import typing

import cuda.bindings.driver as cuda
import torch
from typing_extensions import override

import cutlass

# Make the `helpers.*` package resolvable for direct `python <file>.py`
# invocation; under pytest the test conftest already extends sys.path.
if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(current_dir, "../../.."))

from helpers.efc.dense_gemm.sm100 import DenseGemmEFC


class DenseGemmScalarReduce(DenseGemmEFC):
    """Subclass adding the D output and the rank-0 sum_sq accumulator
    on top of ``DenseGemmEFC``'s base A / B tensors.
    """

    class CLIParser(DenseGemmEFC.CLIParser):
        @override
        def more_parsing(self):
            # Two extra parameters: the D output dtype and a starting
            # value for the reduction buffer.  The latter exercises
            # the "compose on top of pre-existing content" semantic
            # -- pick something non-zero (e.g. --sum_sq_init 7.0) to see
            # the kernel add to it rather than overwrite.
            self.parser.add_argument(
                "--d_dtype", type=cutlass.dtype, default=cutlass.Float32
            )
            self.parser.add_argument(
                "--sum_sq_init",
                type=float,
                default=0.0,
                help=(
                    "initial value of sum_sq before the kernel runs; "
                    "must be a whole number (or integer-valued float) "
                    "when --epi_dtype is an integer type, since the "
                    "cast to the destination dtype would otherwise "
                    "silently truncate"
                ),
            )

    @override
    def create_arguments(
        self,
        l,
        m,
        n,
        k,
        a_major,
        b_major,
        cd_major,
        ab_dtype,
        d_dtype,
        sum_sq_init,
    ):
        """Build A, B (via parent), D, and the rank-0 sum_sq buffer."""
        # Parent gives us A and B plus their CPU mirrors.
        std_args = super().create_arguments(
            l, m, n, k, a_major, b_major, cd_major, ab_dtype
        )

        import cutlass.torch as cutlass_torch

        # Regular GEMM output D.
        d_torch_cpu = cutlass_torch.matrix(l, m, n, cd_major == "m", d_dtype)
        d_tensor, d_torch_gpu = cutlass_torch.cute_tensor_like(
            d_torch_cpu, d_dtype, is_dynamic_layout=True, assumed_align=16
        )

        # The reduce destination: a single-element FP32 buffer
        # initialised to ``sum_sq_init`` so the kernel composes on top.
        # ``is_dynamic_layout=False`` is required for rank-0 cute
        # tensors -- ``mark_layout_dynamic`` fails on an empty
        # stride tuple.  See the design doc's section 8 caveat.
        sum_sq_dtype = self.epi_dtype
        sum_sq_torch_cpu = torch.tensor(
            sum_sq_init, dtype=cutlass_torch.dtype(sum_sq_dtype)
        )
        sum_sq_tensor, sum_sq_torch_gpu = cutlass_torch.cute_tensor_like(
            sum_sq_torch_cpu, sum_sq_dtype, is_dynamic_layout=False
        )

        return (
            *std_args,
            d_tensor,
            d_torch_cpu,
            d_torch_gpu,
            sum_sq_tensor,
            sum_sq_torch_cpu,
            sum_sq_torch_gpu,
        )

    def compare(
        self,
        a_torch_cpu,
        b_torch_cpu,
        epi_dtype,
        tolerance,
        # GPU-side tensors to compare:
        d_torch_gpu,
        sum_sq_torch_gpu,
        # CPU-side reference inputs / outputs:
        d_torch_cpu,
        sum_sq_torch_cpu,
    ):
        """Run the PyTorch reference epilogue and assert that the GPU
        D matrix and the GPU sum_sq scalar both match.

        The reference path lives in ``Tensor.reduce`` for the
        ``PyTorchEvaluation`` phase: it does
        ``sum_sq_torch_cpu.copy_(sum_sq_torch_cpu + (acc*acc).sum().view_as(sum_sq_torch_cpu))``,
        mirroring the "atomic-add onto pre-existing content"
        behaviour of the device-side path.
        """
        self.evaluate_on_cpu(
            a_torch_cpu,
            b_torch_cpu,
            epi_dtype,
            # Same order as the epilogue function's parameters
            # (after ``efc_config``).
            d_torch_cpu,
            sum_sq_torch_cpu,
        )
        # D: regular tile-shaped output.
        torch.testing.assert_close(
            d_torch_gpu.cpu(), d_torch_cpu, atol=tolerance, rtol=1e-05
        )
        # sum_sq: rank-0 scalar.  Use a relaxed tolerance --
        # the GPU sums via many atomic adds in non-deterministic
        # order, which is not bit-identical to the CPU's
        # left-to-right ``.sum()`` due to float non-associativity.
        torch.testing.assert_close(
            sum_sq_torch_gpu.cpu(),
            sum_sq_torch_cpu,
            atol=tolerance * max(1.0, abs(sum_sq_torch_cpu.item())),
            rtol=1e-03,
        )


def run(
    mnkl: tuple[int, int, int, int],
    ab_dtype: typing.Type[cutlass.Numeric],
    acc_dtype: typing.Type[cutlass.Numeric],
    epi_dtype: typing.Type[cutlass.Numeric],
    a_major: str,
    b_major: str,
    cd_major: str,
    d_dtype: typing.Type[cutlass.Numeric],
    sum_sq_init: float,
    mma_tiler_mn: tuple[int, int],
    cluster_shape_mn: tuple[int, int],
    use_2cta_instrs: bool,
    tolerance: float,
    skip_ref_check: bool = False,
    warmup_iterations: int = 0,
    iterations: int = 1,
    use_cold_l2: bool = False,
    swizzle_size: int = 1,
    raster_along: str = "m",
):
    print("Running Blackwell EFC scalar-reduction example:")
    print(f"\tmnkl: {mnkl}")
    print(f"\tAB={ab_dtype}, D={d_dtype}, Acc={acc_dtype}, Epi={epi_dtype}")
    print(f"\tmma_tiler_mn={mma_tiler_mn}, cluster={cluster_shape_mn}")
    print(f"\tsum_sq_init={sum_sq_init}, tolerance={tolerance}")

    # Reject fractional ``--sum_sq_init`` for integer epilogues: the
    # ``torch.tensor(..., dtype=int)`` cast in ``create_arguments``
    # silently truncates (``0.5`` -> ``0``), which makes the value the
    # kernel actually sees disagree with what the user typed on the
    # command line.  Fail fast here so the CLI argument is never
    # misleading.
    if not epi_dtype.is_float and not float(sum_sq_init).is_integer():
        raise ValueError(
            f"--sum_sq_init={sum_sq_init!r} is fractional but "
            f"--epi_dtype={epi_dtype.__name__} is an integer type; "
            f"use a whole-number initial value (e.g. 0, 7) or an "
            f"integer-valued float (e.g. 7.0) when reducing into "
            f"an integer destination."
        )

    m, n, k, l = mnkl
    if not torch.cuda.is_available():
        raise RuntimeError("GPU is required to run this example!")

    torch_stream = torch.cuda.current_stream()
    current_stream = cuda.CUstream(torch_stream.cuda_stream)

    # The epilogue.  Two writes happen:
    #   - ``D.store(acc)``    : a plain tile-shaped store, same as
    #                           any other EFC example.
    #   - ``sum_sq.remap_modes[:,:,:].reduce(acc*acc, op=ADD)``
    #                         : the scalar reduction.  The all-``:``
    #                           remap subscript marks every output
    #                           mode as ``folded`` -- this is the
    #                           dual of the all-``:`` broadcast that
    #                           expands a 0-d source to fill the
    #                           tile.
    def epilogue(efc_config, D, sum_sq):
        acc = efc_config.accum()
        D.store(acc)
        sum_sq.remap_modes[:, :, :].reduce(acc * acc, op=efc_config.ADD)

    gemm = DenseGemmScalarReduce(
        acc_dtype,
        epi_dtype,
        use_2cta_instrs,
        mma_tiler_mn,
        cluster_shape_mn,
        epilogue,
        swizzle_size=swizzle_size,
        raster_along=raster_along,
    )

    (
        a_tensor,
        b_tensor,
        a_torch_cpu,
        b_torch_cpu,
        d_tensor,
        d_torch_cpu,
        d_torch_gpu,
        sum_sq_tensor,
        sum_sq_torch_cpu,
        sum_sq_torch_gpu,
    ) = gemm.create_arguments(
        l, m, n, k, a_major, b_major, cd_major, ab_dtype, d_dtype, sum_sq_init
    )

    gemm.check_implementable(a_tensor, b_tensor, d_tensor)

    max_active_clusters = cutlass.utils.HardwareInfo().get_max_active_clusters(
        cluster_shape_mn[0] * cluster_shape_mn[1]
    )

    compiled_gemm = gemm.compile(
        a_tensor,
        b_tensor,
        max_active_clusters,
        current_stream,
        # Same order as the epilogue parameters (after efc_config):
        d_tensor,
        sum_sq_tensor,
    )

    compiled_gemm(
        a_tensor,
        b_tensor,
        current_stream,
        d_tensor,
        sum_sq_tensor,
    )

    # Generate fresh tensors for benchmarking so the destination
    # accumulator is reseeded each iteration -- without this the
    # cross-CTA atomic-add path would compound across iterations and
    # the post-loop reference check would diverge by a factor of
    # ``iterations``.  The original ``*_torch_gpu`` tensors keep
    # their single-launch results for the reference comparison
    # below.
    workspace_count = 1
    if use_cold_l2:
        one_workspace_bytes = (
            a_torch_cpu.numel() * a_torch_cpu.element_size()
            + b_torch_cpu.numel() * b_torch_cpu.element_size()
            + d_torch_gpu.numel() * d_torch_gpu.element_size()
            + sum_sq_torch_gpu.numel() * sum_sq_torch_gpu.element_size()
        )
        workspace_count = cutlass.testing.get_workspace_count(
            one_workspace_bytes, warmup_iterations, iterations
        )

    def generate_tensors():
        tensors = gemm.create_arguments(
            l, m, n, k, a_major, b_major, cd_major, ab_dtype, d_dtype, sum_sq_init
        )
        # ``create_arguments`` returns
        # (a, b, a_cpu, b_cpu, d, d_cpu, d_gpu, sum_sq, sum_sq_cpu, sum_sq_gpu);
        # the kernel only needs (a, b, d, sum_sq).
        a, b = tensors[0], tensors[1]
        d, sum_sq = tensors[4], tensors[7]
        args = cutlass.testing.JitArguments(
            a,
            b,
            current_stream,
            d,
            sum_sq,
        )
        args.add_to_scope(list(tensors))
        return args

    exec_time = cutlass.testing.benchmark(
        compiled_gemm,
        workspace_generator=generate_tensors,
        workspace_count=workspace_count,
        stream=current_stream,
        warmup_iterations=warmup_iterations,
        iterations=iterations,
    )
    print(f"Execution time: {exec_time} us")

    if not skip_ref_check:
        print("Checking results against CPU reference...")
        gemm.compare(
            a_torch_cpu,
            b_torch_cpu,
            epi_dtype,
            tolerance,
            d_torch_gpu,
            sum_sq_torch_gpu,
            d_torch_cpu,
            sum_sq_torch_cpu,
        )
        print(f"\tsum_sq (GPU) = {sum_sq_torch_gpu.cpu().item()}")
        print(f"\tsum_sq (CPU) = {sum_sq_torch_cpu.item()}")
        print("Results match CPU reference!")


if __name__ == "__main__":
    args = DenseGemmScalarReduce.CLIParser().parse()

    try:
        run(
            args.mnkl,
            args.ab_dtype,
            args.acc_dtype,
            args.epi_dtype,
            args.a_major,
            args.b_major,
            args.cd_major,
            args.d_dtype,
            args.sum_sq_init,
            args.mma_tiler_mn,
            args.cluster_shape_mn,
            args.use_2cta_instrs,
            args.tolerance,
            args.skip_ref_check,
            args.warmup_iterations,
            args.iterations,
            args.use_cold_l2,
            swizzle_size=args.swizzle_size,
            raster_along=args.raster_order,
        )
        print("PASS")
    except Exception as exc:
        traceback.print_exception(exc)
        raise
