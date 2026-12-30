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
This module provides jit executor related classes for CUTLASS.
"""

import ctypes
import functools
import inspect
import sys
import weakref
import threading
from typing import Any, Callable, List, Optional, Tuple, Union

import cuda.bindings.runtime as cuda_runtime
import cuda.bindings.driver as cuda_driver

# Local modules imports
from ..base_dsl.jit_executor import (
    JitExecutor,
    JitCompiledFunction,
    JitModule,
    ExecutionArgs,
    JitFunctionArtifacts,
    _notify_library_unload,
)
from ..base_dsl.compiler import HostTarget
from ..base_dsl.utils.logger import log
from ..base_dsl.common import DSLRuntimeError, DSLUserCodeError
from ..base_dsl.dsl_lock import with_dsl_lock
from ..base_dsl.diagnostics import DiagId
from ..base_dsl.typing import Int32
from ..base_dsl.runtime.cuda import checkCudaErrors
from ..base_dsl.runtime.jit_arg_adapters import JitArgAdapterRegistry

from .._mlir import ir, execution_engine


_cudaGetDevice = cuda_runtime.cudaGetDevice
_CUDA_SUCCESS = cuda_runtime.cudaError_t.cudaSuccess


class CudaDialectJitModule:
    """Holds the execution engine and cuda libraries."""

    def __init__(
        self,
        engine: execution_engine.ExecutionEngine,
        capi_func: Any,
        execution_args: ExecutionArgs,
        cuda_library: list["cuda_runtime.cudaLibrary_t"],
        load_to_device: Optional[Callable[[int], None]] = None,
    ) -> None:
        self.engine = engine
        self.capi_func = capi_func
        self.execution_args = execution_args
        self.cuda_library = cuda_library
        self._unloaded = False
        # Per-device kernel setup (kernel lookup + device scoped attributes) is
        # done lazily, only for the devices this module actually runs on.
        self._load_to_device = load_to_device
        self._loaded_devices: set[int] = set()
        # One lock per device, so that a setup waiting for one device does not
        # hold back the first call under another one.
        self._device_locks: dict[int, threading.Lock] = {}
        self._device_locks_guard = threading.Lock()

    def load_to_device(self, device: int) -> None:
        """Resolves the kernels and applies device scoped attributes for ``device``.

        Idempotent and thread safe. Only ``device`` is touched: setting a
        device scoped attribute makes the driver load the module into that
        device's context, which waits for work already running there, so it
        must not be done for devices this module is not about to run on. For
        the same reason the setups of different devices do not wait for each
        other.
        """
        if self._load_to_device is None or device in self._loaded_devices:
            return
        with self._device_locks_guard:
            device_lock = self._device_locks.setdefault(device, threading.Lock())
        with device_lock:
            if device in self._loaded_devices:
                return
            self._load_to_device(device)
            self._loaded_devices.add(device)

    def load_to_current_device(self) -> None:
        """Calls :meth:`load_to_device` for the calling thread's current device."""
        if self._load_to_device is None:
            return
        self.load_to_device(checkCudaErrors(cuda_runtime.cudaGetDevice()))

    def is_unloaded(self) -> bool:
        return self._unloaded

    @with_dsl_lock
    def unload(self) -> None:
        try:
            for library in self.cuda_library:
                # Notify subscribers (e.g. NVSHMEM interop) while the handle is
                # still valid so they can drop their references first.
                _notify_library_unload(int(library))
                cuda_runtime.cudaLibraryUnload(library)
            self.cuda_library.clear()
        except Exception as e:
            pass
        finally:
            self._unloaded = True

    def __del__(self) -> None:
        # At interpreter shutdown leave libraries to the driver: unload
        # callbacks and driver calls are not safe during teardown.
        if not sys.is_finalizing():
            self.unload()


