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
Unit tests for the target names the TMEM helpers of ``cute.arch`` and
``TmemAllocator`` accept: the base name ("sm_100"), a suffixed name
("sm_100a", "sm_100f") and an ``Arch``. No GPU is needed.
"""

import unittest

import cutlass
import cutlass.cute as cute
import cutlass.pipeline as pipeline
from cutlass.base_dsl import Arch
from cutlass.memory import TmemAllocator


def compile_allocator_kernel(arch):
    @cute.kernel
    def kernel():
        barrier = pipeline.NamedBarrier(barrier_id=1, num_threads=32)
        tmem = TmemAllocator(barrier_for_retrieve=barrier, arch=arch)
        tmem.allocate(64)
        tmem.wait_for_alloc()
        tmem.relinquish_alloc_permit()
        tmem.free(tmem.retrieve_ptr(cutlass.Float32), 64)

    @cute.jit
    def host():
        kernel().launch(grid=[1, 1, 1], block=[32, 1, 1])

    # Compile only, no GPU needed.
    cute.compile(host, options="--gpu-arch sm_100a")


class TestTmemTargetNames(unittest.TestCase):
    def test_suffixed_names_and_arch_members_give_the_base_capacity(self):
        for target, max_cols in (
            ("sm_100a", 512),
            ("sm_100f", 512),
            ("sm_103a", 512),
            (Arch.sm_100a, 512),
            (Arch.sm_103f, 512),
            ("sm_107a", 576),
            (Arch.sm_107f, 576),
        ):
            with self.subTest(target=target):
                self.assertEqual(cute.arch.get_max_tmem_alloc_cols(target), max_cols)
                self.assertEqual(cute.arch.get_min_tmem_alloc_cols(target), 32)

    def test_base_names_are_unchanged(self):
        self.assertEqual(cute.arch.get_max_tmem_alloc_cols("sm_100"), 512)
        self.assertEqual(cute.arch.get_max_tmem_alloc_cols("sm_107"), 576)
        self.assertEqual(cute.arch.get_min_tmem_alloc_cols("sm_103"), 32)

    def test_unknown_names_are_refused(self):
        for target in ("sm_90a", "sm_95", "100", Arch.sm_90a):
            with self.subTest(target=target):
                with self.assertRaises(ValueError):
                    cute.arch.get_max_tmem_alloc_cols(target)
                with self.assertRaises(ValueError):
                    cute.arch.get_min_tmem_alloc_cols(target)

    def test_every_sm_107_target_has_the_exclusive_threshold(self):
        for target in ("sm_107", "sm_107a", "sm_107f", Arch.sm_107a, Arch.sm_107f):
            with self.subTest(target=target):
                self.assertEqual(
                    cute.arch.get_tmem_allocation_exclusive_threshold(target), 512
                )
                self.assertTrue(cute.arch.is_tmem_allocation_exclusive(576, target))
                self.assertFalse(cute.arch.is_tmem_allocation_exclusive(512, target))
        for target in ("sm_100", "sm_100a", Arch.sm_103a):
            with self.subTest(target=target):
                self.assertIsNone(
                    cute.arch.get_tmem_allocation_exclusive_threshold(target)
                )

    def test_allocator_takes_a_target_name(self):
        for arch in ("sm_100", "sm_100a"):
            with self.subTest(arch=arch):
                compile_allocator_kernel(arch)


if __name__ == "__main__":
    unittest.main()
