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
This module provides jit cache load/dump helper functions
"""

from collections import OrderedDict
import os
import io
import sys
import uuid
import random
import tempfile
import time
from typing import Any
from collections.abc import Callable
from pathlib import Path
import hashlib
from functools import lru_cache
import weakref
import zlib

from .utils.logger import log
from .jit_executor import JitCompiledFunction
from .common import DSLRuntimeError

from .._mlir import ir

# =============================================================================
# Jit Cache Helper functions
# =============================================================================


def get_windows_user() -> str:
    """
    Get the current user on Windows.
    """
    import getpass

    return getpass.getuser()


def get_current_user() -> str:
    """
    Get the current user. This is used to determine the path to the cache directory.
    """
    user = os.getenv("USER") or os.getenv("USERNAME")
    if user:
        return user
    # pwd only exists on Unix. Testing sys.platform (not just catching the
    # ImportError) also stops mypy from type-checking these calls for Windows.
    if sys.platform != "win32":
        try:
            import pwd

            return pwd.getpwuid(os.getuid()).pw_name
        except (ImportError, KeyError, AttributeError, OSError):
            pass
    # Fallback for Windows or if pwd fails
    return get_windows_user()


def normalize_path(path: str | Path) -> Path:
    """
    Normalize a path to its full long form.
    """
    return Path(path).resolve()


def get_default_generated_ir_path(dsl_name: str = "CUTE_DSL") -> str:
    """
    Return the cache directory path.
    """
    if path := os.getenv(f"{dsl_name}_CACHE_DIR", None):
        return path
    tmp_dir = Path(os.environ.get("TMPDIR", tempfile.gettempdir()))

    # Preserve the legacy "cutlass_python_cache" directory name for CUTE_DSL
    # (the historical default) so existing caches on disk stay valid. Other
    # callers get their own cache directory derived from dsl_name so they
    # don't collide with -- or get shadowed by -- CuTe's.
    dir_name = (
        "cutlass_python_cache"
        if dsl_name == "CUTE_DSL"
        else f"{dsl_name.lower()}_cache"
    )

    def get_reusable_temp_dir(name: str) -> str:
        p = tmp_dir / f"{get_current_user()}/{name}"
        p.mkdir(parents=True, exist_ok=True)
        return str(p)

    try:
        return get_reusable_temp_dir(dir_name)
    except Exception as e:
        fallback = str(tmp_dir / dir_name)
        log().warning(
            f"Could not determine user or create cache directory, using fallback path {fallback}. Error: {e}"
        )
        return fallback


default_generated_ir_path = get_default_generated_ir_path()


@lru_cache(maxsize=1)
def get_default_file_dump_root() -> Path:
    """
    Get the default file dump root.
    """
    dump_root = Path.cwd()
    return dump_root


def write_bytecode_with_crc32(f: io.BufferedIOBase, module: ir.Module) -> None:
    """Write the bytecode to the file and calculate the crc32 checksum.

    :param f: The file to write the bytecode to.
    :type f: file
    :param module: The IR module to write the bytecode to.
    :type module: object
    """
    s = io.BytesIO()
    module.operation.write_bytecode(s)
    content = s.getvalue()
    crc = zlib.crc32(content)
    s.write(crc.to_bytes(4, sys.byteorder))
    f.write(s.getvalue())
    return


def read_bytecode_and_check_crc32(f: io.BufferedReader) -> ir.Module:
    """
    Read the bytecode from the file and check the crc32 checksum.

    :param f: The file to read the bytecode with appended CRC32 from.
    :type f: file
    :return: The bytecode content if checksum matches.
    :rtype: bytes
    :raises DSLRuntimeError: If checksum does not match.
    """
    content = f.read()
    if len(content) < 4:
        raise DSLRuntimeError(
            f"File {f.name} does not contain enough data for CRC32 checksum."
        )
    bytecode = content[:-4]
    crc_appended = content[-4:]
    crc_appended_int = int.from_bytes(crc_appended, sys.byteorder)
    crc_computed = zlib.crc32(bytecode)
    if crc_appended_int != crc_computed:
        raise DSLRuntimeError(
            f"CRC32 checksum mismatch! Expected {crc_computed}, got {crc_appended_int}"
        )
    return ir.Module.parse(bytecode)


def load_ir(
    file: str,
    asBytecode: bool = False,
    bytecode_reader: Callable[..., Any] | None = None,
) -> tuple[str, ir.Module]:
    """Load generated IR from a file.

    :param file: The path to the file to load.
    :type file: str
    :param asBytecode: Whether to load the IR as bytecode, defaults to False
    :type asBytecode: bool, optional
    :param bytecode_reader: The bytecode reader to use, defaults to None
    :type bytecode_reader: callable, optional
    :return: The function name and the IR module
    :rtype: tuple[str, ir.Module]
    """
    assert "mlir" in file
    func_name = file.split(".mlir")[0].split("dsl_")[-1]
    with ir.Context():
        with open(file, "rb" if asBytecode else "r") as f:
            if bytecode_reader:
                module = bytecode_reader(f)
            else:
                module = ir.Module.parse(f.read())
    return func_name, module


def make_unique_filename(fpath: Path, new_ext: str | None = None) -> Path:
    """
    Generate a unique filename with an optional new extension.

    :param fpath: The path to the file to generate a unique filename for.
    :type fpath: Path
    :param new_ext: The new extension to add to the filename, defaults to None
    :type new_ext: str, optional
    :return: The unique filename
    :rtype: Path
    """
    random_part = random.randint(0, 999999)
    timestamp = time.time()
    hash_input = f"{fpath}_{timestamp}_{random_part}".encode()
    hash_code = hashlib.md5(hash_input, usedforsecurity=False).hexdigest()[:16]  # Shorter hash for readability
    stem_with_hash = f"{fpath.stem}_{hash_code}"
    return fpath.with_name(stem_with_hash).with_suffix(new_ext or fpath.suffix)


def save_ir(
    dsl_name: str,
    module: ir.Module,
    fname: str,
    output_dir: str | None = None,
    as_bytecode: bool = False,
    bytecode_writer: Callable[..., Any] | None = None,
    enable_debug_info: bool = True,
) -> Path:
    """Save generated IR to a file.

    :param dsl_name: The name of the DSL.
    :type dsl_name: str
    :param module: The IR module to save.
    :type module: object
    :param fname: The name of the file to save.
    :type fname: str
    :param output_dir: The path to the output directory, defaults to None
    :type output_dir: str, optional
    :param as_bytecode: Whether to save the IR as bytecode, defaults to False
    :type as_bytecode: bool, optional
    :param bytecode_writer: The bytecode writer to use, defaults to None
    :type bytecode_writer: callable, optional
    :param enable_debug_info: Whether to include location info in the IR, defaults to True
    :type enable_debug_info: bool, optional
    :return: The path to the saved file
    :rtype: str
    """
    initial_name = f"{dsl_name.lower()}_{fname}.mlir"
    save_path = normalize_path(
        output_dir if output_dir else get_default_generated_ir_path(dsl_name)
    )
    save_fname = save_path / initial_name
    # Random ID to avoid any collisions
    rnd_id = str(uuid.uuid4())
    pid = os.getpid()
    # use temp dir to be robust against program interruptions
    temp_dir = os.path.join(save_path, f"tmp.pid_{pid}_{rnd_id}")
    # If the process exits abnormally, may leave a temporary folder. Needs to be removed manually.
    os.makedirs(temp_dir, exist_ok=False)
    temp_fname = os.path.join(temp_dir, initial_name)

    if as_bytecode:
        with open(temp_fname, "wb") as f:
            if bytecode_writer:
                bytecode_writer(f)
            else:
                module.operation.write_bytecode(f)
    else:
        with open(temp_fname, "w") as f:
            print(module.operation.get_asm(enable_debug_info=enable_debug_info), file=f)
    # os.replace is guaranteed to be atomic on POSIX systems if it succeeds
    # so filepath cannot see a partial write
    os.replace(temp_fname, save_fname)
    os.removedirs(temp_dir)
    log().debug("Generated IR saved into %s", save_fname)
    return save_fname


def load_cache_from_path(
    dsl_name: str,
    file: str,
    path: str | None = None,
    bytecode_reader: Callable[..., Any] | None = None,
) -> JitCompiledFunction | None:
    """Load cache from a directory path.

    :param dsl_name: The name of the DSL.
    :type dsl_name: str
    :param file: The name of the file to load.
    :type file: str
    :param path: The path to the cache directory, defaults to get_default_generated_ir_path(dsl_name)
    :type path: str, optional
    :param bytecode_reader: The bytecode reader to use, defaults to None
    :type bytecode_reader: callable, optional
    :return: The cache
    :rtype: dict
    """
    if path is None:
        path = get_default_generated_ir_path(dsl_name)
    if not os.path.exists(path):
        return None
    ret = None
    try:
        file = f"{dsl_name.lower()}_{file}.mlir"
        if os.path.exists(os.path.join(path, file)):
            _, module = load_ir(
                os.path.join(path, file),
                asBytecode=True,
                bytecode_reader=bytecode_reader,
            )
            ret = JitCompiledFunction(module, None, None, None, None, [], False, None)  # type: ignore[arg-type]
    except Exception as e:
        log().warning(
            f"{dsl_name} failed with loading generated IR cache for {file}.", e
        )
    return ret


def dump_cache_to_path(
    dsl_name: str,
    jit_function: JitCompiledFunction,
    file: str,
    path: str | None = None,
    bytecode_writer: Callable[..., Any] | None = None,
) -> None:
    """Dump the cache to a directory path.

    :param dsl_name: The name of the DSL.
    :type dsl_name: str
    :param jit_function: The JitCompiledFunction to dump.
    :type jit_function: JitCompiledFunction
    :param file: The name of the file to dump.
    :type file: str
    :param path: The path to the cache directory, defaults to get_default_generated_ir_path(dsl_name)
    :type path: str, optional
    :param bytecode_writer: The bytecode writer to use, defaults to None
    :type bytecode_writer: callable, optional
    """
    log().info("JIT cache : dumping [%s] file=[%s]", dsl_name, file)
    if path is None:
        path = get_default_generated_ir_path(dsl_name)
    os.makedirs(path, exist_ok=True)
    try:
        save_ir(
            dsl_name,
            jit_function.ir_module,
            file,
            output_dir=path,
            as_bytecode=True,
            bytecode_writer=bytecode_writer,
        )
    except Exception as e:
        log().warning(
            f"{dsl_name} failed with dumping generated IR cache for {file}: {e}"
        )


class JitCacheDict:
    def __init__(self, max_elems: int | None = None):
        """
        This is a dictionary-like object that stores JitCompiledFunction objects
        and will garbage collect them when the associated function is garbage
        collected. This is done to prevent memory leaks of compiled functions.

        If max_elems is not None, the cache will use an LRU eviction policy to
        evict the least recently used item when the cache is full.

        :param max_elems: The maximum number of elements in the cache.
        If None, the cache is unlimited. Default is None.
        :type max_elems: int | None
        """
        self._dict: OrderedDict[Any, tuple[Any, weakref.finalize | None]] = (
            OrderedDict() if max_elems is not None else dict()  # type: ignore[assignment]
        )
        self.max_elems = max_elems

    def get(self, key: Any) -> Any | None:
        """
        Try to get the JitCompiledFunction object for the given key. If the key
        is not in the cache, None will be returned. This has the same semantics
        as `dict.get` in that it will not raise a KeyError if the key is not in
        the cache.

        This implementation will use the dictionary as a LRU cache.
        First it will get the underlying weak reference to the value (compiled
        artifact). Then it will convert the weak reference to an object.

        If the object found by the weak reference is None, it will remove the
        key from the cache and return None to indicate that the key is not in
        the cache.

        Otherwise, it will return the object and move the key to the end of the
        cache to indicate that it is recently used.

        :param key: The key to get the value for.
        :type key: Any
        :return: The value for the key or None if the key is not in the cache.
        :rtype: Any | None
        """
        if self.max_elems == 0:
            return None

        # returns a object, finalizer pair and we just want the object
        value = self._dict.get(key)
        if value is not None:
            # unpack the value into the object and finalizer
            obj, _ = value

            # Move the key to the end of the cache to indicate that it is recently used
            if self.max_elems is not None:
                self._dict.move_to_end(key, last=True)
            return obj
        else:
            # Key is truly missing, return None
            return None

    def set(self, key: Any, value: Any, funcBody: Any = None) -> None:
        """
        Set the JitCompiledFunction object for the given key. After calling this
        method, the key will be in the cache if maxsize is not 0.

        If the cache is disabled, the value will not be set.

        If the cache is full, the least recently used item will be evicted.

        The implementation will use the dictionary as a LRU cache. First we will
        remove any existing finalizer for the key to prevent the old finalizer
        from interacting with the cache. Then we will add the new value to the
        cache with a new finalizer. Finally, we will move the key to the end of
        the cache to indicate that it is recently used.

        :param key: The key to set the value for.
        :type key: Any
        :param value: The value to set for the given key.
        :type value: Any
        :param funcBody: The function body that is associated with the value.
        :type funcBody: Any
        """
        if self.max_elems == 0:
            # Cache disabled: ignore writes.
            return

        # Detach any existing finalizer for this key so that collection of the
        # old value cannot accidentally remove or interfere with the new entry.
        old = self._dict.get(key)
        if old is not None:
            _, old_finalize = old
            # Finalizer now will not be called anymore for this key
            if old_finalize is not None:
                old_finalize.detach()

        def _remove_entry(
            k: Any, self_ref: weakref.ref[JitCacheDict] = weakref.ref(self)
        ) -> None:
            # Called from GC/finalizer; be defensive and avoid raising.
            self_obj = self_ref()
            if self_obj is not None:
                # Provide None to avoid pop throwing a key error
                self_obj.delete(k)

        # Explicit check rather than assert: assert is stripped under `python -O`,
        # which would silently drop this circular-reference guard.
        if value is funcBody:
            raise ValueError(
                "value and funcBody cannot be the same object to avoid circular references"
            )
        self._dict[key] = (
            value,
            None
            if funcBody is None
            else weakref.finalize(funcBody, _remove_entry, key),
        )
        # Move the key to the end of the cache to indicate that it is recently used
        if self.max_elems is not None:
            self._dict.move_to_end(key, last=True)
            # If the cache is full, the least recently used item will be evicted
            while len(self._dict) > self.max_elems:
                # pop from the front
                evicted_key, evicted_value = self._dict.popitem(last=False)
                # Finalizer now will not be called anymore for this key
                _, finalize = evicted_value
                if finalize is not None:
                    finalize.detach()

    def __contains__(self, key: str) -> bool:
        """
        Check if the given key is in the cache.

        :param key: The key to check if it is in the cache.
        :type key: Any
        :return: True if the key is in the cache, False otherwise.
        :rtype: bool
        """
        return key in self._dict

    def __len__(self) -> int:
        """
        Get the number of items in the cache.

        :return: The number of items in the cache.
        :rtype: int
        """
        return len(self._dict)

    def delete(self, key: Any) -> None:
        """
        Try to delete the value for the given key.

        If the key is not in the cache, this will do nothing.

        This will detach the finalizer for the key to prevent it from
        being called anymore in the case that the value is garbage collected.

        :param key: The key to delete the value for.
        :type key: Any
        """
        try:
            _, finalize = self._dict.pop(key)
            if finalize is not None:
                finalize.detach()
        except KeyError:
            # Key is truly missing, do nothing
            pass

    def clear(self) -> None:
        """
        Clear the cache.
        """
        for key, value in self._dict.items():
            _, finalize = value
            if finalize is not None:
                finalize.detach()
        self._dict.clear()
