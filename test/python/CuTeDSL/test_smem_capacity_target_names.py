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
Unit tests for the target names ``cutlass.memory.get_smem_capacity_in_bytes``
accepts: the base name ("sm_100"), a suffixed name ("sm_100a", "sm_100f") and
an ``Arch``. No GPU is needed.
"""

import unittest

from cutlass.base_dsl import Arch
from cutlass.memory import get_smem_capacity_in_bytes


class TestSmemCapacityTargetNames(unittest.TestCase):
    def test_suffixed_names_give_the_capacity_of_the_base_name(self):
        for base in ("sm_90", "sm_100", "sm_103", "sm_120"):
            for suffix in ("a", "f"):
                name = base + suffix
                if name not in Arch.__members__:
                    continue
                with self.subTest(name=name):
                    self.assertEqual(
                        get_smem_capacity_in_bytes(name),
                        get_smem_capacity_in_bytes(base),
                    )

    def test_arch_members_are_accepted(self):
        for arch, base in ((Arch.sm_100a, "sm_100"), (Arch.sm_120f, "sm_120")):
            with self.subTest(arch=arch):
                self.assertEqual(
                    get_smem_capacity_in_bytes(arch), get_smem_capacity_in_bytes(base)
                )

    def test_base_names_are_unchanged(self):
        self.assertEqual(get_smem_capacity_in_bytes("sm_100"), (228 - 1) * 1024)
        self.assertEqual(get_smem_capacity_in_bytes("sm_120"), (100 - 1) * 1024)

    def test_unknown_names_are_refused(self):
        for name in ("sm_100x", "100"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    get_smem_capacity_in_bytes(name)


if __name__ == "__main__":
    unittest.main()
