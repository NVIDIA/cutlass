.. _deprecation:

Deprecation Policy
==================

Purpose
-------

The goal of this policy is to evolve the DSL and its APIs while keeping user
programs stable. Features or APIs are deprecated only when they are redundant,
unsafe, or block better designs.

Deprecation Process
-------------------

The warning grows louder as removal approaches, so you get notice early without
noise in the meantime:

#. ``silent`` - annotated, but nothing is emitted at runtime.
#. ``warn once`` - one warning per process.
#. ``warn once per call site`` - one warning for each place your code uses it.
#. ``warn every call`` - a warning on every use, in the release before removal.
#. ``removed`` - the feature is gone.

**Step 1 - Soft Deprecation**

When a feature is considered for removal, it is first annotated with the
``@deprecated`` decorator or ``DeprecationWarning`` and documented with a
suggested alternative. At this stage, the feature continues to work normally.

Users are encouraged to provide feedback and describe their use cases.
If there is strong justification, we may keep or redesign the feature.

**Step 2 - Removal**

If no valid use cases remain, the deprecated feature is removed, no earlier than
**four minor releases** after the deprecation was introduced. See
`Removal Window`_ for the rule and its qualifications.

Removal Window
--------------

An API is removed no earlier than **four minor releases** after the release
that introduced its deprecation. A deprecation introduced in 4.6 is therefore
removable in 4.10.

.. note::

   The release version follows the format ``<major>.<minor>.<patch>``. Only
   minor releases are counted: patch releases never remove an API.

Four releases is chosen so that even conservative upgraders see the warning in
their own code before they meet a breaking change.

These rules follow from that promise:

* An entry still in the ``silent`` stage has not started its window, since no
  warning has reached you yet. Those are clocked from the release that arms
  their warning rather than the release that introduced them.

Seeing the Warnings
-------------------

Deprecations are reported as ``cutlass.DSLDeprecationWarning``, a subclass of
``DeprecationWarning``, and are shown by default. Python itself shows
``DeprecationWarning`` only when the call site is in ``__main__``; CuTe DSL
shows its own deprecations wherever your code uses them, including kernels that
live in a package. Each warning names the line in your code that uses the
deprecated API, for example::

    my_kernels/gemm.py:42: DSLDeprecationWarning: cute.arch.exp is deprecated, use cute.math.exp with `fastmath=True` instead

How often a warning repeats follows its stage in `Deprecation Process`_.

Silencing the Warnings
----------------------

To silence only CuTe DSL deprecations, filter on their category after
``import cutlass``::

    import warnings

    import cutlass

    warnings.filterwarnings("ignore", category=cutlass.DSLDeprecationWarning)

Deprecations from other libraries are still shown. To fail at the first CuTe DSL
deprecation instead, use ``"error"`` in place of ``"ignore"``; the traceback
goes through the line that uses the deprecated API.

To turn off every warning CuTe DSL emits, deprecations included, set
``CUTE_DSL_WARNINGS_IGNORE``::

    CUTE_DSL_WARNINGS_IGNORE=1 python your_kernel.py

Warnings from other libraries are still shown. Every CuTe DSL warning derives
from ``cutlass.DSLWarning``, so the setting has the same effect as
``warnings.filterwarnings("ignore", category=cutlass.DSLWarning)``, except that
it takes effect during ``import cutlass`` and so also covers warnings the import
itself emits. Filters you install after the import take precedence over it.

To silence every deprecation, including those from other libraries, set
``PYTHONWARNINGS=ignore::DeprecationWarning`` or run
``python -W ignore::DeprecationWarning``. A ``DeprecationWarning`` filter
installed in code before ``import cutlass`` is overridden for CuTe DSL
deprecations, so install it after the import.

If you pass any ``-W`` option or set ``PYTHONWARNINGS``, CuTe DSL no longer
turns its deprecations on for you, and Python's default applies to whatever your
options do not cover, so deprecations used from a package are hidden again. Add
``-W default::DeprecationWarning`` to keep seeing them.

Communication
-------------

All deprecations are announced through this page and through the in-code
warning message.


Scheduled Removals
------------------

The current inventory uses the 4.9 announcement baseline and is eligible for
removal no earlier than 4.14. The ``Deprecation introduced`` column records the
release introducing the deprecation, not the release that originally added
the API. This column does not change the common announcement baseline. The
``Current state`` column describes the current source tree using the stages
from `Deprecation Process`_.

