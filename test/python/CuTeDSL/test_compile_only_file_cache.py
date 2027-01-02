# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

"""Tests for persistent file and in-memory caching in ``cute.compile``."""

import importlib.util
import json
import os
import subprocess
import sys
from dataclasses import dataclass

import pytest
import torch

import cutlass
import cutlass.cute as cute
from cutlass.base_dsl.compile_backend import CompilerBackend
from cutlass.cute.runtime import from_dlpack


HELPER_SOURCE = """
import json
import os
import sys
from dataclasses import dataclass

import torch
import cutlass
import cutlass.cute as cute
from cutlass.base_dsl.compile_backend import CompilerBackend
from cutlass.cute.runtime import from_dlpack


@dataclass
class RuntimeScaleConfig:
    scale: cutlass.Float32
    bias: cutlass.Float32


@cute.kernel
def _add_kernel(a: cute.Tensor, b: cute.Tensor, c: cute.Tensor):
    tid, _, _ = cute.arch.thread_idx()
    bidx, _, _ = cute.arch.block_idx()
    bdim, _, _ = cute.arch.block_dim()
    idx = bidx * bdim + tid
    if idx < cute.size(a):
        c[idx] = a[idx] + b[idx]


@cute.jit
def launch_add(a: cute.Tensor, b: cute.Tensor, c: cute.Tensor):
    n = cute.size(a)
    _add_kernel(a, b, c).launch(grid=[(n + 127) // 128, 1, 1], block=[128, 1, 1])


@cute.kernel
def _affine_kernel(
    a: cute.Tensor,
    c: cute.Tensor,
    alpha: cutlass.Float32,
    bias: cutlass.Float32,
):
    tid, _, _ = cute.arch.thread_idx()
    bidx, _, _ = cute.arch.block_idx()
    bdim, _, _ = cute.arch.block_dim()
    idx = bidx * bdim + tid
    if idx < cute.size(a):
        c[idx] = a[idx] * alpha + bias


@cute.jit
def launch_affine(
    a: cute.Tensor,
    c: cute.Tensor,
    scale: cutlass.Float32 = 2.0,
    *,
    bias: cutlass.Float32 = 1.0,
):
    n = cute.size(a)
    _affine_kernel(a, c, scale, bias).launch(
        grid=[(n + 127) // 128, 1, 1], block=[128, 1, 1]
    )


@cute.jit
def launch_affine_cfg(
    a: cute.Tensor,
    c: cute.Tensor,
    cfg: RuntimeScaleConfig,
):
    n = cute.size(a)
    _affine_kernel(a, c, cfg.scale, cfg.bias).launch(
        grid=[(n + 127) // 128, 1, 1], block=[128, 1, 1]
    )


@cute.jit
def launch_affine_default_alt(
    a: cute.Tensor,
    c: cute.Tensor,
    scale: cutlass.Float32 = 3.0,
    *,
    bias: cutlass.Float32 = 1.0,
):
    n = cute.size(a)
    _affine_kernel(a, c, scale, bias).launch(
        grid=[(n + 127) // 128, 1, 1], block=[128, 1, 1]
    )


def _instrument_backend():
    events = {"hits": [], "misses": []}
    orig_hit = CompilerBackend._record_cache_hit
    orig_miss = CompilerBackend._record_cache_miss

    def wrapped_hit(self, ctx):
        events["hits"].append(ctx.function_name)
        return orig_hit(self, ctx)

    def wrapped_miss(self, ctx):
        events["misses"].append(ctx.function_name)
        return orig_miss(self, ctx)

    CompilerBackend._record_cache_hit = wrapped_hit
    CompilerBackend._record_cache_miss = wrapped_miss
    return events


def main():
    mode = sys.argv[1]
    cache_dir = sys.argv[2]
    out_json = sys.argv[3]
    os.environ["CUTE_DSL_CACHE_DIR"] = cache_dir

    events = _instrument_backend()
    n = 512
    a_t = torch.arange(n, device="cuda", dtype=torch.float32)
    b_t = torch.full((n,), 3.0, device="cuda", dtype=torch.float32)
    c_t = torch.zeros_like(a_t)

    if mode == "default":
        compiled = cute.compile(
            launch_add,
            from_dlpack(a_t).mark_layout_dynamic(),
            from_dlpack(b_t).mark_layout_dynamic(),
            from_dlpack(c_t).mark_layout_dynamic(),
        )
        compiled(a_t, b_t, c_t)
        torch.cuda.synchronize()
        err = float((c_t - (a_t + b_t)).abs().max().item())
    elif mode == "no_cache":
        compiled = cute.compile(
            launch_add,
            from_dlpack(a_t).mark_layout_dynamic(),
            from_dlpack(b_t).mark_layout_dynamic(),
            from_dlpack(c_t).mark_layout_dynamic(),
            no_cache=True,
        )
        compiled(a_t, b_t, c_t)
        torch.cuda.synchronize()
        err = float((c_t - (a_t + b_t)).abs().max().item())
    elif mode == "tvm_ffi_default_args":
        compiled = cute.compile(
            launch_affine,
            from_dlpack(a_t).mark_layout_dynamic(),
            from_dlpack(c_t).mark_layout_dynamic(),
            cutlass.Float32(2.0),
            bias=cutlass.Float32(1.0),
            options="--enable-tvm-ffi",
        )
        compiled(a_t, c_t)
        torch.cuda.synchronize()
        err = float((c_t - (a_t * 2.0 + 1.0)).abs().max().item())
    elif mode == "tvm_ffi_alt_default_args":
        compiled = cute.compile(
            launch_affine_default_alt,
            from_dlpack(a_t).mark_layout_dynamic(),
            from_dlpack(c_t).mark_layout_dynamic(),
            cutlass.Float32(3.0),
            bias=cutlass.Float32(1.0),
            options="--enable-tvm-ffi",
        )
        compiled(a_t, c_t)
        torch.cuda.synchronize()
        err = float((c_t - (a_t * 3.0 + 1.0)).abs().max().item())
    elif mode == "tvm_ffi_dataclass":
        compile_cfg = RuntimeScaleConfig(cutlass.Float32(4.0), cutlass.Float32(2.0))
        runtime_cfg = RuntimeScaleConfig(4.0, 2.0)
        compiled = cute.compile(
            launch_affine_cfg,
            from_dlpack(a_t).mark_layout_dynamic(),
            from_dlpack(c_t).mark_layout_dynamic(),
            compile_cfg,
            options="--enable-tvm-ffi",
        )
        compiled(a_t, c_t, runtime_cfg)
        torch.cuda.synchronize()
        err = float((c_t - (a_t * 4.0 + 2.0)).abs().max().item())
    elif mode == "export_to_c":
        compiled = cute.compile(
            launch_add,
            from_dlpack(a_t).mark_layout_dynamic(),
            from_dlpack(b_t).mark_layout_dynamic(),
            from_dlpack(c_t).mark_layout_dynamic(),
        )
        export_dir = sys.argv[4]
        os.makedirs(export_dir, exist_ok=True)
        compiled.export_to_c(export_dir, "cached_add_kernel")
        err = 0.0
    else:
        raise ValueError(f"Unknown mode: {mode}")

    result = {
        "hits": len(events["hits"]),
        "misses": len(events["misses"]),
        "cls": type(compiled).__name__,
        "err": err,
    }
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(result, f)


if __name__ == "__main__":
    main()
"""


