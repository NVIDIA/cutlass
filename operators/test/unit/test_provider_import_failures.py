# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: BSD-3-Clause

# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:

# 1. Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.

# 2. Redistributions in binary form must reproduce the above copyright notice,
# this list of conditions and the following disclaimer in the documentation
# and/or other materials provided with the distribution.

# 3. Neither the name of the copyright holder nor the names of its
# contributors may be used to endorse or promote products derived from
# this software without specific prior written permission.

# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

"""Provider import failures must not retain their importers via tracebacks."""

import gc
import importlib.util
import sys
import types
import weakref

import pytest

import cutlass.operators as ops

_PROVIDERS = [
    ("cutedsl", "CuTeDSLProvider"),
]


class _Payload:
    pass


@pytest.fixture
def stub_providers(monkeypatch):
    # Exercise internal imports even when the installed DSL is a public wheel.
    for suffix, name in _PROVIDERS:
        module_name = f"cutlass.operators.providers.{suffix}"
        provider = types.ModuleType(module_name)
        setattr(provider, name, type("FakeProvider", (), {}))
        monkeypatch.setitem(sys.modules, module_name, provider)


def _import_fresh_providers():
    """Load a fresh providers module while an importer-local object is alive."""
    payload = _Payload()
    spec = importlib.util.spec_from_file_location(
        "_fresh_operator_providers", ops.providers.__file__
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, weakref.ref(payload)


@pytest.mark.parametrize("suffix, name", _PROVIDERS)
@pytest.mark.parametrize("missing", [True, False], ids=["missing", "import-error"])
def test_failed_provider_import_does_not_retain_importer(
    monkeypatch, stub_providers, suffix, name, missing
):
    module_name = f"cutlass.operators.providers.{suffix}"
    patched_module = None if missing else types.ModuleType(module_name)
    monkeypatch.setitem(sys.modules, module_name, patched_module)
    module, payload_ref = _import_fresh_providers()
    gc.collect()
    assert payload_ref() is None
    with pytest.raises(ImportError, match="Original error:") as excinfo:
        getattr(module, name)
    expected_prefix = (
        f"{name} is unavailable: {module._PROVIDER_INSTALL_HINTS[name]}."
        if missing
        else f"{name} failed to import."
    )
    assert str(excinfo.value).startswith(expected_prefix)
    assert ("ModuleNotFoundError" if missing else "ImportError") in str(excinfo.value)
    assert module_name in str(excinfo.value)
    assert excinfo.value.__cause__ is None
    for _, other_name in _PROVIDERS:
        if other_name != name:
            assert getattr(module, other_name).__name__ == "FakeProvider"


@pytest.mark.parametrize("suffix, name", _PROVIDERS)
def test_missing_known_provider_and_unknown_attribute(stub_providers, suffix, name):
    module, _ = _import_fresh_providers()
    delattr(module, name)
    with pytest.raises(ImportError, match=f"{name} is unavailable"):
        getattr(module, name)
    with pytest.raises(AttributeError, match="unknown_provider"):
        _ = module.unknown_provider
