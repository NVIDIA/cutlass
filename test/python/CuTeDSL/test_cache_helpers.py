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

import hashlib
import unittest
from pathlib import Path
from unittest import mock

from cutlass.base_dsl import cache_helpers


class TestMakeUniqueFilename(unittest.TestCase):
    def test_works_when_md5_is_unavailable_for_security(self):
        real_md5 = hashlib.md5

        def fips_md5(data=b"", *, usedforsecurity=True):
            if usedforsecurity:
                raise ValueError("[digital envelope routines] unsupported")
            return real_md5(data)

        with (
            mock.patch.object(cache_helpers.hashlib, "md5", fips_md5),
            mock.patch.object(cache_helpers.random, "randint", return_value=123),
            mock.patch.object(cache_helpers.time, "time", return_value=42.0),
        ):
            result = cache_helpers.make_unique_filename(Path("a.txt"))

        digest = real_md5(b"a.txt_42.0_123").hexdigest()[:16]
        self.assertEqual(result, Path(f"a_{digest}.txt"))

    def test_preserves_suffix_and_digest(self):
        with (
            mock.patch.object(cache_helpers.random, "randint", return_value=7),
            mock.patch.object(cache_helpers.time, "time", return_value=42.0),
        ):
            result = cache_helpers.make_unique_filename(Path("dir/run.py"), new_ext=".cubin")

        digest = hashlib.md5(b"dir/run.py_42.0_7").hexdigest()[:16]
        self.assertEqual(result, Path(f"dir/run_{digest}.cubin"))


if __name__ == "__main__":
    unittest.main()
