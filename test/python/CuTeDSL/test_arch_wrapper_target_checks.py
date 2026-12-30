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

import cutlass
import cutlass.cute as cute
from cutlass.base_dsl.common import DSLUserCodeError

arch = cute.arch

# call -> (body, a target the call does not exist on, a target it exists on)
SM_90 = ("sm_89", "sm_90")
SETMAXNREG = ("sm_100", "sm_90a")
CASES = {
    "cluster_idx": (lambda x: cute.printf("%d\n", arch.cluster_idx()[0]), *SM_90),
    "cluster_dim": (lambda x: cute.printf("%d\n", arch.cluster_dim()[0]), *SM_90),
    "block_in_cluster_idx": (
        lambda x: cute.printf("%d\n", arch.block_in_cluster_idx()[0]),
        *SM_90,
    ),
    "block_in_cluster_dim": (
        lambda x: cute.printf("%d\n", arch.block_in_cluster_dim()[0]),
        *SM_90,
    ),
    "cluster_size": (lambda x: cute.printf("%d\n", arch.cluster_size()), *SM_90),
    "block_idx_in_cluster": (
        lambda x: cute.printf("%d\n", arch.block_idx_in_cluster()),
        *SM_90,
    ),
    "fence_proxy async": (lambda x: arch.fence_proxy("async"), *SM_90),
    "fence_proxy async.shared": (
        lambda x: arch.fence_proxy("async.shared", space="cta"),
        *SM_90,
    ),
    "fence_view_async_shared": (lambda x: arch.fence_view_async_shared(), *SM_90),
    "cp_async_bulk_commit_group": (
        lambda x: arch.cp_async_bulk_commit_group(),
        *SM_90,
    ),
    "cp_async_bulk_wait_group": (lambda x: arch.cp_async_bulk_wait_group(0), *SM_90),
    "cluster_arrive": (lambda x: arch.cluster_arrive(), *SM_90),
    "cluster_arrive_relaxed": (lambda x: arch.cluster_arrive_relaxed(), *SM_90),
    "cluster_wait": (lambda x: arch.cluster_wait(), *SM_90),
    "griddepcontrol_wait": (lambda x: arch.griddepcontrol_wait(), *SM_90),
    "griddepcontrol_launch_dependents": (
        lambda x: arch.griddepcontrol_launch_dependents(),
        *SM_90,
    ),
    "setmaxregister_increase": (
        lambda x: arch.setmaxregister_increase(64),
        *SETMAXNREG,
    ),
    "setmaxregister_decrease": (
        lambda x: arch.setmaxregister_decrease(64),
        *SETMAXNREG,
    ),
    "fence_view_async_tmem_op": (
        lambda x: arch.fence_view_async_tmem_op("load"),
        "sm_120a",
        "sm_100a",
    ),
    "fmax with three inputs": (
        lambda x: cute.printf("%f\n", arch.fmax(x, x, x)),
        "sm_90a",
        "sm_100",
    ),
}
# Forms of the same wrappers that have no such requirement.
UNRESTRICTED = {
    "fence_proxy alias": lambda x: arch.fence_proxy("alias"),
    "fmax with two inputs": lambda x: cute.printf("%f\n", arch.fmax(x, x)),
}


def compile_for(body, target):
    @cute.kernel
    def kernel(x: cutlass.Float32):
        body(x)

    @cute.jit
    def host(x: cutlass.Float32):
        kernel(x).launch(grid=[1, 1, 1], block=[32, 1, 1])

    # Compile only, no GPU needed.
    cute.compile(host, cutlass.Float32(1.0), options=f"--gpu-arch {target}")


class TestArchWrapperTargetChecks(unittest.TestCase):
    def test_missing_target_is_reported_at_the_call(self):
        for name, (body, missing, _) in CASES.items():
            with self.subTest(call=name, target=missing):
                with self.assertRaises(DSLUserCodeError) as ctx:
                    compile_for(body, missing)
                self.assertEqual(ctx.exception.code, "CONFIG_UNSUPPORTED_ARCH")

    def test_supported_target_compiles(self):
        for name, (body, _, supported) in CASES.items():
            with self.subTest(call=name, target=supported):
                compile_for(body, supported)

    def test_unrestricted_forms_compile_on_sm_80(self):
        for name, body in UNRESTRICTED.items():
            with self.subTest(call=name):
                compile_for(body, "sm_80")


if __name__ == "__main__":
    unittest.main()
