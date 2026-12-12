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
Unit tests for the PTX and CUBIN dumps when the dump directory does not exist
yet: the directory is created, as it already is for the IR dump. The tests only
compile, so they need no GPU.
"""

import os
import tempfile
import unittest

import cutlass
import cutlass.cute as cute


@cute.kernel
def _print(x: cutlass.Int32):
    cute.printf("%d\n", x)


@cute.jit
def _launch(x: cutlass.Int32):
    _print(x).launch(grid=[1, 1, 1], block=[1, 1, 1])


class TestKeepDumpDir(unittest.TestCase):
    def test_ptx_and_cubin_dumps_create_the_dump_directory(self):
        for flag, extension in (("--keep-ptx", ".ptx"), ("--keep-cubin", ".cubin")):
            with self.subTest(flag=flag), tempfile.TemporaryDirectory() as tmp:
                dump_dir = os.path.join(tmp, "not", "created", "yet")
                cute.compile(
                    _launch,
                    cutlass.Int32(1),
                    options=f"--gpu-arch sm_100a {flag} --dump-dir {dump_dir}",
                )
                dumped = os.listdir(dump_dir)
                self.assertTrue(
                    any(name.endswith(extension) for name in dumped), dumped
                )


if __name__ == "__main__":
    unittest.main()