def _run_subprocess(
    tmp_path, helper_path: str, mode: str, cache_dir, extra_args: list[str] | None = None
):
    out_json = tmp_path / f"out_{mode}_{len(list(tmp_path.glob('out_*.json')))}.json"
    env = os.environ.copy()
    env["CUTE_DSL_CACHE_DIR"] = str(cache_dir)
    env.pop("CUTE_DSL_DISABLE_FILE_CACHING", None)
    env.pop("CUTE_DSL_NO_CACHE", None)
    cmd = [sys.executable, helper_path, mode, str(cache_dir), str(out_json)]
    if extra_args:
        cmd.extend(extra_args)
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"Subprocess failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    return json.loads(out_json.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def helper_script(tmp_path_factory):
    path = tmp_path_factory.mktemp("compile_cache_helpers") / "cache_worker.py"
    path.write_text(HELPER_SOURCE, encoding="utf-8")
    return str(path)


def test_compile_only_cross_process_file_cache_default(tmp_path, helper_script):
    cache_dir = tmp_path / "cache_default"
    cache_dir.mkdir()

    r1 = _run_subprocess(tmp_path, helper_script, "default", cache_dir)
    assert r1["err"] == pytest.approx(0.0)
    assert r1["misses"] >= 1
    assert len(list(cache_dir.glob("*.mlir"))) == 1

    r2 = _run_subprocess(tmp_path, helper_script, "default", cache_dir)
    assert r2["err"] == pytest.approx(0.0)
    assert r2["hits"] >= 1
    assert r2["misses"] == 0
    assert len(list(cache_dir.glob("*.mlir"))) == 1


def test_compile_only_no_cache_opt_out(tmp_path, helper_script):
    cache_dir = tmp_path / "cache_disabled"
    cache_dir.mkdir()

    r1 = _run_subprocess(tmp_path, helper_script, "no_cache", cache_dir)
    assert r1["err"] == pytest.approx(0.0)
    assert r1["hits"] == 0
    assert r1["misses"] >= 1
    assert list(cache_dir.glob("*.mlir")) == []


