# SPDX-FileCopyrightText: Copyright (c) 2025 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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
Unit tests for ``ClcDynamicPersistentTileSchedulerParams.get_grid_shape()``.

When ``swizzle_size > 1`` does not divide the non-raster cluster axis,
``problem_layout_ncluster_mnl`` pads that axis up to a multiple of
``swizzle_size``. ``get_grid_shape()`` must launch one cluster per slot of
``problem_layout_ncluster_mnl`` so tail tiles whose swizzled linear indices
fall past the unpadded cluster count are not silently dropped.

No GPU execution is involved, so these run anywhere.
"""

import math
import pathlib
import sys
import unittest
import warnings

import cutlass
from cutlass import Int32
import cutlass.cute as cute
import cutlass.utils as utils


@cute.jit
def _check_static_grid_and_coverage(
    problem_shape_ntile_mnl: cutlass.Constexpr,
    cluster_shape_mnk: cutlass.Constexpr,
    swizzle_size: cutlass.Constexpr,
    raster_along_m: cutlass.Constexpr,
    expected_grid: cutlass.Constexpr,
):
    params = utils.ClcDynamicPersistentTileSchedulerParams(
        problem_shape_ntile_mnl=problem_shape_ntile_mnl,
        cluster_shape_mnk=cluster_shape_mnk,
        swizzle_size=swizzle_size,
        raster_along_m=raster_along_m,
    )
    grid = params.get_grid_shape()
    wrapper_grid = utils.ClcDynamicPersistentTileScheduler.get_grid_shape(params)
    assert grid == expected_grid, f"got {grid}, expected {expected_grid}"
    assert wrapper_grid == expected_grid, (
        f"wrapper got {wrapper_grid}, expected {expected_grid}"
    )

    if cutlass.const_expr(swizzle_size > 1):
        layout = params.problem_layout_ncluster_mnl
        assert grid[2] == cute.size(layout), (
            f"grid_z={grid[2]} != layout size {cute.size(layout)}"
        )
        ncluster_m = math.ceil(problem_shape_ntile_mnl[0] / cluster_shape_mnk[0])
        ncluster_n = math.ceil(problem_shape_ntile_mnl[1] / cluster_shape_mnk[1])
        ncluster_l = problem_shape_ntile_mnl[2]

        visited = set()
        for z in cutlass.range_constexpr(grid[2]):
            cm, cn, cl = layout.get_flat_coord(z)
            if cutlass.const_expr(cm < ncluster_m and cn < ncluster_n):
                visited.add((cm, cn, cl))

        expected_clusters = {
            (m, n, l)
            for m in range(ncluster_m)
            for n in range(ncluster_n)
            for l in range(ncluster_l)
        }
        assert visited == expected_clusters, (
            f"missing {len(expected_clusters - visited)} valid clusters: "
            f"{sorted(expected_clusters - visited)[:6]}"
        )


@cute.jit
def _dynamic_grid_shape_compiles(
    ntiles_m: Int32,
    ntiles_n: Int32,
    ntiles_l: Int32,
    cluster_shape_mnk: cutlass.Constexpr,
    swizzle_size: cutlass.Constexpr,
    raster_along_m: cutlass.Constexpr,
):
    params = utils.ClcDynamicPersistentTileSchedulerParams(
        problem_shape_ntile_mnl=(ntiles_m, ntiles_n, ntiles_l),
        cluster_shape_mnk=cluster_shape_mnk,
        swizzle_size=swizzle_size,
        raster_along_m=raster_along_m,
    )
    _ = params.get_grid_shape()


@cute.jit
def _check_matches_helpers_grid(
    helpers_params_cls: cutlass.Constexpr,
    problem_shape_ntile_mnl: cutlass.Constexpr,
    cluster_shape_mnk: cutlass.Constexpr,
    swizzle_size: cutlass.Constexpr,
    raster_along_m: cutlass.Constexpr,
):
    utils_params = utils.ClcDynamicPersistentTileSchedulerParams(
        problem_shape_ntile_mnl=problem_shape_ntile_mnl,
        cluster_shape_mnk=cluster_shape_mnk,
        swizzle_size=swizzle_size,
        raster_along_m=raster_along_m,
    )
    helpers_params = helpers_params_cls(
        problem_shape_ntile_mnl=problem_shape_ntile_mnl,
        cluster_shape_mnk=cluster_shape_mnk,
        swizzle_size=swizzle_size,
        raster_along_m=raster_along_m,
    )
    assert utils_params.get_grid_shape() == helpers_params.get_grid_shape(), (
        f"utils {utils_params.get_grid_shape()} != helpers {helpers_params.get_grid_shape()}"
    )


class TestClcDynamicPersistentTileSchedulerGridShape(unittest.TestCase):
    def setUp(self):
        self._warnings_ctx = warnings.catch_warnings()
        self._warnings_ctx.__enter__()
        warnings.simplefilter("ignore")

    def tearDown(self):
        self._warnings_ctx.__exit__(None, None, None)

    def test_swizzle_non_divisible_raster_along_m(self):
        # 8 x 6 tiles with swizzle_size=8 along M pads N to 8 -> 64 linear slots.
        _check_static_grid_and_coverage(
            (8, 6, 1), (1, 1, 1), 8, True, (1, 1, 64)
        )

    def test_swizzle_non_divisible_raster_along_n(self):
        # 6 x 8 tiles with swizzle_size=8 along N pads M to 8 -> 64 linear slots.
        _check_static_grid_and_coverage(
            (6, 8, 1), (1, 1, 1), 8, False, (1, 1, 64)
        )

    def test_swizzle_divisible(self):
        # 8 x 8 tiles with swizzle_size=4 has no padding -> 64 linear slots.
        _check_static_grid_and_coverage(
            (8, 8, 1), (1, 1, 1), 4, True, (1, 1, 64)
        )
        _check_static_grid_and_coverage(
            (8, 8, 1), (1, 1, 1), 4, False, (1, 1, 64)
        )

    def test_swizzle_with_multi_cta_cluster_and_batch(self):
        # problem (12, 10, 3) with cluster (2, 2, 1) -> cluster grid (6, 5, 3).
        # swizzle_size=4, raster_along_m=True -> padded N=8 -> 6 * 8 * 3 = 144 clusters.
        _check_static_grid_and_coverage(
            (12, 10, 3), (2, 2, 1), 4, True, (2, 2, 144)
        )
        # swizzle_size=4, raster_along_m=False -> padded M=8 -> 8 * 5 * 3 = 120 clusters.
        _check_static_grid_and_coverage(
            (12, 10, 3), (2, 2, 1), 4, False, (2, 2, 120)
        )
        # Non-divisible tile count by cluster shape: (7, 5, 2) with cluster (2, 2, 1)
        # -> cluster grid (4, 3, 2); swizzle_size=4, raster_along_m=True -> 4 * 4 * 2 = 32.
        _check_static_grid_and_coverage(
            (7, 5, 2), (2, 2, 1), 4, True, (2, 2, 32)
        )

    def test_no_swizzle_grid_shape_unchanged(self):
        # swizzle_size=1, raster_along_m=True returns 3D CTA ceiling grid directly.
        _check_static_grid_and_coverage(
            (7, 5, 2), (2, 2, 1), 1, True, (8, 6, 2)
        )
        # swizzle_size=1, raster_along_m=False linearizes unpadded clusters along Z.
        _check_static_grid_and_coverage(
            (7, 5, 2), (2, 2, 1), 1, False, (2, 2, 24)
        )

    def test_dynamic_problem_shape_compiles(self):
        for swizzle_size in (1, 4, 8):
            for raster_along_m in (True, False):
                with self.subTest(
                    swizzle_size=swizzle_size, raster_along_m=raster_along_m
                ):
                    cute.compile(
                        _dynamic_grid_shape_compiles,
                        Int32(8),
                        Int32(6),
                        Int32(1),
                        (2, 1, 1),
                        swizzle_size,
                        raster_along_m,
                    )

    def test_matches_helpers_copy(self):
        examples_dir = (
            pathlib.Path(__file__).resolve().parents[3]
            / "examples"
            / "python"
            / "CuTeDSL"
        )
        if not (
            examples_dir / "helpers" / "dynamic_persistent_tile_scheduler.py"
        ).is_file():
            self.skipTest("examples/python/CuTeDSL/helpers not present")

        added = str(examples_dir) not in sys.path
        if added:
            sys.path.insert(0, str(examples_dir))
        try:
            from helpers.dynamic_persistent_tile_scheduler import (
                ClcDynamicPersistentTileSchedulerParams as HelpersParams,
            )
        finally:
            if added:
                sys.path.remove(str(examples_dir))

        cases = [
            ((8, 6, 1), (1, 1, 1), 8, True),
            ((6, 8, 1), (1, 1, 1), 8, False),
            ((12, 10, 3), (2, 2, 1), 4, True),
            ((12, 10, 3), (2, 2, 1), 4, False),
            ((7, 5, 2), (2, 2, 1), 1, True),
            ((7, 5, 2), (2, 2, 1), 1, False),
        ]
        for shape, cluster, swizzle, raster_m in cases:
            with self.subTest(
                shape=shape, cluster=cluster, swizzle=swizzle, raster_m=raster_m
            ):
                _check_matches_helpers_grid(
                    HelpersParams, shape, cluster, swizzle, raster_m
                )


if __name__ == "__main__":
    unittest.main()
