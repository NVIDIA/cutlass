.. _dsl_jit_compilation_options:
.. |DSL| replace:: CuTe DSL

.. _JIT_Compilation_Options:

JIT Compilation Options
=======================

JIT Compilation Options Overview
--------------------------------

When compiling a JIT function using |DSL|, you may want to control various aspects of the compilation process, such as optimization level, or debugging flags. |DSL| provides a flexible interface for specifying these compilation options when invoking ``cute.compile``.

Compilation options allow you to customize how your JIT-compiled functions are built and executed. This can be useful for:

* Enabling or disabling specific compiler optimizations
* Generating debug information for troubleshooting

These options can be passed as keyword arguments to ``cute.compile`` or set globally for all JIT compilations. The available options and their effects are described in the following sections, along with usage examples to help you get started.

The |DSL| provides multiple ways to specify compilation options - either by specifying additional arguments to ``cute.compile`` or by using a more Pythonic approach with separate Python types for ``cute.compile``.


``cute.compile`` Compilation Options as strings
-----------------------------------------------

You can provide additional compilation options as a string when calling ``cute.compile``. The |DSL| uses ``argparse`` to parse the documented driver options below and will raise an error if any invalid options are specified.

.. list-table::
   :header-rows: 1
   :widths: 20 20 15 25

   * - **Option**
     - **Description**
     - **Default**
     - **Type**
   * - ``opt-level``
     - Optimization level of compilation. The higher the level, the more optimizations are applied. The valid value range is [0, 3].
     - 3 (highest level of optimization)
     - int
   * - ``enable-assertions``
     - Enable host and device code assertions.
     - False
     - bool
   * - ``keep-cubin``
     - Keep the generated CUBIN file.
     - False
     - bool
   * - ``keep-ptx``
     - Keep the generated PTX file.
     - False
     - bool
   * - ``keep-sass``
     - Keep the generated SASS disassembly file.
     - False
     - bool
   * - ``nvdisasm-options``
     - Flags passed to ``nvdisasm`` when disassembling the CUBIN to SASS.
     - "-g -c"
     - str
   * - ``ptxas-options``
     - The options to pass to the PTX Compiler library.
     - ""
     - str
   * - ``generate-line-info``
     - Generate line information for debugging.
     - False
     - bool
   * - ``gpu-arch``
     - The GPU architecture to compile for.
     - ""
     - str
   * - ``host-target``
     - Target spec for AOT host cross-compilation. Empty targets the build host (native). A non-empty value cross-compiles the exported AOT host object for the requested target (AArch64 only). Accepts a preset tag (``linux-aarch64``) or the long form ``llvm -mtriple=<triple> [-mcpu=<cpu>] [-mattr=<features>]``. See :ref:`dsl_aot_host_cross_compilation`.
     - ""
     - str
   * - ``enable-tvm-ffi``
     - Enable Apache TVM FFI.
     - False
     - bool
   * - ``insert-random-delay{max-ns=<N>}``
     - Inject a random ``nanosleep`` before synchronization primitives to help surface concurrency bugs. The bare form enables unbounded jitter; the optional ``{max-ns=<N>}`` bounds each injected delay to ``N`` nanoseconds (``0`` or omitting it leaves the delay unbounded).
     - disabled
     - flag

You can use the following code to specify compilation options:

.. code-block:: python

   jit_executor_with_opt_level_2 = cute.compile(add, 1, 2, options="--opt-level 2")
   jit_executor_with_opt_level_1 = cute.compile(add, 1, 2, options="--opt-level 1")
   jit_executor_with_enable_assertions = cute.compile(add, 1, 2, options="--enable-assertions")
   jit_executor_with_keep_cubin = cute.compile(add, 1, 2, options="--keep-cubin")
   jit_executor_with_keep_ptx = cute.compile(add, 1, 2, options="--keep-ptx")
   jit_executor_with_keep_sass = cute.compile(add, 1, 2, options="--keep-sass")
   jit_executor_with_nvdisasm_options = cute.compile(add, 1, 2, options="--keep-sass --nvdisasm-options '-c'")
   jit_executor_with_ptxas_options = cute.compile(add, 1, 2, options="--ptxas-options '--opt-level=2'")
   jit_executor_with_random_delay = cute.compile(add, 1, 2, options="insert-random-delay{max-ns=500}")


Advanced compiler-stage forwarding
----------------------------------

The options string also accepts ``cute{...}`` and ``cute_ext{...}`` groups for
explicitly forwarding options to a logical compiler stage. ``cute{...}``
targets CuTe-to-NVVM lowering, while ``cute_ext{...}`` targets the
compiler-managed extension lowering stage.

Compiler pass options are not a stable public interface unless they are
separately documented and may change without notice. Prefer the documented
driver options above unless explicit stage routing is required.

For example, the documented ``opt-level`` option can be explicitly routed to
CuTe-to-NVVM lowering as follows:

.. code-block:: python

   jit_executor = cute.compile(add, 1, 2, options="cute{opt-level=2}")


``cute.compile`` Compilation Options as separate Python types
-------------------------------------------------------------

Alternatively, you can also use a more Pythonic way to specify compilation options with separate Python types.
Compilation options can be programmatically composed using tuple and passed to ``cute.compile`` separately.

.. code-block:: python

  from cutlass.cute import (
    OptLevel,
    EnableAssertions,
    GenerateLineInfo,
    KeepCUBIN,
    KeepPTX,
    KeepSASS,
    NvdisasmOptions,
    PtxasOptions,
  )

  my_debugging_options = (OptLevel(1), EnableAssertions, GenerateLineInfo, KeepCUBIN, KeepPTX)
  compiled_kernel_1 = cute.compile[my_debugging_options](my_kernel_1, ...)
  compiled_kernel_2 = cute.compile[my_debugging_options](my_kernel_2, ...)

This approach causes invalid options to raise errors immediately, making it much easier to detect typos when specifying multiple options.
Notebly, boolean options are automatically converted to True instances of the option type for convenience.

.. code-block:: python

   jit_executor_with_opt_level_2 = cute.compile[OptLevel(2)](add, 1, 2)
   jit_executor_with_opt_level_1 = cute.compile[OptLevel(1)](add, 1, 2)
   jit_executor_with_enable_assertions = cute.compile[EnableAssertions](add, 1, 2)
   jit_executor_with_keep_cubin = cute.compile[KeepCUBIN](add, 1, 2)
   jit_executor_with_keep_ptx = cute.compile[KeepPTX](add, 1, 2)
   jit_executor_with_keep_sass = cute.compile[KeepSASS](add, 1, 2)
   jit_executor_with_nvdisasm_options = cute.compile[KeepSASS, NvdisasmOptions("-c")](add, 1, 2)
   jit_executor_with_ptxas_options = cute.compile[PtxasOptions("--opt-level=2")](add, 1, 2)