def test_compile_only_in_memory_cache_hit(helper_script, tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("cache_worker_mod", helper_script)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)

    cache_dir = tmp_path / "mem_only"
    cache_dir.mkdir()
    from cutlass.cutlass_dsl import CuTeDSL

    dsl = CuTeDSL._get_dsl()
    monkeypatch.setattr(dsl.envar, "disable_file_caching", True)

    a_t = torch.arange(256, device="cuda", dtype=torch.float32)
    b_t = torch.ones(256, device="cuda", dtype=torch.float32)
    c_t = torch.zeros_like(a_t)

    backend_calls = 0
    orig_compile = CompilerBackend.compile

    def counted_compile(self, ctx):
        nonlocal backend_calls
        backend_calls += 1
        return orig_compile(self, ctx)

    monkeypatch.setattr(CompilerBackend, "compile", counted_compile)

    c1 = cute.compile(
        mod.launch_add,
        from_dlpack(a_t).mark_layout_dynamic(),
        from_dlpack(b_t).mark_layout_dynamic(),
        from_dlpack(c_t).mark_layout_dynamic(),
    )
    c2 = cute.compile(
        mod.launch_add,
        from_dlpack(a_t).mark_layout_dynamic(),
        from_dlpack(b_t).mark_layout_dynamic(),
        from_dlpack(c_t).mark_layout_dynamic(),
    )
    assert c1 is c2
    assert backend_calls == 1
    assert list(cache_dir.glob("*.mlir")) == []


def test_compile_only_tvm_ffi_reload_and_key_isolation(tmp_path, helper_script):
    pytest.importorskip("tvm_ffi")
    cache_dir = tmp_path / "cache_tvm_ffi"
    cache_dir.mkdir()

    # Cold compile with default C ABI, then with TVM-FFI ABI in the SAME cache dir.
    r_c = _run_subprocess(tmp_path, helper_script, "default", cache_dir)
    assert r_c["err"] == pytest.approx(0.0)
    assert len(list(cache_dir.glob("*.mlir"))) == 1

    r_ffi_1 = _run_subprocess(tmp_path, helper_script, "tvm_ffi_default_args", cache_dir)
    assert r_ffi_1["err"] == pytest.approx(0.0)
    assert r_ffi_1["misses"] >= 1
    # Must create a distinct cache file from the non-TVM-FFI C ABI artifact.
    assert len(list(cache_dir.glob("*.mlir"))) == 2

    # Cross-process reload of TVM-FFI artifact must hit disk cache cleanly.
    r_ffi_2 = _run_subprocess(tmp_path, helper_script, "tvm_ffi_default_args", cache_dir)
    assert r_ffi_2["err"] == pytest.approx(0.0)
    assert r_ffi_2["hits"] >= 1
    assert r_ffi_2["misses"] == 0
    assert r_ffi_2["cls"] == r_ffi_1["cls"]
    assert len(list(cache_dir.glob("*.mlir"))) == 2

    # Different default kwargs spec must hash to a distinct cache file.
    r_alt = _run_subprocess(
        tmp_path, helper_script, "tvm_ffi_alt_default_args", cache_dir
    )
    assert r_alt["err"] == pytest.approx(0.0)
    assert len(list(cache_dir.glob("*.mlir"))) == 3


def test_compile_only_tvm_ffi_dataclass_reload(tmp_path, helper_script):
    pytest.importorskip("tvm_ffi")
    cache_dir = tmp_path / "cache_tvm_ffi_dc"
    cache_dir.mkdir()

    r1 = _run_subprocess(tmp_path, helper_script, "tvm_ffi_dataclass", cache_dir)
    assert r1["err"] == pytest.approx(0.0)
    assert r1["misses"] >= 1
    assert len(list(cache_dir.glob("*.mlir"))) == 1

    r2 = _run_subprocess(tmp_path, helper_script, "tvm_ffi_dataclass", cache_dir)
    assert r2["err"] == pytest.approx(0.0)
    assert r2["hits"] >= 1
    assert r2["misses"] == 0
    assert r2["cls"] == r1["cls"]


def test_compile_only_export_to_c_on_disk_reloaded_handle(tmp_path, helper_script):
    cache_dir = tmp_path / "cache_export"
    cache_dir.mkdir()
    export_dir_1 = tmp_path / "export_1"
    export_dir_2 = tmp_path / "export_2"

    r1 = _run_subprocess(
        tmp_path, helper_script, "export_to_c", cache_dir, [str(export_dir_1)]
    )
    assert r1["misses"] >= 1
    assert (export_dir_1 / "cached_add_kernel.h").is_file()
    assert (export_dir_1 / "cached_add_kernel.o").is_file()

    r2 = _run_subprocess(
        tmp_path, helper_script, "export_to_c", cache_dir, [str(export_dir_2)]
    )
    assert r2["hits"] >= 1
    assert r2["misses"] == 0
    assert (export_dir_2 / "cached_add_kernel.h").is_file()
    assert (export_dir_2 / "cached_add_kernel.o").is_file()