Removal No Earlier Than 4.14
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :class: table-compact table-expandable
   :name: table-removed-in-4-14
   :widths: 22 6 6 18 9 22 17

   * - API changing
     - Deprecation introduced
     - Earliest removal
     - Reason for removal
     - Current state
     - Before and after
     - Deprecation message
   * - ``cutlass.dynamic_expr``
     - 4.1.0
     - 4.14
     - Redundant: plain Python range and expressions now generate the same runtime code
     - warn once per call site
     - ::

           Before: if cutlass.dynamic_expr(a > b):

           After:  if a > b:
     - dynamic_expr is deprecated and will be removed in the future, please remove it.
   * - ``cutlass.range_dynamic``
     - 4.1.0
     - 4.14
     - Redundant: plain Python range and expressions now generate the same runtime code
     - warn once per call site
     - ::

           Before: for i in cutlass.range_dynamic(n):

           After:  for i in range(n):
     - range_dynamic is deprecated and will be removed in the future, please remove it.
   * - ``cutlass.cute.arch.exp``
     - 4.2.0
     - 4.14
     - Superseded by cutlass.cute.math, which exposes the same fast path through an explicit fastmath flag
     - warn once per call site
     - ::

           Before: cutlass.cute.arch.exp(x)

           After:  cutlass.cute.math.exp(x, fastmath=True)
     - cute.arch.exp is deprecated, use cute.math.exp with \`fastmath=True\` instead
   * - ``cutlass.cute.arch.exp2``
     - 4.2.0
     - 4.14
     - Superseded by cutlass.cute.math, which exposes the same fast path through an explicit fastmath flag
     - warn once per call site
     - ::

           Before: cutlass.cute.arch.exp2(x)

           After:  cutlass.cute.math.exp2(x, fastmath=True)
     - cute.arch.exp2 is deprecated, use cute.math.exp2 with \`fastmath=True\` instead
   * - ``cutlass.cute.arch.exp_packed_f32x2``
     - 4.2.0
     - 4.14
     - Superseded by cutlass.cute.math, which exposes the same fast path through an explicit fastmath flag
     - warn once per call site
     - ::

           Before: cutlass.cute.arch.exp_packed_f32x2(x)

           After:  cutlass.cute.math.exp2(
                       cutlass.cute.arch.mul_packed_f32x2(x, log2e),
                       fastmath=True)
     - cute.arch.exp_packed_f32x2 is deprecated, use cute.arch.mul_packed_f32x2 and cute.math.exp2 with \`fastmath=True\` instead
   * - ``cutlass.range(pipelining=)``
     - 4.2.0
     - 4.14
     - Renamed for clarity: the argument controls prefetch depth, not pipelining
     - warn once per call site
     - ::

           Before: cutlass.range(n, pipelining=2)

           After:  cutlass.range(n, prefetch_stages=2)
     - pipelining is deprecated, use prefetch_stages instead
   * - ``cutlass.pipeline.CooperativeGroup(alignment=)``
     - 4.3.0
     - 4.14
     - Argument was never used and had no effect
     - warn once per call site
     - ::

           Before: cutlass.pipeline.CooperativeGroup(
                       Agent.Thread, 128, alignment=16)

           After:  cutlass.pipeline.CooperativeGroup(Agent.Thread, 128)
     - The 'alignment' parameter of CooperativeGroup's constructor is deprecated and will be removed in a subsequent release, please remove it from your code.
   * - ``cutlass.pipeline.helpers._sync``
     - 4.3.0
     - 4.14
     - Private implementation detail that leaked into user code; replaced by a supported public API
     - warn once per call site
     - ::

           Before: cutlass.pipeline.helpers._sync(Agent.ThreadBlock)

           After:  cutlass.pipeline.agent_sync(Agent.ThreadBlock)
     - _sync is deprecated. Please use agent_sync instead.
   * - ``cutlass.cute.arch.warpgroup_reg_alloc``
     - 4.4.0
     - 4.14
     - Renamed to match the underlying PTX instruction (setmaxnreg)
     - warn once per call site
     - ::

           Before: cutlass.cute.arch.warpgroup_reg_alloc(...)

           After:  cutlass.cute.arch.setmaxregister_increase(...)
     - API is deprecated, use setmaxregister_increase instead
   * - ``cutlass.cute.arch.warpgroup_reg_dealloc``
     - 4.4.0
     - 4.14
     - Renamed to match the underlying PTX instruction (setmaxnreg)
     - warn once per call site
     - ::

           Before: cutlass.cute.arch.warpgroup_reg_dealloc(...)

           After:  cutlass.cute.arch.setmaxregister_decrease(...)
     - API is deprecated, use setmaxregister_decrease instead
   * - ``CUTE_DSL_KEEP_CUBIN (env var)``
     - 4.5.0
     - 4.14
     - Consolidated the per-artifact keep switches into a single CUTE_DSL_KEEP variable
     - warn once per call site
     - ::

           Before: CUTE_DSL_KEEP_CUBIN=1

           After:  CUTE_DSL_KEEP=cubin
     - CUTE_DSL_KEEP_CUBIN is deprecated; use CUTE_DSL_KEEP=cubin instead.
   * - ``CUTE_DSL_KEEP_IR (env var)``
     - 4.5.0
     - 4.14
     - Consolidated the per-artifact keep switches into a single CUTE_DSL_KEEP variable
     - warn once per call site
     - ::

           Before: CUTE_DSL_KEEP_IR=1

           After:  CUTE_DSL_KEEP=ir-debug
     - CUTE_DSL_KEEP_IR is deprecated; use CUTE_DSL_KEEP=ir-debug instead.
   * - ``CUTE_DSL_KEEP_PTX (env var)``
     - 4.5.0
     - 4.14
     - Consolidated the per-artifact keep switches into a single CUTE_DSL_KEEP variable
     - warn once per call site
     - ::

           Before: CUTE_DSL_KEEP_PTX=1

           After:  CUTE_DSL_KEEP=ptx
     - CUTE_DSL_KEEP_PTX is deprecated; use CUTE_DSL_KEEP=ptx instead.
   * - ``cutlass.cute.arch.atomic_max_float32``
     - 4.5.0
     - 4.14
     - Renamed or folded into a more general API with the same behaviour
     - warn once per call site
     - ::

           Before: cutlass.cute.arch.atomic_max_float32(...)

           After:  cutlass.cute.arch.atomic_fmax(...)
     - atomic_max_float32 is deprecated, use atomic_fmax instead
   * - ``cutlass.cute.nvgpu.cpasync.group_bulk_copy_modes``
     - 4.5.0
     - 4.14
     - Renamed or folded into a more general API with the same behaviour
     - warn once per call site
     - ::

           Before: src, dst = cutlass.cute.nvgpu.cpasync.group_bulk_copy_modes(src, dst)

           After:  src = cutlass.cute.group_modes(src, 0, cutlass.cute.rank(src))
                   dst = cutlass.cute.group_modes(dst, 0, cutlass.cute.rank(dst))
     - \`group_bulk_copy_modes\` is deprecated, use \`group_modes\` instead
   * - ``cutlass.cute.nvgpu.cpasync.LoadCacheMode``
     - 4.5.0
     - 4.14
     - Moved CUTLASS Python constants out of a CuTe DSL-specific namespace
     - warn once per call site
     - ::

           Before: cutlass.cute.nvgpu.cpasync.LoadCacheMode.ALWAYS

           After:  cutlass.cute.nvgpu.LoadCacheMode.ALWAYS
     - cute.nvgpu.cpasync.LoadCacheMode is deprecated, use cute.nvgpu.LoadCacheMode instead
   * - ``cutlass.cute.nvgpu.tcgen05 MMA ops (a_major_mode=/b_major_mode= as tcgen05.OperandMajorMode)``
     - 4.5.0
     - 4.14
     - Moved CUTLASS Python constants out of a CuTe DSL-specific namespace
     - warn once per call site
     - ::

           Before: cutlass.cute.nvgpu.tcgen05.MmaOp(
                       ..., a_major_mode=tcgen05.OperandMajorMode.K)

           After:  cutlass.cute.nvgpu.tcgen05.MmaOp(
                       ..., a_major_mode=cutlass.cute.nvgpu.OperandMajorMode.K)
     - tcgen05.OperandMajorMode is deprecated, use cute.nvgpu.OperandMajorMode instead
   * - ``cutlass.cute.nvgpu.tcgen05.MmaFP8Op``
     - 4.5.0
     - 4.14
     - Renamed to reflect the full set of element types the instruction supports
     - warn once per call site
     - ::

           Before: cutlass.cute.nvgpu.tcgen05.MmaFP8Op(...)

           After:  cutlass.cute.nvgpu.tcgen05.MmaF8F6F4Op(...)
     - MmaFP8Op is deprecated, use MmaF8F6F4Op instead
   * - ``cutlass.cute.nvgpu.tcgen05.MmaMXF8Op``
     - 4.5.0
     - 4.14
     - Renamed to reflect the full set of element types the instruction supports
     - warn once per call site
     - ::

           Before: cutlass.cute.nvgpu.tcgen05.MmaMXF8Op(...)

           After:  cutlass.cute.nvgpu.tcgen05.MmaMXF8F6F4Op(...)
     - MmaMXF8Op is deprecated, use MmaMXF8F6F4Op instead
   * - ``cutlass.cute.nvgpu.tcgen05.OperandMajorMode``
     - 4.5.0
     - 4.14
     - Moved CUTLASS Python constants out of a CuTe DSL-specific namespace
     - warn once per call site
     - ::

           Before: cutlass.cute.nvgpu.tcgen05.OperandMajorMode.MN

           After:  cutlass.cute.nvgpu.OperandMajorMode.MN
     - tcgen05.OperandMajorMode is deprecated, use cute.nvgpu.OperandMajorMode instead
   * - ``cutlass.cute.nvgpu.warpgroup MMA ops (a_major_mode=/b_major_mode= as warpgroup.OperandMajorMode)``
     - 4.5.0
     - 4.14
     - Moved CUTLASS Python constants out of a CuTe DSL-specific namespace
     - warn once per call site
     - ::

           Before: cutlass.cute.nvgpu.warpgroup.MmaOp(
                       ..., a_major_mode=warpgroup.OperandMajorMode.K)

           After:  cutlass.cute.nvgpu.warpgroup.MmaOp(
                       ..., a_major_mode=cutlass.cute.nvgpu.OperandMajorMode.K)
     - warpgroup.OperandMajorMode is deprecated, use cute.nvgpu.OperandMajorMode instead
   * - ``cutlass.cute.nvgpu.warpgroup.OperandMajorMode``
     - 4.5.0
     - 4.14
     - Moved CUTLASS Python constants out of a CuTe DSL-specific namespace
     - warn once per call site
     - ::

           Before: cutlass.cute.nvgpu.warpgroup.OperandMajorMode.MN

           After:  cutlass.cute.nvgpu.OperandMajorMode.MN
     - warpgroup.OperandMajorMode is deprecated, use cute.nvgpu.OperandMajorMode instead
   * - ``cutlass.cute.struct.<scalar_field>.value``
     - 4.5.0
     - 4.14
     - Private implementation detail that leaked into user code; replaced by a supported public API
     - warn once per call site
     - ::

           Before: my_struct.my_scalar.value

           After:  my_struct.my_scalar.ptr
     - Using \`struct.scalar\` as pointer is deprecated.
   * - ``cutlass.cutlass_dsl.KernelLauncher.smem_usage``
     - 4.5.0
     - 4.14
     - Private implementation detail that leaked into user code; replaced by a supported public API
     - warn once per call site
     - ::

           Before: my_kernel(...).smem_usage()

           After:  cutlass.cute.arch.dynamic_smem_size()
     - \`smem_usage()\` is deprecated, use public API \`arch.dynamic_smem_size()\` instead.
   * - ``cutlass.utils.distributed.atomicAdd``
     - 4.5.0
     - 4.14
     - Renamed or folded into a more general API with the same behaviour
     - warn once per call site
     - ::

           Before: cutlass.utils.distributed.atomicAdd(ptr, v)

           After:  cutlass.cute.arch.atomic_add(ptr, v)
     - atomicAdd is deprecated, use cute.arch.atomic_add instead
   * - ``cutlass.utils.distributed.ld_bypass``
     - 4.5.0
     - 4.14
     - Renamed or folded into a more general API with the same behaviour
     - warn once per call site
     - ::

           Before: cutlass.utils.distributed.ld_bypass(ptr)

           After:  cutlass.cute.arch.load(ptr, cop='cv')
     - ld_bypass is deprecated, use cute.arch.load with cop='cv' directly instead
   * - ``cutlass.utils.make_blockscaled_trivial_tiled_mma(ab_dtype=)``
     - 4.5.0
     - 4.14
     - Single ab_dtype cannot express mixed-input GEMM; replaced by separate a_dtype and b_dtype
     - warn once per call site
     - ::

           Before: cutlass.utils.make_blockscaled_trivial_tiled_mma(
                       ab_dtype=Float8E4M3, ...)

           After:  cutlass.utils.make_blockscaled_trivial_tiled_mma(
                       a_dtype=Float8E4M3, b_dtype=Float8E4M3, ...)
     - make_blockscaled_trivial_tiled_mma with ab_dtype is deprecated, use the overload with separate a_dtype and b_dtype instead
   * - ``cutlass.utils.make_trivial_tiled_mma(ab_dtype=)``
     - 4.5.0
     - 4.14
     - Single ab_dtype cannot express mixed-input GEMM; replaced by separate a_dtype and b_dtype
     - warn once per call site
     - ::

           Before: cutlass.utils.make_trivial_tiled_mma(ab_dtype=Float16, ...)

           After:  cutlass.utils.make_trivial_tiled_mma(
                       a_dtype=Float16, b_dtype=Float16, ...)
     - make_trivial_tiled_mma with ab_dtype is deprecated, use the overload with separate a_dtype and b_dtype instead
   * - ``cutlass.cute.nvgpu.cpasync.CopyReduceBulkTensorTileS2GOp(reduction_kind=cute.ReductionOp)``
     - 4.5.2
     - 4.14
     - Compute reductions and TMA hardware reductions need distinct enums
     - warn once per call site
     - ::

           Before: cutlass.cute.nvgpu.cpasync.CopyReduceBulkTensorTileS2GOp(
                       reduction_kind=cutlass.cute.ReductionOp.ADD)

           After:  cutlass.cute.nvgpu.cpasync.CopyReduceBulkTensorTileS2GOp(
                       reduction_kind=cutlass.cute.ReductionKind.ADD)
     - Passing cute.ReductionOp to CopyReduceBulkTensorTileS2GOp is deprecated: cute.ReductionOp models compute reductions (for cute.reduce). TMA hardware reduction uses a separate enum -- use cute.ReductionKind instead.
   * - ``CUTE_DSL_KEEP_SASS (env var)``
     - 4.6.0
     - 4.14
     - Consolidated the per-artifact keep switches into a single CUTE_DSL_KEEP variable
     - warn once per call site
     - ::

           Before: CUTE_DSL_KEEP_SASS=1

           After:  CUTE_DSL_KEEP=sass
     - CUTE_DSL_KEEP_SASS is deprecated; use CUTE_DSL_KEEP=sass instead.
   * - ``cutlass.cute.testing.add_tensor_init_args``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.add_tensor_init_args(...)

           After:  cutlass.testing.add_tensor_init_args(...)
     - cute.testing.add_tensor_init_args is deprecated, use cutlass.testing.add_tensor_init_args instead
   * - ``cutlass.cute.testing.benchmark``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.benchmark(...)

           After:  cutlass.testing.benchmark(...)
     - cute.testing.benchmark is deprecated, use cutlass.testing.benchmark instead
   * - ``cutlass.cute.testing.CantImplementError``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.CantImplementError(...)

           After:  cutlass.testing.CantImplementError(...)
     - cute.testing.CantImplementError is deprecated, use cutlass.testing.CantImplementError instead
   * - ``cutlass.cute.testing.CuptiProfiler``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.CuptiProfiler(...)

           After:  cutlass.testing.CuptiProfiler(...)
     - cute.testing.CuptiProfiler is deprecated, use cutlass.testing.CuptiProfiler instead
   * - ``cutlass.cute.testing.get_workspace_count``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.get_workspace_count(...)

           After:  cutlass.testing.get_workspace_count(...)
     - cute.testing.get_workspace_count is deprecated, use cutlass.testing.get_workspace_count instead
   * - ``cutlass.cute.testing.JitArguments``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.JitArguments(...)

           After:  cutlass.testing.JitArguments(...)
     - cute.testing.JitArguments is deprecated, use cutlass.testing.JitArguments instead
   * - ``cutlass.cute.testing.sample_pytest``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.sample_pytest(...)

           After:  cutlass.testing.sample_pytest(...)
     - cute.testing.sample_pytest is deprecated, use cutlass.testing.sample_pytest instead
   * - ``cutlass.cute.testing.should_use_normal_init``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.should_use_normal_init(...)

           After:  cutlass.testing.should_use_normal_init(...)
     - cute.testing.should_use_normal_init is deprecated, use cutlass.testing.should_use_normal_init instead
   * - ``cutlass.cute.testing.tensor_init_config_from_args``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.tensor_init_config_from_args(...)

           After:  cutlass.testing.tensor_init_config_from_args(...)
     - cute.testing.tensor_init_config_from_args is deprecated, use cutlass.testing.tensor_init_config_from_args instead
   * - ``cutlass.cute.testing.TensorInitConfig``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.TensorInitConfig(...)

           After:  cutlass.testing.TensorInitConfig(...)
     - cute.testing.TensorInitConfig is deprecated, use cutlass.testing.TensorInitConfig instead
   * - ``cutlass.cute.testing.tune``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.tune(...)

           After:  cutlass.testing.tune(...)
     - cute.testing.tune is deprecated, use cutlass.testing.tune instead
   * - ``cutlass.cute.testing.validate_tensor_init_args``
     - 4.6.0
     - 4.14
     - Moved framework-agnostic test helpers out of the CuTe namespace into cutlass.testing
     - warn once per call site
     - ::

           Before: cutlass.cute.testing.validate_tensor_init_args(...)

           After:  cutlass.testing.validate_tensor_init_args(...)
     - cute.testing.validate_tensor_init_args is deprecated, use cutlass.testing.validate_tensor_init_args instead
   * - ``cutlass.memory.SmemAllocator._allocated_bytes``
     - 4.6.0
     - 4.14
     - Private implementation detail that leaked into user code; replaced by a supported public API
     - warn once per call site
     - ::

           Before: allocator._allocated_bytes

           After:  cutlass.cute.arch.dynamic_smem_size()
     - Private attribute \`_allocated_bytes\` is deprecated, use public API \`arch.dynamic_smem_size()\` instead.
   * - ``cutlass.pipeline.PipelineTmaMultiConsumersAsync.create(force_deprecated_per_lane_signaling=)``
     - 4.6.0
     - 4.14
     - Legacy per-lane arrival path replaced by one arrival per warp
     - warn once per call site
     - ::

           Before: cutlass.pipeline.PipelineTmaMultiConsumersAsync.create(
                       ..., consumer_group_async=CooperativeGroup(Agent.Thread, 4 * 32))

           After:  cutlass.pipeline.PipelineTmaMultiConsumersAsync.create(
                       ..., consumer_group_async=CooperativeGroup(Agent.Thread, 4))
     - Automatic legacy fallback:

       PipelineTmaMultiConsumersAsync now expects only one lane per warp to arrive on the empty barrier, but consumer_group arrive count is a multiple of WARP_SIZE - this suggests you are expecting the legacy behavior where every lane arrives. Falling back to the legacy path. Divide the arrive count by WARP_SIZE to migrate, or pass force_deprecated_per_lane_signaling=False to opt out of this auto-detection.

       Explicit legacy selection:

       force_deprecated_per_lane_signaling=True is deprecated.
   * - ``cutlass.utils.ClcDynamicPersistentTileScheduler``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: from cutlass.utils import ClcDynamicPersistentTileScheduler

           After:  from helpers.dynamic_persistent_tile_scheduler import (
                       ClcDynamicPersistentTileScheduler,
                   )  # copy from examples/CuTeDSL/helpers/
     - Migrated to examples/CuTeDSL/helpers/dynamic_persistent_tile_scheduler.py (BSD-3). The wheel copy will be removed in a future release.
   * - ``cutlass.utils.ClcDynamicPersistentTileSchedulerParams``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: from cutlass.utils import (
                       ClcDynamicPersistentTileSchedulerParams,
                   )

           After:  from helpers.dynamic_persistent_tile_scheduler import (
                       ClcDynamicPersistentTileSchedulerParams,
                   )  # copy from examples/CuTeDSL/helpers/
     - Migrated to examples/CuTeDSL/helpers/dynamic_persistent_tile_scheduler.py (BSD-3). The wheel copy will be removed in a future release.
   * - ``cutlass.utils.create_initial_search_state``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: from cutlass.utils import create_initial_search_state

           After:  from helpers.grouped_gemm_persistent_tile_scheduler import (
                       create_initial_search_state,
                   )  # copy from examples/CuTeDSL/helpers/
     - Migrated to examples/CuTeDSL/helpers/grouped_gemm_persistent_tile_scheduler.py (BSD-3). The wheel copy will be removed in a future release.
   * - ``cutlass.utils.GroupedGemmGroupSearchState``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: from cutlass.utils import GroupedGemmGroupSearchState

           After:  from helpers.grouped_gemm_persistent_tile_scheduler import (
                       GroupedGemmGroupSearchState,
                   )  # copy from examples/CuTeDSL/helpers/
     - Migrated to examples/CuTeDSL/helpers/grouped_gemm_persistent_tile_scheduler.py (BSD-3). The wheel copy will be removed in a future release.
   * - ``cutlass.utils.GroupedGemmTileSchedulerHelper``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: cutlass.utils.GroupedGemmTileSchedulerHelper(...)

           After:  from helpers.grouped_gemm_persistent_tile_scheduler import (
                       StaticPersistentGroupTileScheduler,
                   )  # copy from examples/CuTeDSL/helpers/
                   StaticPersistentGroupTileScheduler(...)
     - GroupedGemmTileSchedulerHelper is deprecated, use StaticPersistentGroupTileScheduler from examples/CuTeDSL/helpers/grouped_gemm_persistent_tile_scheduler.py (BSD-3) instead. The wheel copy will be removed in a future release.
   * - ``cutlass.utils.GroupedWorkTileInfo``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: from cutlass.utils import GroupedWorkTileInfo

           After:  from helpers.grouped_gemm_persistent_tile_scheduler import (
                       GroupedWorkTileInfo,
                   )  # copy from examples/CuTeDSL/helpers/
     - Migrated to examples/CuTeDSL/helpers/grouped_gemm_persistent_tile_scheduler.py (BSD-3). The wheel copy will be removed in a future release.
   * - ``cutlass.utils.GroupSearchResult``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: from cutlass.utils import GroupSearchResult

           After:  from helpers.grouped_gemm_persistent_tile_scheduler import (
                       GroupSearchResult,
                   )  # copy from examples/CuTeDSL/helpers/
     - Migrated to examples/CuTeDSL/helpers/grouped_gemm_persistent_tile_scheduler.py (BSD-3). The wheel copy will be removed in a future release.
   * - ``cutlass.utils.PersistentTileSchedulerParams``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: from cutlass.utils import PersistentTileSchedulerParams

           After:  from helpers.static_persistent_tile_scheduler import (
                       PersistentTileSchedulerParams,
                   )  # copy from examples/CuTeDSL/helpers/
     - Migrated to examples/CuTeDSL/helpers/static_persistent_tile_scheduler.py (BSD-3). The wheel copy will be removed in a future release.
   * - ``cutlass.utils.StaticPersistentGroupTileScheduler``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: from cutlass.utils import StaticPersistentGroupTileScheduler

           After:  from helpers.grouped_gemm_persistent_tile_scheduler import (
                       StaticPersistentGroupTileScheduler,
                   )  # copy from examples/CuTeDSL/helpers/
     - Migrated to examples/CuTeDSL/helpers/grouped_gemm_persistent_tile_scheduler.py (BSD-3). The wheel copy will be removed in a future release.
   * - ``cutlass.utils.StaticPersistentRuntimeTileScheduler``
     - 4.6.0
     - 4.14
     - Tile schedulers moved to BSD-3 licensed example helpers so users can fork and modify them
     - warn once per call site
     - ::

           Before: from cutlass.utils import StaticPersistentRuntimeTileScheduler

           After:  from helpers.static_persistent_tile_scheduler import (
                       StaticPersistentRuntimeTileScheduler,
                   )  # copy from examples/CuTeDSL/helpers/
     - Migrated to examples/CuTeDSL/helpers/static_persistent_tile_scheduler.py (BSD-3). The wheel copy will be removed in a future release.
   * - ``cutlass.base_dsl.arch.Arch``
     - 4.7.0
     - 4.14
     - Moved CUTLASS Python constants out of a CuTe DSL-specific namespace
     - warn once per call site
     - ::

           Before: from cutlass.base_dsl.arch import Arch

           After:  from cutlass import Arch
     - Arch from arch.py is deprecated. Use Arch from enums.py instead.
   * - ``cutlass.utils.Band``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.Band

           After:  cutlass.cute.viz.Band
     - cutlass.utils.Band is deprecated; use cutlass.cute.viz.Band instead. It will be removed in a future release.
   * - ``cutlass.utils.block.block_copy``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; block copy now lives in cutlass.block
     - warn once per call site
     - ::

           Before: cutlass.utils.block.block_copy(...)

           After:  cutlass.block.block_copy(...)
     - cutlass.utils.block.block_copy is deprecated; use cutlass.block.block_copy instead. It will be removed in a future release.
   * - ``cutlass.utils.layout.LayoutEnum``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; tensor metadata now lives in cutlass.tensor_utils
     - warn once per call site
     - ::

           Before: cutlass.utils.layout.LayoutEnum.ROW_MAJOR

           After:  cutlass.tensor_utils.LayoutEnum.ROW_MAJOR
     - cutlass.utils.layout.LayoutEnum is deprecated; use cutlass.tensor_utils.LayoutEnum instead. It will be removed in a future release.
   * - ``cutlass.utils.LayoutEnum``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; tensor metadata now lives in cutlass.tensor_utils
     - warn once per call site
     - ::

           Before: cutlass.utils.LayoutEnum.ROW_MAJOR

           After:  cutlass.tensor_utils.LayoutEnum.ROW_MAJOR
     - cutlass.utils.LayoutEnum is deprecated; use cutlass.tensor_utils.LayoutEnum instead. It will be removed in a future release.
   * - ``cutlass.utils.PALETTES``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.PALETTES

           After:  cutlass.cute.viz.PALETTES
     - cutlass.utils.PALETTES is deprecated; use cutlass.cute.viz.PALETTES instead. It will be removed in a future release.
   * - ``cutlass.utils.print_latex.Band``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.print_latex.Band

           After:  cutlass.cute.viz.Band
     - cutlass.utils.print_latex.Band is deprecated; use cutlass.cute.viz.Band instead. It will be removed in a future release.
   * - ``cutlass.utils.print_latex.PALETTES``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.print_latex.PALETTES

           After:  cutlass.cute.viz.PALETTES
     - cutlass.utils.print_latex.PALETTES is deprecated; use cutlass.cute.viz.PALETTES instead. It will be removed in a future release.
   * - ``cutlass.utils.print_latex.print_latex``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.print_latex.print_latex(...)

           After:  cutlass.cute.viz.print_latex(...)
     - cutlass.utils.print_latex.print_latex is deprecated; use cutlass.cute.viz.print_latex instead. It will be removed in a future release.
   * - ``cutlass.utils.print_latex.print_latex_tv``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.print_latex.print_latex_tv(...)

           After:  cutlass.cute.viz.print_latex_tv(...)
     - cutlass.utils.print_latex.print_latex_tv is deprecated; use cutlass.cute.viz.print_latex_tv instead. It will be removed in a future release.
   * - ``cutlass.utils.print_latex.tikz_color_bwx8``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.print_latex.tikz_color_bwx8(...)

           After:  cutlass.cute.viz.tikz_color_bwx8(...)
     - cutlass.utils.print_latex.tikz_color_bwx8 is deprecated; use cutlass.cute.viz.tikz_color_bwx8 instead. It will be removed in a future release.
   * - ``cutlass.utils.print_latex.tikz_color_rainbow``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.print_latex.tikz_color_rainbow(...)

           After:  cutlass.cute.viz.tikz_color_rainbow(...)
     - cutlass.utils.print_latex.tikz_color_rainbow is deprecated; use cutlass.cute.viz.tikz_color_rainbow instead. It will be removed in a future release.
   * - ``cutlass.utils.print_latex.tikz_color_tv``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.print_latex.tikz_color_tv(...)

           After:  cutlass.cute.viz.tikz_color_tv(...)
     - cutlass.utils.print_latex.tikz_color_tv is deprecated; use cutlass.cute.viz.tikz_color_tv instead. It will be removed in a future release.
   * - ``cutlass.utils.print_latex.tikz_color_white``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.print_latex.tikz_color_white(...)

           After:  cutlass.cute.viz.tikz_color_white(...)
     - cutlass.utils.print_latex.tikz_color_white is deprecated; use cutlass.cute.viz.tikz_color_white instead. It will be removed in a future release.
   * - ``cutlass.utils.print_latex.tikz_escape``
     - 4.8.0
     - 4.14
     - Moved layout visualisation helpers into the cutlass.cute.viz namespace
     - warn once per call site
     - ::

           Before: cutlass.utils.print_latex.tikz_escape(...)

           After:  cutlass.cute.viz.tikz_escape(...)
     - cutlass.utils.print_latex.tikz_escape is deprecated; use cutlass.cute.viz.tikz_escape instead. It will be removed in a future release.
   * - ``cutlass.utils.smem_allocator.get_kernel_smem_size``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.smem_allocator.get_kernel_smem_size(...)

           After:  cutlass.memory.get_kernel_smem_size(...)
     - cutlass.utils.smem_allocator.get_kernel_smem_size is deprecated; use cutlass.memory.get_kernel_smem_size instead. It will be removed in a future release.
   * - ``cutlass.utils.smem_allocator.get_smem_capacity_in_bytes``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.smem_allocator.get_smem_capacity_in_bytes(...)

           After:  cutlass.memory.get_smem_capacity_in_bytes(...)
     - cutlass.utils.smem_allocator.get_smem_capacity_in_bytes is deprecated; use cutlass.memory.get_smem_capacity_in_bytes instead. It will be removed in a future release.
   * - ``cutlass.utils.smem_allocator.SMEM_CAPACITY_MAP``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.smem_allocator.SMEM_CAPACITY_MAP["sm_100"]

           After:  cutlass.memory.get_smem_capacity_in_bytes("sm_100")
     - cutlass.utils.smem_allocator.SMEM_CAPACITY_MAP is deprecated; use cutlass.memory.get_smem_capacity_in_bytes instead. It will be removed in a future release.
   * - ``cutlass.utils.smem_allocator.SmemAllocator``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.smem_allocator.SmemAllocator(...)

           After:  cutlass.memory.SmemAllocator(...)
     - cutlass.utils.smem_allocator.SmemAllocator is deprecated; use cutlass.memory.SmemAllocator instead. It will be removed in a future release.
   * - ``cutlass.utils.smem_allocator.SmemAllocator.capacity_in_bytes``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.smem_allocator.SmemAllocator.capacity_in_bytes(
                       ...)

           After:  cutlass.memory.SmemAllocator.capacity_in_bytes(...)
     - cutlass.utils.smem_allocator.SmemAllocator.capacity_in_bytes is deprecated; use cutlass.memory.SmemAllocator.capacity_in_bytes instead. It will be removed in a future release.
   * - ``cutlass.utils.smem_allocator.SmemPartition``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.smem_allocator.SmemPartition.USER

           After:  cutlass.memory.SmemPartition.USER
     - cutlass.utils.smem_allocator.SmemPartition is deprecated; use cutlass.memory.SmemPartition instead. It will be removed in a future release.
   * - ``cutlass.utils.SmemPartition``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.SmemPartition.USER

           After:  cutlass.memory.SmemPartition.USER
     - cutlass.utils.SmemPartition is deprecated; use cutlass.memory.SmemPartition instead. It will be removed in a future release.
   * - ``cutlass.utils.tensormap_manager.TensorMapManager``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; tensor metadata now lives in cutlass.tensor_utils
     - warn once per call site
     - ::

           Before: cutlass.utils.tensormap_manager.TensorMapManager(...)

           After:  cutlass.tensor_utils.TensorMapManager(...)
     - cutlass.utils.tensormap_manager.TensorMapManager is deprecated; use cutlass.tensor_utils.TensorMapManager instead. It will be removed in a future release.
   * - ``cutlass.utils.tensormap_manager.TensorMapUpdateMode``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; tensor metadata now lives in cutlass.tensor_utils
     - warn once per call site
     - ::

           Before: cutlass.utils.tensormap_manager.TensorMapUpdateMode.GMEM

           After:  cutlass.tensor_utils.TensorMapUpdateMode.GMEM
     - cutlass.utils.tensormap_manager.TensorMapUpdateMode is deprecated; use cutlass.tensor_utils.TensorMapUpdateMode instead. It will be removed in a future release.
   * - ``cutlass.utils.TensorMapUpdateMode``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; tensor metadata now lives in cutlass.tensor_utils
     - warn once per call site
     - ::

           Before: cutlass.utils.TensorMapUpdateMode.GMEM

           After:  cutlass.tensor_utils.TensorMapUpdateMode.GMEM
     - cutlass.utils.TensorMapUpdateMode is deprecated; use cutlass.tensor_utils.TensorMapUpdateMode instead. It will be removed in a future release.
   * - ``cutlass.utils.tmem_allocator.compute_tmem_cols_from_layout``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.tmem_allocator.compute_tmem_cols_from_layout(...)

           After:  cutlass.memory.compute_tmem_cols_from_layout(...)
     - cutlass.utils.tmem_allocator.compute_tmem_cols_from_layout is deprecated; use cutlass.memory.compute_tmem_cols_from_layout instead. It will be removed in a future release.
   * - ``cutlass.utils.tmem_allocator.get_num_tmem_alloc_cols``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.tmem_allocator.get_num_tmem_alloc_cols(...)

           After:  cutlass.memory.get_num_tmem_alloc_cols(...)
     - cutlass.utils.tmem_allocator.get_num_tmem_alloc_cols is deprecated; use cutlass.memory.get_num_tmem_alloc_cols instead. It will be removed in a future release.
   * - ``cutlass.utils.tmem_allocator.TmemAllocator``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.tmem_allocator.TmemAllocator(...)

           After:  cutlass.memory.TmemAllocator(...)
     - cutlass.utils.tmem_allocator.TmemAllocator is deprecated; use cutlass.memory.TmemAllocator instead. It will be removed in a future release.
   * - ``cutlass.utils.tmem_allocator.TmemBufferPool``
     - 4.8.0
     - 4.14
     - Reorganised cutlass.utils into semantic namespaces; allocators now live in cutlass.memory
     - warn once per call site
     - ::

           Before: cutlass.utils.tmem_allocator.TmemBufferPool(...)

           After:  cutlass.memory.TmemBufferPool(...)
     - cutlass.utils.tmem_allocator.TmemBufferPool is deprecated; use cutlass.memory.TmemBufferPool instead. It will be removed in a future release.
   * - ``cutlass.jax.cutlass_call(input_mode=)``
     - 4.4.0
     - 4.14
     - Renamed for consistency with the rest of the JAX integration
     - warn once per call site
     - ::

           Before: cutlass.jax.cutlass_call(fn, input_mode=mode)

           After:  cutlass.jax.cutlass_call(fn, input_spec=spec)
     - cutlass.jax.cutlass_call(input_mode=) is deprecated; use input_spec= instead.
   * - ``cutlass.jax.cutlass_call(output_mode=)``
     - 4.4.0
     - 4.14
     - Renamed for consistency with the rest of the JAX integration
     - warn once per call site
     - ::

           Before: cutlass.jax.cutlass_call(fn, output_mode=mode)

           After:  cutlass.jax.cutlass_call(fn, output_spec=spec)
     - cutlass.jax.cutlass_call(output_mode=) is deprecated; use output_spec= instead.
   * - ``cutlass.jax.TensorMode``
     - 4.4.0
     - 4.14
     - Renamed for consistency with the rest of the JAX integration
     - warn once per call site
     - ::

           Before: cutlass.jax.TensorMode(...)

           After:  cutlass.jax.TensorSpec(...)
     - cutlass.jax.TensorMode is deprecated; use cutlass.jax.TensorSpec instead.
   * - ``cutlass.cute.AddressSpace``
     - 4.6.0
     - 4.14
     - Moved CUTLASS Python constants out of a CuTe DSL-specific namespace
     - warn once per call site
     - ::

           Before: cutlass.cute.AddressSpace.smem

           After:  cutlass.AddressSpace.smem
     - cutlass.cute.AddressSpace is deprecated; use cutlass.AddressSpace instead.
   * - ``cutlass.cute.experimental.memory.tma_load_multicast``
     - 4.6.0
     - 4.14
     - Folded into tma_load, which now covers multicast through its operation-type argument
     - warn once per call site
     - ::

           Before: cutlass.cute.experimental.memory.tma_load_multicast(
                       src, dst, ...)

           After:  cutlass.cute.experimental.memory.tma_load(
                       src, dst, tma_operation_type=..., vmnk_layout=...,
                       multicast_mode=...)
     - tma_load_multicast is deprecated; use tma_load with a multicast tma_operation_type, vmnk_layout and multicast_mode instead.
   * - ``cutlass.experimental.task_scheduling.memory.SmemAllocator.get_typed_ptr``
     - 4.7.0
     - 4.14
     - Renamed or folded into a more general API with the same behaviour
     - warn once per call site
     - ::

           Before: alloc.get_typed_ptr(a, Float32, 4)

           After:  alloc.get_as_type(a, Float32, 4)
     - SmemAllocator.get_typed_ptr is deprecated; use get() or get_as_type() instead.
   * - ``cutlass.cute.experimental.pipeline.UMMAtoAsyncPipeline.create(cluster_layout_vmnk=)``
     - 4.9.0
     - 4.14
     - Argument is ignored; the pipeline derives the value from the cluster-local CTA rank
     - warn once per call site
     - ::

           Before: cutlass.cute.experimental.pipeline.UMMAtoAsyncPipeline.create(
                       ..., cluster_layout_vmnk=cta_layout_vmnk)

           After:  cutlass.cute.experimental.pipeline.UMMAtoAsyncPipeline.create(...)
     - UMMAtoAsyncPipeline.create(cluster_layout_vmnk=) is deprecated; the argument is ignored, remove it.
   * - Default semantics change for signed-integer ``%`` and floating-point ``%`` and ``//``
     - 4.9.0
     - 4.14
     - Switch the default to Python modulo and floor-division semantics.
       Explicit ``--divmod-semantics=legacy`` remains supported.
     - warn once per call site
     - ::

           # Int32 operands: a = -7, b = 3
           Before: a % b  # -1
           After:  a % b  # 2

           # Float64 operands: a = -7.0, b = 3.0
           Before: a % b  # -1.0
           After:  a % b  # 2.0

           # Float64 operands: a = 1.0, b = 0.1
           Before: a // b  # 10.0
           After:  a // b  # 9.0
     - Signed-integer ``%``:

       The % operator on signed integers will adopt Python modulo semantics
       in a future release, with the result taking the sign of the divisor.
       Compile with options="--divmod-semantics=python" to opt in now, or
       options="--divmod-semantics=legacy" to keep the current behavior.

       Floating-point ``%`` and ``//`` (summary):

       The % and // operators on floating-point values will adopt Python
       modulo and floor-division semantics, respectively, in a future
       release; compile with
       options="--divmod-semantics=python" to opt in now, or
       options="--divmod-semantics=legacy" to keep the current behavior.
   * - ``cutlass.cute.arch.vote_sync_op``
     - 4.9.0
     - 4.14
     - Generic form of the four named vote functions
     - warn once per call site
     - ::

           Before: cute.arch.vote_sync_op(pred, "ballot")

           After:  cute.arch.vote_ballot_sync(pred)
     - cute.arch.vote_sync_op is deprecated, use cute.arch.vote_ballot_sync, vote_any_sync, vote_all_sync or vote_uni_sync instead
   * - ``cutlass.cute.experimental`` helpers re-exported from ``utils``:
       ``mainloop_mma``, ``mainloop_mma_sm120``, ``epilogue_tma_store``,
       ``make_tmem_layout_acc``, ``make_tmem_layout_a``,
       ``make_t2r_rmem_layout``, ``get_cta_v_map_ab``, ``get_cta_v_map_c``,
       ``get_cluster_shape``, ``is_preferred_cluster``,
       ``resolve_fallback_cluster_shape``
     - 4.10.0
     - 4.12
     - Convenience helpers live under ``cute.experimental.utils`` so they read
       as optional wrappers over the core API, not as part of it
     - warn once per call site
     - ::

           Before: cute.experimental.mainloop_mma(...)

           After:  cute.experimental.utils.mainloop_mma(...)
     - cute.experimental.<name> is deprecated; use cute.experimental.utils.<name> instead.

Removal No Earlier Than 4.15
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :class: table-compact table-expandable
   :name: table-removed-in-4-15
   :widths: 22 6 6 18 9 22 17

   * - API changing
     - Deprecation introduced
     - Earliest removal
     - Reason for removal
     - Current state
     - Before and after
     - Deprecation message
   * - ``cutlass.utils.tensor_helpers.is_fp8_dtype``
     - 4.10.0
     - 4.15
     - Consolidated fp8 tensor helpers in cutlass.tensor_utils
     - warn once per call site
     - ::

           Before: cutlass.utils.tensor_helpers.is_fp8_dtype(...)

           After:  cutlass.tensor_utils.is_fp8_dtype(...)
     - cutlass.utils.tensor_helpers.is_fp8_dtype is deprecated; use cutlass.tensor_utils.is_fp8_dtype instead. It will be removed in a future release.
   * - ``cutlass.utils.is_fp8_dtype``
     - 4.10.0
     - 4.15
     - Consolidated fp8 tensor helpers in cutlass.tensor_utils
     - warn once per call site
     - ::

           Before: cutlass.utils.is_fp8_dtype(...)

           After:  cutlass.tensor_utils.is_fp8_dtype(...)
     - cutlass.utils.tensor_helpers.is_fp8_dtype is deprecated; use cutlass.tensor_utils.is_fp8_dtype instead. It will be removed in a future release.
   * - ``cutlass.utils.tensor_helpers.create_cute_tensor_for_fp8``
     - 4.10.0
     - 4.15
     - Consolidated PyTorch tensor preparation and conversion helpers in cutlass.torch
     - warn once per call site
     - ::

           Before: cutlass.utils.tensor_helpers.create_cute_tensor_for_fp8(...)

           After:  cutlass.tensor_utils.create_cute_tensor_for_fp8(...)
     - cutlass.utils.tensor_helpers.create_cute_tensor_for_fp8 is deprecated; use cutlass.tensor_utils.create_cute_tensor_for_fp8 instead. It will be removed in a future release.
   * - ``cutlass.utils.create_cute_tensor_for_fp8``
     - 4.10.0
     - 4.15
     - Consolidated fp8 tensor helpers in cutlass.tensor_utils
     - warn once per call site
     - ::

           Before: cutlass.utils.create_cute_tensor_for_fp8(...)

           After:  cutlass.tensor_utils.create_cute_tensor_for_fp8(...)
     - cutlass.utils.tensor_helpers.create_cute_tensor_for_fp8 is deprecated; use cutlass.tensor_utils.create_cute_tensor_for_fp8 instead. It will be removed in a future release.
   * - ``cutlass.utils.gemm.tensor_utils.create_gemm_tensor_torch``
     - 4.10.0
     - 4.15
     - Consolidated PyTorch tensor preparation and conversion helpers in cutlass.torch
     - warn once per call site
     - ::

           Before: cutlass.utils.gemm.tensor_utils.create_gemm_tensor_torch(...)

           After:  cutlass.torch.create_gemm_tensor_torch(...)
     - cutlass.utils.gemm.tensor_utils.create_gemm_tensor_torch is deprecated; use cutlass.torch.create_gemm_tensor_torch instead. It will be removed in a future release.
   * - ``cutlass.utils.gemm.tensor_utils.get_gemm_tensor``
     - 4.10.0
     - 4.15
     - Consolidated PyTorch tensor preparation and conversion helpers in cutlass.torch
     - warn once per call site
     - ::

           Before: cutlass.utils.gemm.tensor_utils.get_gemm_tensor(...)

           After:  cutlass.torch.get_gemm_tensor(...)
     - cutlass.utils.gemm.tensor_utils.get_gemm_tensor is deprecated; use cutlass.torch.get_gemm_tensor instead. It will be removed in a future release.
   * - ``cutlass.utils.gemm.tensor_utils.get_gemm_tensors``
     - 4.10.0
     - 4.15
     - Consolidated PyTorch tensor preparation and conversion helpers in cutlass.torch
     - warn once per call site
     - ::

           Before: cutlass.utils.gemm.tensor_utils.get_gemm_tensors(...)

           After:  cutlass.torch.get_gemm_tensors(...)
     - cutlass.utils.gemm.tensor_utils.get_gemm_tensors is deprecated; use cutlass.torch.get_gemm_tensors instead. It will be removed in a future release.
   * - ``cutlass.utils.gemm.tensor_utils.unpack_scale_factors``
     - 4.10.0
     - 4.15
     - Consolidated PyTorch tensor preparation and conversion helpers in cutlass.torch
     - warn once per call site
     - ::

           Before: cutlass.utils.gemm.tensor_utils.unpack_scale_factors(...)

           After:  cutlass.torch.unpack_scale_factors(...)
     - cutlass.utils.gemm.tensor_utils.unpack_scale_factors is deprecated; use cutlass.torch.unpack_scale_factors instead. It will be removed in a future release.
   * - ``cutlass.utils.gemm.tensor_utils.create_scale_factor_tensor``
     - 4.10.0
     - 4.15
     - Consolidated PyTorch tensor preparation and conversion helpers in cutlass.torch
     - warn once per call site
     - ::

           Before: cutlass.utils.gemm.tensor_utils.create_scale_factor_tensor(...)

           After:  cutlass.torch.create_scale_factor_tensor(...)
     - cutlass.utils.gemm.tensor_utils.create_scale_factor_tensor is deprecated; use cutlass.torch.create_scale_factor_tensor instead. It will be removed in a future release.
   * - ``cutlass.utils.gemm.tensor_utils.decode_float4e2m1fn``
     - 4.10.0
     - 4.15
     - Consolidated PyTorch tensor preparation and conversion helpers in cutlass.torch
     - warn once per call site
     - ::

           Before: cutlass.utils.gemm.tensor_utils.decode_float4e2m1fn(...)

           After:  cutlass.torch.decode_float4e2m1fn(...)
     - cutlass.utils.gemm.tensor_utils.decode_float4e2m1fn is deprecated; use cutlass.torch.decode_float4e2m1fn instead. It will be removed in a future release.

Deprecated Python Packages
~~~~~~~~~~~~~~~~~~~~~~~~~~

The following packages under ``cutlass/python`` are deprecated starting in
**4.10**. They follow the `Removal Window`_ rule: each is removed no earlier than
**four minor releases** after the deprecation, that is, no earlier than **4.14**.

.. list-table::
   :header-rows: 1
   :widths: 20 12 12 26 30

   * - Package
     - Deprecation introduced
     - Earliest removal
     - Location
     - Use instead
   * - ``cutlass_cppgen``
     - 4.10.0
     - 4.14
     - ``python/cutlass_cppgen``
     - —
   * - ``pycute``
     - 4.10.0
     - 4.14
     - ``python/pycute``
     - Official PyCuTe: `NVlabs/CuTe <https://github.com/NVlabs/CuTe>`_

