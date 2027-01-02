# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

"""Tests for CUDA graph, event, CUPTI, and NVTX resource cleanup in cutlass.testing."""

import gc
import sys
import types

import pytest
import torch
import cuda.bindings.driver as cuda_driver
import cuda.bindings.runtime as cuda_runtime

import cutlass
import cutlass.cute as cute
from cutlass import testing
from cutlass.cute.runtime import from_dlpack


@cute.kernel
def _vec_add_kernel(a: cute.Tensor, b: cute.Tensor, c: cute.Tensor):
    tid, _, _ = cute.arch.thread_idx()
    bidx, _, _ = cute.arch.block_idx()
    bdim, _, _ = cute.arch.block_dim()
    idx = bidx * bdim + tid
    if idx < cute.size(a):
        c[idx] = a[idx] + b[idx]


@cute.jit
def _launch_vec_add(
    a: cute.Tensor,
    b: cute.Tensor,
    c: cute.Tensor,
    stream: cuda_driver.CUstream,
):
    n = cute.size(a)
    _vec_add_kernel(a, b, c).launch(
        grid=[(n + 127) // 128, 1, 1], block=[128, 1, 1], stream=stream
    )


def _make_non_default_stream():
    err, stream = cuda_driver.cuStreamCreate(0)
    testing._cuda_success(err, "cuStreamCreate failed")
    return stream


def test_benchmark_cuda_graph_destroys_graphs_execs_and_events_on_gpu(monkeypatch):
    n = 1024
    a_t = torch.arange(n, device="cuda", dtype=torch.float32)
    b_t = torch.full((n,), 2.5, device="cuda", dtype=torch.float32)
    c_t = torch.zeros_like(a_t)
    compiled = cute.compile(
        _launch_vec_add,
        from_dlpack(a_t),
        from_dlpack(b_t),
        from_dlpack(c_t),
        cuda_driver.CUstream(0),
    )

    captured_graphs = []
    instantiated_execs = []
    destroyed_graphs = []
    destroyed_execs = []
    created_events = []
    destroyed_events = []

    orig_end_capture = cuda_runtime.cudaStreamEndCapture
    orig_graph_destroy = cuda_runtime.cudaGraphDestroy
    orig_instantiate = cuda_runtime.cudaGraphInstantiate
    orig_exec_destroy = cuda_runtime.cudaGraphExecDestroy
    orig_event_create = cuda_driver.cuEventCreate
    orig_event_destroy = cuda_driver.cuEventDestroy

    def spy_end_capture(stream):
        err, graph = orig_end_capture(stream)
        if err == cuda_runtime.cudaError_t.cudaSuccess:
            captured_graphs.append(int(graph))
        return err, graph

    def spy_graph_destroy(graph):
        destroyed_graphs.append(int(graph))
        return orig_graph_destroy(graph)

    def spy_instantiate(graph, flags):
        err, exec_handle = orig_instantiate(graph, flags)
        if err == cuda_runtime.cudaError_t.cudaSuccess:
            instantiated_execs.append(int(exec_handle))
        return err, exec_handle

    def spy_exec_destroy(exec_handle):
        destroyed_execs.append(int(exec_handle))
        return orig_exec_destroy(exec_handle)

    def spy_event_create(flags):
        err, ev = orig_event_create(flags)
        if err == cuda_driver.CUresult.CUDA_SUCCESS:
            created_events.append(int(ev))
        return err, ev

    def spy_event_destroy(ev):
        destroyed_events.append(int(ev))
        return orig_event_destroy(ev)

    monkeypatch.setattr(cuda_runtime, "cudaStreamEndCapture", spy_end_capture)
    monkeypatch.setattr(cuda_runtime, "cudaGraphDestroy", spy_graph_destroy)
    monkeypatch.setattr(cuda_runtime, "cudaGraphInstantiate", spy_instantiate)
    monkeypatch.setattr(cuda_runtime, "cudaGraphExecDestroy", spy_exec_destroy)
    monkeypatch.setattr(cuda_driver, "cuEventCreate", spy_event_create)
    monkeypatch.setattr(cuda_driver, "cuEventDestroy", spy_event_destroy)

    stream = _make_non_default_stream()
    try:
        # _does_kernel_use_stream captures 1 graph before use_cuda_graphs runs.
        time_us = testing.benchmark(
            compiled,
            warmup_iterations=3,
            iterations=5,
            stream=stream,
            kernel_arguments=testing.JitArguments(a_t, b_t, c_t, stream),
            use_cuda_graphs=True,
        )
    finally:
        destroy_err = cuda_driver.cuStreamDestroy(stream)
        testing._cuda_success(destroy_err, "cuStreamDestroy failed")

    assert time_us > 0.0
    torch.cuda.synchronize()
    assert torch.allclose(c_t, a_t + b_t)

    # 2 captures in benchmark(warmup + profiling); all graphs, execs, and events destroyed
    assert len(captured_graphs) == 2
    assert sorted(destroyed_graphs) == sorted(captured_graphs)
    assert len(instantiated_execs) == 2
    assert sorted(destroyed_execs) == sorted(instantiated_execs)
    assert len(created_events) == 2
    assert sorted(destroyed_events) == sorted(created_events)
    assert gc.isenabled()


def test_benchmark_cuda_graph_cleans_up_on_warmup_exception_real_gpu(monkeypatch):
    n = 256
    a_t = torch.ones(n, device="cuda", dtype=torch.float32)
    b_t = torch.ones(n, device="cuda", dtype=torch.float32)
    c_t = torch.zeros_like(a_t)
    compiled = cute.compile(
        _launch_vec_add,
        from_dlpack(a_t),
        from_dlpack(b_t),
        from_dlpack(c_t),
        cuda_driver.CUstream(0),
    )

    destroyed_graphs = []
    destroyed_events = []
    orig_graph_destroy = cuda_runtime.cudaGraphDestroy
    orig_event_destroy = cuda_driver.cuEventDestroy

    def spy_graph_destroy(graph):
        destroyed_graphs.append(int(graph))
        return orig_graph_destroy(graph)

    def spy_event_destroy(ev):
        destroyed_events.append(int(ev))
        return orig_event_destroy(ev)

    monkeypatch.setattr(cuda_runtime, "cudaGraphDestroy", spy_graph_destroy)
    monkeypatch.setattr(cuda_driver, "cuEventDestroy", spy_event_destroy)

    call_count = 0

    def flaky_kernel(a, b, c, s):
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise RuntimeError("boom during warmup capture")
        compiled(a, b, c, s)

    stream = _make_non_default_stream()
    try:
        with pytest.raises(RuntimeError, match="boom during warmup capture"):
            testing.benchmark(
                flaky_kernel,
                warmup_iterations=4,
                iterations=5,
                stream=stream,
                kernel_arguments=testing.JitArguments(a_t, b_t, c_t, stream),
                use_cuda_graphs=True,
            )

        # Call 1 recorded 1 kernel node into warmup capture, Call 2 raised, and
        # _capture_cuda_graph ended capture and destroyed the partial warmup graph.
        assert len(destroyed_graphs) == 1
        assert len(destroyed_events) == 2
        assert gc.isenabled()

        # Verify the stream was cleanly taken out of capture mode and can capture again.
        err = cuda_runtime.cudaStreamBeginCapture(
            stream, cuda_runtime.cudaStreamCaptureMode.cudaStreamCaptureModeThreadLocal
        )
        testing._cuda_success(err, "Stream should not remain stuck in capture mode")
        err, empty_graph = cuda_runtime.cudaStreamEndCapture(stream)
        testing._cuda_success(err, "Ending recovery capture failed")
        err = cuda_runtime.cudaGraphDestroy(empty_graph)
        testing._cuda_success(err, "Destroying recovery graph failed")
        assert len(destroyed_graphs) == 2
    finally:
        destroy_err = cuda_driver.cuStreamDestroy(stream)
        testing._cuda_success(destroy_err, "cuStreamDestroy failed")


def test_benchmark_cuda_graph_cleans_up_on_instantiate_and_launch_errors(monkeypatch):
    destroyed_graphs = []
    destroyed_execs = []
    destroyed_events = []
    nvtx_ended = []

    next_graph_id = 100
    next_exec_id = 200
    fail_instantiate_on = 2

    def fake_begin_capture(stream, mode):
        return (cuda_runtime.cudaError_t.cudaSuccess,)

    def fake_end_capture(stream):
        nonlocal next_graph_id
        gid = next_graph_id
        next_graph_id += 1
        return (cuda_runtime.cudaError_t.cudaSuccess, gid)

    def fake_get_nodes(graph):
        return (cuda_runtime.cudaError_t.cudaSuccess, [1, 2, 3], 3)

    def fake_instantiate(graph, flags):
        nonlocal next_exec_id
        if graph == 101 and fail_instantiate_on == 2:
            return (cuda_runtime.cudaError_t.cudaErrorUnknown, None)
        eid = next_exec_id
        next_exec_id += 1
        return (cuda_runtime.cudaError_t.cudaSuccess, eid)

    def fake_launch(exec_handle, stream):
        return (cuda_runtime.cudaError_t.cudaSuccess,)

    def fake_graph_destroy(graph):
        destroyed_graphs.append(graph)
        return (cuda_runtime.cudaError_t.cudaSuccess,)

    def fake_exec_destroy(exec_handle):
        destroyed_execs.append(exec_handle)
        return (cuda_runtime.cudaError_t.cudaSuccess,)

    monkeypatch.setattr(cuda_runtime, "cudaStreamBeginCapture", fake_begin_capture)
    monkeypatch.setattr(cuda_runtime, "cudaStreamEndCapture", fake_end_capture)
    monkeypatch.setattr(cuda_runtime, "cudaGraphGetNodes", fake_get_nodes)
    monkeypatch.setattr(cuda_runtime, "cudaGraphInstantiate", fake_instantiate)
    monkeypatch.setattr(cuda_runtime, "cudaGraphLaunch", fake_launch)
    monkeypatch.setattr(cuda_runtime, "cudaGraphDestroy", fake_graph_destroy)
    monkeypatch.setattr(cuda_runtime, "cudaGraphExecDestroy", fake_exec_destroy)
    monkeypatch.setattr(
        testing, "_create_timing_events", lambda s: (cuda_driver.CUevent(1), cuda_driver.CUevent(2))
    )
    monkeypatch.setattr(
        cuda_driver,
        "cuEventRecord",
        lambda ev, s: (cuda_driver.CUresult.CUDA_SUCCESS,),
    )
    monkeypatch.setattr(
        cuda_driver,
        "cuEventSynchronize",
        lambda ev: (cuda_driver.CUresult.CUDA_SUCCESS,),
    )
    monkeypatch.setattr(
        cuda_driver,
        "cuEventElapsedTime",
        lambda s, e: (cuda_driver.CUresult.CUDA_SUCCESS, 0.05),
    )
    monkeypatch.setattr(
        cuda_driver,
        "cuEventDestroy",
        lambda ev: (destroyed_events.append(int(ev)) or (cuda_driver.CUresult.CUDA_SUCCESS,)),
    )

    # Case 0: Warmup raises after cudaStreamEndCapture returns a partial graph ->
    # aborted graph and both events must be destroyed.
    def fail_in_warmup():
        raise RuntimeError("partial warmup failure")

    monkeypatch.setattr(
        cuda_runtime,
        "cudaStreamEndCapture",
        lambda s: (cuda_runtime.cudaError_t.cudaSuccess, 99),
    )
    with pytest.raises(RuntimeError, match="partial warmup failure"):
        testing.benchmark(
            fail_in_warmup,
            warmup_iterations=3,
            iterations=3,
            kernel_arguments=testing.JitArguments(),
            use_cuda_graphs=True,
        )
    assert destroyed_graphs == [99]
    assert destroyed_events == [1, 2]
    assert gc.isenabled()

    # Case 1: Second cudaGraphInstantiate fails -> warmup_graph_exec, warmup_graph,
    # profiling_graph, and both events must be destroyed.
    destroyed_graphs.clear()
    destroyed_execs.clear()
    destroyed_events.clear()
    next_graph_id = 100
    next_exec_id = 200
    monkeypatch.setattr(cuda_runtime, "cudaStreamEndCapture", fake_end_capture)

    with pytest.raises(RuntimeError, match="instantiating profiling graph"):
        testing.benchmark(
            lambda: None,
            warmup_iterations=3,
            iterations=3,
            kernel_arguments=testing.JitArguments(),
            use_cuda_graphs=True,
        )
    assert destroyed_execs == [200]
    assert destroyed_graphs == [101, 100]
    assert destroyed_events == [1, 2]
    assert gc.isenabled()

    # Case 2: cudaGraphLaunch fails on profiling graph with NVTX active.
    destroyed_graphs.clear()
    destroyed_execs.clear()
    destroyed_events.clear()
    fail_instantiate_on = -1

    def fake_launch_fail_second(exec_handle, stream):
        if exec_handle == 202:
            return (cuda_runtime.cudaError_t.cudaErrorUnknown,)
        return (cuda_runtime.cudaError_t.cudaSuccess,)

    fake_nvtx = types.SimpleNamespace(
        start_range=lambda tag: 42,
        end_range=lambda rid: nvtx_ended.append(rid),
    )
    monkeypatch.setitem(sys.modules, "nvtx", fake_nvtx)
    monkeypatch.setattr(cuda_runtime, "cudaGraphLaunch", fake_launch_fail_second)

    with pytest.raises(RuntimeError, match="launching profiling graph"):
        testing.benchmark(
            lambda: None,
            warmup_iterations=3,
            iterations=3,
            kernel_arguments=testing.JitArguments(),
            use_cuda_graphs=True,
            nvtx_tag="profile_step",
        )
    assert destroyed_execs == [202, 201]
    assert destroyed_graphs == [103, 102]
    assert destroyed_events == [1, 2]
    assert nvtx_ended == [42]
    assert gc.isenabled()


def test_benchmark_cupti_and_event_modes_cleanup_on_exception(monkeypatch):
    destroyed_events = []
    nvtx_ended = []
    cupti_stopped = []

    fake_nvtx = types.SimpleNamespace(
        start_range=lambda tag: 99,
        end_range=lambda rid: nvtx_ended.append(rid),
    )
    monkeypatch.setitem(sys.modules, "nvtx", fake_nvtx)
    monkeypatch.setattr(
        testing,
        "_create_timing_events",
        lambda s: (cuda_driver.CUevent(10), cuda_driver.CUevent(11)),
    )
    monkeypatch.setattr(
        cuda_driver,
        "cuEventRecord",
        lambda ev, s: (cuda_driver.CUresult.CUDA_SUCCESS,),
    )
    monkeypatch.setattr(
        cuda_driver,
        "cuEventDestroy",
        lambda ev: (destroyed_events.append(int(ev)) or (cuda_driver.CUresult.CUDA_SUCCESS,)),
    )

    calls = 0

    def fail_on_profile():
        nonlocal calls
        calls += 1
        if calls > 2:
            raise RuntimeError("kernel failure during profile")

    # Event mode: 2 warmup calls succeed, 3rd call (profiling) raises.
    with pytest.raises(RuntimeError, match="kernel failure during profile"):
        testing.benchmark(
            fail_on_profile,
            warmup_iterations=2,
            iterations=3,
            kernel_arguments=testing.JitArguments(),
            nvtx_tag="evt_mode",
        )
    assert destroyed_events == [10, 11]
    assert nvtx_ended == [99]
    assert gc.isenabled()

    # CUPTI mode: stop() must run even when kernel_launcher raises.
    destroyed_events.clear()
    nvtx_ended.clear()
    calls = 0

    class FakeCuptiProfiler:
        def __init__(self):
            self._is_active = False

        def start(self):
            self._is_active = True

        def stop(self):
            self._is_active = False
            cupti_stopped.append(True)

        def get_duration(self):
            return 1.0

    monkeypatch.setattr(testing, "_create_cupti_profiler_or_none", FakeCuptiProfiler)
    with pytest.raises(RuntimeError, match="kernel failure during profile"):
        testing.benchmark(
            fail_on_profile,
            warmup_iterations=2,
            iterations=3,
            kernel_arguments=testing.JitArguments(),
            use_cupti=True,
            nvtx_tag="cupti_mode",
        )
    assert cupti_stopped == [True]
    assert destroyed_events == [10, 11]
    assert nvtx_ended == [99]
    assert gc.isenabled()


def test_benchmark_for_autotune_frees_l2_buffer_and_events_on_base_exception(monkeypatch):
    freed_ptrs = []
    destroyed_events = []

    monkeypatch.setattr(
        cuda_driver,
        "cuMemAlloc",
        lambda sz: (cuda_driver.CUresult.CUDA_SUCCESS, 0xDEADBEEF),
    )
    monkeypatch.setattr(
        cuda_driver,
        "cuMemFree",
        lambda ptr: (freed_ptrs.append(int(ptr)) or (cuda_driver.CUresult.CUDA_SUCCESS,)),
    )
    monkeypatch.setattr(
        testing,
        "_create_timing_events",
        lambda s: (cuda_driver.CUevent(20), cuda_driver.CUevent(21)),
    )
    monkeypatch.setattr(
        cuda_driver,
        "cuEventDestroy",
        lambda ev: (destroyed_events.append(int(ev)) or (cuda_driver.CUresult.CUDA_SUCCESS,)),
    )
    monkeypatch.setattr(
        cuda_driver,
        "cuEventRecord",
        lambda ev, s: (cuda_driver.CUresult.CUDA_SUCCESS,),
    )

    def raise_interrupt():
        raise KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        testing._benchmark_for_autotune(
            raise_interrupt,
            warmup_iterations=1,
            iterations=1,
            use_cold_l2=True,
            print_verbose=False,
        )

    assert freed_ptrs == [0xDEADBEEF]
    assert destroyed_events == [20, 21]
