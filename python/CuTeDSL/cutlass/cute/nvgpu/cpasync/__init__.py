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

from .copy import *
from .copy import LoadCacheMode as LoadCacheMode
from .helpers import *

from cutlass.base_dsl.common import _warn_deprecated
from typing import Any

_deprecated_names = {
    "LoadCacheMode": (
        LoadCacheMode,
        "cute.nvgpu.cpasync.LoadCacheMode is deprecated, use cute.nvgpu.LoadCacheMode instead",
    ),
}
del LoadCacheMode


def __getattr__(name: str) -> Any:
    if name in _deprecated_names:
        obj, msg = _deprecated_names[name]
        _warn_deprecated(msg)
        return obj
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted({*globals(), *_deprecated_names})


# __all__ is required here for documentation generation
__all__ = [
    #
    # copy.py
    #
    "LoadCacheMode",
    "CopyG2SOp",
    "CopyBulkTensorTileG2SOp",
    "CopyBulkTensorTileG2SMulticastOp",
    "CopyBulkTensorTileS2GOp",
    "CopyReduceBulkTensorTileS2GOp",
    "CopyDsmemStoreOp",
    "CopyBulkG2SOp",
    "CopyBulkG2SMulticastOp",
    "CopyBulkS2GOp",
    "CopyBulkS2GByteMaskOp",
    "CopyBulkS2SOp",
    "TmaCopyOp",
    "SentinelPattern",
    #
    # helpers.py
    #
    "TmaInfo",
    "make_tiled_tma_atom",
    "tma_partition",
    "create_tma_multicast_mask",
    "prefetch_descriptor",
    "copy_tensormap",
    "update_tma_descriptor",
    "fence_tma_desc_acquire",
    "cp_fence_tma_desc_release",
    "fence_tma_desc_release",
    "group_bulk_copy_modes",
]