Not Scheduled for Removal
~~~~~~~~~~~~~~~~~~~~~~~~~

Migration warnings, not removals. The old spelling still works in the context
it was designed for; the warning only tells you it does not apply where you
used it.

.. list-table::
   :header-rows: 1
   :class: table-compact table-expandable
   :name: table-not-scheduled-for-removal
   :widths: 22 6 6 18 9 22 17

   * - API changing
     - Deprecation introduced
     - Scheduled removal
     - Reason for removal
     - Current state
     - Before and after
     - Deprecation message
   * - ``CUTE_EXPERIMENTAL_DSL_* (env var prefix, for @cute.jit programs)``
     - 4.9.0
     - not scheduled
     - Environment prefix unified: @cute.jit reads CUTE_DSL\_\*, while CUTE_EXPERIMENTAL_DSL\_\* keeps configuring @cute.experimental.jit
     - warn once
     - ::

           Before: CUTE_EXPERIMENTAL_DSL_PRINT_IR=1 # ignored by @cute.jit

           After:  CUTE_DSL_PRINT_IR=1
     - The following CuteExperimentalDSL environment variables do not configure this @cute.jit program: .... Set the CUTE_DSL\_\* replacements if these settings should apply here. The CUTE_EXPERIMENTAL_DSL\_\* variables continue to configure @cute.experimental.jit programs.

Removed Features
----------------

*(None yet. Entries move here as they are removed.)*