class CudaDialectJitExecutor(JitExecutor):
    """A :class:`JitExecutor` for a CUDA library, which is context free.

    The same executor may be called under any device. The device scoped part of
    the library setup is done on the first call under each device.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        # Host only modules have nothing to set up per device.
        self._per_device_setup = (
            getattr(self.jit_module, "_load_to_device", None) is not None
        )

    def run_compiled_program(self, exe_args: list[Any]) -> int | None:
        # This is on the launch path: one cudaGetDevice and one set lookup when
        # the device is already set up.
        if self._per_device_setup:
            err, device = _cudaGetDevice()
            if err != _CUDA_SUCCESS or device not in self.jit_module._loaded_devices:
                self.jit_module.load_to_current_device()
        return super().run_compiled_program(exe_args)


class CudaDialectJitCompiledFunction(JitCompiledFunction):
    """Holds a compiled function and its module."""

    _KERNEL_EXTRA_ARGS_ATTR = "lir.kernel_extra_args"
    _jit_arg_adapter_scope = JitArgAdapterRegistry.CUDA_DIALECT_SCOPE
    jit_module: "JitModule | CudaDialectJitModule | None"  # type: ignore[assignment]
    device_header: Optional[str]
    device_object_path: Optional[str]
    device_ptx_path: Optional[str]

    def __init__(
        self,
        ir_module: ir.Module,
        engine: Optional[execution_engine.ExecutionEngine],
        capi_func: Any,
        signature: Optional[inspect.Signature],
        function_name: str,
        kernel_info: Optional[dict],
        jit_time_profiling: bool,
        jit_function_artifacts: Optional[JitFunctionArtifacts],
        prefix: Optional[str] = None,
        load_from_binary: bool = False,
        dynamic_args: tuple[Any] = tuple[Any](),
        dynamic_kwargs: dict[str, Any] = dict[str, Any](),
        has_gpu_module: bool = True,
        host_target: HostTarget | None = None,
    ) -> None:
        super().__init__(
            ir_module,
            engine,
            capi_func,
            signature,
            function_name,
            kernel_info,
            jit_time_profiling,
            jit_function_artifacts,
            prefix,
            load_from_binary,
            dynamic_args,
            dynamic_kwargs,
            has_gpu_module,
            host_target=host_target,
        )

        self.kernel_extra_args: dict[str, int] = {}
        self.total_added_arguments: int = 0
        # Extension finalization records workspace arguments on the module;
        # Modules compiled without CuTe extension support simply omit this attribute.
        if self.ir_module is not None:
            attrs = self.ir_module.operation.attributes
            if self._KERNEL_EXTRA_ARGS_ATTR in attrs:
                for named in ir.DictAttr(attrs[self._KERNEL_EXTRA_ARGS_ATTR]):
                    self.kernel_extra_args[named.name] = ir.IntegerAttr(
                        named.attr
                    ).value
                self.total_added_arguments = self.kernel_extra_args.pop(
                    "total_added_arguments", 0
                )

        # Set cuda result return type.
        # When execution engine/capi function is None, do not set the return type.
        if self.capi_func:
            self.capi_func.restype = ctypes.c_int32
        if self.execution_args:
            self.execution_args.signature = self.execution_args.signature.replace(
                return_annotation=Int32
            )

    def __call__(self, *args: Any, **kwargs: Any) -> int | None:
        n = self.execution_args._meta.arg_count
        n_extra = max(0, len(args) - n)
        if n_extra != self.total_added_arguments:
            raise DSLUserCodeError(
                DiagId.ARG_WORKSPACE_COUNT_MISMATCH,
                expected=self.total_added_arguments,
                got=n_extra,
            )
        return super().__call__(*args, **kwargs)

    @functools.cached_property
    def num_devices(self) -> int:
        """Returns the number of CUDA devices available."""
        return checkCudaErrors(cuda_runtime.cudaGetDeviceCount())

    def _deserializer(self) -> List["cuda_runtime.cudaLibrary_t"]:
        """Load the cuda library from the binary execution engine.
        @return: The list of cuda kernels.
        """
        library = ctypes.c_void_p()
        pointer_to_library = ctypes.pointer(library)
        pointer_to_pointer_to_library = ctypes.pointer(pointer_to_library)
        err = ctypes.c_int32(0)
        pointer_to_err = ctypes.pointer(err)

        # cuda init takes in a pointer to a cudaLibrary_t and returns
        # a i32 cudaError_t. It initialized (lazy loads) our cudaLibrary_t
        cuda_init = self.engine.lookup(f"_mlir_{self.prefix}_cuda_init")
        if cuda_init is None:
            raise DSLRuntimeError("cuda_init not found")
        cuda_init = ctypes.CFUNCTYPE(None, ctypes.c_void_p)(cuda_init)
        # cuda load takes in a pointer to a cudaLibrary_t and returns
        # a i32 cudaError_t. It loads the functions from the cuda library,
        # sets function attributes, and returns an error if encountered.
        cuda_load = self.engine.lookup(f"_mlir_{self.prefix}_cuda_load")
        if cuda_load is None:
            raise DSLRuntimeError("cuda_load not found")
        cuda_load = ctypes.CFUNCTYPE(None, ctypes.c_void_p)(cuda_load)

        cuda_init_args: List[Any] = [pointer_to_pointer_to_library, pointer_to_err]
        packed_args = (ctypes.c_void_p * len(cuda_init_args))()
        for i in range(len(cuda_init_args)):
            packed_args[i] = ctypes.cast(cuda_init_args[i], ctypes.c_void_p)
        cuda_init(packed_args)

        checkCudaErrors((cuda_runtime.cudaError_t(err.value),))

        cuda_load_args: List[Any] = [pointer_to_library, pointer_to_err]
        packed_args = (ctypes.c_void_p * len(cuda_load_args))()
        for i in range(len(cuda_load_args)):
            packed_args[i] = ctypes.cast(cuda_load_args[i], ctypes.c_void_p)
        cuda_load(packed_args)

        checkCudaErrors((cuda_runtime.cudaError_t(err.value),))

        return [cuda_runtime.cudaLibrary_t(library.value)]

    def _get_cuda_init_and_load(self) -> Tuple[Any, Any]:
        """Returns the cuda init and load functions from the engine."""
        # cuda init takes in a pointer to a cudaLibrary_t and returns
        # a i32 cudaError_t. It initialized (lazy loads) our cudaLibrary_t

        cuda_init = None

        # cuda load for device takes in a pointer to a cudaLibrary_t and a device index and returns
        # a i32 cudaError_t. It resolves each kernel from the cuda library,
        # and applies device scoped attributes for the given device id, and returns an error if encountered.
        cuda_load_to_device = None

        # When load_from_binary is true, the symbols are prefixed by _mlir_<prefix>_ and are looked
        # up from the JIT engine. Otherwise we look for the unprefixed forms. Looking up cuda_init
        # and cuda_load_to_device from the engine which are defined in CudaToLLVM.
        if self.load_from_binary:
            if self.prefix is None:
                raise DSLUserCodeError(DiagId.CONFIG_BINARY_LOAD_PREFIX_REQUIRED)
            cuda_init = self.engine.lookup(f"_mlir_{self.prefix}_cuda_init")
            if cuda_init is None:
                raise DSLRuntimeError(f"cuda_init not found for prefix {self.prefix}")
            cuda_load_to_device = self.engine.lookup(
                f"_mlir_{self.prefix}_cuda_load_to_device"
            )
            if cuda_load_to_device is None:
                raise DSLRuntimeError(
                    f"cuda_load_to_device not found for prefix {self.prefix}"
                )
        else:
            cuda_init = self.engine.raw_lookup("cuda_init")
            if cuda_init is None:
                raise DSLRuntimeError("cuda_init not found")
            cuda_load_to_device = self.engine.raw_lookup("cuda_load_to_device")
            if cuda_load_to_device is None:
                raise DSLRuntimeError("cuda_load_to_device not found")
        cuda_init = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p)(cuda_init)
        cuda_load_to_device = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p)(
            cuda_load_to_device
        )

        return cuda_init, cuda_load_to_device

    def _load_cuda_library(
        self,
    ) -> Tuple[List["cuda_runtime.cudaLibrary_t"], Callable[[int], None]]:
        """Loads the CUDA library from the engine.

        Returns the library and a function that finishes the setup for one
        device (see :meth:`CudaDialectJitModule.load_to_device`). No device is
        set up here: with several visible devices, doing so for all of them
        makes the first call wait for the work running on every other device.
        """

        cuda_init, cuda_load_to_device = self._get_cuda_init_and_load()

        library = ctypes.c_void_p()
        pointer_to_library = ctypes.pointer(library)
        pointer_to_pointer_to_library = ctypes.pointer(pointer_to_library)
        err = ctypes.c_int32(0)
        pointer_to_err = ctypes.pointer(err)

        cuda_init_args: List[Any] = [pointer_to_pointer_to_library, pointer_to_err]
        packed_args = (ctypes.c_void_p * len(cuda_init_args))()
        for i in range(len(cuda_init_args)):
            packed_args[i] = ctypes.cast(cuda_init_args[i], ctypes.c_void_p)
        cuda_init(packed_args)

        checkCudaErrors((cuda_runtime.cudaError_t(err.value),))

        # The closure keeps the library handle and the engine function alive.
        # The device and error slots are per call: different devices may be set
        # up at the same time.
        def load_to_device(dev: int) -> None:
            device_id = ctypes.c_int32(dev)
            load_err = ctypes.c_int32(0)
            cuda_load_args: List[Any] = [
                pointer_to_pointer_to_library,
                ctypes.pointer(device_id),
                ctypes.pointer(load_err),
            ]
            packed_load_args = (ctypes.c_void_p * len(cuda_load_args))()
            for i, arg in enumerate(cuda_load_args):
                packed_load_args[i] = ctypes.cast(arg, ctypes.c_void_p)
            cuda_load_to_device(packed_load_args)
            checkCudaErrors((cuda_runtime.cudaError_t(load_err.value),))

        return [cuda_runtime.cudaLibrary_t(library.value)], load_to_device

    def to(self, device: Optional[int] = None) -> JitExecutor:
        """Returns an executable function bound to the given device.

        For multi-device execution this method can be called for each device where
        the kernel will run.

        Since CudaJitCompiledFunction uses CUDA libraries, which are context free,
        the returned executor is not bound to a device. The device scoped part of
        the library setup is done once per device: here for ``device`` when it is
        given as an index, otherwise on the first call under each device. Pass the
        index to pay that cost ahead of the first launch on that device.

        :param device: Device index to set the library up for now. If None, each
            device is set up on the first call under it.
        :type device: Optional[Union[int, CUdevice]]
        :return: A callable executor function.
        :rtype: JitExecutor
        """
        super()._validate_engine()
        with self._executor_lock:
            # We need to ensure that the modules are loaded if not already
            if self.jit_module is None or (
                isinstance(self.jit_module, CudaDialectJitModule)
                and self.jit_module.is_unloaded()
            ):
                cuda_library, load_to_device = (
                    self._load_cuda_library() if self.has_gpu_module else ([], None)
                )
                self.jit_module = CudaDialectJitModule(
                    self.engine,
                    self.capi_func,
                    self.execution_args,
                    cuda_library,
                    load_to_device,
                )

            if isinstance(device, int) and isinstance(
                self.jit_module, CudaDialectJitModule
            ):
                self.jit_module.load_to_device(device)

            # F-SPEC: the derived executor validates re-entries against the
            # same sealed record as the handle it came from.
            return CudaDialectJitExecutor(
                self.jit_module, None, self.jit_time_profiling, spec=self._pyir_spec
            )

    @property
    def library(self) -> "cuda_runtime.cudaLibrary_t":
        """Loaded ``cudaLibrary_t`` for this compile's single cubin.

        Triggers a lazy ``.to()`` call if the library isn't loaded yet,
        so callers can access this before any explicit kernel launch
        (the typical case: passing ``compiled.library`` as a ``!cuda.library``
        argument into another ``@cute.jit`` body for an in-trace symbol store).

        :raises RuntimeError: when the compile produced no gpu.module
            (host-only program) or multiple cubins (explicit selection
            is not yet supported).
        """
        # Trigger lazy load if the library isn't materialized yet.  Same
        # check ``store_to_symbol``'s eager path uses today.
        if self.jit_module is None or (
            isinstance(self.jit_module, CudaDialectJitModule)
            and self.jit_module.is_unloaded()
        ):
            self.to()

        libraries = (
            getattr(self.jit_module, "cuda_library", []) if self.jit_module else []
        )
        if not libraries:
            raise RuntimeError(
                "compiled.library: no cudaLibrary_t — the compile produced "
                "no gpu.module (host-only function), or used "
                "`cute.compile[DeviceTarget]` (which doesn't register a "
                "runtime cudaLibrary_t)."
            )
        if len(libraries) > 1:
            raise RuntimeError(
                "compiled.library: this compile produced multiple cubins; "
                "explicit library= selection is not yet supported."
            )
        return libraries[0]
