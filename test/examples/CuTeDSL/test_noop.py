# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

from dsl_tutorials.noop import run


def test_noop():
    assert run() == "NOOP PASS"
