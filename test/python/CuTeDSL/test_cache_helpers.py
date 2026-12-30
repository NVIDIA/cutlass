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
Unit tests for cache helper filename generation.

`make_unique_filename()` hashes a path, timestamp, and random value with MD5
to build a short unique suffix. The digest is only a filename, not a security
check. On FIPS-enabled hosts, OpenSSL rejects `hashlib.md5()` unless
`usedforsecurity=False` is passed.

These tests do not need a FIPS host or a GPU. They simulate FIPS rejection by
wrapping `hashlib.md5` so that a call without `usedforsecurity=False` raises.
"""

import hashlib
import unittest
from pathlib import Path
from unittest import mock

from cutlass.base_dsl import cache_helpers


_REAL_MD5 = hashlib.md5


def _fips_md5(data=b"", *, usedforsecurity=True):
    """Reject MD5 the way FIPS-mode OpenSSL does unless it is marked non-security."""
    if usedforsecurity:
        raise ValueError("[digital envelope routines] unsupported")
    return _REAL_MD5(data, usedforsecurity=False)


class TestMakeUniqueFilename(unittest.TestCase):
    def test_returns_hashed_name_with_original_suffix(self):
        result = cache_helpers.make_unique_filename(Path("kernel.mlir"))

        self.assertIsInstance(result, Path)
        self.assertEqual(result.suffix, ".mlir")
        self.assertTrue(result.stem.startswith("kernel_"))
        hash_suffix = result.stem[len("kernel_") :]
        self.assertEqual(len(hash_suffix), 16)
        int(hash_suffix, 16)

    def test_replaces_suffix_when_new_ext_is_given(self):
        result = cache_helpers.make_unique_filename(Path("kernel.mlir"), new_ext=".bc")

        self.assertEqual(result.suffix, ".bc")
        self.assertTrue(result.stem.startswith("kernel_"))

    def test_succeeds_when_fips_rejects_unprotected_md5(self):
        with mock.patch.object(cache_helpers.hashlib, "md5", side_effect=_fips_md5):
            result = cache_helpers.make_unique_filename(Path("a.txt"))

        self.assertIsInstance(result, Path)
        self.assertEqual(result.suffix, ".txt")
        self.assertTrue(result.name.startswith("a_"))
        self.assertNotEqual(result.name, "a.txt")


if __name__ == "__main__":
    unittest.main()
