# CUTLASS Operator API Profiler

The CUTLASS Operator API Profiler is a command-line driven benchmarking and verification tool for
operators exposed through the CUTLASS Operator API. Profilers are organized by
their top-level RuntimeArguments contract: GemmArguments covers dense and
block-scaled GEMM, while IndexPtrGroupedGemmArguments covers grouped GEMM.

## Quick start

Installing the `nvidia-cutlass-operators` wheel puts a `cutlass_profiler`
executable in the active Python environment. For a fresh virtualenv:

```bash
python -m venv .venv
source .venv/bin/activate
pip install 'nvidia-cutlass-operators[torch]'
cutlass_profiler run --operation gemm --M 1024 --N 1024 --K 512 \
    --A-dtype f16 --B-dtype f16 --out-dtype f16 --accum-dtype f32 \
    --layout tnt --limit 1
```

PyTorch is what the profiler allocates operands and computes references with,
so install the `[torch]` extra; the core `nvidia-cutlass-operators` wheel leaves
it optional.

`--A-dtype`, `--B-dtype`, `--out-dtype`, and `--accum-dtype` pick the A, B,
output, and accumulator types; the values above are the defaults, and
[GEMM arguments](#gemm-arguments) lists the dtype names.

`--layout tnt --limit 1` keeps this first run to a single kernel. A `run`
command profiles every combination of problem size, dtype and layout
configuration, and matching operator. Without `--limit` or a filter, that is
every operator that supports the problem, in every layout those operators
support: on a B200 the command above would otherwise profile about 29,000
kernels (about 3,600 operators in each of 8 layouts), each compiled just in
time before it runs. The examples in this README stay at four kernels or fewer
per command. Raise or drop `--limit` to compare more operators, and see
[GEMM examples](#gemm-examples) for ways to choose them.

Every command below also runs as `python -m cutlass.profiler ...`, which is the
same entry point and is useful for pinning a specific interpreter:

```bash
python -m cutlass.profiler run --operation gemm --M 1024 --N 1024 --K 512 \
    --A-dtype f16 --B-dtype f16 --out-dtype f16 --accum-dtype f32 \
    --layout tnt --limit 1
```

Running benchmarks requires a CUDA-capable NVIDIA GPU. The metadata-only
`inspect` mode and configuration-only `dry-run` mode do not execute kernels.

## Command-line reference

Use `cutlass_profiler --help` for mode help and an operation-specific
command for complete runtime options, for example:

```bash
cutlass_profiler run --operation gemm --help
cutlass_profiler run --operation grouped_gemm --help
cutlass_profiler inspect --operation all --help
```

The sections below list the options shared by every operation, grouped by
purpose (`--help` prints them as one list). Operation-specific options are under
[GEMM arguments](#gemm-arguments) and
[Grouped GEMM arguments](#grouped-gemm-arguments).

### Modes and operation

```text
  {run,dry-run,compile,inspect}    Profiler mode.
    run                            Run end-to-end GPU operator profiling and testing.
    dry-run                        Validate and print an operator configuration without
                                   executing it.
    compile                        Reserved; this mode is not implemented.
    inspect                        Print the name of every operator that matches the
                                   filters.

  --operation {gemm,grouped_gemm}      Operation type to profile. Inspect also accepts
                                       `all` to query every operation.
```

### Operator selection options

See [GEMM examples](#gemm-examples) for an example.

```text
  --provider {cutedsl,...}           Operator provider. If not specified, queries all providers.

  --op_class <regex>                 Filter by OperatorMetadata.operator_class class name.
                                     The regular expression is combined with name and metadata
                                     filters.

  --operators <pattern>              Filter operators by name (fnmatch wildcards).
                                     --operators 'cutedsl.Sm100*'
                                     --operators 'cutedsl.Sm100DenseGemmUniversalOperator*'

  --target-sm <string>               Operator target, such as 100a or sm_100a.
                                     If not provided, use CUTE_DSL_ARCH, else the
                                     compute capability of CUDA device 0.

  --heuristic <name>                 Optional Operator API heuristic that ranks
                                     matching operators best-first before profiling
                                     and drops those it does not recommend
                                     (e.g. --heuristic nvmatmul). Default: unset
                                     (discovery order). Combine with --limit to
                                     profile only the first N ranked operators.
                                     Requires the heuristic's optional deps when set
                                     (for nvmatmul, nvidia-matmul-heuristics>=0.1.0.27,<0.2,
                                     installed by the nvidia-cutlass-operators[heuristics]
                                     extra). GEMM only; grouped GEMM ignores it.

  --limit <int>                      Profile only the first N matching operators
                                     via get_operators(limit=N). Default: profile
                                     all matches. Without --heuristic, N is taken
                                     from discovery order. GEMM only; grouped GEMM
                                     ignores it.
```

### Profiling options

See [Measuring performance](#measuring-performance) for how these interact.

```text
  --measure-performance            Enable warmups, repeated timed iterations, and L2 cache
                                   rotation. Without this flag, run one timed iteration with
                                   no warmup or L2 rotation.

  --warmup-iterations <int>        Number of warmup iterations (default: 0, or 10 with
                                   --measure-performance).

  --profiling-iterations <int>     Number of timed iterations (default: 1, or 100 with
                                   --measure-performance).

  --workspace-count <int|auto>     Number of distinct workspaces for L2 cache rotation.
                                   Defaults to 1, or 'auto' with --measure-performance.

                                   The three options above can change only with
                                   --measure-performance; without it they must stay
                                   at 0, 1, and 1.

  --use-graphs                     Launch via CUDA graphs. Requires warmups; use
                                   --measure-performance.

  --timing-method <string>         Timing backend (default: cuda_events). Only cuda_events
                                   is currently supported.
```

### Initialization options

```text
  --initialization <spec>          Data distribution for input tensors (default: auto)
                                     --initialization auto
                                     --initialization uniform:min,max
                                     --initialization normal:mean,std
                                     --initialization randint:min,max
                                     --initialization constant:value
                                   e2m1 operands and block-scale factors are not
                                   affected (see Verification).
  --seed <int>                     Operand seed, reset for each problem and workspace. Used to enforce deterministic
                                   initialization.
```

### Verification options

See [Verification](#verification) for the default data and tolerances.

```text
  --verification-mode <string>     Correctness verification against the PyTorch reference
                                   {none, cpu, cuda, auto*}. `none` skips verification,
                                   `cpu` and `cuda` pick the device the reference runs on,
                                   and `auto` verifies on the device cutlass_profiler selects.

  --atol <float>                   Absolute tolerance for verification.
                                   Default: derived per problem (see Verification).

  --rtol <float>                   Relative tolerance for verification.
                                   Default: derived per problem (see Verification).
```

### Output options

See [Output](#output) for the record format.

```text
  --output-format {yaml,json,csv}  Format for standard output and --output-file
                                   (default: yaml). csv is deprecated and will be
                                   removed in a later release.

  --output-file <path>             Write the formatted results to the exact path.

  --append                         Merge results into --output-file while preserving
                                   valid YAML, JSON, or CSV; requires --output-file.
                                   Deprecated; will be removed in a later release.

  --verbose / --no-verbose         Enable or suppress dry-run configuration output.

  --sort-results-flops-per-sec     Sort results by TFLOP/s, highest first.

  --sort-results-flops-per-byte    Sort results by arithmetic intensity, highest first.
                                   The two sort options are mutually exclusive.
```

### Nsight Systems options

```text
  --nsys                           Re-execute the profiler under nsys. Not functional in
                                   this release (see Measuring performance).

  --nsys-args <string>             Additional arguments forwarded to nsys; requires --nsys
                                   (e.g., "--trace cuda,nvtx --sample cpu").
```

## GEMM

The profiler benchmarks GEMM operators: `out = A @ B`.

### GEMM arguments

The complete set of GEMM-specific arguments appears as follows.

```text
  --M <int|list|range>                M dimension (required).
  --N <int|list|range>                N dimension (required).
  --K <int|list|range>                K dimension (required).
  --L <int|list|range>                L dimension / batch count for batched GEMM (default: 1).
  --A-dtype <dtype|list>              A matrix dtype (default: f16).
  --B-dtype <dtype|list>              B matrix dtype (default: f16).
  --out-dtype <dtype|list>            out matrix dtype (default: f16).
  --accum-dtype <dtype|list>          Accumulator dtype (default: f32).
  --layout <layout|list|auto>         A/B/out memory layouts (default: auto).
  --AB-scale-dtype <dtype|list>       Shared A/B scale factor dtype. (optional)
  --AB-scale-mode <shape|list>        Shared A/B scale block shape {1x16, 1x32}. (optional)
  --AB-scale-swizzle <swizzle>        Shared A/B scale swizzle {none, 32x4x4}. (default when scaling: 32x4x4)
```

Supported input data types: `f16`, `bf16`, `f32`, `e4m3`, `e5m2`, `e2m1`, `i8`, `i32`.
Supported scale factor data types: `ue4m3`, `ue8m0`, `ue5m3`. `--AB-scale-dtype` and
`--AB-scale-mode` must be provided together. The optional `--AB-scale-swizzle`
defaults to `32x4x4`. The profiler applies the same dtype, mode, and swizzle to
both operands. `--AB-scale-swizzle` is scalar; all dtype, scale dtype, scale
mode, and layout options accept comma-separated values.

A layout is three characters for A, B, and out, each `t` (row-major) or `n`
(column-major); `tnt` keeps A and B K-major. The default `auto` profiles every
layout that the matching operators support, each as its own configuration,
unless the `--operators` pattern names one (for example `'*_tnt_*'`).

Dimension arguments accept a single integer, comma-separated integers, or inclusive
ranges with the syntax `start:end:increment` or `start:end`. Quote values that
contain spaces, such as `"128, 1024"`. All combinations of M, N, K, and L values
are profiled. Dtype, layout, scale-dtype, and scale-mode lists are also expanded
as a Cartesian product. Each concrete result contains a scalar `cmd` that reruns
its problem and dtype/layout configuration with every other option as given,
filters and `--limit` included.

### GEMM examples

Profile one problem with bf16 inputs and an f32 output, using the first
matching operator:
```bash
cutlass_profiler run --operation gemm --M 1024 --N 1024 --K 512 \
    --A-dtype bf16 --B-dtype bf16 --out-dtype f32 --accum-dtype f32 \
    --layout tnt --limit 1
```

Sweep problem sizes with a list for M, a range for K, and a batch count; this
profiles 2 x 2 problems of 4 batches each:
```bash
cutlass_profiler run --operation gemm --M 1024,2048 --N 1024 --K 512:1024:512 --L 4 \
    --layout tnt --limit 1
```

Sweep block-scaled FP4 configurations, two output dtypes by two scale dtypes.
CPU verification is unavailable for scaled GEMM, so verification runs on the
GPU (`--verification-mode cuda`, or `none` to skip it):
```bash
cutlass_profiler run --operation gemm --M 2048 --N 2048 --K 1024 \
    --A-dtype e2m1 --B-dtype e2m1 --out-dtype f16,f32 --accum-dtype f32 \
    --AB-scale-dtype ue8m0,ue4m3 --AB-scale-mode 1x16 --layout tnt --limit 1
```

Choose the operators for an FP8 problem by provider, implementation class, and
design fields:
```bash
cutlass_profiler run --operation gemm --M 4096 --N 4096 --K 4096 \
    --A-dtype e4m3 --B-dtype e4m3 --out-dtype bf16 --accum-dtype f32 --layout tnt \
    --provider cutedsl --op_class '^Sm100DenseGemmUniversalOperator$' \
    --design.cluster_shape 1x1x1 --design.use_tma_store --limit 1
```

The selection options combine:
- `--operators` matches operator names with shell wildcards, for example
  `'cutedsl.Sm100*'`.
- `--op_class` is a regular expression searched in the implementation class
  name, which ends in `Operator`.
- `--design sm100` keeps one design metadata class. `--design.<field>` matches
  one field, with dots for nested fields such as
  `--design.tile_scheduler.rasterization.raster_order`;
  `cutlass_profiler run --operation gemm --help` lists them all.
- `--limit N` keeps the first N matches for each configuration.

`inspect` with the same filters prints the matching operator names without
compiling anything. It ignores the problem, dtypes, and target, so it lists
operators for every architecture.

Rank the operators with a heuristic and profile the top three. `--heuristic`
also drops the operators it does not recommend. `nvmatmul` needs the
`nvidia-cutlass-operators[heuristics]` extra:
```bash
cutlass_profiler run --operation gemm --M 1024 --N 1024 --K 512 --layout tnt \
    --heuristic nvmatmul --limit 3
```

## Grouped GEMM

The grouped profiler covers contiguous-offset grouped GEMM with one varying
dimension.

### Grouped GEMM arguments

The complete set of grouped-GEMM-specific arguments appears as follows.

```text
  --M-extents <tuple[;tuple...]>      Per-group M extents; choose exactly one extents option.
  --N-extents <tuple[;tuple...]>      Per-group N extents; choose exactly one extents option.
  --K-extents <tuple[;tuple...]>      Per-group K extents; choose exactly one extents option.
  --M <int|list|range>                Fixed M dimension; required unless M extents are selected.
  --N <int|list|range>                Fixed N dimension; required unless N extents are selected.
  --K <int|list|range>                Fixed K dimension; required unless K extents are selected.
  --A-dtype <dtype|list>              A matrix dtype (default: f16).
  --B-dtype <dtype|list>              B matrix dtype (default: f16).
  --out-dtype <dtype|list>            out matrix dtype (default: f16).
  --accum-dtype <dtype|list>          Accumulator dtype (default: f32).
  --layout <layout|list|auto>         A/B/out memory layouts (default: auto).
```

Select exactly one of `--M-extents`, `--N-extents`, or `--K-extents`. Omit the
fixed dimension for that axis and provide the other two fixed dimensions. Each
extents argument accepts semicolon-separated problem tuples whose entries are
comma-separated per-group extents. Fixed dimensions accept the same single,
comma-separated, and inclusive-range forms as GEMM dimensions.

The CLI accepts the same data dtype names listed for GEMM. Available dtype
combinations and offset axes depend on the selected operator; the current SM100
contiguous-offset operator supports M offsets. Dtype and layout lists are
expanded as a Cartesian product for every grouped problem size.

`total_bytes`, and the `bandwidth_gb_per_sec` and `flop_per_byte` derived
from it, count only the A, B, and out operands. The offsets buffer is
per-group index metadata rather than GEMM traffic, so it is excluded from
the roofline.

### Grouped GEMM examples

Profile two grouped problems of three groups each. Grouped GEMM does not apply
`--limit` or `--heuristic` in this release, so the example narrows the
operators with class and design filters instead:
```bash
cutlass_profiler run --operation grouped_gemm \
    --M-extents '64,128,64;128,128,128' --N 512 --K 128 \
    --A-dtype f16 --B-dtype f16 --out-dtype f16 --accum-dtype f32 --layout tnt \
    --op_class '^Sm100ContiguousOffset2D3DDenseGemmOperator$' \
    --design.tile_shape 128x128x64 --design.cluster_shape 1x1x1 \
    --verification-mode none
```

## Measuring performance

By default, `run` launches each kernel once, with no warmup and no L2 cache
rotation. That is enough to check that a kernel runs and verifies, but not for
timing: `operator_runtime_ms` then times a single cold launch. On a B200 the
quick-start command reported 53 ms and 116 ms in two such runs, against
0.014 ms with `--measure-performance`. `--measure-performance` adds 10 warmup
iterations, 100 timed iterations, and enough workspaces to rotate the L2 cache.
`--warmup-iterations`, `--profiling-iterations`, and `--workspace-count`
override those defaults, and they can be changed only together with
`--measure-performance`:
```bash
cutlass_profiler run --operation gemm --M 4096 --N 4096 --K 4096 --layout tnt --limit 1 \
    --measure-performance
```

`--use-graphs` captures the warmup and timed iterations as CUDA graphs and
replays them. It needs warmups, so pass it together with
`--measure-performance`.

`--nsys` does not work in this release: it re-runs the profiler as
`python -m cutlass_profiler`, and no module has that name.

## Verification

Initialization and verification tolerance are set together, because the
tolerance that is meaningful depends on the data the kernel is given.

The default `--initialization auto` draws low-variance integers whose range is
derived from the operand and output dtypes: `{-2, -1, 0, 1, 2}` in general,
halved to `{-1, -0.5, 0, 0.5, 1}` when either the operand or the output is 8
bits or narrower, and `{-1, 0, 1}` for narrow integers. Every value is a small
power of two, so products are exact and, at small K, so are their sums: the
kernel's accumulation order cannot change the result.

Two inputs ignore `--initialization`: e2m1 (FP4) operands always draw from
`{-1, 0, 1}`, and block-scale factors are always 1.

Against that data, `--atol` and `--rtol` default to values derived per problem
from the accumulator dtype and K:

| Accumulator | K | atol | rtol |
|---|---|---|---|
| integer | any | 0.0 | 0.0 |
| float | < 512 | 0.0 | 0.0 |
| float | >= 512 | 0.0 | `0.001 * (ulp / fp16_ulp) * (K / 512) ** 1.5` |

Below K = 512 the comparison is exact. Above it, accumulated rounding error
grows with the number of terms summed and with the accumulator's ULP, so rtol
grows with both. `atol` stays `0.0`: the error being modelled is proportional
to the magnitude being accumulated. Grouped GEMM uses the largest per-group K,
so the tolerance covers the group that accumulates the most terms.

Any other `--initialization` is higher variance, so the kernel and the
reference can legitimately disagree in the last bits and the derived
tolerances will be too tight. Pass `--atol`/`--rtol` explicitly with them:

```bash
cutlass_profiler run --operation gemm --M 1024 --N 1024 --K 512 --layout tnt --limit 1 \
    --initialization uniform:-1,1 --atol 1e-1 --rtol 1e-2
```

## Output

### YAML (default)

The default standard output is a YAML multi-document stream. Each completed
result is printed immediately as a mapping introduced by `---`. Each record
includes the problem and operator identity, a `cmd` that reruns its
configuration, the problem spec (`M`/`N`/`K`/... and dtypes), correctness
information (`status`, `verified`, `max_abs_error`, `max_rel_error`, and
wall-clock time for compilation, benchmarking, and verification in
`test_elapsed_ms`), and finally performance metrics (`operator_runtime_ms`,
`total_bytes`, `tflop_per_sec`, ...). `verified`, `max_abs_error`, and
`max_rel_error` are left out under `--verification-mode none`. JSON, CSV, and
sorted YAML output are buffered until all results are available so their
document structure or requested order is preserved.

```bash
cutlass_profiler run --operation gemm --M 1024 --N 1024 --K 512 \
    --A-dtype f16 --B-dtype f16 --out-dtype f16 --accum-dtype f32 \
    --layout tnt --limit 1
```

```yaml
---
problem_id: 1
provider: cutedsl
operation_kind: gemm
operator_name: cutedsl.PersistentDenseGemmEFCOperator_sm100_tnt_AFloat16_BFloat16_outFloat16_accFloat32_2cta_cluster2x1x1_tile128x32x64_tma_store
cmd: cutlass_profiler run --operation gemm --limit 1 --A-dtype f16 --B-dtype f16 --out-dtype f16 --accum-dtype f32 --layout tnt --M 1024 --N 1024 --K 512 --L 1
M: 1024
N: 1024
K: 512
layout: tnt
a_dtype: f16
b_dtype: f16
out_dtype: f16
L: 1
status: Success
verified: true
max_abs_error: 0.00000e+00
max_rel_error: 0.00000e+00
test_elapsed_ms: 21623.5
operator_runtime_ms: 115.663
total_bytes: 4194304
tflop_per_sec: 0.00928339
flop_per_byte: 256.0
flop_count: 1.07374e+09
bandwidth_gb_per_sec: 3.62632e-02
bandwidth_gib_per_sec: 3.37728e-02
```

This record comes from a B200 and shows what a default run measures. Without
`--measure-performance`, the kernel runs once with no warmup, so
`operator_runtime_ms` (115.663 ms) times a single cold launch, and
`tflop_per_sec` and the bandwidth fields derived from it are just as far off.
`test_elapsed_ms` (21.6 s) also covers JIT-compiling the operator, which
dominates a first run. `max_abs_error` and
`max_rel_error` are 0 because the default `--initialization auto` data makes
the result exact (see [Verification](#verification)). Adding
`--measure-performance` to the same command reports 0.0139907 ms and
76.7467 TFLOP/s for this operator (see
[Measuring performance](#measuring-performance)).

Every reported float carries six significant digits. Integers, such as
`total_bytes`, `problem_id`, and the dimensions, stay exact.

`max_abs_error`, `max_rel_error`, `bandwidth_gb_per_sec`,
`bandwidth_gib_per_sec`, and `flop_count` are always written in scientific
notation, because they span many orders of magnitude between runs and a fixed
exponent form stays comparable at a glance. The remaining floats use
scientific notation only when their magnitude calls for it.

The values stay YAML and JSON numbers and reload as floats; only their
rendering changes. JSON renders them in whichever form the `json` module
picks, so a JSON record may spell the same value as `0.00108357` where YAML
spells it `1.08357e-03`.

`flop_count` is consequently reported to six significant digits rather than
exactly (`1.07374e+09` for 1073741824, a relative error around 1e-6). When
you need the exact count it is `2 * M * N * K * L` from the same record, or
`2 * M * N * K` for grouped GEMM, whose records have no `L`.

Metric names distinguish counts from rates: `flop_count` is the number of
floating-point operations performed, `flop_per_byte` is arithmetic intensity,
and `tflop_per_sec` is throughput. Every format reports throughput in the same
TFLOP/s unit.

### JSON, CSV, and output files

CSV output (`--output-format csv`) and `--append` still work in this release
but are deprecated: a later release removes both. Prefer YAML or JSON, and
write each run to its own `--output-file` instead of appending to one.

`--output-format` selects the machine-readable format for both standard output
and `--output-file`. When `--output-file` is provided without `--append`, the
file contains exactly the same payload as standard output and uses the path
verbatim; no operation name or extension is added.

`--append` keeps the destination valid for its selected format. YAML retains one
explicit document per result, JSON promotes single-result mappings to a sequence
as records accumulate, and CSV retains one header and appends only data rows.
If the file exists and is not empty, it must already contain output written
with the same format; otherwise it is created.

CSV includes `Command`, `OperatorRuntime`, and `TestElapsed` columns, and
names its metric columns for their units: `FlopCount`, `Flop/Byte`, `GB/s`,
and `TFLOP/s`. YAML and JSON records for scaled GEMM also include
`ab_scale_dtype`, `ab_scale_mode`, and `ab_scale_swizzle`; CSV always has
`AB_scale_dtype`, `AB_scale_mode`, and `AB_scale_swizzle` columns, empty for
dense GEMM.

```bash
# Print JSON and write the identical payload to report.json.
cutlass_profiler run --operation gemm --M 1024 --N 1024 --K 512 --layout tnt --limit 1 \
    --output-format json --output-file report.json

# Merge another run into the same valid JSON result sequence.
cutlass_profiler run --operation gemm --M 2048 --N 1024 --K 512 --layout tnt --limit 1 \
    --output-format json --output-file report.json --append

# CSV can still be redirected when no output file is needed.
cutlass_profiler run --operation gemm --M 512:2048:512 --N 1024 --K 256 --layout tnt --limit 1 \
    --output-format csv > report.csv
```

## Extending the profiler

```text
cutlass/profiler/
├── __init__.py        main() and the extension APIs
├── __main__.py        CLI entry point, argparse, nsys integration
├── cli.py             Dtype maps, parsing helpers, common CLI args
├── inspect.py         inspect mode: names of matching operators
├── timing.py          CUDA event timing, CUDA graphs, L2 cache rotation
├── analysis.py        PerfMetrics, bandwidth, verification
├── formatters.py      YAML, JSON, and CSV formatting helpers
├── profiling_results.py  Typed operation-independent results
├── cli_reflection/    --design/--design.<field> flags and metadata filters
│   ├── cli_builder.py    Builds the CLI flags and filter predicates
│   ├── command_line.py   Binds a metadata field to its CLI flag
│   ├── fields.py         Walks dataclass type hints into CLI fields
│   ├── metadata.py       Metadata categories and classes exposed on the CLI
│   └── registry.py       Registered design classes, register_design()
└── operations/
    ├── __init__.py    OPERATIONS registry, register_operation()
    ├── base.py        OperationProfiler ABC, operator selection
    ├── desc.py        Typed operation problem descriptions
    ├── operand_factory.py  Runtime dense/scaled tensor allocation
    ├── gemm.py        GemmArguments profiler (dense and scaled)
    └── grouped_gemm.py  M/N/K-offset IndexPtrGroupedGemmArguments profiler
```

The profiler uses an operation-based architecture. Each operation type (GEMM, grouped GEMM, etc.)
implements the abstract methods of `OperationProfiler`:
- `name()` - value accepted by `--operation`
- `add_arguments()` - register operation-specific CLI args
- `validate_arguments()` - reject invalid argument combinations with `ValueError`
- `profile()` - run profiling, return results
- `_print_operation_config()` - print the operation-specific part of the
  configuration; the inherited `print_config()` prints the rest

The root package exposes the profiler entry point and extension APIs. Register a
custom operation profiler before invoking `main()`:

```python
from cutlass.profiler import OperationProfiler, main, register_operation


@register_operation
class MyProfiler(OperationProfiler):
    ...


main()
```

Custom design metadata can likewise be registered before parser construction.
The class must be a dataclass. The optional third argument lists the modules
needed to resolve its string type hints:

```python
from cutlass.profiler import register_design

register_design("my_design", MyDesignMetadata)
```

## Copyright

Copyright (c) 2025 - 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
SPDX-License-Identifier: BSD-3-Clause

```text
  Redistribution and use in source and binary forms, with or without
  modification, are permitted provided that the following conditions are met:

  1. Redistributions of source code must retain the above copyright notice, this
  list of conditions and the following disclaimer.

  2. Redistributions in binary form must reproduce the above copyright notice,
  this list of conditions and the following disclaimer in the documentation
  and/or other materials provided with the distribution.

  3. Neither the name of the copyright holder nor the names of its
  contributors may be used to endorse or promote products derived from
  this software without specific prior written permission.

  THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
  AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
  IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
  DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
  FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
  DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
  SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
  CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
  OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
  OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```
