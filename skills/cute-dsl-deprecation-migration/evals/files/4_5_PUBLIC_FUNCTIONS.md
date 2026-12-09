# CuTeDSL public functions and symbols

<!--
SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
SPDX-License-Identifier: CC-BY-4.0 AND Apache-2.0
-->

Generated from the tracked Python implementation and examples on release/4.5 at v4.5.3 using fresh AST and package-export analysis. `__init__.py` files contribute export metadata only and never define inventory entries. Source-marked deprecated objects and paths are excluded.

# Priority 1: Direct kernel-authoring surface

## `cutlass/base_dsl/`

### `ast_helpers.py`

#### Kernel control flow and staged expressions

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.base_dsl.ast_helpers.range_constexpr(*args: Any) -> None` — function, line 392
  - Public imports: `cutlass.cutlass_dsl.range_constexpr`, `cutlass.range_constexpr`
- `cutlass.base_dsl.ast_helpers.const_expr(expression: Any) -> Any` — function, line 401
  - Public imports: `cutlass.const_expr`, `cutlass.cutlass_dsl.const_expr`

### `compiler.py`

#### Public compilation configuration

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.base_dsl.compiler.OptLevel.__init__(val: int)` — constructor, line 289
  - Public imports: `cutlass.cute.OptLevel.__init__`, `cutlass.cutlass_dsl.OptLevel.__init__`
- `cutlass.base_dsl.compiler.GPUArch.__init__(val: str)` — constructor, line 324
  - Public imports: `cutlass.cute.GPUArch.__init__`, `cutlass.cutlass_dsl.GPUArch.__init__`
- `cutlass.base_dsl.compiler.GPUArch.value(self) -> str` — method, line 334
  - Public imports: `cutlass.cute.GPUArch.value`, `cutlass.cutlass_dsl.GPUArch.value`
- `cutlass.base_dsl.compiler.GPUArch.value(self, value: str) -> None` — method, line 338
  - Public imports: `cutlass.cute.GPUArch.value`, `cutlass.cutlass_dsl.GPUArch.value`

### `dsl.py`

#### User-defined kernel value construction

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.base_dsl.dsl.extract_mlir_values(obj: object, *, structured: bool=False) -> Any` — function, line 108
  - Public imports: `cutlass.base_dsl.extract_mlir_values`, `cutlass.cutlass_dsl.extract_mlir_values`, `cutlass.extract_mlir_values`
- `cutlass.base_dsl.dsl.flatten_mlir_values(values: Any) -> list[ir.Value]` — function, line 174
  - Public imports: `cutlass.base_dsl.flatten_mlir_values`
- `cutlass.base_dsl.dsl.unflatten_mlir_values(flat_values: Any, template: Any) -> Any` — function, line 205
  - Public imports: `cutlass.base_dsl.unflatten_mlir_values`
- `cutlass.base_dsl.dsl.new_from_mlir_values(obj: Any, values: Any, *, structured: bool=False) -> Any` — function, line 442
  - Public imports: `cutlass.base_dsl.new_from_mlir_values`, `cutlass.cutlass_dsl.new_from_mlir_values`, `cutlass.new_from_mlir_values`

### `native_struct.py`

#### Kernel-visible native structures

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.base_dsl.native_struct.native_struct(cls: type | None=None, *, zero_init: bool=True, packed: bool=False) -> Any` — function, line 95
  - Public imports: `cutlass.cute.native_struct`, `cutlass.cutlass_dsl.native_struct`
- `cutlass.base_dsl.native_struct.make_native_struct(name: str, *, zero_init: bool=True, packed: bool=False, **fields: Any) -> type` — function, line 385
  - Public imports: `cutlass.cute.make_native_struct`, `cutlass.cutlass_dsl.make_native_struct`

### `typing.py`

#### Kernel-visible numeric, pointer, and value operations

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 3 example files; Abstraction distance: 0 (direct); Stability: public; Blast radius: broad.

- `cutlass.base_dsl.typing.cast(obj: Union[bool, int, float, Value, 'Numeric'], type_: Type['Numeric']) -> 'Numeric'` — function, line 466
- `cutlass.base_dsl.typing.Numeric.__init__(value: Union[bool, int, float, Value], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 944
- `cutlass.base_dsl.typing.Numeric.__str__(self) -> str; operator str()` — dunder method, line 953
- `cutlass.base_dsl.typing.Numeric.__repr__(self) -> str; operator repr()` — dunder method, line 962
- `cutlass.base_dsl.typing.Numeric.__hash__(self) -> int; operator hash()` — dunder method, line 965
- `cutlass.base_dsl.typing.Numeric.dtype(self) -> Type['Numeric']` — method, line 969
- `cutlass.base_dsl.typing.Numeric.to(self, dtype: Type['Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'` — method overload, line 973
- `cutlass.base_dsl.typing.Numeric.to(self, dtype: Type[int], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> int` — method overload, line 982
- `cutlass.base_dsl.typing.Numeric.to(self, dtype: Type[float], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> float` — method overload, line 991
- `cutlass.base_dsl.typing.Numeric.to(self, dtype: Type[bool], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> bool` — method overload, line 1000
- `cutlass.base_dsl.typing.Numeric.to(self, dtype: Type[ir.Value], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method overload, line 1009
- `cutlass.base_dsl.typing.Numeric.to(self, dtype: Type, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 1017
- `cutlass.base_dsl.typing.Numeric.ir_value(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method, line 1097
- `cutlass.base_dsl.typing.Numeric.bitcast(self, dtype: 'Type[Numeric]', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'` — method, line 1105
- `cutlass.base_dsl.typing.Numeric.zero(self) -> 'Numeric'` — method, line 1128
- `cutlass.base_dsl.typing.Numeric.__dsl_not__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[bool, 'Boolean']` — dunder method, line 1130
- `cutlass.base_dsl.typing.Numeric.__dsl_and__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'` — dunder method, line 1155
- `cutlass.base_dsl.typing.Numeric.__dsl_or__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'` — dunder method, line 1211
- `cutlass.base_dsl.typing.Numeric.__dsl_bool__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Boolean'` — dunder method, line 1259
- `cutlass.base_dsl.typing.Numeric.__bool__(self) -> bool; operator bool()` — dunder method, line 1280
- `cutlass.base_dsl.typing.Numeric.__index__(self) -> int; operator index()` — dunder method, line 1293
- `cutlass.base_dsl.typing.Numeric.__neg__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator -; operand types: loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1302
- `cutlass.base_dsl.typing.Numeric.__abs__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator abs(); operand types: loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1313
- `cutlass.base_dsl.typing.Numeric.__add__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator +; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1348
- `cutlass.base_dsl.typing.Numeric.__sub__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator -; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1358
- `cutlass.base_dsl.typing.Numeric.__mul__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator *; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1368
- `cutlass.base_dsl.typing.Numeric.__floordiv__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator //; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1378
- `cutlass.base_dsl.typing.Numeric.__truediv__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator /; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1390
- `cutlass.base_dsl.typing.Numeric.__mod__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator %; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1402
- `cutlass.base_dsl.typing.Numeric.__radd__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator +; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1412
- `cutlass.base_dsl.typing.Numeric.__rsub__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator -; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1422
- `cutlass.base_dsl.typing.Numeric.__rmul__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator *; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1434
- `cutlass.base_dsl.typing.Numeric.__rfloordiv__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator //; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1444
- `cutlass.base_dsl.typing.Numeric.__rtruediv__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator /; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1456
- `cutlass.base_dsl.typing.Numeric.__rmod__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator %; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1468
- `cutlass.base_dsl.typing.Numeric.__eq__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Boolean'; operator ==; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1480
- `cutlass.base_dsl.typing.Numeric.__ne__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Boolean'; operator !=; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1490
- `cutlass.base_dsl.typing.Numeric.__lt__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Boolean'; operator <; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1500
- `cutlass.base_dsl.typing.Numeric.__le__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Boolean'; operator <=; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1510
- `cutlass.base_dsl.typing.Numeric.__gt__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Boolean'; operator >; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1520
- `cutlass.base_dsl.typing.Numeric.__ge__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Boolean'; operator >=; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1530
- `cutlass.base_dsl.typing.Numeric.__pow__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator **; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1540
- `cutlass.base_dsl.typing.Numeric.__c_pointers__(self) -> list[ctypes.c_void_p]` — dunder method, line 1549
- `cutlass.base_dsl.typing.Numeric.__get_mlir_types__(self) -> list[ir.Type]` — dunder method, line 1554
- `cutlass.base_dsl.typing.Numeric.from_mlir_type(mlir_type: ir.Type) -> Type['Numeric']` — method, line 1558
- `cutlass.base_dsl.typing.as_numeric(obj: Union[bool, int, float, ir.Value, Numeric]) -> Numeric` — function, line 1597
- `cutlass.base_dsl.typing.Integer.__init__(x: Union[bool, int, float, ir.Value, 'Integer', 'Float'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 1672
- `cutlass.base_dsl.typing.Integer.__invert__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Integer'; operator ~; operand types: loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1719
- `cutlass.base_dsl.typing.Integer.__lshift__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator <<; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1728
- `cutlass.base_dsl.typing.Integer.__rlshift__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator <<; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1737
- `cutlass.base_dsl.typing.Integer.__rshift__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator >>; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1749
- `cutlass.base_dsl.typing.Integer.__rrshift__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator >>; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1758
- `cutlass.base_dsl.typing.Integer.__and__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator &; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1770
- `cutlass.base_dsl.typing.Integer.__rand__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator &; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1779
- `cutlass.base_dsl.typing.Integer.__or__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator |; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1788
- `cutlass.base_dsl.typing.Integer.__ror__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator |; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1797
- `cutlass.base_dsl.typing.Integer.__xor__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator ^; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1806
- `cutlass.base_dsl.typing.Integer.__rxor__(self, other: Union[int, float, bool, 'Numeric'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator ^; operand types: other: Union[int, float, bool, 'Numeric'], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1815
- `cutlass.base_dsl.typing.Integer.__tvm_ffi_int__(self) -> Union[int, ir.Value]` — dunder method, line 1824
- `cutlass.base_dsl.typing.Float.__init__(x: Union[bool, int, float, ir.Value, 'Integer', 'Float'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 1878
- `cutlass.base_dsl.typing.Float.__tvm_ffi_float__(self) -> Union[float, ir.Value]` — dunder method, line 1913
- `cutlass.base_dsl.typing.Boolean.__init__(a: Union[bool, int, float, ir.Value, Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 1949
- `cutlass.base_dsl.typing.Boolean.ir_value_int8(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method, line 1972
- `cutlass.base_dsl.typing.Boolean.__neg__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Numeric'; operator -; operand types: loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1994
- `cutlass.base_dsl.typing.Float64.__c_pointers__(self) -> list[ctypes.c_void_p]` — dunder method, line 2062
- `cutlass.base_dsl.typing.Float32.__c_pointers__(self) -> list[ctypes.c_void_p]` — dunder method, line 2076
- `cutlass.base_dsl.typing.TFloat32.__c_pointers__(self) -> list[ctypes.c_void_p]` — dunder method, line 2084
- `cutlass.base_dsl.typing.Float16.__c_pointers__(self) -> list[ctypes.c_void_p]` — dunder method, line 2102
- `cutlass.base_dsl.typing.BFloat16.__c_pointers__(self) -> list[ctypes.c_void_p]` — dunder method, line 2109
- `cutlass.base_dsl.typing.dtype(dtype_: str) -> Type[Numeric]` — function, line 2191
- `cutlass.base_dsl.typing.align.__new__(value: int)` — constructor, line 2243
- `cutlass.base_dsl.typing.align.__str__(self) -> str; operator str()` — dunder method, line 2248
- `cutlass.base_dsl.typing.Pointer.__init__(value: Any)` — constructor, line 2319
- `cutlass.base_dsl.typing.Pointer.__str__(self) -> str; operator str()` — dunder method, line 2322
- `cutlass.base_dsl.typing.IRConst.__init__(ty: TY)` — constructor, line 2329
- `cutlass.base_dsl.typing.IRValue.__init__(ty: TY)` — constructor, line 2336
- `cutlass.base_dsl.typing.IRVariadic.__init__(operands: list[ir.Value])` — constructor, line 2345
- `cutlass.base_dsl.typing.IRVariadic.block_arg_types(self) -> list[ir.Type]` — method, line 2351
- `cutlass.base_dsl.typing.IRVariadic.set_func_args(self, block_args: list[ir.Value]) -> None` — method, line 2357
- `cutlass.base_dsl.typing.IRVariadic.__len__(self) -> int; operator len()` — dunder method, line 2366
- `cutlass.base_dsl.typing.FuncArgWithAttr.__init__(ty: Any, attr_name: str, attr_ty: Any, attr_value: Any=None)` — constructor, line 2378
- `cutlass.base_dsl.typing.implicitDowncastNumericType(value: Union[bool, int, float, 'Numeric']) -> Union[bool, int, float, ir.Value]` — function, line 2390

## `cutlass/cute/`

### `algorithm.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.algorithm.gemm(atom: MmaAtom, d: Tensor, a: Union[Tensor, List[Tensor], Tuple[Tensor, ...]], b: Union[Tensor, List[Tensor], Tuple[Tensor, ...]], c: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> None` — function, line 57
  - Public imports: `cutlass.cute.gemm`
- `cutlass.cute.algorithm.basic_copy(src: Tensor, dst: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 207
  - Public imports: `cutlass.cute.basic_copy`
- `cutlass.cute.algorithm.basic_copy_if(pred: Tensor, src: Tensor, dst: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 248
  - Public imports: `cutlass.cute.basic_copy_if`
- `cutlass.cute.algorithm.autovec_copy(src: Tensor, dst: Tensor, *, l1c_evict_priority: CacheEvictionPriority=CacheEvictionPriority.EVICT_NORMAL, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 304
  - Public imports: `cutlass.cute.autovec_copy`
- `cutlass.cute.algorithm.copy(atom: CopyAtom, src: Union[Tensor, List[Tensor], Tuple[Tensor, ...]], dst: Union[Tensor, List[Tensor], Tuple[Tensor, ...]], *, pred: Optional[Tensor]=None, unroll_factor: Optional[int]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> None` — function, line 453
  - Public imports: `cutlass.cute.copy`
- `cutlass.cute.algorithm.prefetch(atom: CopyAtom, src: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 619
  - Public imports: `cutlass.cute.prefetch`

### `atom.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.atom.Trait.__init__(value: ir.Value)` — constructor, line 91
- `cutlass.cute.atom.Trait.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 94
- `cutlass.cute.atom.Trait.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'Trait'` — dunder method, line 97
- `cutlass.cute.atom.Trait.set(self, field: Any, value: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 100
- `cutlass.cute.atom.Trait.get(self, field: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 112
- `cutlass.cute.atom.Trait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> ir.Value` — method, line 123
- `cutlass.cute.atom.Trait.with_(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> 'Trait'` — method, line 132
- `cutlass.cute.atom.make_atom(ty: ir.Type, values: Optional[List[ir.Value]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.OpResult` — function, line 142
  - Public imports: `cutlass.cute.make_atom`
- `cutlass.cute.atom.Atom.__init__(op: Op, trait: Trait)` — constructor, line 176
  - Public imports: `cutlass.cute.Atom.__init__`
- `cutlass.cute.atom.Atom.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 180
  - Public imports: `cutlass.cute.Atom.__extract_mlir_values__`
- `cutlass.cute.atom.Atom.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'Atom'` — dunder method, line 183
  - Public imports: `cutlass.cute.Atom.__new_from_mlir_values__`
- `cutlass.cute.atom.Atom.op(self) -> Op` — method, line 192
  - Public imports: `cutlass.cute.Atom.op`
- `cutlass.cute.atom.Atom.type(self) -> ir.Type` — method, line 196
  - Public imports: `cutlass.cute.Atom.type`
- `cutlass.cute.atom.Atom.set(self, modifier: Any, value: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 200
  - Public imports: `cutlass.cute.Atom.set`
- `cutlass.cute.atom.Atom.get(self, field: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 227
  - Public imports: `cutlass.cute.Atom.get`
- `cutlass.cute.atom.Atom.with_(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> 'Atom'` — method, line 251
  - Public imports: `cutlass.cute.Atom.with_`
- `cutlass.cute.atom.MmaAtom.__str__(self) -> str; operator str()` — dunder method, line 294
  - Public imports: `cutlass.cute.MmaAtom.__str__`
- `cutlass.cute.atom.MmaAtom.thr_id(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method, line 309
  - Public imports: `cutlass.cute.MmaAtom.thr_id`
- `cutlass.cute.atom.MmaAtom.shape_mnk(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Shape` — method, line 319
  - Public imports: `cutlass.cute.MmaAtom.shape_mnk`
- `cutlass.cute.atom.MmaAtom.tv_layout_A(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method, line 329
  - Public imports: `cutlass.cute.MmaAtom.tv_layout_A`
- `cutlass.cute.atom.MmaAtom.tv_layout_B(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method, line 339
  - Public imports: `cutlass.cute.MmaAtom.tv_layout_B`
- `cutlass.cute.atom.MmaAtom.tv_layout_C(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method, line 349
  - Public imports: `cutlass.cute.MmaAtom.tv_layout_C`
- `cutlass.cute.atom.MmaAtom.make_fragment_A(self, input: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.OpResult` — method, line 362
  - Public imports: `cutlass.cute.MmaAtom.make_fragment_A`
- `cutlass.cute.atom.MmaAtom.make_fragment_B(self, input: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.OpResult` — method, line 381
  - Public imports: `cutlass.cute.MmaAtom.make_fragment_B`
- `cutlass.cute.atom.MmaAtom.make_fragment_C(self, input: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.OpResult` — method, line 399
  - Public imports: `cutlass.cute.MmaAtom.make_fragment_C`
- `cutlass.cute.atom.TiledMma.__str__(self) -> str; operator str()` — dunder method, line 421
  - Public imports: `cutlass.cute.TiledMma.__str__`
- `cutlass.cute.atom.TiledMma.tv_layout_A_tiled(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method, line 439
  - Public imports: `cutlass.cute.TiledMma.tv_layout_A_tiled`
- `cutlass.cute.atom.TiledMma.tv_layout_B_tiled(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method, line 449
  - Public imports: `cutlass.cute.TiledMma.tv_layout_B_tiled`
- `cutlass.cute.atom.TiledMma.tv_layout_C_tiled(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method, line 459
  - Public imports: `cutlass.cute.TiledMma.tv_layout_C_tiled`
- `cutlass.cute.atom.TiledMma.permutation_mnk(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tile` — method, line 469
  - Public imports: `cutlass.cute.TiledMma.permutation_mnk`
- `cutlass.cute.atom.TiledMma.thr_layout_vmnk(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method, line 479
  - Public imports: `cutlass.cute.TiledMma.thr_layout_vmnk`
- `cutlass.cute.atom.TiledMma.size(self) -> int` — method, line 488
  - Public imports: `cutlass.cute.TiledMma.size`
- `cutlass.cute.atom.TiledMma.get_tile_size(self, mode_idx: int) -> Shape` — method, line 495
  - Public imports: `cutlass.cute.TiledMma.get_tile_size`
- `cutlass.cute.atom.TiledMma.get_slice(self, thr_idx: Union[int, Int32]) -> 'ThrMma'` — method, line 511
  - Public imports: `cutlass.cute.TiledMma.get_slice`
- `cutlass.cute.atom.TiledMma.partition_shape_A(self, shape_mk: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 536
  - Public imports: `cutlass.cute.TiledMma.partition_shape_A`
- `cutlass.cute.atom.TiledMma.partition_shape_B(self, shape_nk: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 546
  - Public imports: `cutlass.cute.TiledMma.partition_shape_B`
- `cutlass.cute.atom.TiledMma.partition_shape_C(self, shape_mn: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 556
  - Public imports: `cutlass.cute.TiledMma.partition_shape_C`
- `cutlass.cute.atom.TiledMma._thrfrg(self, operand_id: Any, input: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method overload, line 570
  - Public imports: `cutlass.cute.TiledMma._thrfrg`
- `cutlass.cute.atom.TiledMma._thrfrg(self, operand_id: Any, input: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — method overload, line 580
  - Public imports: `cutlass.cute.TiledMma._thrfrg`
- `cutlass.cute.atom.ThrMma.__init__(op: Op, trait: Trait, thr_idx: Union[int, Int32])` — constructor, line 648
  - Public imports: `cutlass.cute.ThrMma.__init__`
- `cutlass.cute.atom.ThrMma.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'ThrMma'` — dunder method, line 652
  - Public imports: `cutlass.cute.ThrMma.__new_from_mlir_values__`
- `cutlass.cute.atom.ThrMma.thr_idx(self) -> Union[int, Int32]` — method, line 658
  - Public imports: `cutlass.cute.ThrMma.thr_idx`
- `cutlass.cute.atom.ThrMma.partition_A(self, input_mk: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — method, line 662
  - Public imports: `cutlass.cute.ThrMma.partition_A`
- `cutlass.cute.atom.ThrMma.partition_B(self, input_nk: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — method, line 680
  - Public imports: `cutlass.cute.ThrMma.partition_B`
- `cutlass.cute.atom.ThrMma.partition_C(self, input_mn: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — method, line 698
  - Public imports: `cutlass.cute.ThrMma.partition_C`
- `cutlass.cute.atom.make_mma_atom(op: MmaOp, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> MmaAtom` — function, line 717
  - Public imports: `cutlass.cute.make_mma_atom`
- `cutlass.cute.atom.make_tiled_mma(op_or_atom: Union[Op, MmaAtom], atom_layout_mnk: Any=(1, 1, 1), permutation_mnk: Any=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> TiledMma` — function, line 740
  - Public imports: `cutlass.cute.make_tiled_mma`
- `cutlass.cute.atom.CopyAtom.__str__(self) -> str; operator str()` — dunder method, line 802
  - Public imports: `cutlass.cute.CopyAtom.__str__`
- `cutlass.cute.atom.CopyAtom.value_type(self) -> Type[Numeric]` — method, line 815
  - Public imports: `cutlass.cute.CopyAtom.value_type`
- `cutlass.cute.atom.CopyAtom.thr_id(self) -> Layout` — method, line 819
  - Public imports: `cutlass.cute.CopyAtom.thr_id`
- `cutlass.cute.atom.CopyAtom.layout_src_tv(self) -> Layout` — method, line 823
  - Public imports: `cutlass.cute.CopyAtom.layout_src_tv`
- `cutlass.cute.atom.CopyAtom.layout_dst_tv(self) -> Layout` — method, line 827
  - Public imports: `cutlass.cute.CopyAtom.layout_dst_tv`
- `cutlass.cute.atom.TiledCopy.__str__(self) -> str; operator str()` — dunder method, line 836
  - Public imports: `cutlass.cute.TiledCopy.__str__`
- `cutlass.cute.atom.TiledCopy.layout_tv_tiled(self) -> Layout` — method, line 852
  - Public imports: `cutlass.cute.TiledCopy.layout_tv_tiled`
- `cutlass.cute.atom.TiledCopy.tiler_mn(self) -> Tile` — method, line 856
  - Public imports: `cutlass.cute.TiledCopy.tiler_mn`
- `cutlass.cute.atom.TiledCopy.layout_src_tv_tiled(self) -> Layout` — method, line 860
  - Public imports: `cutlass.cute.TiledCopy.layout_src_tv_tiled`
- `cutlass.cute.atom.TiledCopy.layout_dst_tv_tiled(self) -> Layout` — method, line 864
  - Public imports: `cutlass.cute.TiledCopy.layout_dst_tv_tiled`
- `cutlass.cute.atom.TiledCopy.size(self) -> int` — method, line 868
  - Public imports: `cutlass.cute.TiledCopy.size`
- `cutlass.cute.atom.TiledCopy.get_slice(self, thr_idx: Union[int, Int32]) -> 'ThrCopy'` — method, line 875
  - Public imports: `cutlass.cute.TiledCopy.get_slice`
- `cutlass.cute.atom.TiledCopy.retile(self, src: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 879
  - Public imports: `cutlass.cute.TiledCopy.retile`
- `cutlass.cute.atom.ThrCopy.__init__(op: Op, trait: Trait, thr_idx: Union[int, Int32])` — constructor, line 899
  - Public imports: `cutlass.cute.ThrCopy.__init__`
- `cutlass.cute.atom.ThrCopy.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'ThrCopy'` — dunder method, line 903
  - Public imports: `cutlass.cute.ThrCopy.__new_from_mlir_values__`
- `cutlass.cute.atom.ThrCopy.thr_idx(self) -> Union[int, Int32]` — method, line 909
  - Public imports: `cutlass.cute.ThrCopy.thr_idx`
- `cutlass.cute.atom.ThrCopy.partition_S(self, src: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — method, line 913
  - Public imports: `cutlass.cute.ThrCopy.partition_S`
- `cutlass.cute.atom.ThrCopy.partition_D(self, dst: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — method, line 930
  - Public imports: `cutlass.cute.ThrCopy.partition_D`
- `cutlass.cute.atom.make_copy_atom(op: CopyOp, copy_internal_type: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> CopyAtom` — function, line 948
  - Public imports: `cutlass.cute.make_copy_atom`
- `cutlass.cute.atom.make_tiled_copy(atom: Any, layout_tv: Any, tiler_mn: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TiledCopy'` — function, line 1008
  - Public imports: `cutlass.cute.make_tiled_copy`
- `cutlass.cute.atom.make_tiled_copy_tv(atom: CopyAtom, thr_layout: Layout, val_layout: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TiledCopy` — function, line 1036
  - Public imports: `cutlass.cute.make_tiled_copy_tv`
- `cutlass.cute.atom.make_cotiled_copy(atom: CopyAtom, atom_layout_tv: Layout, data_layout: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TiledCopy` — function, line 1070
  - Public imports: `cutlass.cute.make_cotiled_copy`
- `cutlass.cute.atom.make_tiled_copy_A(atom: Any, tiled_mma: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TiledCopy'` — function, line 1169
  - Public imports: `cutlass.cute.make_tiled_copy_A`
- `cutlass.cute.atom.make_tiled_copy_B(atom: Any, tiled_mma: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TiledCopy'` — function, line 1201
  - Public imports: `cutlass.cute.make_tiled_copy_B`
- `cutlass.cute.atom.make_tiled_copy_C(atom: Any, tiled_mma: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TiledCopy'` — function, line 1233
  - Public imports: `cutlass.cute.make_tiled_copy_C`
- `cutlass.cute.atom.make_tiled_copy_S(atom: Any, tiled_copy: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TiledCopy'` — function, line 1265
  - Public imports: `cutlass.cute.make_tiled_copy_S`
- `cutlass.cute.atom.make_tiled_copy_D(atom: Any, tiled_copy: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TiledCopy'` — function, line 1293
  - Public imports: `cutlass.cute.make_tiled_copy_D`
- `cutlass.cute.atom.make_tiled_copy_C_atom(atom: CopyAtom, mma: TiledMma, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TiledCopy'` — function, line 1321
  - Public imports: `cutlass.cute.make_tiled_copy_C_atom`
- `cutlass.cute.atom.copy_atom_call(atom: CopyAtom, src: Union[Tensor, List[Tensor], Tuple[Tensor, ...]], dst: Union[Tensor, List[Tensor], Tuple[Tensor, ...]], *, pred: Optional[Tensor]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> None` — function, line 1422
  - Public imports: `cutlass.cute.copy_atom_call`
- `cutlass.cute.atom.mma_atom_call(atom: MmaAtom, d: Tensor, a: Union[Tensor, List[Tensor], Tuple[Tensor, ...]], b: Union[Tensor, List[Tensor], Tuple[Tensor, ...]], c: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> None` — function, line 1529
  - Public imports: `cutlass.cute.mma_atom_call`

### `core.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 1 example file; Abstraction distance: 0 (direct); Stability: public; Blast radius: broad.

- `cutlass.cute.core.IntValue.__init__(v: Any, signed: bool=True, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 399
- `cutlass.cute.core.IntValue.get_typed_value(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method, line 418
- `cutlass.cute.core.IntValue.divisibility(self) -> int` — method, line 437
- `cutlass.cute.core.IntValue.__str__(self) -> str; operator str()` — dunder method, line 444
- `cutlass.cute.core.IntValue.__repr__(self) -> str; operator repr()` — dunder method, line 451
- `cutlass.cute.core.IntValue.pretty_str(self) -> str` — method, line 455
- `cutlass.cute.core.IntValue.__add__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator +; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 484
- `cutlass.cute.core.IntValue.__sub__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator -; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 497
- `cutlass.cute.core.IntValue.__mul__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator *; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 510
- `cutlass.cute.core.IntValue.__floordiv__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator //; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 523
- `cutlass.cute.core.IntValue.__mod__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator %; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 536
- `cutlass.cute.core.IntValue.__radd__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator +; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 549
- `cutlass.cute.core.IntValue.__rsub__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator -; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 562
- `cutlass.cute.core.IntValue.__rmul__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator *; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 575
- `cutlass.cute.core.IntValue.__rfloordiv__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator //; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 588
- `cutlass.cute.core.IntValue.__rmod__(self, other: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'IntValue'; operator %; operand types: other: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 601
- `cutlass.cute.core.Ratio.__init__(numerator: int, denominator: int)` — constructor, line 627
  - Public imports: `cutlass.cute.Ratio.__init__`
- `cutlass.cute.core.Ratio.is_integral(self) -> bool` — method, line 634
  - Public imports: `cutlass.cute.Ratio.is_integral`
- `cutlass.cute.core.Ratio.reduced(self) -> 'Ratio'` — method, line 642
  - Public imports: `cutlass.cute.Ratio.reduced`
- `cutlass.cute.core.Ratio.__mul__(self, other: Union['Ratio', int]) -> 'Ratio'; operator *; operand types: other: Union['Ratio', int]` — dunder method, line 651
  - Public imports: `cutlass.cute.Ratio.__mul__`
- `cutlass.cute.core.Ratio.__rmul__(self, other: Union['Ratio', int]) -> 'Ratio'; operator *; operand types: other: Union['Ratio', int]` — dunder method, line 670
  - Public imports: `cutlass.cute.Ratio.__rmul__`
- `cutlass.cute.core.Ratio.__str__(self) -> str; operator str()` — dunder method, line 680
  - Public imports: `cutlass.cute.Ratio.__str__`
- `cutlass.cute.core.Ratio.to(self, dtype: type) -> ir.Value` — method, line 688
  - Public imports: `cutlass.cute.Ratio.to`
- `cutlass.cute.core.ScaledBasis.__init__(value: Any, mode: Union[int, List[int]])` — constructor, line 745
  - Public imports: `cutlass.cute.ScaledBasis.__init__`
- `cutlass.cute.core.ScaledBasis.is_static(self) -> bool` — method, line 755
  - Public imports: `cutlass.cute.ScaledBasis.is_static`
- `cutlass.cute.core.ScaledBasis.to(self, dtype: type, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 764
  - Public imports: `cutlass.cute.ScaledBasis.to`
- `cutlass.cute.core.ScaledBasis.__str__(self) -> str; operator str()` — dunder method, line 800
  - Public imports: `cutlass.cute.ScaledBasis.__str__`
- `cutlass.cute.core.ScaledBasis.__hash__(self) -> int; operator hash()` — dunder method, line 803
  - Public imports: `cutlass.cute.ScaledBasis.__hash__`
- `cutlass.cute.core.ScaledBasis.value(self) -> Any` — method, line 807
  - Public imports: `cutlass.cute.ScaledBasis.value`
- `cutlass.cute.core.ScaledBasis.mode(self) -> List[int]` — method, line 815
  - Public imports: `cutlass.cute.ScaledBasis.mode`
- `cutlass.cute.core.ScaledBasis.__eq__(self, other: object) -> bool; operator ==; operand types: other: object` — dunder method, line 823
  - Public imports: `cutlass.cute.ScaledBasis.__eq__`
- `cutlass.cute.core.ScaledBasis.__rmul__(self, scale: Union[Int, ir.Value, Ratio], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ScaledBasis'; operator *; operand types: scale: Union[Int, ir.Value, Ratio], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 829
  - Public imports: `cutlass.cute.ScaledBasis.__rmul__`
- `cutlass.cute.core.ScaledBasis.__mul__(self, scale: Union[Int, ir.Value, Ratio], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ScaledBasis'; operator *; operand types: scale: Union[Int, ir.Value, Ratio], loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 878
  - Public imports: `cutlass.cute.ScaledBasis.__mul__`
- `cutlass.cute.core.ScaledBasis.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 903
  - Public imports: `cutlass.cute.ScaledBasis.__extract_mlir_values__`
- `cutlass.cute.core.E(mode: Union[int, List[int]]) -> Union[ScaledBasis, int]` — function, line 911
  - Public imports: `cutlass.cute.E`
- `cutlass.cute.core.get_divisibility(x: Int) -> int` — function, line 948
  - Public imports: `cutlass.cute.get_divisibility`
- `cutlass.cute.core.basis_value(e: Union[ScaledBasis, Any]) -> Union[Int, ir.Value, Ratio]` — function, line 961
  - Public imports: `cutlass.cute.basis_value`
- `cutlass.cute.core.basis_get(basis: Union[ScaledBasis, Numeric, int], t: Union[XTuple, Layout, ComposedLayout], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[XTuple, Layout, ComposedLayout]` — function, line 988
  - Public imports: `cutlass.cute.basis_get`
- `cutlass.cute.core.Swizzle.__str__(self) -> str; operator str()` — dunder method, line 1065
  - Public imports: `cutlass.cute.Swizzle.__str__`
- `cutlass.cute.core.Swizzle.__eq__(self, other: object) -> Union[bool, Boolean]; operator ==; operand types: other: object` — dunder method, line 1069
  - Public imports: `cutlass.cute.Swizzle.__eq__`
- `cutlass.cute.core.Swizzle.num_bits(self) -> int` — method, line 1084
  - Public imports: `cutlass.cute.Swizzle.num_bits`
- `cutlass.cute.core.Swizzle.num_base(self) -> int` — method, line 1091
  - Public imports: `cutlass.cute.Swizzle.num_base`
- `cutlass.cute.core.Swizzle.num_shift(self) -> int` — method, line 1098
  - Public imports: `cutlass.cute.Swizzle.num_shift`
- `cutlass.cute.core.ModeOpDecorator(func: Any) -> Any` — function, line 1861
- `cutlass.cute.core.is_valid_leaf(a: object) -> bool` — function, line 1923
- `cutlass.cute.core.is_static(x: object) -> bool` — function, line 1934
  - Public imports: `cutlass.cute.is_static`
- `cutlass.cute.core.has_underscore(a: XTuple) -> bool` — function, line 1980
  - Public imports: `cutlass.cute.has_underscore`
- `cutlass.cute.core.has_scaled_basis(a: XTuple) -> bool` — function, line 1987
- `cutlass.cute.core.pretty_str(arg: object) -> str` — function, line 2024
  - Public imports: `cutlass.cute.pretty_str`
- `cutlass.cute.core.printf(*args: Any, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, end: str='\n') -> None` — function, line 2040
  - Public imports: `cutlass.cute.printf`
- `cutlass.cute.core.front(input: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — function, line 2142
  - Public imports: `cutlass.cute.front`
- `cutlass.cute.core.is_major(mode: Union[int, List[int]], stride: Stride, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> bool` — function, line 2171
  - Public imports: `cutlass.cute.is_major`
- `cutlass.cute.core.assume(src: Any, divby: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — function, line 2188
  - Public imports: `cutlass.cute.assume`
- `cutlass.cute.core.make_swizzle(b: int, m: int, s: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Swizzle` — function, line 2221
  - Public imports: `cutlass.cute.make_swizzle`
- `cutlass.cute.core.static(value: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — function, line 2240
  - Public imports: `cutlass.cute.static`
- `cutlass.cute.core.get_leaves(value: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — function, line 2250
  - Public imports: `cutlass.cute.get_leaves`
- `cutlass.cute.core.depth(a: Union[XTuple, Layout, 'ComposedLayout']) -> int` — function, line 2264
  - Public imports: `cutlass.cute.depth`
- `cutlass.cute.core.rank(a: Union[XTuple, Layout, 'ComposedLayout'], mode: List[int]=[]) -> int` — function, line 2297
  - Public imports: `cutlass.cute.rank`
- `cutlass.cute.core.is_congruent(a: Union[XTuple, Layout, ComposedLayout, Tensor], b: Union[XTuple, Layout, ComposedLayout, Tensor]) -> bool` — function, line 2331
  - Public imports: `cutlass.cute.is_congruent`
- `cutlass.cute.core.is_weakly_congruent(a: Union[XTuple, Layout, ComposedLayout, Tensor], b: Union[XTuple, Layout, ComposedLayout, Tensor]) -> bool` — function, line 2366
  - Public imports: `cutlass.cute.is_weakly_congruent`
- `cutlass.cute.core.get(input: Layout, mode: Any=..., *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 2405
  - Public imports: `cutlass.cute.get`
- `cutlass.cute.core.get(input: ComposedLayout, mode: Any=..., *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 2413
  - Public imports: `cutlass.cute.get`
- `cutlass.cute.core.get(input: XTuple, mode: Any=..., *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> XTuple` — overload, line 2421
  - Public imports: `cutlass.cute.get`
- `cutlass.cute.core.get(input: Any, mode: List[int]=[], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — function, line 2431
  - Public imports: `cutlass.cute.get`
- `cutlass.cute.core.select(input: Layout, mode: Any=..., *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 2495
  - Public imports: `cutlass.cute.select`
- `cutlass.cute.core.select(input: ComposedLayout, mode: Any=..., *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 2503
  - Public imports: `cutlass.cute.select`
- `cutlass.cute.core.select(input: XTuple, mode: Any=..., *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> XTuple` — overload, line 2511
  - Public imports: `cutlass.cute.select`
- `cutlass.cute.core.select(input: Any, mode: List[int]=[], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — function, line 2522
  - Public imports: `cutlass.cute.select`
- `cutlass.cute.core.group_modes(input: Layout, begin: int, end: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 2576
  - Public imports: `cutlass.cute.group_modes`
- `cutlass.cute.core.group_modes(input: ComposedLayout, begin: int, end: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 2585
  - Public imports: `cutlass.cute.group_modes`
- `cutlass.cute.core.group_modes(input: Tensor, begin: int, end: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 2594
  - Public imports: `cutlass.cute.group_modes`
- `cutlass.cute.core.group_modes(input: XTuple, begin: int, end: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> XTuple` — overload, line 2603
  - Public imports: `cutlass.cute.group_modes`
- `cutlass.cute.core.group_modes(input: Union[Layout, ComposedLayout, Tensor, XTuple], begin: int, end: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout, Tensor, XTuple]` — function, line 2614
  - Public imports: `cutlass.cute.group_modes`
- `cutlass.cute.core.slice_(src: Layout, coord: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 2680
  - Public imports: `cutlass.cute.slice_`
- `cutlass.cute.core.slice_(src: _ComposedLayout, coord: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> _ComposedLayout` — overload, line 2688
  - Public imports: `cutlass.cute.slice_`
- `cutlass.cute.core.slice_(src: Tensor, coord: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 2696
  - Public imports: `cutlass.cute.slice_`
- `cutlass.cute.core.slice_(src: XTuple, coord: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> XTuple` — overload, line 2704
  - Public imports: `cutlass.cute.slice_`
- `cutlass.cute.core.slice_(src: Union[Layout, _ComposedLayout, Tensor, XTuple], coord: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, _ComposedLayout, Tensor, XTuple]` — function, line 2714
  - Public imports: `cutlass.cute.slice_`
- `cutlass.cute.core.dice(src: Layout, dicer: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 2800
  - Public imports: `cutlass.cute.dice`
- `cutlass.cute.core.dice(src: ComposedLayout, dicer: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 2808
  - Public imports: `cutlass.cute.dice`
- `cutlass.cute.core.dice(src: XTuple, dicer: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> XTuple` — overload, line 2816
  - Public imports: `cutlass.cute.dice`
- `cutlass.cute.core.dice(src: Union[Layout, ComposedLayout, XTuple], dicer: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout, XTuple]` — function, line 2827
  - Public imports: `cutlass.cute.dice`
- `cutlass.cute.core.prepend(input: Layout, elem: Layout, up_to_rank: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 2942
  - Public imports: `cutlass.cute.prepend`
- `cutlass.cute.core.prepend(input: ComposedLayout, elem: Layout, up_to_rank: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 2951
  - Public imports: `cutlass.cute.prepend`
- `cutlass.cute.core.prepend(input: XTuple, elem: XTuple, up_to_rank: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> XTuple` — overload, line 2960
  - Public imports: `cutlass.cute.prepend`
- `cutlass.cute.core.prepend(input: Union[Layout, ComposedLayout, XTuple], elem: Any, up_to_rank: Union[None, int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout, XTuple]` — function, line 2971
  - Public imports: `cutlass.cute.prepend`
- `cutlass.cute.core.append(input: Layout, elem: Layout, up_to_rank: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 3019
  - Public imports: `cutlass.cute.append`
- `cutlass.cute.core.append(input: ComposedLayout, elem: Layout, up_to_rank: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 3028
  - Public imports: `cutlass.cute.append`
- `cutlass.cute.core.append(input: XTuple, elem: XTuple, up_to_rank: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> XTuple` — overload, line 3037
  - Public imports: `cutlass.cute.append`
- `cutlass.cute.core.append(input: Union[Layout, ComposedLayout, XTuple], elem: Any, up_to_rank: Union[None, int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout, XTuple]` — function, line 3048
  - Public imports: `cutlass.cute.append`
- `cutlass.cute.core.prepend_ones(t: Tensor, up_to_rank: Union[None, int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 3102
  - Public imports: `cutlass.cute.prepend_ones`
- `cutlass.cute.core.append_ones(t: Layout, up_to_rank: Union[None, int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 3117
  - Public imports: `cutlass.cute.append_ones`
- `cutlass.cute.core.append_ones(t: Tensor, up_to_rank: Union[None, int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 3127
  - Public imports: `cutlass.cute.append_ones`
- `cutlass.cute.core.append_ones(t: Union[Layout, Tensor], up_to_rank: Union[None, int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, Tensor]` — function, line 3137
  - Public imports: `cutlass.cute.append_ones`
- `cutlass.cute.core.repeat_as_tuple(x: Any, n: int) -> tuple` — function, line 3156
  - Public imports: `cutlass.cute.repeat_as_tuple`
- `cutlass.cute.core.repeat(x: Any, n: int) -> Any` — function, line 3182
  - Public imports: `cutlass.cute.repeat`
- `cutlass.cute.core.repeat_like(x: Any, target: Any) -> Any` — function, line 3210
  - Public imports: `cutlass.cute.repeat_like`
- `cutlass.cute.core.flatten(a: Layout) -> Layout` — overload, line 3241
  - Public imports: `cutlass.cute.flatten`
- `cutlass.cute.core.flatten(a: Tensor) -> Tensor` — overload, line 3245
  - Public imports: `cutlass.cute.flatten`
- `cutlass.cute.core.flatten(a: XTuple) -> XTuple` — overload, line 3247
  - Public imports: `cutlass.cute.flatten`
- `cutlass.cute.core.flatten(a: Union[Layout, Tensor, XTuple]) -> Union[Layout, Tensor, XTuple]` — function, line 3250
  - Public imports: `cutlass.cute.flatten`
- `cutlass.cute.core.filter_zeros(input: Layout, *, target_profile: Optional[Stride]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 3287
  - Public imports: `cutlass.cute.filter_zeros`
- `cutlass.cute.core.filter_zeros(input: Tensor, *, target_profile: Optional[Stride]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 3295
  - Public imports: `cutlass.cute.filter_zeros`
- `cutlass.cute.core.filter_zeros(input: Union[Layout, Tensor], *, target_profile: Optional[Stride]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, Tensor]` — function, line 3305
  - Public imports: `cutlass.cute.filter_zeros`
- `cutlass.cute.core.filter(input: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 3343
  - Public imports: `cutlass.cute.filter`
- `cutlass.cute.core.filter(input: ComposedLayout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 3350
  - Public imports: `cutlass.cute.filter`
- `cutlass.cute.core.filter(input: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 3357
  - Public imports: `cutlass.cute.filter`
- `cutlass.cute.core.filter(input: Union[Layout, ComposedLayout, Tensor], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout, Tensor]` — function, line 3366
  - Public imports: `cutlass.cute.filter`
- `cutlass.cute.core.size(a: Union[IntTuple, Shape, Layout, ComposedLayout, Tensor], mode: List[int]=[], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int` — function, line 3403
  - Public imports: `cutlass.cute.size`
- `cutlass.cute.core.shape_div(lhs: Shape, rhs: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Shape` — function, line 3449
  - Public imports: `cutlass.cute.shape_div`
- `cutlass.cute.core.ceil_div(input: Shape, tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Shape` — function, line 3478
  - Public imports: `cutlass.cute.ceil_div`
- `cutlass.cute.core.round_up(a: IntTuple, b: IntTuple) -> IntTuple` — function, line 3521
  - Public imports: `cutlass.cute.round_up`
- `cutlass.cute.core.make_layout(shape: Shape, *, stride: Union[Stride, None]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — function, line 3553
  - Public imports: `cutlass.cute.make_layout`
- `cutlass.cute.core.make_identity_layout(shape: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — function, line 3622
  - Public imports: `cutlass.cute.make_identity_layout`
- `cutlass.cute.core.make_ordered_layout(shape: Shape, order: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — function, line 3663
  - Public imports: `cutlass.cute.make_ordered_layout`
- `cutlass.cute.core.make_layout_like(input: Union[Layout, Tensor], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — function, line 3712
  - Public imports: `cutlass.cute.make_layout_like`
- `cutlass.cute.core.make_composed_layout(inner: Any, offset: IntTuple, outer: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — function, line 3807
  - Public imports: `cutlass.cute.make_composed_layout`
- `cutlass.cute.core.cosize(a: Union[Layout, ComposedLayout, Tensor], mode: List[int]=[], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int` — function, line 3867
  - Public imports: `cutlass.cute.cosize`
- `cutlass.cute.core.size_in_bytes(dtype: Union[Type[Numeric],], layout: Union[Layout, ComposedLayout, None], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int` — function, line 3918
  - Public imports: `cutlass.cute.size_in_bytes`
- `cutlass.cute.core.coalesce(input: Union[Layout, ComposedLayout, Tensor], *, target_profile: Optional[Coord]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout, Tensor]` — function, line 3971
  - Public imports: `cutlass.cute.coalesce`
- `cutlass.cute.core.crd2idx(coord: Coord, layout: Union[Layout, ComposedLayout, tuple, int], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int` — function, line 3989
  - Public imports: `cutlass.cute.crd2idx`
- `cutlass.cute.core.idx2crd(idx: Int, shape: Int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int` — overload, line 4040
  - Public imports: `cutlass.cute.idx2crd`
- `cutlass.cute.core.idx2crd(idx: IntTuple, shape: Tuple, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple` — overload, line 4050
  - Public imports: `cutlass.cute.idx2crd`
- `cutlass.cute.core.idx2crd(idx: IntTuple, shape: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> IntTuple` — function, line 4060
  - Public imports: `cutlass.cute.idx2crd`
- `cutlass.cute.core.increment_coord(coord: Coord, shape: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Coord` — function, line 4108
  - Public imports: `cutlass.cute.increment_coord`
- `cutlass.cute.core.recast_layout(new_type_bits: int, old_type_bits: int, src_layout: Union[Layout, ComposedLayout], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 4157
  - Public imports: `cutlass.cute.recast_layout`
- `cutlass.cute.core.slice_and_offset(coord: Coord, src: Union[Layout, ComposedLayout], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> tuple` — function, line 4215
  - Public imports: `cutlass.cute.slice_and_offset`
- `cutlass.cute.core.shape(input: Union[Shape, Tensor, Layout, Tile], *, mode: Optional[int]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Shape` — function, line 4229
  - Public imports: `cutlass.cute.shape`
- `cutlass.cute.core.recast_ptr(ptr: Pointer, swizzle_: Optional[Swizzle]=None, dtype: Optional[Type[Numeric]]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Pointer` — function, line 4287
  - Public imports: `cutlass.cute.recast_ptr`
- `cutlass.cute.core.make_ptr(dtype: Union[Type[Numeric], None], value: Union[int, Integer, ir.Value], mem_space: Optional[AddressSpace]=None, *, assumed_align: Optional[int]=None, swizzle_: Optional[Swizzle]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Pointer` — function, line 4308
  - Public imports: `cutlass.cute.make_ptr`
- `cutlass.cute.core.composition(lhs: Layout, rhs: Union[Layout, Shape, Tile], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4375
  - Public imports: `cutlass.cute.composition`
- `cutlass.cute.core.composition(lhs: ComposedLayout, rhs: Union[Layout, Shape, Tile], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 4383
  - Public imports: `cutlass.cute.composition`
- `cutlass.cute.core.composition(lhs: Tensor, rhs: Union[Layout, Shape, Tile], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 4391
  - Public imports: `cutlass.cute.composition`
- `cutlass.cute.core.composition(lhs: Union[Layout, ComposedLayout, Tensor], rhs: Union[Layout, Shape, Tile], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout, Tensor]` — function, line 4401
  - Public imports: `cutlass.cute.composition`
- `cutlass.cute.core.complement(input: Layout, cotarget: Union[Layout, Shape], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — function, line 4462
  - Public imports: `cutlass.cute.complement`
- `cutlass.cute.core.right_inverse(input: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — function, line 4511
  - Public imports: `cutlass.cute.right_inverse`
- `cutlass.cute.core.left_inverse(input: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — function, line 4524
  - Public imports: `cutlass.cute.left_inverse`
- `cutlass.cute.core.logical_product(block: Layout, tiler: Tile, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4537
  - Public imports: `cutlass.cute.logical_product`
- `cutlass.cute.core.logical_product(block: ComposedLayout, tiler: Tile, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 4545
  - Public imports: `cutlass.cute.logical_product`
- `cutlass.cute.core.logical_product(block: Union[Layout, ComposedLayout], tiler: Tile, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 4555
  - Public imports: `cutlass.cute.logical_product`
- `cutlass.cute.core.zipped_product(block: Layout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4588
  - Public imports: `cutlass.cute.zipped_product`
- `cutlass.cute.core.zipped_product(block: ComposedLayout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 4596
  - Public imports: `cutlass.cute.zipped_product`
- `cutlass.cute.core.zipped_product(block: Union[Layout, ComposedLayout], tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 4606
  - Public imports: `cutlass.cute.zipped_product`
- `cutlass.cute.core.tiled_product(block: Layout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4620
  - Public imports: `cutlass.cute.tiled_product`
- `cutlass.cute.core.tiled_product(block: ComposedLayout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 4628
  - Public imports: `cutlass.cute.tiled_product`
- `cutlass.cute.core.tiled_product(block: Union[Layout, ComposedLayout], tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 4638
  - Public imports: `cutlass.cute.tiled_product`
- `cutlass.cute.core.flat_product(block: Layout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4652
  - Public imports: `cutlass.cute.flat_product`
- `cutlass.cute.core.flat_product(block: ComposedLayout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 4660
  - Public imports: `cutlass.cute.flat_product`
- `cutlass.cute.core.flat_product(block: Union[Layout, ComposedLayout], tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 4670
  - Public imports: `cutlass.cute.flat_product`
- `cutlass.cute.core.raked_product(block: Layout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4684
  - Public imports: `cutlass.cute.raked_product`
- `cutlass.cute.core.raked_product(block: ComposedLayout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 4692
  - Public imports: `cutlass.cute.raked_product`
- `cutlass.cute.core.raked_product(block: Union[Layout, ComposedLayout], tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 4702
  - Public imports: `cutlass.cute.raked_product`
- `cutlass.cute.core.blocked_product(block: Layout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4716
  - Public imports: `cutlass.cute.blocked_product`
- `cutlass.cute.core.blocked_product(block: ComposedLayout, tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 4724
  - Public imports: `cutlass.cute.blocked_product`
- `cutlass.cute.core.blocked_product(block: Union[Layout, ComposedLayout], tiler: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 4734
  - Public imports: `cutlass.cute.blocked_product`
- `cutlass.cute.core.logical_divide(target: Layout, tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4748
  - Public imports: `cutlass.cute.logical_divide`
- `cutlass.cute.core.logical_divide(target: Tensor, tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 4756
  - Public imports: `cutlass.cute.logical_divide`
- `cutlass.cute.core.logical_divide(target: Union[Layout, Tensor], tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, Tensor]` — function, line 4766
  - Public imports: `cutlass.cute.logical_divide`
- `cutlass.cute.core.zipped_divide(target: Layout, tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4781
  - Public imports: `cutlass.cute.zipped_divide`
- `cutlass.cute.core.zipped_divide(target: Tensor, tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 4789
  - Public imports: `cutlass.cute.zipped_divide`
- `cutlass.cute.core.zipped_divide(target: Union[Layout, Tensor], tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, Tensor]` — function, line 4799
  - Public imports: `cutlass.cute.zipped_divide`
- `cutlass.cute.core.tiled_divide(target: Layout, tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4848
  - Public imports: `cutlass.cute.tiled_divide`
- `cutlass.cute.core.tiled_divide(target: Tensor, tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 4856
  - Public imports: `cutlass.cute.tiled_divide`
- `cutlass.cute.core.tiled_divide(target: Union[Layout, Tensor], tiler: Tiler, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, Tensor]` — function, line 4866
  - Public imports: `cutlass.cute.tiled_divide`
- `cutlass.cute.core.flat_divide(target: Layout, tiler: Tile, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4881
  - Public imports: `cutlass.cute.flat_divide`
- `cutlass.cute.core.flat_divide(target: Tensor, tiler: Tile, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 4889
  - Public imports: `cutlass.cute.flat_divide`
- `cutlass.cute.core.flat_divide(target: Union[Layout, Tensor], tiler: Tile, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, Tensor]` — function, line 4899
  - Public imports: `cutlass.cute.flat_divide`
- `cutlass.cute.core.max_common_layout(a: Union[Layout, Tensor], b: Union[Layout, Tensor], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — function, line 4919
  - Public imports: `cutlass.cute.max_common_layout`
- `cutlass.cute.core.max_common_vector(a: Union[Layout, Tensor], b: Union[Layout, Tensor], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> int` — function, line 4946
  - Public imports: `cutlass.cute.max_common_vector`
- `cutlass.cute.core.tile_to_shape(atom: Layout, trg_shape: Shape, order: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 4973
  - Public imports: `cutlass.cute.tile_to_shape`
- `cutlass.cute.core.tile_to_shape(atom: ComposedLayout, trg_shape: Shape, order: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 4982
  - Public imports: `cutlass.cute.tile_to_shape`
- `cutlass.cute.core.tile_to_shape(atom: Union[Layout, ComposedLayout], trg_shape: Shape, order: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 4993
  - Public imports: `cutlass.cute.tile_to_shape`
- `cutlass.cute.core.local_partition(target: Tensor, tiler: Union[Layout, Shape], index: Union[int, Numeric], proj: XTuple=1, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 5011
  - Public imports: `cutlass.cute.local_partition`
- `cutlass.cute.core.local_tile(input: Tensor, tiler: Tiler, coord: Coord, proj: XTuple=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 5037
  - Public imports: `cutlass.cute.local_tile`
- `cutlass.cute.core.make_layout_image_mask(lay: Layout, coord: Coord, mode: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int16` — function, line 5130
  - Public imports: `cutlass.cute.make_layout_image_mask`
- `cutlass.cute.core.leading_dim(shape: Shape, stride: Stride) -> Union[int, Tuple[int, ...], None]` — function, line 5176
  - Public imports: `cutlass.cute.leading_dim`
- `cutlass.cute.core.make_layout_tv(thr_layout: Layout, val_layout: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Shape, Layout]` — function, line 5211
  - Public imports: `cutlass.cute.make_layout_tv`
- `cutlass.cute.core.get_nonswizzle_portion(layout: Union[Layout, ComposedLayout], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 5297
  - Public imports: `cutlass.cute.get_nonswizzle_portion`
- `cutlass.cute.core.get_swizzle_portion(layout: Union[Layout, ComposedLayout], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Swizzle` — function, line 5330
  - Public imports: `cutlass.cute.get_swizzle_portion`
- `cutlass.cute.core.nullspace(layout: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — function, line 5368
  - Public imports: `cutlass.cute.nullspace`
- `cutlass.cute.core.struct.__init__(cls: type)` — constructor, line 5809
  - Public imports: `cutlass.cute.struct.__init__`
- `cutlass.cute.core.struct.__call__(self, base: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any; operator (); operand types: base: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 5892
  - Public imports: `cutlass.cute.struct.__call__`
- `cutlass.cute.core.struct.size_in_bytes(self) -> int` — method, line 5935
  - Public imports: `cutlass.cute.struct.size_in_bytes`
- `cutlass.cute.core.struct.__sizeof__(self) -> int` — dunder method, line 5944
  - Public imports: `cutlass.cute.struct.__sizeof__`
- `cutlass.cute.core.struct.__alignof__(self) -> int` — dunder method, line 5948
  - Public imports: `cutlass.cute.struct.__alignof__`
- `cutlass.cute.core.struct.align_offset(offset: Any, align: int) -> Any` — method, line 5953
  - Public imports: `cutlass.cute.struct.align_offset`
- `cutlass.cute.core.union.__init__(cls: type)` — constructor, line 6019
  - Public imports: `cutlass.cute.union.__init__`
- `cutlass.cute.core.union.__call__(self, base: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any; operator (); operand types: base: Any, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 6091
  - Public imports: `cutlass.cute.union.__call__`
- `cutlass.cute.core.union.__setattr__(self, name: str, value: Any) -> None` — dunder method, line 6132
  - Public imports: `cutlass.cute.union.__setattr__`
- `cutlass.cute.core.union.size_in_bytes(self) -> int` — method, line 6134
  - Public imports: `cutlass.cute.union.size_in_bytes`
- `cutlass.cute.core.union.__sizeof__(self) -> int` — dunder method, line 6142
  - Public imports: `cutlass.cute.union.__sizeof__`
- `cutlass.cute.core.union.__alignof__(self) -> int` — dunder method, line 6150
  - Public imports: `cutlass.cute.union.__alignof__`
- `cutlass.cute.core.FastDivmodDivisor.__init__(divisor: Integer, is_power_of_2: Optional[bool]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 6197
  - Public imports: `cutlass.cute.FastDivmodDivisor.__init__`
- `cutlass.cute.core.FastDivmodDivisor.__rdivmod__(self, dividend: Integer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Integer, Integer]; operator divmod(); operand types: dividend: Integer, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 6233
  - Public imports: `cutlass.cute.FastDivmodDivisor.__rdivmod__`
- `cutlass.cute.core.FastDivmodDivisor.__rfloordiv__(self, dividend: Integer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Integer; operator //; operand types: dividend: Integer, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 6269
  - Public imports: `cutlass.cute.FastDivmodDivisor.__rfloordiv__`
- `cutlass.cute.core.FastDivmodDivisor.__rmod__(self, dividend: Integer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Integer; operator %; operand types: dividend: Integer, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 6289
  - Public imports: `cutlass.cute.FastDivmodDivisor.__rmod__`
- `cutlass.cute.core.FastDivmodDivisor.divisor(self) -> Integer` — method, line 6309
  - Public imports: `cutlass.cute.FastDivmodDivisor.divisor`
- `cutlass.cute.core.FastDivmodDivisor.divisor(self, value: Integer) -> None` — method, line 6333
  - Public imports: `cutlass.cute.FastDivmodDivisor.divisor`
- `cutlass.cute.core.FastDivmodDivisor.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 6345
  - Public imports: `cutlass.cute.FastDivmodDivisor.__extract_mlir_values__`
- `cutlass.cute.core.FastDivmodDivisor.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'FastDivmodDivisor'` — dunder method, line 6359
  - Public imports: `cutlass.cute.FastDivmodDivisor.__new_from_mlir_values__`
- `cutlass.cute.core.FastDivmodDivisor.__repr__(self) -> str; operator repr()` — dunder method, line 6375
  - Public imports: `cutlass.cute.FastDivmodDivisor.__repr__`
- `cutlass.cute.core.fast_divmod_create_divisor(divisor: Integer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> FastDivmodDivisor` — function, line 6397
  - Public imports: `cutlass.cute.fast_divmod_create_divisor`

### `math.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.math.acos(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 58
  - Public imports: `cutlass.cute.acos`
- `cutlass.cute.math.asin(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 90
  - Public imports: `cutlass.cute.asin`
- `cutlass.cute.math.atan(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 122
  - Public imports: `cutlass.cute.atan`
- `cutlass.cute.math.atan2(a: Union[TensorSSA, Numeric], b: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 154
  - Public imports: `cutlass.cute.atan2`
- `cutlass.cute.math.absf(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 192
  - Public imports: `cutlass.cute.absf`
- `cutlass.cute.math.copysign(a: Union[TensorSSA, Numeric], b: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 224
  - Public imports: `cutlass.cute.copysign`
- `cutlass.cute.math.cos(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 261
  - Public imports: `cutlass.cute.cos`
- `cutlass.cute.math.erf(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 293
  - Public imports: `cutlass.cute.erf`
- `cutlass.cute.math.exp(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 328
  - Public imports: `cutlass.cute.exp`
- `cutlass.cute.math.exp2(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 360
  - Public imports: `cutlass.cute.exp2`
- `cutlass.cute.math.floor(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 392
  - Public imports: `cutlass.cute.floor`
- `cutlass.cute.math.log(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 424
  - Public imports: `cutlass.cute.log`
- `cutlass.cute.math.log2(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 456
  - Public imports: `cutlass.cute.log2`
- `cutlass.cute.math.log10(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 488
  - Public imports: `cutlass.cute.log10`
- `cutlass.cute.math.rsqrt(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 520
  - Public imports: `cutlass.cute.rsqrt`
- `cutlass.cute.math.sin(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 554
  - Public imports: `cutlass.cute.sin`
- `cutlass.cute.math.sqrt(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 586
  - Public imports: `cutlass.cute.sqrt`
- `cutlass.cute.math.tan(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 618
  - Public imports: `cutlass.cute.tan`
- `cutlass.cute.math.tanh(a: Union[TensorSSA, Numeric], fastmath: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[TensorSSA, Numeric]` — function, line 650
  - Public imports: `cutlass.cute.tanh`

### `tensor.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.tensor.make_tensor(iterator: Union[Pointer, IntTuple, ir.Value], layout: Union[Shape, Layout, ComposedLayout], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 689
  - Public imports: `cutlass.cute.make_tensor`
- `cutlass.cute.tensor.make_identity_tensor(shape: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 789
  - Public imports: `cutlass.cute.make_identity_tensor`
- `cutlass.cute.tensor.make_rmem_tensor(layout_or_shape: Union[Layout, Shape], dtype: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 835
  - Public imports: `cutlass.cute.make_rmem_tensor`
- `cutlass.cute.tensor.make_rmem_tensor_like(src: Union[Layout, ComposedLayout, Tensor, 'TensorSSA'], dtype: Optional[Type[Numeric]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 911
  - Public imports: `cutlass.cute.make_rmem_tensor_like`
- `cutlass.cute.tensor.make_fragment_like(src: Tensor, dtype: Optional[Type[Numeric]], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — overload, line 1001
  - Public imports: `cutlass.cute.make_fragment_like`
- `cutlass.cute.tensor.make_fragment_like(src: Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 1009
  - Public imports: `cutlass.cute.make_fragment_like`
- `cutlass.cute.tensor.make_fragment_like(src: ComposedLayout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 1016
  - Public imports: `cutlass.cute.make_fragment_like`
- `cutlass.cute.tensor.make_fragment_like(src: Union[Layout, ComposedLayout, Tensor], dtype: Optional[Type[Numeric]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, Tensor]` — function, line 1025
  - Public imports: `cutlass.cute.make_fragment_like`
- `cutlass.cute.tensor.recast_tensor(src: Tensor, dtype: Type[Numeric], swizzle_: object=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 1048
  - Public imports: `cutlass.cute.recast_tensor`
- `cutlass.cute.tensor.domain_offset(coord: Coord, tensor: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 1106
  - Public imports: `cutlass.cute.domain_offset`
- `cutlass.cute.tensor.print_tensor(tensor: Union[Tensor, 'TensorSSA'], *, verbose: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 1169
  - Public imports: `cutlass.cute.print_tensor`
- `cutlass.cute.tensor.TensorSSA.__init__(value: ir.Value, shape: Shape, dtype: Optional[Type[Numeric]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 1375
  - Public imports: `cutlass.cute.TensorSSA.__init__`
- `cutlass.cute.tensor.TensorSSA.from_vector(value: ir.Value, *, dtype: Optional[Type[Numeric]]=None, shape: Optional[Shape]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'` — method, line 1432
  - Public imports: `cutlass.cute.TensorSSA.from_vector`
- `cutlass.cute.tensor.TensorSSA.to_vector(self, *, force_flatten: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method, line 1477
  - Public imports: `cutlass.cute.TensorSSA.to_vector`
- `cutlass.cute.tensor.TensorSSA.dtype(self) -> Type[Numeric]` — method, line 1501
  - Public imports: `cutlass.cute.TensorSSA.dtype`
- `cutlass.cute.tensor.TensorSSA.element_type(self) -> Type[Numeric]` — method, line 1505
  - Public imports: `cutlass.cute.TensorSSA.element_type`
- `cutlass.cute.tensor.TensorSSA.__extract_mlir_values__(self) -> list` — dunder method, line 1508
  - Public imports: `cutlass.cute.TensorSSA.__extract_mlir_values__`
- `cutlass.cute.tensor.TensorSSA.__new_from_mlir_values__(self, values: list) -> 'TensorSSA'` — dunder method, line 1511
  - Public imports: `cutlass.cute.TensorSSA.__new_from_mlir_values__`
- `cutlass.cute.tensor.TensorSSA.__str__(self) -> str; operator str()` — dunder method, line 1514
  - Public imports: `cutlass.cute.TensorSSA.__str__`
- `cutlass.cute.tensor.TensorSSA.shape(self) -> Shape` — method, line 1518
  - Public imports: `cutlass.cute.TensorSSA.shape`
- `cutlass.cute.tensor.TensorSSA.apply_op(self, op: Callable, other: object, flip: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'` — method, line 1615
  - Public imports: `cutlass.cute.TensorSSA.apply_op`
- `cutlass.cute.tensor.TensorSSA.broadcast_to(self, target_shape: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'` — method, line 1658
  - Public imports: `cutlass.cute.TensorSSA.broadcast_to`
- `cutlass.cute.tensor.TensorSSA.__pow__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator **; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1720
  - Public imports: `cutlass.cute.TensorSSA.__pow__`
- `cutlass.cute.tensor.TensorSSA.__rpow__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator **; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1738
  - Public imports: `cutlass.cute.TensorSSA.__rpow__`
- `cutlass.cute.tensor.TensorSSA.__add__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator +; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1756
  - Public imports: `cutlass.cute.TensorSSA.__add__`
- `cutlass.cute.tensor.TensorSSA.__radd__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator +; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1774
  - Public imports: `cutlass.cute.TensorSSA.__radd__`
- `cutlass.cute.tensor.TensorSSA.__sub__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator -; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1792
  - Public imports: `cutlass.cute.TensorSSA.__sub__`
- `cutlass.cute.tensor.TensorSSA.__rsub__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator -; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1810
  - Public imports: `cutlass.cute.TensorSSA.__rsub__`
- `cutlass.cute.tensor.TensorSSA.__mul__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator *; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1828
  - Public imports: `cutlass.cute.TensorSSA.__mul__`
- `cutlass.cute.tensor.TensorSSA.__rmul__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator *; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1846
  - Public imports: `cutlass.cute.TensorSSA.__rmul__`
- `cutlass.cute.tensor.TensorSSA.__mod__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator %; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1864
  - Public imports: `cutlass.cute.TensorSSA.__mod__`
- `cutlass.cute.tensor.TensorSSA.__rmod__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator %; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1882
  - Public imports: `cutlass.cute.TensorSSA.__rmod__`
- `cutlass.cute.tensor.TensorSSA.__floordiv__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator //; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1900
  - Public imports: `cutlass.cute.TensorSSA.__floordiv__`
- `cutlass.cute.tensor.TensorSSA.__rfloordiv__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator //; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1918
  - Public imports: `cutlass.cute.TensorSSA.__rfloordiv__`
- `cutlass.cute.tensor.TensorSSA.__truediv__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator /; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1936
  - Public imports: `cutlass.cute.TensorSSA.__truediv__`
- `cutlass.cute.tensor.TensorSSA.__rtruediv__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator /; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1954
  - Public imports: `cutlass.cute.TensorSSA.__rtruediv__`
- `cutlass.cute.tensor.TensorSSA.__eq__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator ==; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1972
  - Public imports: `cutlass.cute.TensorSSA.__eq__`
- `cutlass.cute.tensor.TensorSSA.__ne__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator !=; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1990
  - Public imports: `cutlass.cute.TensorSSA.__ne__`
- `cutlass.cute.tensor.TensorSSA.__lt__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator <; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2008
  - Public imports: `cutlass.cute.TensorSSA.__lt__`
- `cutlass.cute.tensor.TensorSSA.__le__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator <=; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2026
  - Public imports: `cutlass.cute.TensorSSA.__le__`
- `cutlass.cute.tensor.TensorSSA.__gt__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator >; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2044
  - Public imports: `cutlass.cute.TensorSSA.__gt__`
- `cutlass.cute.tensor.TensorSSA.__ge__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator >=; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2062
  - Public imports: `cutlass.cute.TensorSSA.__ge__`
- `cutlass.cute.tensor.TensorSSA.__xor__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator ^; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2080
  - Public imports: `cutlass.cute.TensorSSA.__xor__`
- `cutlass.cute.tensor.TensorSSA.__rxor__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator ^; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2098
  - Public imports: `cutlass.cute.TensorSSA.__rxor__`
- `cutlass.cute.tensor.TensorSSA.__or__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator |; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2116
  - Public imports: `cutlass.cute.TensorSSA.__or__`
- `cutlass.cute.tensor.TensorSSA.__ror__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator |; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2134
  - Public imports: `cutlass.cute.TensorSSA.__ror__`
- `cutlass.cute.tensor.TensorSSA.__and__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator &; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2152
  - Public imports: `cutlass.cute.TensorSSA.__and__`
- `cutlass.cute.tensor.TensorSSA.__rand__(self, other: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator &; operand types: other: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2170
  - Public imports: `cutlass.cute.TensorSSA.__rand__`
- `cutlass.cute.tensor.TensorSSA.__neg__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator -; operand types: loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2188
  - Public imports: `cutlass.cute.TensorSSA.__neg__`
- `cutlass.cute.tensor.TensorSSA.__abs__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'; operator abs(); operand types: loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2204
  - Public imports: `cutlass.cute.TensorSSA.__abs__`
- `cutlass.cute.tensor.TensorSSA.reshape(self, shape: Shape, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'` — method, line 2261
  - Public imports: `cutlass.cute.TensorSSA.reshape`
- `cutlass.cute.tensor.TensorSSA.__getitem__(self, crd: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union['TensorSSA', Numeric]; operator []; operand types: crd: Coord, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 2291
  - Public imports: `cutlass.cute.TensorSSA.__getitem__`
- `cutlass.cute.tensor.TensorSSA.to(self, dtype: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'` — method, line 2385
  - Public imports: `cutlass.cute.TensorSSA.to`
- `cutlass.cute.tensor.TensorSSA.bitcast(self, dtype: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'` — method, line 2448
  - Public imports: `cutlass.cute.TensorSSA.bitcast`
- `cutlass.cute.tensor.TensorSSA.ir_value(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'` — method, line 2479
  - Public imports: `cutlass.cute.TensorSSA.ir_value`
- `cutlass.cute.tensor.TensorSSA.ir_value_int8(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method, line 2488
  - Public imports: `cutlass.cute.TensorSSA.ir_value_int8`
- `cutlass.cute.tensor.TensorSSA.reduce(self, op: ReductionOp, init_val: object, reduction_profile: Coord, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union['TensorSSA', ir.Value]` — method, line 2516
  - Public imports: `cutlass.cute.TensorSSA.reduce`
- `cutlass.cute.tensor.full(shape: Shape, fill_value: Union[ir.Value, int, float, bool, Numeric], dtype: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TensorSSA` — function, line 2617
  - Public imports: `cutlass.cute.full`
- `cutlass.cute.tensor.full_like(a: Union[TensorSSA, Tensor], fill_value: object, dtype: Union[None, Type[Numeric]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TensorSSA` — function, line 2654
  - Public imports: `cutlass.cute.full_like`
- `cutlass.cute.tensor.empty_like(a: Union[TensorSSA, Tensor], dtype: Optional[Type[Numeric]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TensorSSA` — function, line 2696
  - Public imports: `cutlass.cute.empty_like`
- `cutlass.cute.tensor.ones_like(a: Union[TensorSSA, Tensor], dtype: Optional[Type[Numeric]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TensorSSA` — function, line 2717
  - Public imports: `cutlass.cute.ones_like`
- `cutlass.cute.tensor.zeros_like(a: Union[TensorSSA, Tensor], dtype: Optional[Type[Numeric]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TensorSSA` — function, line 2738
  - Public imports: `cutlass.cute.zeros_like`
- `cutlass.cute.tensor.where(cond: TensorSSA, x: Union[TensorSSA, Numeric], y: Union[TensorSSA, Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TensorSSA` — function, line 2759
  - Public imports: `cutlass.cute.where`
- `cutlass.cute.tensor.any_(x: TensorSSA, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 2822
  - Public imports: `cutlass.cute.any_`
- `cutlass.cute.tensor.all_(x: TensorSSA, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 2843
  - Public imports: `cutlass.cute.all_`
- `cutlass.cute.tensor.gather(input: Tensor, mode: int, index: TensorSSA, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TensorSSA` — function, line 2864
- `cutlass.cute.tensor.scatter(output: Tensor, mode: int, index: TensorSSA, data: TensorSSA, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 2985

### `tuple.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.tuple.wrap(x: XTuple) -> Tuple[Any, ...]` — function, line 31
  - Public imports: `cutlass.cute.wrap`
- `cutlass.cute.tuple.unwrap(x: XTuple) -> XTuple` — function, line 40
  - Public imports: `cutlass.cute.unwrap`
- `cutlass.cute.tuple.flatten_to_tuple(a: XTuple) -> Tuple[Any, ...]` — function, line 57
  - Public imports: `cutlass.cute.flatten_to_tuple`
- `cutlass.cute.tuple.unflatten(sequence: Union[Tuple[Any, ...], List[Any], Iterable[Any]], profile: XTuple) -> XTuple` — function, line 82
  - Public imports: `cutlass.cute.unflatten`
- `cutlass.cute.tuple.product(a: Union[IntTuple, Shape], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> IntTuple` — function, line 116
  - Public imports: `cutlass.cute.product`
- `cutlass.cute.tuple.product_like(a: IntTuple, target_profile: XTuple, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> IntTuple` — function, line 152
  - Public imports: `cutlass.cute.product_like`
- `cutlass.cute.tuple.product_each(a: IntTuple, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> IntTuple` — function, line 190
  - Public imports: `cutlass.cute.product_each`
- `cutlass.cute.tuple.find_if(t: XTuple, pred_fn: Callable[[XTuple, int], bool], hierarchical: bool=True) -> Union[int, Tuple[int, ...], None]` — function, line 226
  - Public imports: `cutlass.cute.find_if`
- `cutlass.cute.tuple.find(t: XTuple, x: int, hierarchical: bool=True) -> Union[int, Tuple[int, ...], None]` — function, line 304
  - Public imports: `cutlass.cute.find`
- `cutlass.cute.tuple.transform_leaf(f: Callable[..., XTuple], *args: XTuple) -> XTuple` — function, line 330
  - Public imports: `cutlass.cute.transform_leaf`
- `cutlass.cute.tuple.elem_less(lhs: Union[Shape, IntTuple, Coord], rhs: Union[Shape, IntTuple, Coord], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 363
  - Public imports: `cutlass.cute.elem_less`
- `cutlass.cute.tuple.tuple_cat(*tuples: XTuple) -> Tuple[Any, ...]` — function, line 378
  - Public imports: `cutlass.cute.tuple_cat`
- `cutlass.cute.tuple.transform_apply(*args: XTuple, f: Callable[..., XTuple], g: Callable[..., XTuple]) -> XTuple` — function, line 409
  - Public imports: `cutlass.cute.transform_apply`
- `cutlass.cute.tuple.filter_tuple(*args: XTuple, f: Callable[..., Tuple[Any, ...]]) -> Tuple[Any, ...]` — function, line 489
  - Public imports: `cutlass.cute.filter_tuple`

### `typing.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 15 example files; Abstraction distance: 0 (direct); Stability: public; Blast radius: broad.

- `cutlass.cute.typing.SymInt.__init__(width: Literal[32, 64]=32, *, divisibility: int=1, symbol: str | None=None)` — constructor, line 69
  - Public imports: `cutlass.SymInt.__init__`, `cutlass.cute.SymInt.__init__`
- `cutlass.cute.typing.SymInt.__hash__(self) -> int; operator hash()` — dunder method, line 83
  - Public imports: `cutlass.SymInt.__hash__`, `cutlass.cute.SymInt.__hash__`
- `cutlass.cute.typing.SymInt.width(self) -> int` — method, line 87
  - Public imports: `cutlass.SymInt.width`, `cutlass.cute.SymInt.width`
- `cutlass.cute.typing.SymInt.divisibility(self) -> int` — method, line 91
  - Public imports: `cutlass.SymInt.divisibility`, `cutlass.cute.SymInt.divisibility`
- `cutlass.cute.typing.SymInt.symbol(self) -> str | None` — method, line 95
  - Public imports: `cutlass.SymInt.symbol`, `cutlass.cute.SymInt.symbol`
- `cutlass.cute.typing.SymInt.__str__(self) -> str; operator str()` — dunder method, line 98
  - Public imports: `cutlass.SymInt.__str__`, `cutlass.cute.SymInt.__str__`
- `cutlass.cute.typing.SymInt.__repr__(self) -> str; operator repr()` — dunder method, line 105
  - Public imports: `cutlass.SymInt.__repr__`, `cutlass.cute.SymInt.__repr__`
- `cutlass.cute.typing.SymInt.__eq__(self, other: object) -> bool; operator ==; operand types: other: object` — dunder method, line 108
  - Public imports: `cutlass.SymInt.__eq__`, `cutlass.cute.SymInt.__eq__`
- `cutlass.cute.typing.SymInt.__mod__(self, other: int | SymInt) -> SymInt | int; operator %; operand types: other: int | SymInt` — dunder method, line 120
  - Public imports: `cutlass.SymInt.__mod__`, `cutlass.cute.SymInt.__mod__`
- `cutlass.cute.typing.SymInt.__rmod__(self, other: int) -> int; operator %; operand types: other: int` — dunder method, line 138
  - Public imports: `cutlass.SymInt.__rmod__`, `cutlass.cute.SymInt.__rmod__`
- `cutlass.cute.typing.SymInt.__mul__(self, other: int | SymInt) -> SymInt; operator *; operand types: other: int | SymInt` — dunder method, line 144
  - Public imports: `cutlass.SymInt.__mul__`, `cutlass.cute.SymInt.__mul__`
- `cutlass.cute.typing.SymInt.__rmul__(self, other: int | SymInt) -> SymInt; operator *; operand types: other: int | SymInt` — dunder method, line 155
  - Public imports: `cutlass.SymInt.__rmul__`, `cutlass.cute.SymInt.__rmul__`
- `cutlass.cute.typing.SymInt.__c_pointers__(self) -> List[int | None]` — dunder method, line 158
  - Public imports: `cutlass.SymInt.__c_pointers__`, `cutlass.cute.SymInt.__c_pointers__`
- `cutlass.cute.typing.SymInt.__get_mlir_types__(self) -> List[ir.Type]` — dunder method, line 161
  - Public imports: `cutlass.SymInt.__get_mlir_types__`, `cutlass.cute.SymInt.__get_mlir_types__`
- `cutlass.cute.typing.SymInt.__new_from_mlir_values__(self, values: List[ir.Value]) -> SymInt` — dunder method, line 167
  - Public imports: `cutlass.SymInt.__new_from_mlir_values__`, `cutlass.cute.SymInt.__new_from_mlir_values__`
- `cutlass.cute.typing.sym_int(width: Literal[32, 64]=32, *, divisibility: int=1, symbol: str | None=None) -> SymInt` — function, line 178
  - Public imports: `cutlass.cute.sym_int`, `cutlass.sym_int`
- `cutlass.cute.typing.sym_int32(divisibility: int=1, symbol: str | None=None) -> SymInt` — function, line 184
  - Public imports: `cutlass.cute.sym_int32`, `cutlass.sym_int32`
- `cutlass.cute.typing.sym_int64(divisibility: int=1, symbol: str | None=None) -> SymInt` — function, line 188
  - Public imports: `cutlass.cute.sym_int64`, `cutlass.sym_int64`
- `cutlass.cute.typing.Layout.__init__(op_result: ir.Value)` — constructor, line 205
  - Public imports: `cutlass.Layout.__init__`, `cutlass.cute.Layout.__init__`
- `cutlass.cute.typing.Layout.__str__(self) -> str; operator str()` — dunder method, line 208
  - Public imports: `cutlass.Layout.__str__`, `cutlass.cute.Layout.__str__`
- `cutlass.cute.typing.Layout.get_hier_coord(self, idx: Int) -> Coord` — method, line 211
  - Public imports: `cutlass.Layout.get_hier_coord`, `cutlass.cute.Layout.get_hier_coord`
- `cutlass.cute.typing.Layout.shape(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Shape` — method, line 216
  - Public imports: `cutlass.Layout.shape`, `cutlass.cute.Layout.shape`
- `cutlass.cute.typing.Layout.stride(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Stride` — method, line 226
  - Public imports: `cutlass.Layout.stride`, `cutlass.cute.Layout.stride`
- `cutlass.cute.typing.ComposedLayout.type(self) -> ir.Type` — method, line 293
  - Public imports: `cutlass.ComposedLayout.type`, `cutlass.cute.ComposedLayout.type`
- `cutlass.cute.typing.ComposedLayout.is_normal(self) -> bool` — method, line 297
  - Public imports: `cutlass.ComposedLayout.is_normal`, `cutlass.cute.ComposedLayout.is_normal`
- `cutlass.cute.typing.ComposedLayout.inner(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, 'Swizzle']` — method, line 301
  - Public imports: `cutlass.ComposedLayout.inner`, `cutlass.cute.ComposedLayout.inner`
- `cutlass.cute.typing.ComposedLayout.offset(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> IntTuple` — method, line 310
  - Public imports: `cutlass.ComposedLayout.offset`, `cutlass.cute.ComposedLayout.offset`
- `cutlass.cute.typing.ComposedLayout.outer(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — method, line 319
  - Public imports: `cutlass.ComposedLayout.outer`, `cutlass.cute.ComposedLayout.outer`
- `cutlass.cute.typing.ComposedLayout.shape(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Shape` — method, line 328
  - Public imports: `cutlass.ComposedLayout.shape`, `cutlass.cute.ComposedLayout.shape`
- `cutlass.cute.typing.ComposedLayout.__call__(self, coord: Coord, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> IntTuple; operator (); operand types: coord: Coord, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 336
  - Public imports: `cutlass.ComposedLayout.__call__`, `cutlass.cute.ComposedLayout.__call__`
- `cutlass.cute.typing.Pointer.type(self) -> ir.Type` — method, line 360
  - Public imports: `cutlass.Pointer.type`, `cutlass.cute.Pointer.type`
- `cutlass.cute.typing.Pointer.value_type(self) -> Type[Numeric]` — method, line 365
  - Public imports: `cutlass.Pointer.value_type`, `cutlass.cute.Pointer.value_type`
- `cutlass.cute.typing.Pointer.dtype(self) -> Type[Numeric]` — method, line 369
  - Public imports: `cutlass.Pointer.dtype`, `cutlass.cute.Pointer.dtype`
- `cutlass.cute.typing.Pointer.memspace(self) -> AddressSpace` — method, line 374
  - Public imports: `cutlass.Pointer.memspace`, `cutlass.cute.Pointer.memspace`
- `cutlass.cute.typing.Pointer.max_alignment(self) -> int` — method, line 379
  - Public imports: `cutlass.Pointer.max_alignment`, `cutlass.cute.Pointer.max_alignment`
- `cutlass.cute.typing.Pointer.llvm_ptr(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method, line 384
  - Public imports: `cutlass.Pointer.llvm_ptr`, `cutlass.cute.Pointer.llvm_ptr`
- `cutlass.cute.typing.Pointer.toint(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — method, line 393
  - Public imports: `cutlass.Pointer.toint`, `cutlass.cute.Pointer.toint`
- `cutlass.cute.typing.Pointer.align(self, min_align: int) -> 'Pointer'` — method, line 402
  - Public imports: `cutlass.Pointer.align`, `cutlass.cute.Pointer.align`
- `cutlass.cute.typing.Pointer.__add__(self, other: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Pointer'; operator +; operand types: other: int, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 406
  - Public imports: `cutlass.Pointer.__add__`, `cutlass.cute.Pointer.__add__`
- `cutlass.cute.typing.Pointer.__get_mlir_types__(self) -> List[ir.Type]` — dunder method, line 416
  - Public imports: `cutlass.Pointer.__get_mlir_types__`, `cutlass.cute.Pointer.__get_mlir_types__`
- `cutlass.cute.typing.Pointer.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 420
  - Public imports: `cutlass.Pointer.__extract_mlir_values__`, `cutlass.cute.Pointer.__extract_mlir_values__`
- `cutlass.cute.typing.Pointer.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'Pointer'` — dunder method, line 424
  - Public imports: `cutlass.Pointer.__new_from_mlir_values__`, `cutlass.cute.Pointer.__new_from_mlir_values__`
- `cutlass.cute.typing.TypedTensor.__init__(dtype: Type[Numeric], shape: Shape, stride: Stride, memspace: AddressSpace=AddressSpace.generic, assumed_align: int | None=None)` — constructor, line 469
  - Public imports: `cutlass.TypedTensor.__init__`, `cutlass.cute.TypedTensor.__init__`
- `cutlass.cute.typing.TypedTensor.element_type(self) -> Type[Numeric]` — method, line 487
  - Public imports: `cutlass.TypedTensor.element_type`, `cutlass.cute.TypedTensor.element_type`
- `cutlass.cute.typing.TypedTensor.shape(self) -> Shape` — method, line 491
  - Public imports: `cutlass.TypedTensor.shape`, `cutlass.cute.TypedTensor.shape`
- `cutlass.cute.typing.TypedTensor.stride(self) -> Stride` — method, line 495
  - Public imports: `cutlass.TypedTensor.stride`, `cutlass.cute.TypedTensor.stride`
- `cutlass.cute.typing.TypedTensor.memspace(self) -> AddressSpace` — method, line 499
  - Public imports: `cutlass.TypedTensor.memspace`, `cutlass.cute.TypedTensor.memspace`
- `cutlass.cute.typing.TypedTensor.assumed_align(self) -> int | None` — method, line 503
  - Public imports: `cutlass.TypedTensor.assumed_align`, `cutlass.cute.TypedTensor.assumed_align`
- `cutlass.cute.typing.TypedTensor.isinstance(self, other: object) -> bool` — method, line 506
  - Public imports: `cutlass.TypedTensor.isinstance`, `cutlass.cute.TypedTensor.isinstance`
- `cutlass.cute.typing.TypedTensor.mlir_type(self) -> ir.Type` — method, line 513
  - Public imports: `cutlass.TypedTensor.mlir_type`, `cutlass.cute.TypedTensor.mlir_type`
- `cutlass.cute.typing.TypedTensor.__get_mlir_types__(self) -> List[ir.Type]` — dunder method, line 526
  - Public imports: `cutlass.TypedTensor.__get_mlir_types__`, `cutlass.cute.TypedTensor.__get_mlir_types__`
- `cutlass.cute.typing.TypedTensor.__str__(self) -> str; operator str()` — dunder method, line 529
  - Public imports: `cutlass.TypedTensor.__str__`, `cutlass.cute.TypedTensor.__str__`
- `cutlass.cute.typing.Tensor.__class_getitem__(cls, args: tuple) -> TypedTensor` — dunder method, line 597
  - Public imports: `cutlass.Tensor.__class_getitem__`, `cutlass.cute.Tensor.__class_getitem__`
- `cutlass.cute.typing.Tensor.__str__(self) -> str; operator str()` — dunder method, line 601
  - Public imports: `cutlass.Tensor.__str__`, `cutlass.cute.Tensor.__str__`
- `cutlass.cute.typing.Tensor.__getitem__(self, idx: Union[Int, slice, Coord, Tuple]) -> Union['Tensor', ir.Value, IntTuple]; operator []; operand types: idx: Union[Int, slice, Coord, Tuple]` — dunder method, line 604
  - Public imports: `cutlass.Tensor.__getitem__`, `cutlass.cute.Tensor.__getitem__`
- `cutlass.cute.typing.Tensor.__setitem__(self, idx: Union[Int, slice, Coord, Tuple], value: Union[Numeric, ir.Value]) -> None; operator []=; operand types: idx: Union[Int, slice, Coord, Tuple], value: Union[Numeric, ir.Value]` — dunder method, line 609
  - Public imports: `cutlass.Tensor.__setitem__`, `cutlass.cute.Tensor.__setitem__`
- `cutlass.cute.typing.Tensor.element_type(self) -> Union[Type[Numeric], Type[IntTuple]]` — method, line 615
  - Public imports: `cutlass.Tensor.element_type`, `cutlass.cute.Tensor.element_type`
- `cutlass.cute.typing.Tensor.element_type(self, new_type: Union[Type[Numeric], Type[IntTuple]]) -> None` — method, line 618
  - Public imports: `cutlass.Tensor.element_type`, `cutlass.cute.Tensor.element_type`
- `cutlass.cute.typing.Tensor.dtype(self) -> Type[Numeric]` — method, line 621
  - Public imports: `cutlass.Tensor.dtype`, `cutlass.cute.Tensor.dtype`
- `cutlass.cute.typing.Tensor.memspace(self) -> AddressSpace` — method, line 627
  - Public imports: `cutlass.Tensor.memspace`, `cutlass.cute.Tensor.memspace`
- `cutlass.cute.typing.Tensor.iterator(self) -> Union[Pointer, IntTuple]` — method, line 631
  - Public imports: `cutlass.Tensor.iterator`, `cutlass.cute.Tensor.iterator`
- `cutlass.cute.typing.Tensor.leading_dim(self) -> Union[int, Tuple[int, ...], None]` — method, line 635
  - Public imports: `cutlass.Tensor.leading_dim`, `cutlass.cute.Tensor.leading_dim`
- `cutlass.cute.typing.Tensor.layout(self) -> Union[Layout, 'ComposedLayout']` — method, line 650
  - Public imports: `cutlass.Tensor.layout`, `cutlass.cute.Tensor.layout`
- `cutlass.cute.typing.Tensor.shape(self) -> Shape` — method, line 656
  - Public imports: `cutlass.Tensor.shape`, `cutlass.cute.Tensor.shape`
- `cutlass.cute.typing.Tensor.stride(self) -> Stride` — method, line 660
  - Public imports: `cutlass.Tensor.stride`, `cutlass.cute.Tensor.stride`
- `cutlass.cute.typing.Tensor.load(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'TensorSSA'` — method, line 662
  - Public imports: `cutlass.Tensor.load`, `cutlass.cute.Tensor.load`
- `cutlass.cute.typing.Tensor.store(self, data: 'TensorSSA', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 671
  - Public imports: `cutlass.Tensor.store`, `cutlass.cute.Tensor.store`
- `cutlass.cute.typing.Tensor.mark_layout_dynamic(self, leading_dim: Optional[int]=None) -> 'Tensor'` — method, line 679
  - Public imports: `cutlass.Tensor.mark_layout_dynamic`, `cutlass.cute.Tensor.mark_layout_dynamic`
- `cutlass.cute.typing.Tensor.mark_compact_shape_dynamic(self, mode: int, stride_order: Optional[tuple[int, ...]]=None, divisibility: int=1) -> 'Tensor'` — method, line 685
  - Public imports: `cutlass.Tensor.mark_compact_shape_dynamic`, `cutlass.cute.Tensor.mark_compact_shape_dynamic`
- `cutlass.cute.typing.Tensor.fill(self, value: Numeric) -> None` — method, line 695
  - Public imports: `cutlass.Tensor.fill`, `cutlass.cute.Tensor.fill`
- `cutlass.cute.typing.is_integer(a: object) -> bool` — function, line 698
  - Public imports: `cutlass.cute.is_integer`, `cutlass.is_integer`
- `cutlass.cute.typing.is_int_tuple(a: object) -> bool` — function, line 706
  - Public imports: `cutlass.cute.is_int_tuple`, `cutlass.is_int_tuple`

## `cutlass/cute/experimental/`

### `algorithm.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: experimental; Blast radius: medium.

- `cutlass.cute.experimental.algorithm.simt_auto_vec_copy(src: cute.Tensor, dst: cute.Tensor, async_op: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 23
  - Public imports: `cutlass.cute.experimental.simt_auto_vec_copy`
- `cutlass.cute.experimental.algorithm.partition(buffer: cute.Tensor, agent_id: cute.Int32, *, layout_tv: cute.Layout, tiler: cute.Layout, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Tensor` — function, line 42
  - Public imports: `cutlass.cute.experimental.partition`
- `cutlass.cute.experimental.algorithm.partition_and_copy(tiled_copy: cute.core.ThrCopy, src: cute.Tensor, dst: cute.Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 69
  - Public imports: `cutlass.cute.experimental.partition_and_copy`

### `core.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: experimental; Blast radius: medium.

- `cutlass.cute.experimental.core.elect_sync(loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 36
  - Public imports: `cutlass.cute.experimental.elect_sync`
- `cutlass.cute.experimental.core.get_mbarrier(stage_token: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 43
  - Public imports: `cutlass.cute.experimental.get_mbarrier`
- `cutlass.cute.experimental.core.PipelineState.__init__(value: ir.Value)` — constructor, line 56
  - Public imports: `cutlass.cute.experimental.PipelineState.__init__`
- `cutlass.cute.experimental.core.PipelineState.type(self) -> ir.Type` — method, line 65
  - Public imports: `cutlass.cute.experimental.PipelineState.type`
- `cutlass.cute.experimental.core.PipelineState.__new_from_mlir_values__(cls, values: list[ir.Value]) -> 'PipelineState'` — dunder method, line 69
  - Public imports: `cutlass.cute.experimental.PipelineState.__new_from_mlir_values__`
- `cutlass.cute.experimental.core.create_pipeline(stage: cute.Int32, producer: OperationTypeEnum, consumer: OperationTypeEnum, producer_arv_count: cute.Int32, consumer_arv_count: cute.Int32, arrival_mask: Optional[cute.Int16]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **compat_kwargs: object) -> tuple[PipelineState, PipelineState, PipelineState]` — function, line 167
  - Public imports: `cutlass.cute.experimental.create_pipeline`
- `cutlass.cute.experimental.core.create_pipeline_with_mask(stage: cute.Int32, producer: OperationTypeEnum, consumer: OperationTypeEnum, producer_arv_count: cute.Int32, consumer_arv_count: cute.Int32, arrival_mask: cute.Int16, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> tuple[PipelineState, PipelineState, PipelineState]` — function, line 206
  - Public imports: `cutlass.cute.experimental.create_pipeline_with_mask`
- `cutlass.cute.experimental.core.pipeline_advance_iterator(pipe: ir.Value, state: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 230
  - Public imports: `cutlass.cute.experimental.pipeline_advance_iterator`
- `cutlass.cute.experimental.core.producer_acquire(pipe: ir.Value, state: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 244
  - Public imports: `cutlass.cute.experimental.producer_acquire`
- `cutlass.cute.experimental.core.producer_commit(pipe: ir.Value, state: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 258
  - Public imports: `cutlass.cute.experimental.producer_commit`
- `cutlass.cute.experimental.core.consumer_wait(pipe: ir.Value, state: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 272
  - Public imports: `cutlass.cute.experimental.consumer_wait`
- `cutlass.cute.experimental.core.consumer_release(pipe: ir.Value, state: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 286
  - Public imports: `cutlass.cute.experimental.consumer_release`
- `cutlass.cute.experimental.core.consumer_release_elect_one_sync(pipe: ir.Value, state: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 300
  - Public imports: `cutlass.cute.experimental.consumer_release_elect_one_sync`
- `cutlass.cute.experimental.core.consumer_tail(pipe: ir.Value, state: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 316
  - Public imports: `cutlass.cute.experimental.consumer_tail`
- `cutlass.cute.experimental.core.get_pipeline_produce_stage(pipeline: ir.Value, state: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> tuple[ir.Value, ir.Value]` — function, line 330
  - Public imports: `cutlass.cute.experimental.get_pipeline_produce_stage`
- `cutlass.cute.experimental.core.get_pipeline_consume_stage(pipeline: ir.Value, state: ir.Value, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> tuple[ir.Value, ir.Value]` — function, line 353
  - Public imports: `cutlass.cute.experimental.get_pipeline_consume_stage`
- `cutlass.cute.experimental.core.CircularBufferPipelineState.__init__(value: ir.Value)` — constructor, line 379
  - Public imports: `cutlass.cute.experimental.CircularBufferPipelineState.__init__`
- `cutlass.cute.experimental.core.CircularBufferPipelineState.type(self) -> ir.Type` — method, line 388
  - Public imports: `cutlass.cute.experimental.CircularBufferPipelineState.type`
- `cutlass.cute.experimental.core.CircularBufferPipelineState.__new_from_mlir_values__(cls, values: list[ir.Value]) -> 'CircularBufferPipelineState'` — dunder method, line 392
  - Public imports: `cutlass.cute.experimental.CircularBufferPipelineState.__new_from_mlir_values__`
- `cutlass.cute.experimental.core.create_circular_buffer_pipeline(pipeline: ir.Value, pipeline_state: PipelineState, stages: int, count_per_stage: int, count_per_iteration: int, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> CircularBufferPipelineState` — function, line 400
  - Public imports: `cutlass.cute.experimental.create_circular_buffer_pipeline`
- `cutlass.cute.experimental.core.circular_buffer_pipeline_consume(pipeline: ir.Value, circular_buffer_pipeline_state: CircularBufferPipelineState, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 443
  - Public imports: `cutlass.cute.experimental.circular_buffer_pipeline_consume`
- `cutlass.cute.experimental.core.circular_buffer_pipeline_consumer_release(pipeline: ir.Value, circular_buffer_pipeline_state: CircularBufferPipelineState, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 472
  - Public imports: `cutlass.cute.experimental.circular_buffer_pipeline_consumer_release`
- `cutlass.cute.experimental.core.circular_buffer_pipeline_advance_iterator(pipeline: ir.Value, circular_buffer_pipeline_state: CircularBufferPipelineState, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> CircularBufferPipelineState` — function, line 501
  - Public imports: `cutlass.cute.experimental.circular_buffer_pipeline_advance_iterator`
- `cutlass.cute.experimental.core.mbarrier_expect_tx(mbarPtr: ir.Value, txBytes: cute.Int32, ctaId: Optional[ir.Value]=None, elect_one_sync: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 532
  - Public imports: `cutlass.cute.experimental.mbarrier_expect_tx`
- `cutlass.cute.experimental.core.normalize_skip_wait_token(token: Optional[SkipWaitToken], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Optional[ir.Value]` — function, line 558
  - Public imports: `cutlass.cute.experimental.normalize_skip_wait_token`
- `cutlass.cute.experimental.core.producer_try_acquire(pipe: ir.Value, state: ir.Value, *, token: Optional[SkipWaitToken]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 579
  - Public imports: `cutlass.cute.experimental.producer_try_acquire`
- `cutlass.cute.experimental.core.consumer_try_wait(pipe: ir.Value, state: ir.Value, *, token: Optional[SkipWaitToken]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 598
  - Public imports: `cutlass.cute.experimental.consumer_try_wait`

### `host_runtime.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 1 example file; Abstraction distance: 0 (direct); Stability: experimental; Blast radius: medium.

- `cutlass.cute.experimental.host_runtime.AllocationRequirement.__repr__(self) -> str; operator repr()` — dunder method, line 38
  - Public imports: `cutlass.cute.experimental.AllocationRequirement.__repr__`
- `cutlass.cute.experimental.host_runtime.QueryDeviceWorkspaceFunc.__init__(func_ptr: int, args_spec: ExecutionArgs)` — constructor, line 63
  - Public imports: `cutlass.cute.experimental.QueryDeviceWorkspaceFunc.__init__`
- `cutlass.cute.experimental.host_runtime.QueryDeviceWorkspaceFunc.__call__(self, *args: Any, **kwargs: Any) -> AllocationRequirement; operator ()` — dunder method, line 67
  - Public imports: `cutlass.cute.experimental.QueryDeviceWorkspaceFunc.__call__`

### `math.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: experimental; Blast radius: medium.

- `cutlass.cute.experimental.math.dot_block_scaled(mma_atom: cute.MmaAtom, a: cute.Tensor, sfa: cute.Tensor, b: cute.Tensor, sfb: cute.Tensor, c: cute.Tensor, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 21
  - Public imports: `cutlass.cute.experimental.dot_block_scaled`
- `cutlass.cute.experimental.math.dot(mma_atom: cute.MmaAtom, a: cute.Tensor, b: cute.Tensor, c: cute.Tensor, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 44
  - Public imports: `cutlass.cute.experimental.dot`

### `memory.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: experimental; Blast radius: medium.

- `cutlass.cute.experimental.memory.allocate(type: Type[cute.Numeric], address_space: cute.AddressSpace, layout: cute.Layout | cute.ComposedLayout, alignment: cute.Int32, is2cta: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Tensor` — function, line 40
  - Public imports: `cutlass.cute.experimental.allocate`
- `cutlass.cute.experimental.memory.tma_load(src: cute.Tensor, dst: cute.Tensor, mbar: ir.Value, *, cta_v_map: Optional[cute.Layout]=None, tma_operation_type: Optional[OperationTypeEnum]=None, internal_type: Optional[Type[cute.Numeric]]=None, update_expect_tx: bool=True, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 94
  - Public imports: `cutlass.cute.experimental.tma_load`
- `cutlass.cute.experimental.memory.tma_load_multicast(src: cute.Tensor, dst: cute.Tensor, mbar: ir.Value, *, vmnk_layout: cute.Layout, cta_v_map: Optional[cute.Layout]=None, tma_operation_type: OperationTypeEnum, multicast_mode: int, update_expect_tx: bool=True, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 143
  - Public imports: `cutlass.cute.experimental.tma_load_multicast`
- `cutlass.cute.experimental.memory.tma_store(src: cute.Tensor, dst: cute.Tensor, *, cta_v_map: Optional[cute.Layout]=None, internal_type: Optional[Type[cute.Numeric]]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 190
  - Public imports: `cutlass.cute.experimental.tma_store`
- `cutlass.cute.experimental.memory.copy(src: cute.Tensor, dst: cute.Tensor, *, copy_atom: cute.CopyAtom, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 227
  - Public imports: `cutlass.cute.experimental.copy`

### `pipeline.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: experimental; Blast radius: broad.

- `cutlass.cute.experimental.pipeline.GenericPipelineBase.__init__(raw_pipeline: ir.Value, num_stages: cute.Int32, producer_state: ir.Value, consumer_state: ir.Value)` — constructor, line 57
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.__init__`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.__extract_mlir_values__(self) -> list` — dunder method, line 70
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.__extract_mlir_values__`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.__new_from_mlir_values__(cls, values: list) -> 'GenericPipelineBase'` — dunder method, line 92
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.__new_from_mlir_values__`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.producer_acquire(self) -> 'GenericPipelineBase'` — method, line 110
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.producer_acquire`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.producer_try_acquire(self, *, token: Optional[SkipWaitToken]=None) -> Boolean` — method, line 115
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.producer_try_acquire`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.get_producer_stage(self) -> ir.Value` — method, line 119
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.get_producer_stage`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.get_consumer_stage(self) -> ir.Value` — method, line 123
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.get_consumer_stage`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.producer_acquire_and_get_stage(self, *, token: Optional[SkipWaitToken]=None) -> tuple[ir.Value, ir.Value]` — method, line 128
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.producer_acquire_and_get_stage`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.producer_commit(self) -> 'GenericPipelineBase'` — method, line 153
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.producer_commit`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.consumer_try_wait(self, *, token: Optional[SkipWaitToken]=None) -> Boolean` — method, line 158
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.consumer_try_wait`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.consumer_release(self) -> 'GenericPipelineBase'` — method, line 162
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.consumer_release`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.producer_commit_and_advance(self) -> 'GenericPipelineBase'` — method, line 167
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.producer_commit_and_advance`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.consumer_wait_and_get_stage(self, *, token: Optional[SkipWaitToken]=None) -> tuple[ir.Value, ir.Value]` — method, line 176
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.consumer_wait_and_get_stage`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.consumer_wait(self, state: Optional[PipelineState]=None) -> 'GenericPipelineBase'` — method, line 201
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.consumer_wait`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.consumer_release_and_advance(self) -> 'GenericPipelineBase'` — method, line 211
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.consumer_release_and_advance`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.consumer_tail(self) -> 'GenericPipelineBase'` — method, line 220
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.consumer_tail`
- `cutlass.cute.experimental.pipeline.GenericPipelineBase.increment_state(self, state: PipelineState) -> ir.Value` — method, line 225
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase.increment_state`
- `cutlass.cute.experimental.pipeline.GenericPipeline.create(*, producer: OperationTypeEnum, consumer: OperationTypeEnum, producer_arv_count: cute.Int32, consumer_arv_count: cute.Int32, num_stages: cute.Int32) -> 'GenericPipeline'` — method, line 236
  - Public imports: `cutlass.cute.experimental.GenericPipeline.create`
- `cutlass.cute.experimental.pipeline.TMAToUMMAPipeline.create(*, num_stages: cute.Int32, mma_operation_type: OperationTypeEnum, tma_operation_type: Optional[OperationTypeEnum]=None, cluster_layout_vmnk: Optional[cute.Layout]=None) -> 'TMAToUMMAPipeline'` — method, line 308
  - Public imports: `cutlass.cute.experimental.TMAToUMMAPipeline.create`
- `cutlass.cute.experimental.pipeline.TMAToUMMAPipeline.create_with_mask(*, num_stages: cute.Int32, tma_operation_type: OperationTypeEnum, mma_operation_type: OperationTypeEnum, cluster_layout_vmnk: cute.Layout) -> 'TMAToUMMAPipeline'` — method, line 389
  - Public imports: `cutlass.cute.experimental.TMAToUMMAPipeline.create_with_mask`
- `cutlass.cute.experimental.pipeline.TMAToUMMAPipeline.producer_commit(self) -> 'TMAToUMMAPipeline'` — method, line 475
  - Public imports: `cutlass.cute.experimental.TMAToUMMAPipeline.producer_commit`
- `cutlass.cute.experimental.pipeline.TMAToUMMAPipeline.consumer_release(self) -> 'TMAToUMMAPipeline'` — method, line 487
  - Public imports: `cutlass.cute.experimental.TMAToUMMAPipeline.consumer_release`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.__init__(raw_pipeline: ir.Value, num_stages: cute.Int32, producer_state: ir.Value, consumer_state: ir.Value, circular_buffer_state: ir.Value, count_per_stage: int, count_per_iteration: int)` — constructor, line 502
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.__init__`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.create(*, num_stages: cute.Int32, mma_operation_type: OperationTypeEnum, count_per_stage: int, count_per_iteration: int, tma_operation_type: Optional[OperationTypeEnum]=None, cluster_layout_vmnk: Optional[cute.Layout]=None) -> 'TMAToUMMACircularPipeline'` — method, line 518
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.create`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.__extract_mlir_values__(self) -> list` — dunder method, line 569
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.__extract_mlir_values__`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.__new_from_mlir_values__(cls, values: list) -> 'TMAToUMMACircularPipeline'` — dunder method, line 586
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.__new_from_mlir_values__`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.consumer_wait(self) -> 'TMAToUMMACircularPipeline'` — method, line 615
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.consumer_wait`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.consumer_release(self) -> 'TMAToUMMACircularPipeline'` — method, line 620
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.consumer_release`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.consumer_release_and_advance(self) -> 'TMAToUMMACircularPipeline'` — method, line 628
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.consumer_release_and_advance`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.get_consumer_stage(self) -> None` — method, line 637
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.get_consumer_stage`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.consumer_wait_and_get_stage(self, *, token: Optional[SkipWaitToken]=None) -> NoReturn` — method, line 643
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.consumer_wait_and_get_stage`
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline.consumer_tail(self) -> NoReturn` — method, line 651
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline.consumer_tail`
- `cutlass.cute.experimental.pipeline.TMAToAsyncPipeline.create(*, num_stages: cute.Int32, consumer: OperationTypeEnum, consumer_arv_count: cute.Int32) -> 'TMAToAsyncPipeline'` — method, line 664
  - Public imports: `cutlass.cute.experimental.TMAToAsyncPipeline.create`
- `cutlass.cute.experimental.pipeline.TMAToAsyncPipeline.producer_commit(self) -> 'TMAToAsyncPipeline'` — method, line 688
  - Public imports: `cutlass.cute.experimental.TMAToAsyncPipeline.producer_commit`
- `cutlass.cute.experimental.pipeline.AsyncToUMMAPipeline.create(*, num_stages: cute.Int32, producer: OperationTypeEnum, producer_arv_count: cute.Int32, mma_operation_type: OperationTypeEnum) -> 'AsyncToUMMAPipeline'` — method, line 701
  - Public imports: `cutlass.cute.experimental.AsyncToUMMAPipeline.create`
- `cutlass.cute.experimental.pipeline.AsyncToUMMAPipeline.consumer_release(self) -> 'AsyncToUMMAPipeline'` — method, line 732
  - Public imports: `cutlass.cute.experimental.AsyncToUMMAPipeline.consumer_release`
- `cutlass.cute.experimental.pipeline.UMMAtoAsyncPipeline.create(*, num_stages: cute.Int32, consumer: OperationTypeEnum, consumer_arv_count: cute.Int32, mma_operation_type: OperationTypeEnum, cluster_layout_vmnk: Optional[cute.Layout]=None) -> 'UMMAtoAsyncPipeline'` — method, line 745
  - Public imports: `cutlass.cute.experimental.UMMAtoAsyncPipeline.create`
- `cutlass.cute.experimental.pipeline.UMMAtoAsyncPipeline.create_with_mask(*, num_stages: cute.Int32, consumer_type: OperationTypeEnum, consumer_arv_count: cute.Int32, mma_operation_type: OperationTypeEnum, cluster_layout_vmnk: cute.Layout) -> 'UMMAtoAsyncPipeline'` — method, line 791
  - Public imports: `cutlass.cute.experimental.UMMAtoAsyncPipeline.create_with_mask`
- `cutlass.cute.experimental.pipeline.UMMAtoAsyncPipeline.producer_commit(self) -> 'UMMAtoAsyncPipeline'` — method, line 820
  - Public imports: `cutlass.cute.experimental.UMMAtoAsyncPipeline.producer_commit`
- `cutlass.cute.experimental.pipeline.TMAStorePipeline.get_num_stages(self) -> int` — method, line 854
  - Public imports: `cutlass.cute.experimental.TMAStorePipeline.get_num_stages`
- `cutlass.cute.experimental.pipeline.TMAStorePipeline.acquire_sync(self) -> 'TMAStorePipeline'` — method, line 857
  - Public imports: `cutlass.cute.experimental.TMAStorePipeline.acquire_sync`
- `cutlass.cute.experimental.pipeline.TMAStorePipeline.commit_sync(self) -> 'TMAStorePipeline'` — method, line 885
  - Public imports: `cutlass.cute.experimental.TMAStorePipeline.commit_sync`
- `cutlass.cute.experimental.pipeline.TMAStorePipeline.release_advance(self) -> 'TMAStorePipeline'` — method, line 899
  - Public imports: `cutlass.cute.experimental.TMAStorePipeline.release_advance`
- `cutlass.cute.experimental.pipeline.TMAStorePipeline.get_index(self) -> int` — method, line 923
  - Public imports: `cutlass.cute.experimental.TMAStorePipeline.get_index`
- `cutlass.cute.experimental.pipeline.TMAStorePipeline.tail(self) -> 'TMAStorePipeline'` — method, line 927
  - Public imports: `cutlass.cute.experimental.TMAStorePipeline.tail`
- `cutlass.cute.experimental.pipeline.GroupedGemmSchedulerPipeline.create(*, num_stages: cute.Int32, producer_arv_count: cute.Int32, consumer_arv_count: cute.Int32) -> 'GroupedGemmSchedulerPipeline'` — method, line 964
  - Public imports: `cutlass.cute.experimental.GroupedGemmSchedulerPipeline.create`
- `cutlass.cute.experimental.pipeline.GroupedGemmSchedulerPipeline.consumer_wait(self) -> 'GroupedGemmSchedulerPipeline'` — method, line 987
  - Public imports: `cutlass.cute.experimental.GroupedGemmSchedulerPipeline.consumer_wait`
- `cutlass.cute.experimental.pipeline.GroupedGemmSchedulerPipeline.consumer_release(self) -> 'GroupedGemmSchedulerPipeline'` — method, line 992
  - Public imports: `cutlass.cute.experimental.GroupedGemmSchedulerPipeline.consumer_release`
- `cutlass.cute.experimental.pipeline.GroupedGemmSchedulerPipeline.producer_commit_and_advance(self) -> 'GroupedGemmSchedulerPipeline'` — method, line 997
  - Public imports: `cutlass.cute.experimental.GroupedGemmSchedulerPipeline.producer_commit_and_advance`
- `cutlass.cute.experimental.pipeline.CLCPipeline.create(*, num_stages: cute.Int32, consumer_arv_count: cute.Int32) -> 'CLCPipeline'` — method, line 1009
  - Public imports: `cutlass.cute.experimental.CLCPipeline.create`
- `cutlass.cute.experimental.pipeline.CLCPipeline.producer_commit(self) -> 'CLCPipeline'` — method, line 1034
  - Public imports: `cutlass.cute.experimental.CLCPipeline.producer_commit`
- `cutlass.cute.experimental.pipeline.CLCPipeline.get_response_size() -> int` — method, line 1040
  - Public imports: `cutlass.cute.experimental.CLCPipeline.get_response_size`
- `cutlass.cute.experimental.pipeline.CLCPipeline.expect_response(self, mbar_ptr: Pointer) -> None` — method, line 1046
  - Public imports: `cutlass.cute.experimental.CLCPipeline.expect_response`

### `utils.py`

#### Core CuTe kernel-authoring API

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: experimental; Blast radius: medium.

- `cutlass.cute.experimental.utils.get_cta_v_map_ab(gmem_tensor: cute.Tensor, mma_tiler_mnk: cute.Shape, tiled_mma: cute.TiledMma, input_operand: str, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[cute.Layout, cute.ComposedLayout]` — function, line 22
  - Public imports: `cutlass.cute.experimental.get_cta_v_map_ab`
- `cutlass.cute.experimental.utils.get_cta_v_map_c(gmem_tensor: cute.Tensor, epi_tile: Union[cute.Tile, cute.Shape]) -> cute.Layout` — function, line 45
  - Public imports: `cutlass.cute.experimental.get_cta_v_map_c`
- `cutlass.cute.experimental.utils.make_tmem_layout_acc(tiled_mma: cute.TiledMma, mnk_tiler: cute.Shape, acc_stage: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 52
  - Public imports: `cutlass.cute.experimental.make_tmem_layout_acc`
- `cutlass.cute.experimental.utils.make_tmem_layout_a(tiled_mma: cute.TiledMma, mk_tiler: cute.Shape, stage: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 80
  - Public imports: `cutlass.cute.experimental.make_tmem_layout_a`
- `cutlass.cute.experimental.utils.make_t2r_rmem_layout(tiled_copy_t2r: cute.TiledCopy, gC_mnl_epi: cute.Tensor, tidx: cute.Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[cute.Layout, cute.ComposedLayout]` — function, line 105
  - Public imports: `cutlass.cute.experimental.make_t2r_rmem_layout`
- `cutlass.cute.experimental.utils.epilogue_tma_store(cta_tile_shape_mnk: cute.Shape, use_2cta_instrs: bool, tmem_acc_buffer_staged: cute.Tensor, gmem_d: cute.Tensor, cta_d_tile_coord: cute.Coord, tma_store_pipeline: TMAStorePipeline, tma_store_warp_id: int, epilogue_op: Callable[[cute.Tensor], cute.Tensor], d_major_mode: Optional['LayoutEnum']=None, tid_x_in_group: Optional[int]=None) -> TMAStorePipeline` — function, line 136
  - Public imports: `cutlass.cute.experimental.epilogue_tma_store`
- `cutlass.cute.experimental.utils.mainloop_mma(tiled_mma: cute.TiledMma, a_buffer: cute.Tensor, b_buffer: cute.Tensor, acc_buffer: cute.Tensor, k_tile_start: cute.Int32, k_tile_end: cute.Int32, mma_inst_tile_k: cute.Int32, a_buffer_pipeline: TMAToUMMAPipeline, b_buffer_pipeline: TMAToUMMAPipeline, ab_buffer_same_pipeline: bool=True, accumulate_to_acc: bool=False) -> Tuple[TMAToUMMAPipeline, TMAToUMMAPipeline]` — function, line 310
  - Public imports: `cutlass.cute.experimental.mainloop_mma`

## `cutlass/cute/nvgpu/`

### `common.py`

#### Architecture-aware kernel construction helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.nvgpu.common.FragmentBase.make_fragment(self, tensor: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — method, line 741

### `helpers.py`

#### Architecture-aware kernel construction helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.nvgpu.helpers.make_tiled_tma_atom_A(op: Union[CopyBulkTensorTileG2SOp, CopyBulkTensorTileG2SMulticastOp], gmem_tensor: Tensor, smem_layout: Union[Layout, ComposedLayout], mma_tiler_mnk: Shape, tiled_mma: atom.TiledMma, cluster_shape_vmnk: Union[Shape, None]=None, *, internal_type: Optional[Type[Numeric]]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TmaInfo` — function, line 48
  - Public imports: `cutlass.cute.nvgpu.make_tiled_tma_atom_A`
- `cutlass.cute.nvgpu.helpers.make_tiled_tma_atom_B(op: Union[CopyBulkTensorTileG2SOp, CopyBulkTensorTileG2SMulticastOp], gmem_tensor: Tensor, smem_layout: Union[Layout, ComposedLayout], mma_tiler_mnk: Shape, tiled_mma: atom.TiledMma, cluster_shape_vmnk: Union[Shape, None]=None, *, internal_type: Optional[Type[Numeric]]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TmaInfo` — function, line 187
  - Public imports: `cutlass.cute.nvgpu.make_tiled_tma_atom_B`
- `cutlass.cute.nvgpu.helpers.make_im2col_tma_atom_A(op: Union[CopyBulkTensorIm2ColG2SOp, CopyBulkTensorIm2ColG2SMulticastOp], gmem_tensor: Tensor, smem_layout: Union[Layout, ComposedLayout], mma_tiler_mnk: Shape, tiled_mma: atom.TiledMma, filter_trs: Tuple[int, int, int], upper_padding_dhw: Tuple[int, int, int], lower_padding_dhw: Tuple[int, int, int], stride_dhw: Tuple[int, int, int], dilation_dhw: Tuple[int, int, int], cluster_shape_vmnk: Union[Shape, None]=None, *, internal_type: Optional[Type[Numeric]]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TmaInfo` — function, line 326
  - Public imports: `cutlass.cute.nvgpu.make_im2col_tma_atom_A`

## `cutlass/cute/nvgpu/cpasync/`

### `helpers.py`

#### Architecture-aware kernel construction helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.nvgpu.cpasync.helpers.make_im2col_tma_atom(op: TMAOp, gmem_tensor: Tensor, smem_layout_: Union[Layout, ComposedLayout], cta_tiler: Tiler, lower_corner_whd: Optional[IntTuple]=None, upper_corner_whd: Optional[IntTuple]=None, lower_padding_whd: Optional[IntTuple]=None, upper_padding_whd: Optional[IntTuple]=None, stride_whd: Optional[IntTuple]=None, lower_srt: Optional[IntTuple]=None, stride_srt: Optional[IntTuple]=None, num_multicast: int=1, *, internal_type: Optional[Type[Numeric]]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TmaInfo` — function, line 170
  - Public imports: `cutlass.cute.nvgpu.cpasync.make_im2col_tma_atom`
- `cutlass.cute.nvgpu.cpasync.helpers.make_tiled_tma_atom(op: TMAOp, gmem_tensor: Tensor, smem_layout_: Union[Layout, ComposedLayout], cta_tiler: Tiler, num_multicast: int=1, *, internal_type: Optional[Type[Numeric]]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TmaInfo` — function, line 403
  - Public imports: `cutlass.cute.nvgpu.cpasync.make_tiled_tma_atom`
- `cutlass.cute.nvgpu.cpasync.helpers.create_tma_multicast_mask(cta_layout_vmnk: Layout, cta_coord_vmnk: Coord, mcast_mode: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int16` — function, line 597
  - Public imports: `cutlass.cute.nvgpu.cpasync.create_tma_multicast_mask`

## `cutlass/cute/nvgpu/tcgen05/`

### `helpers.py`

#### Architecture-aware kernel construction helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.nvgpu.tcgen05.helpers.make_smem_layout_atom(kind: SmemLayoutAtomKind, element_type: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — function, line 63
  - Public imports: `cutlass.cute.nvgpu.tcgen05.make_smem_layout_atom`
- `cutlass.cute.nvgpu.tcgen05.helpers.make_tmem_copy(atom: CopyAtom, tmem_tensor: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TiledCopy` — function, line 352
  - Public imports: `cutlass.cute.nvgpu.tcgen05.make_tmem_copy`
- `cutlass.cute.nvgpu.tcgen05.helpers.make_s2t_copy(atom: CopyAtom, tmem_tensor: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TiledCopy` — function, line 370
  - Public imports: `cutlass.cute.nvgpu.tcgen05.make_s2t_copy`
- `cutlass.cute.nvgpu.tcgen05.helpers.make_umma_smem_desc(src: Pointer, layout: Layout, major: str, next_src: Optional[Pointer]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — function, line 405
  - Public imports: `cutlass.cute.nvgpu.tcgen05.make_umma_smem_desc`

## `cutlass/cute/nvgpu/warpgroup/`

### `helpers.py`

#### Architecture-aware kernel construction helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cute.nvgpu.warpgroup.helpers.make_smem_layout_atom(kind: SmemLayoutAtomKind, element_type: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — function, line 25
  - Public imports: `cutlass.cute.nvgpu.warpgroup.make_smem_layout_atom`

## `cutlass/cutlass_dsl/`

### `cutlass.py`

#### Decorators, launch, and staged kernel control flow

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.__init__(name: str, compiler_provider: compiler.Compiler, pass_sm_arch_name: str, device_compilation_only: bool=False, preprocess: bool=False)` — constructor, line 244
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.__init__`
- `cutlass.cutlass_dsl.cutlass.CuTeDSL.__init__()` — constructor, line 1245
  - Public imports: `cutlass.cutlass_dsl.CuTeDSL.__init__`
- `cutlass.cutlass_dsl.cutlass.CuteExperimentalDSL.__init__()` — constructor, line 1323
  - Public imports: `cutlass.cutlass_dsl.CuteExperimentalDSL.__init__`
- `cutlass.cutlass_dsl.cutlass.CuteExperimentalDSL.kernel(cls, *dargs: Any, **dkwargs: Any) -> Any` — method, line 1331
  - Public imports: `cutlass.cutlass_dsl.CuteExperimentalDSL.kernel`
- `cutlass.cutlass_dsl.cutlass.KernelLauncher.__init__(dsl: 'CutlassBaseDSL', kernelGenHelper: BaseDSL._KernelGenHelper, funcBody: Callable[..., None], *func_args: Any, **func_kwargs: Any)` — constructor, line 1494
  - Public imports: `cutlass.cutlass_dsl.KernelLauncher.__init__`
- `cutlass.cutlass_dsl.cutlass.KernelLauncher.launch(self, *args: Any, **kwargs: Any) -> Any` — method, line 1538
  - Public imports: `cutlass.cutlass_dsl.KernelLauncher.launch`
- `cutlass.cutlass_dsl.cutlass.KernelLauncher.__call__(self, *args: Any, **kwargs: Any) -> Any; operator ()` — dunder method, line 1564
  - Public imports: `cutlass.cutlass_dsl.KernelLauncher.__call__`
- `cutlass.cutlass_dsl.cutlass.min(*args: Union[Numeric, ir.Value, int, float, bool], loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Numeric, int, float]` — function, line 1885
  - Public imports: `cutlass.cutlass_dsl.min`, `cutlass.min`
- `cutlass.cutlass_dsl.cutlass.max(*args: Union[Numeric, ir.Value, int, float, bool], loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Numeric, int, float]` — function, line 1948
  - Public imports: `cutlass.cutlass_dsl.max`, `cutlass.max`
- `cutlass.cutlass_dsl.cutlass.and_(*args: Union[Numeric, ir.Value, int, float, bool], loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Numeric, int, float, bool]` — function, line 2010
  - Public imports: `cutlass.and_`, `cutlass.cutlass_dsl.and_`
- `cutlass.cutlass_dsl.cutlass.or_(*args: Union[Numeric, ir.Value, int, float, bool], loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Numeric, int, float, bool]` — function, line 2071
  - Public imports: `cutlass.cutlass_dsl.or_`, `cutlass.or_`
- `cutlass.cutlass_dsl.cutlass.all_(iterable: Iterable[Union[Numeric, ir.Value, bool]]) -> Boolean` — function, line 2130
  - Public imports: `cutlass.all_`, `cutlass.cutlass_dsl.all_`
- `cutlass.cutlass_dsl.cutlass.any_(iterable: Iterable[Union[Numeric, ir.Value, bool]]) -> Boolean` — function, line 2160
  - Public imports: `cutlass.any_`, `cutlass.cutlass_dsl.any_`
- `cutlass.cutlass_dsl.cutlass.select_(cond: Union[Boolean, ir.Value, bool], if_value: Union[Numeric, ir.Value, int, float, bool], else_value: Union[Numeric, ir.Value, int, float, bool]) -> ir.Value` — function, line 2195
  - Public imports: `cutlass.cutlass_dsl.select_`, `cutlass.select_`
- `cutlass.cutlass_dsl.cutlass.yield_out(args: Union[List[ir.Value], List[Numeric]]=[], loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 2236
  - Public imports: `cutlass.cutlass_dsl.yield_out`, `cutlass.yield_out`
- `cutlass.cutlass_dsl.cutlass.for_generate(start: Union[Int32, int], stop: Optional[Union[Int32, int]]=None, step: Optional[Union[Int32, int]]=None, iter_args: Optional[Sequence[ir.Value]]=None, *, unroll: Optional[LoopUnroll]=None, prefetch_stages: Optional[int]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Generator` — function, line 2252
  - Public imports: `cutlass.cutlass_dsl.for_generate`, `cutlass.for_generate`
- `cutlass.cutlass_dsl.cutlass.not_(lhs: Union[ir.Value, bool], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Boolean, bool, ir.Value]` — function, line 2319
  - Public imports: `cutlass.cutlass_dsl.not_`, `cutlass.not_`
- `cutlass.cutlass_dsl.cutlass.if_generate(cond: Union[Boolean, ir.Value, bool], then_body: Callable, else_body: Optional[Callable]=None, input_args: Optional[List[DslType]]=None, return_types: Optional[List[DslType]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[List[Numeric], Numeric]` — function, line 2348
  - Public imports: `cutlass.cutlass_dsl.if_generate`, `cutlass.if_generate`
- `cutlass.cutlass_dsl.cutlass.WhileLoopContext.__init__(inputs: Sequence[Union[ir.Value, Numeric]], condition: Callable[[Sequence[ir.Value]], ir.Value], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 2441
  - Public imports: `cutlass.cutlass_dsl.WhileLoopContext.__init__`
- `cutlass.cutlass_dsl.cutlass.while_generate(inputs: Sequence[Union[ir.Value, Numeric]], condition: Callable[[Sequence[Union[ir.Value, Numeric]]], Union[ir.Value, Numeric]], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> WhileLoopContext` — function, line 2495
  - Public imports: `cutlass.cutlass_dsl.while_generate`, `cutlass.while_generate`
- `cutlass.cutlass_dsl.cutlass.equal(lhs: Union[Numeric, ir.Value, int, float, bool], rhs: Union[Numeric, ir.Value, int, float, bool]) -> Union[Boolean, bool]` — function, line 2508
  - Public imports: `cutlass.cutlass_dsl.equal`
- `cutlass.cutlass_dsl.cutlass.not_equal(lhs: Union[Numeric, ir.Value, int, float, bool], rhs: Union[Numeric, ir.Value, int, float, bool]) -> Union[Boolean, bool]` — function, line 2524
  - Public imports: `cutlass.cutlass_dsl.not_equal`
- `cutlass.cutlass_dsl.cutlass.in_(lhs: object, rhs: Any) -> Union[bool, Boolean]` — function, line 2546
  - Public imports: `cutlass.cutlass_dsl.in_`
- `cutlass.cutlass_dsl.cutlass.greater_than(lhs: Union[Numeric, ir.Value, int, float, bool], rhs: Union[Numeric, ir.Value, int, float, bool]) -> Union[Boolean, bool]` — function, line 2631
  - Public imports: `cutlass.cutlass_dsl.greater_than`
- `cutlass.cutlass_dsl.cutlass.greater_equal(lhs: Union[Numeric, ir.Value, int, float, bool], rhs: Union[Numeric, ir.Value, int, float, bool]) -> Union[Boolean, bool]` — function, line 2638
  - Public imports: `cutlass.cutlass_dsl.greater_equal`
- `cutlass.cutlass_dsl.cutlass.less_than(lhs: Union[Numeric, ir.Value, int, float, bool], rhs: Union[Numeric, ir.Value, int, float, bool]) -> Union[Boolean, bool]` — function, line 2645
  - Public imports: `cutlass.cutlass_dsl.less_than`
- `cutlass.cutlass_dsl.cutlass.less_equal(lhs: Union[Numeric, ir.Value, int, float, bool], rhs: Union[Numeric, ir.Value, int, float, bool]) -> Union[Boolean, bool]` — function, line 2652
  - Public imports: `cutlass.cutlass_dsl.less_equal`

## `cutlass/pipeline/`

### `helpers.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: broad.

- `cutlass.pipeline.helpers.CooperativeGroup.__init__(agent: Agent, size: int=1)` — constructor, line 55
  - Public imports: `cutlass.pipeline.CooperativeGroup.__init__`
- `cutlass.pipeline.helpers.SyncObject.arrive(self) -> None` — method, line 127
  - Public imports: `cutlass.pipeline.SyncObject.arrive`
- `cutlass.pipeline.helpers.SyncObject.wait(self) -> None` — method, line 131
  - Public imports: `cutlass.pipeline.SyncObject.wait`
- `cutlass.pipeline.helpers.SyncObject.arrive_and_wait(self) -> None` — method, line 135
  - Public imports: `cutlass.pipeline.SyncObject.arrive_and_wait`
- `cutlass.pipeline.helpers.SyncObject.arrive_and_drop(self) -> None` — method, line 139
  - Public imports: `cutlass.pipeline.SyncObject.arrive_and_drop`
- `cutlass.pipeline.helpers.SyncObject.get_barrier(self) -> Union[cute.Pointer, int, None]` — method, line 143
  - Public imports: `cutlass.pipeline.SyncObject.get_barrier`
- `cutlass.pipeline.helpers.SyncObject.max(self) -> Union[int, None]` — method, line 147
  - Public imports: `cutlass.pipeline.SyncObject.max`
- `cutlass.pipeline.helpers.MbarrierArray.__init__(barrier_storage: cute.Pointer, num_stages: int, agent: tuple[PipelineOp, CooperativeGroup], tx_count: int=0, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 162
  - Public imports: `cutlass.pipeline.MbarrierArray.__init__`
- `cutlass.pipeline.helpers.MbarrierArray.recast_to_new_op_type(self, new_op_type: PipelineOp) -> 'MbarrierArray'` — method, line 193
  - Public imports: `cutlass.pipeline.MbarrierArray.recast_to_new_op_type`
- `cutlass.pipeline.helpers.MbarrierArray.mbarrier_init(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 212
  - Public imports: `cutlass.pipeline.MbarrierArray.mbarrier_init`
- `cutlass.pipeline.helpers.MbarrierArray.arrive(self, index: int, dst: int, cta_group: Optional[cute.nvgpu.tcgen05.CtaGroup]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 238
  - Public imports: `cutlass.pipeline.MbarrierArray.arrive`
- `cutlass.pipeline.helpers.MbarrierArray.arrive_mbarrier(self, index: int, dst_rank: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 283
  - Public imports: `cutlass.pipeline.MbarrierArray.arrive_mbarrier`
- `cutlass.pipeline.helpers.MbarrierArray.arrive_cp_async_mbarrier(self, index: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 301
  - Public imports: `cutlass.pipeline.MbarrierArray.arrive_cp_async_mbarrier`
- `cutlass.pipeline.helpers.MbarrierArray.arrive_tcgen05mma(self, index: int, mask: Optional[int], cta_group: cute.nvgpu.tcgen05.CtaGroup, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 313
  - Public imports: `cutlass.pipeline.MbarrierArray.arrive_tcgen05mma`
- `cutlass.pipeline.helpers.MbarrierArray.arrive_and_expect_tx(self, index: int, tx_count: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 338
  - Public imports: `cutlass.pipeline.MbarrierArray.arrive_and_expect_tx`
- `cutlass.pipeline.helpers.MbarrierArray.arrive_and_expect_tx_with_dst(self, index: int, tx_count: int, dst: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 352
  - Public imports: `cutlass.pipeline.MbarrierArray.arrive_and_expect_tx_with_dst`
- `cutlass.pipeline.helpers.MbarrierArray.try_wait(self, index: int, phase: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — method, line 366
  - Public imports: `cutlass.pipeline.MbarrierArray.try_wait`
- `cutlass.pipeline.helpers.MbarrierArray.wait(self, index: int, phase: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Optional[tuple]` — method, line 379
  - Public imports: `cutlass.pipeline.MbarrierArray.wait`
- `cutlass.pipeline.helpers.MbarrierArray.arrive_and_wait(self, index: int, phase: int, dst: int, cta_group: Optional[cute.nvgpu.tcgen05.CtaGroup]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 393
  - Public imports: `cutlass.pipeline.MbarrierArray.arrive_and_wait`
- `cutlass.pipeline.helpers.MbarrierArray.arrive_and_drop(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 407
  - Public imports: `cutlass.pipeline.MbarrierArray.arrive_and_drop`
- `cutlass.pipeline.helpers.MbarrierArray.get_barrier(self, index: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 416
  - Public imports: `cutlass.pipeline.MbarrierArray.get_barrier`
- `cutlass.pipeline.helpers.MbarrierArray.max(self) -> int` — method, line 425
  - Public imports: `cutlass.pipeline.MbarrierArray.max`
- `cutlass.pipeline.helpers.MbarrierArray.__extract_mlir_values__(self) -> list[object]` — dunder method, line 430
  - Public imports: `cutlass.pipeline.MbarrierArray.__extract_mlir_values__`
- `cutlass.pipeline.helpers.MbarrierArray.__new_from_mlir_values__(self, values: list[object]) -> 'MbarrierArray'` — dunder method, line 433
  - Public imports: `cutlass.pipeline.MbarrierArray.__new_from_mlir_values__`
- `cutlass.pipeline.helpers.NamedBarrier.__post_init__(self) -> None` — dunder method, line 465
  - Public imports: `cutlass.pipeline.NamedBarrier.__post_init__`
- `cutlass.pipeline.helpers.NamedBarrier.arrive(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 473
  - Public imports: `cutlass.pipeline.NamedBarrier.arrive`
- `cutlass.pipeline.helpers.NamedBarrier.arrive_unaligned(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 491
  - Public imports: `cutlass.pipeline.NamedBarrier.arrive_unaligned`
- `cutlass.pipeline.helpers.NamedBarrier.wait(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 508
  - Public imports: `cutlass.pipeline.NamedBarrier.wait`
- `cutlass.pipeline.helpers.NamedBarrier.wait_unaligned(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 527
  - Public imports: `cutlass.pipeline.NamedBarrier.wait_unaligned`
- `cutlass.pipeline.helpers.NamedBarrier.arrive_and_wait(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 541
  - Public imports: `cutlass.pipeline.NamedBarrier.arrive_and_wait`
- `cutlass.pipeline.helpers.NamedBarrier.arrive_and_drop(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 555
  - Public imports: `cutlass.pipeline.NamedBarrier.arrive_and_drop`
- `cutlass.pipeline.helpers.NamedBarrier.sync(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 564
  - Public imports: `cutlass.pipeline.NamedBarrier.sync`
- `cutlass.pipeline.helpers.NamedBarrier.get_barrier(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[int, Int32]` — method, line 573
  - Public imports: `cutlass.pipeline.NamedBarrier.get_barrier`
- `cutlass.pipeline.helpers.NamedBarrier.max(self) -> int` — method, line 581
  - Public imports: `cutlass.pipeline.NamedBarrier.max`
- `cutlass.pipeline.helpers.TmaStoreFence.__init__(num_stages: int=0)` — constructor, line 596
  - Public imports: `cutlass.pipeline.TmaStoreFence.__init__`
- `cutlass.pipeline.helpers.TmaStoreFence.arrive(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 603
  - Public imports: `cutlass.pipeline.TmaStoreFence.arrive`
- `cutlass.pipeline.helpers.TmaStoreFence.wait(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 612
  - Public imports: `cutlass.pipeline.TmaStoreFence.wait`
- `cutlass.pipeline.helpers.TmaStoreFence.arrive_and_wait(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 623
  - Public imports: `cutlass.pipeline.TmaStoreFence.arrive_and_wait`
- `cutlass.pipeline.helpers.TmaStoreFence.arrive_and_drop(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 633
  - Public imports: `cutlass.pipeline.TmaStoreFence.arrive_and_drop`
- `cutlass.pipeline.helpers.TmaStoreFence.get_barrier(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 643
  - Public imports: `cutlass.pipeline.TmaStoreFence.get_barrier`
- `cutlass.pipeline.helpers.TmaStoreFence.max(self) -> None` — method, line 653
  - Public imports: `cutlass.pipeline.TmaStoreFence.max`
- `cutlass.pipeline.helpers.TmaStoreFence.tail(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 657
  - Public imports: `cutlass.pipeline.TmaStoreFence.tail`
- `cutlass.pipeline.helpers.PipelineState.__init__(stages: int, count: Int32, index: Int32, phase: Int32)` — constructor, line 687
  - Public imports: `cutlass.pipeline.PipelineState.__init__`
- `cutlass.pipeline.helpers.PipelineState.clone(self) -> 'PipelineState'` — method, line 693
  - Public imports: `cutlass.pipeline.PipelineState.clone`
- `cutlass.pipeline.helpers.PipelineState.index(self) -> Int32` — method, line 697
  - Public imports: `cutlass.pipeline.PipelineState.index`
- `cutlass.pipeline.helpers.PipelineState.count(self) -> Int32` — method, line 701
  - Public imports: `cutlass.pipeline.PipelineState.count`
- `cutlass.pipeline.helpers.PipelineState.stages(self) -> int` — method, line 705
  - Public imports: `cutlass.pipeline.PipelineState.stages`
- `cutlass.pipeline.helpers.PipelineState.phase(self) -> Int32` — method, line 709
  - Public imports: `cutlass.pipeline.PipelineState.phase`
- `cutlass.pipeline.helpers.PipelineState.reset_count(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 713
  - Public imports: `cutlass.pipeline.PipelineState.reset_count`
- `cutlass.pipeline.helpers.PipelineState.advance(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 722
  - Public imports: `cutlass.pipeline.PipelineState.advance`
- `cutlass.pipeline.helpers.PipelineState.reverse(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 750
  - Public imports: `cutlass.pipeline.PipelineState.reverse`
- `cutlass.pipeline.helpers.PipelineState.__get_mlir_types__(self) -> list[ir.Type]` — dunder method, line 777
  - Public imports: `cutlass.pipeline.PipelineState.__get_mlir_types__`
- `cutlass.pipeline.helpers.PipelineState.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 780
  - Public imports: `cutlass.pipeline.PipelineState.__extract_mlir_values__`
- `cutlass.pipeline.helpers.PipelineState.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'PipelineState'` — dunder method, line 787
  - Public imports: `cutlass.pipeline.PipelineState.__new_from_mlir_values__`
- `cutlass.pipeline.helpers.make_pipeline_state(type: PipelineUserType, stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> PipelineState` — function, line 794
  - Public imports: `cutlass.pipeline.make_pipeline_state`
- `cutlass.pipeline.helpers.pipeline_init_arrive(cluster_shape_mn: Optional[cute.Layout]=None, is_relaxed: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 831
  - Public imports: `cutlass.pipeline.pipeline_init_arrive`
- `cutlass.pipeline.helpers.pipeline_init_wait(cluster_shape_mn: Optional[cute.Layout]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 857
  - Public imports: `cutlass.pipeline.pipeline_init_wait`
- `cutlass.pipeline.helpers.agent_sync(group: Agent, is_relaxed: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 888
  - Public imports: `cutlass.pipeline.agent_sync`
- `cutlass.pipeline.helpers.arrive(barrier_id: int, num_threads: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 916
  - Public imports: `cutlass.pipeline.arrive`
- `cutlass.pipeline.helpers.arrive_unaligned(barrier_id: int, num_threads: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 933
  - Public imports: `cutlass.pipeline.arrive_unaligned`
- `cutlass.pipeline.helpers.wait(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 949
  - Public imports: `cutlass.pipeline.wait`
- `cutlass.pipeline.helpers.wait_unaligned(barrier_id: int, num_threads: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 966
  - Public imports: `cutlass.pipeline.wait_unaligned`
- `cutlass.pipeline.helpers.arrive_and_wait(barrier_id: int, num_threads: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 982
  - Public imports: `cutlass.pipeline.arrive_and_wait`
- `cutlass.pipeline.helpers.sync(barrier_id: int=0, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 995
  - Public imports: `cutlass.pipeline.sync`

### `sm100.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: broad.

- `cutlass.pipeline.sm100.PipelineTmaUmma.create(*, num_stages: int, producer_group: CooperativeGroup, consumer_group: CooperativeGroup, tx_count: int, barrier_storage: Optional[cute.Pointer]=None, cta_layout_vmnk: Optional[cute.Layout]=None, mcast_mode_mn: tuple[int, int]=(1, 1), defer_sync: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'PipelineTmaUmma'` — method, line 164
  - Public imports: `cutlass.pipeline.PipelineTmaUmma.create`
- `cutlass.pipeline.sm100.PipelineTmaUmma.consumer_release(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 267
  - Public imports: `cutlass.pipeline.PipelineTmaUmma.consumer_release`
- `cutlass.pipeline.sm100.PipelineTmaUmma.producer_acquire(self, state: PipelineState, try_acquire_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 281
  - Public imports: `cutlass.pipeline.PipelineTmaUmma.producer_acquire`
- `cutlass.pipeline.sm100.PipelineTmaUmma.producer_commit(self, state: PipelineState) -> None` — method, line 309
  - Public imports: `cutlass.pipeline.PipelineTmaUmma.producer_commit`
- `cutlass.pipeline.sm100.PipelineAsyncUmma.create(*, num_stages: int, producer_group: CooperativeGroup, consumer_group: CooperativeGroup, barrier_storage: Optional[cute.Pointer]=None, cta_layout_vmnk: Optional[cute.Layout]=None, defer_sync: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'PipelineAsyncUmma'` — method, line 400
  - Public imports: `cutlass.pipeline.PipelineAsyncUmma.create`
- `cutlass.pipeline.sm100.PipelineAsyncUmma.consumer_release(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 502
  - Public imports: `cutlass.pipeline.PipelineAsyncUmma.consumer_release`
- `cutlass.pipeline.sm100.PipelineUmmaAsync.create(*, num_stages: int, producer_group: CooperativeGroup, consumer_group: CooperativeGroup, barrier_storage: Optional[cute.Pointer]=None, cta_layout_vmnk: Optional[cute.Layout]=None, defer_sync: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'PipelineUmmaAsync'` — method, line 563
  - Public imports: `cutlass.pipeline.PipelineUmmaAsync.create`
- `cutlass.pipeline.sm100.PipelineUmmaAsync.producer_commit(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 656
  - Public imports: `cutlass.pipeline.PipelineUmmaAsync.producer_commit`
- `cutlass.pipeline.sm100.PipelineUmmaAsync.producer_tail(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 672
  - Public imports: `cutlass.pipeline.PipelineUmmaAsync.producer_tail`
- `cutlass.pipeline.sm100.PipelineClcFetchAsync.create(*, num_stages: int, producer_group: CooperativeGroup, consumer_group: CooperativeGroup, tx_count: int, barrier_storage: Optional[cute.Pointer]=None, producer_mask: Optional[Int32]=None, consumer_mask: Optional[Int32]=None, cta_layout_vmnk: Optional[cute.Layout]=None, defer_sync: bool=False) -> 'PipelineClcFetchAsync'` — method, line 740
  - Public imports: `cutlass.pipeline.PipelineClcFetchAsync.create`
- `cutlass.pipeline.sm100.PipelineClcFetchAsync.producer_acquire(self, state: PipelineState, try_acquire_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 819
  - Public imports: `cutlass.pipeline.PipelineClcFetchAsync.producer_acquire`
- `cutlass.pipeline.sm100.PipelineClcFetchAsync.consumer_wait(self, state: PipelineState, try_wait_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 851
  - Public imports: `cutlass.pipeline.PipelineClcFetchAsync.consumer_wait`
- `cutlass.pipeline.sm100.PipelineClcFetchAsync.consumer_release(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 875
  - Public imports: `cutlass.pipeline.PipelineClcFetchAsync.consumer_release`
- `cutlass.pipeline.sm100.PipelineClcFetchAsync.producer_get_barrier(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 885
  - Public imports: `cutlass.pipeline.PipelineClcFetchAsync.producer_get_barrier`
- `cutlass.pipeline.sm100.PipelineClcFetchAsync.consumer_get_barrier(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 895
  - Public imports: `cutlass.pipeline.PipelineClcFetchAsync.consumer_get_barrier`
- `cutlass.pipeline.sm100.PipelineClcFetchAsync.producer_tail(self, state: PipelineState, try_acquire_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 905
  - Public imports: `cutlass.pipeline.PipelineClcFetchAsync.producer_tail`
- `cutlass.pipeline.sm100.PipelineTmaMultiConsumersAsync.create(*, num_stages: int, producer_group: CooperativeGroup, consumer_group_umma: CooperativeGroup, consumer_group_async: CooperativeGroup, tx_count: int, barrier_storage: Optional[cute.Pointer]=None, cta_layout_vmnk: Optional[cute.Layout]=None, defer_sync: bool=False) -> 'PipelineTmaMultiConsumersAsync'` — method, line 930
  - Public imports: `cutlass.pipeline.PipelineTmaMultiConsumersAsync.create`
- `cutlass.pipeline.sm100.PipelineTmaMultiConsumersAsync.producer_acquire(self, state: PipelineState, try_acquire_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 1033
  - Public imports: `cutlass.pipeline.PipelineTmaMultiConsumersAsync.producer_acquire`
- `cutlass.pipeline.sm100.PipelineTmaMultiConsumersAsync.producer_commit(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 1060
  - Public imports: `cutlass.pipeline.PipelineTmaMultiConsumersAsync.producer_commit`
- `cutlass.pipeline.sm100.PipelineTmaMultiConsumersAsync.consumer_release(self, state: PipelineState, op_type: PipelineOp, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 1073
  - Public imports: `cutlass.pipeline.PipelineTmaMultiConsumersAsync.consumer_release`

### `sm90.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: broad.

- `cutlass.pipeline.sm90.PipelineAsync.create(*, num_stages: int, producer_group: CooperativeGroup, consumer_group: CooperativeGroup, barrier_storage: Optional[cute.Pointer]=None, producer_mask: Optional[Int32]=None, consumer_mask: Optional[Int32]=None, defer_sync: bool=False) -> 'PipelineAsync'` — method, line 154
  - Public imports: `cutlass.pipeline.PipelineAsync.create`
- `cutlass.pipeline.sm90.PipelineAsync.producer_acquire(self, state: PipelineState, try_acquire_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 216
  - Public imports: `cutlass.pipeline.PipelineAsync.producer_acquire`
- `cutlass.pipeline.sm90.PipelineAsync.producer_try_acquire(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — method, line 234
  - Public imports: `cutlass.pipeline.PipelineAsync.producer_try_acquire`
- `cutlass.pipeline.sm90.PipelineAsync.producer_commit(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 244
  - Public imports: `cutlass.pipeline.PipelineAsync.producer_commit`
- `cutlass.pipeline.sm90.PipelineAsync.consumer_wait(self, state: PipelineState, try_wait_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 254
  - Public imports: `cutlass.pipeline.PipelineAsync.consumer_wait`
- `cutlass.pipeline.sm90.PipelineAsync.consumer_try_wait(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — method, line 272
  - Public imports: `cutlass.pipeline.PipelineAsync.consumer_try_wait`
- `cutlass.pipeline.sm90.PipelineAsync.consumer_release(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 282
  - Public imports: `cutlass.pipeline.PipelineAsync.consumer_release`
- `cutlass.pipeline.sm90.PipelineAsync.consumer_get_barrier(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 292
  - Public imports: `cutlass.pipeline.PipelineAsync.consumer_get_barrier`
- `cutlass.pipeline.sm90.PipelineAsync.producer_get_barrier(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 302
  - Public imports: `cutlass.pipeline.PipelineAsync.producer_get_barrier`
- `cutlass.pipeline.sm90.PipelineAsync.producer_tail(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 312
  - Public imports: `cutlass.pipeline.PipelineAsync.producer_tail`
- `cutlass.pipeline.sm90.PipelineAsync.make_producer(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'PipelineProducer'` — method, line 335
  - Public imports: `cutlass.pipeline.PipelineAsync.make_producer`
- `cutlass.pipeline.sm90.PipelineAsync.make_consumer(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'PipelineConsumer'` — method, line 347
  - Public imports: `cutlass.pipeline.PipelineAsync.make_consumer`
- `cutlass.pipeline.sm90.PipelineAsync.make_participants(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'tuple[PipelineProducer, PipelineConsumer]'` — method, line 359
  - Public imports: `cutlass.pipeline.PipelineAsync.make_participants`
- `cutlass.pipeline.sm90.PipelineCpAsync.create(barrier_storage: cute.Pointer, num_stages: Int32, producer_group: CooperativeGroup, consumer_group: CooperativeGroup, producer_mask: Optional[Int32]=None, consumer_mask: Optional[Int32]=None, defer_sync: bool=False) -> 'PipelineCpAsync'` — method, line 375
  - Public imports: `cutlass.pipeline.PipelineCpAsync.create`
- `cutlass.pipeline.sm90.PipelineTmaAsync.init_empty_barrier_arrive_signal(cta_layout_vmnk: cute.Layout, tidx: Int32, mcast_mode_mn: tuple[int, int]=(1, 1)) -> tuple[Int32, Boolean]` — method, line 441
  - Public imports: `cutlass.pipeline.PipelineTmaAsync.init_empty_barrier_arrive_signal`
- `cutlass.pipeline.sm90.PipelineTmaAsync.create(*, num_stages: int, producer_group: CooperativeGroup, consumer_group: CooperativeGroup, tx_count: int, barrier_storage: Optional[cute.Pointer]=None, cta_layout_vmnk: Optional[cute.Layout]=None, tidx: Optional[Int32]=None, mcast_mode_mn: tuple[int, int]=(1, 1), defer_sync: bool=False) -> 'PipelineTmaAsync'` — method, line 498
  - Public imports: `cutlass.pipeline.PipelineTmaAsync.create`
- `cutlass.pipeline.sm90.PipelineTmaAsync.producer_acquire(self, state: PipelineState, try_acquire_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 583
  - Public imports: `cutlass.pipeline.PipelineTmaAsync.producer_acquire`
- `cutlass.pipeline.sm90.PipelineTmaAsync.producer_commit(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 605
  - Public imports: `cutlass.pipeline.PipelineTmaAsync.producer_commit`
- `cutlass.pipeline.sm90.PipelineTmaAsync.consumer_release(self, state: PipelineState, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 618
  - Public imports: `cutlass.pipeline.PipelineTmaAsync.consumer_release`
- `cutlass.pipeline.sm90.PipelineTmaStore.create(*, num_stages: int, producer_group: CooperativeGroup) -> 'PipelineTmaStore'` — method, line 643
  - Public imports: `cutlass.pipeline.PipelineTmaStore.create`
- `cutlass.pipeline.sm90.PipelineTmaStore.producer_acquire(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 666
  - Public imports: `cutlass.pipeline.PipelineTmaStore.producer_acquire`
- `cutlass.pipeline.sm90.PipelineTmaStore.producer_commit(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 675
  - Public imports: `cutlass.pipeline.PipelineTmaStore.producer_commit`
- `cutlass.pipeline.sm90.PipelineTmaStore.consumer_wait(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 684
  - Public imports: `cutlass.pipeline.PipelineTmaStore.consumer_wait`
- `cutlass.pipeline.sm90.PipelineTmaStore.consumer_release(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 693
  - Public imports: `cutlass.pipeline.PipelineTmaStore.consumer_release`
- `cutlass.pipeline.sm90.PipelineTmaStore.producer_tail(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 702
  - Public imports: `cutlass.pipeline.PipelineTmaStore.producer_tail`
- `cutlass.pipeline.sm90.PipelineOrder.create(barrier_storage: cute.Pointer, depth: int, length: int, group_id: int, producer_group: CooperativeGroup, defer_sync: bool=False) -> 'PipelineOrder'` — method, line 753
  - Public imports: `cutlass.pipeline.PipelineOrder.create`
- `cutlass.pipeline.sm90.PipelineOrder.get_barrier_for_current_stage_idx(self, group_id: int, state: Optional[PipelineState]=None) -> Int32` — method, line 793
  - Public imports: `cutlass.pipeline.PipelineOrder.get_barrier_for_current_stage_idx`
- `cutlass.pipeline.sm90.PipelineOrder.arrive(self, state: Optional[PipelineState]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Optional[PipelineState]` — method, line 800
  - Public imports: `cutlass.pipeline.PipelineOrder.arrive`
- `cutlass.pipeline.sm90.PipelineOrder.wait(self, state: Optional[PipelineState]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 819
  - Public imports: `cutlass.pipeline.PipelineOrder.wait`
- `cutlass.pipeline.sm90.ImmutableResourceHandle.__init__(origin: PipelineAsync, immutable_state: PipelineState)` — constructor, line 845
- `cutlass.pipeline.sm90.ImmutableResourceHandle.index(self) -> Int32` — method, line 850
- `cutlass.pipeline.sm90.ImmutableResourceHandle.count(self) -> Int32` — method, line 855
- `cutlass.pipeline.sm90.ImmutableResourceHandle.get_origin(self) -> PipelineAsync` — method, line 861
- `cutlass.pipeline.sm90.ImmutableResourceHandle.__extract_mlir_values__(self) -> list` — dunder method, line 865
- `cutlass.pipeline.sm90.ImmutableResourceHandle.__new_from_mlir_values__(self, values: 'list') -> 'ImmutableResourceHandle'` — dunder method, line 874
- `cutlass.pipeline.sm90.PipelineProducer.__init__(pipeline: PipelineAsync, state: PipelineState, group: CooperativeGroup)` — constructor, line 957
  - Public imports: `cutlass.pipeline.PipelineProducer.__init__`
- `cutlass.pipeline.sm90.PipelineProducer.clone(self) -> 'PipelineProducer'` — method, line 973
  - Public imports: `cutlass.pipeline.PipelineProducer.clone`
- `cutlass.pipeline.sm90.PipelineProducer.reset(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 978
  - Public imports: `cutlass.pipeline.PipelineProducer.reset`
- `cutlass.pipeline.sm90.PipelineProducer.current_handle(self) -> ImmutableResourceHandle` — method, line 987
  - Public imports: `cutlass.pipeline.PipelineProducer.current_handle`
- `cutlass.pipeline.sm90.PipelineProducer.acquire(self, try_acquire_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> ImmutableResourceHandle` — method, line 992
  - Public imports: `cutlass.pipeline.PipelineProducer.acquire`
- `cutlass.pipeline.sm90.PipelineProducer.advance(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 1017
  - Public imports: `cutlass.pipeline.PipelineProducer.advance`
- `cutlass.pipeline.sm90.PipelineProducer.acquire_and_advance(self, try_acquire_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> ImmutableResourceHandle` — method, line 1027
  - Public imports: `cutlass.pipeline.PipelineProducer.acquire_and_advance`
- `cutlass.pipeline.sm90.PipelineProducer.try_acquire(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — method, line 1054
  - Public imports: `cutlass.pipeline.PipelineProducer.try_acquire`
- `cutlass.pipeline.sm90.PipelineProducer.commit(self, handle: Optional[ImmutableResourceHandle]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 1072
  - Public imports: `cutlass.pipeline.PipelineProducer.commit`
- `cutlass.pipeline.sm90.PipelineProducer.tail(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 1096
  - Public imports: `cutlass.pipeline.PipelineProducer.tail`
- `cutlass.pipeline.sm90.PipelineProducer.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 1108
  - Public imports: `cutlass.pipeline.PipelineProducer.__extract_mlir_values__`
- `cutlass.pipeline.sm90.PipelineProducer.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'PipelineProducer'` — dunder method, line 1117
  - Public imports: `cutlass.pipeline.PipelineProducer.__new_from_mlir_values__`
- `cutlass.pipeline.sm90.PipelineConsumer.__init__(pipeline: PipelineAsync, state: PipelineState, group: CooperativeGroup)` — constructor, line 1202
  - Public imports: `cutlass.pipeline.PipelineConsumer.__init__`
- `cutlass.pipeline.sm90.PipelineConsumer.clone(self) -> 'PipelineConsumer'` — method, line 1218
  - Public imports: `cutlass.pipeline.PipelineConsumer.clone`
- `cutlass.pipeline.sm90.PipelineConsumer.reset(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 1223
  - Public imports: `cutlass.pipeline.PipelineConsumer.reset`
- `cutlass.pipeline.sm90.PipelineConsumer.current_handle(self) -> ImmutableResourceHandle` — method, line 1232
  - Public imports: `cutlass.pipeline.PipelineConsumer.current_handle`
- `cutlass.pipeline.sm90.PipelineConsumer.wait(self, try_wait_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ImmutableResourceHandle` — method, line 1237
  - Public imports: `cutlass.pipeline.PipelineConsumer.wait`
- `cutlass.pipeline.sm90.PipelineConsumer.advance(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 1261
  - Public imports: `cutlass.pipeline.PipelineConsumer.advance`
- `cutlass.pipeline.sm90.PipelineConsumer.wait_and_advance(self, try_wait_token: Optional[Boolean]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ImmutableResourceHandle` — method, line 1275
  - Public imports: `cutlass.pipeline.PipelineConsumer.wait_and_advance`
- `cutlass.pipeline.sm90.PipelineConsumer.try_wait(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — method, line 1300
  - Public imports: `cutlass.pipeline.PipelineConsumer.try_wait`
- `cutlass.pipeline.sm90.PipelineConsumer.release(self, handle: Optional[ImmutableResourceHandle]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 1317
  - Public imports: `cutlass.pipeline.PipelineConsumer.release`
- `cutlass.pipeline.sm90.PipelineConsumer.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 1335
  - Public imports: `cutlass.pipeline.PipelineConsumer.__extract_mlir_values__`
- `cutlass.pipeline.sm90.PipelineConsumer.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'PipelineConsumer'` — dunder method, line 1343
  - Public imports: `cutlass.pipeline.PipelineConsumer.__new_from_mlir_values__`

## `cutlass/utils/`

### `blackwell_helpers.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 44 example files; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.blackwell_helpers.OperandSource = cutlass.cute.nvgpu.tcgen05.mma.OperandSource` — public alias, line 69
- `cutlass.utils.blackwell_helpers.get_tma_aligned_contiguous_elements(elem_ty: Type[Numeric]) -> int` — function, line 74
- `cutlass.utils.blackwell_helpers.check_tma_tensor_alignment(tensor_name: str, elem_ty: Type[Numeric], contiguous_dim_size: int, contiguous_dim_name: str) -> None` — function, line 86
- `cutlass.utils.blackwell_helpers.check_gemm_tma_alignment(m: int, n: int, k: int, a_dtype: Type[Numeric], b_dtype: Type[Numeric], d_dtype: Type[Numeric] | None, a_major: str, b_major: str, d_major: str | None, *, output_tensor_name: str='D') -> None` — function, line 103
- `cutlass.utils.blackwell_helpers.compute_epilogue_tile_shape(cta_tile_shape: cute.Shape, use_2cta_instrs: bool, layout_d: LayoutEnum, elem_ty_d: Type[Numeric], *, layout_c: Optional[LayoutEnum]=None, elem_ty_c: Union[Type[Numeric], None]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Tile` — function, line 169
  - Public imports: `cutlass.utils.compute_epilogue_tile_shape`
- `cutlass.utils.blackwell_helpers.get_smem_store_op(layout_d: LayoutEnum, elem_ty_d: Type[Numeric], elem_ty_acc: Type[Numeric], tiled_tmem_load: cute.TiledCopy, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.CopyAtom` — function, line 256
  - Public imports: `cutlass.utils.get_smem_store_op`
- `cutlass.utils.blackwell_helpers.get_tmem_load_op(cta_tile_shape: cute.Shape, layout_d: LayoutEnum, elem_ty_d: Type[Numeric], elem_ty_acc: Type[Numeric], epi_tile: cute.Tile, use_2cta_instrs: bool, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.CopyAtom` — function, line 418
  - Public imports: `cutlass.utils.get_tmem_load_op`
- `cutlass.utils.blackwell_helpers.get_smem_layout_atom_ab(major_mode: OperandMajorMode, element_type: Type[Numeric], smem_shape_mn_k: cute.Tile, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> SmemLayoutAtomKind` — function, line 612
  - Public imports: `cutlass.utils.get_smem_layout_atom_ab`
- `cutlass.utils.blackwell_helpers.make_smem_layout(leading_mode: OperandMajorMode, smem_tile_shape: cute.Tile, a_dtype: Type[Numeric], num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[cute.Layout, cute.ComposedLayout]` — function, line 669
  - Public imports: `cutlass.utils.make_smem_layout`
- `cutlass.utils.blackwell_helpers.make_smem_layout_a(tiled_mma: cute.TiledMma, mma_tiler_mnk: cute.Tile, a_dtype: Type[Numeric], num_stages: int, *, is_k_major: Optional[bool]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[cute.Layout, cute.ComposedLayout]` — function, line 722
  - Public imports: `cutlass.utils.make_smem_layout_a`
- `cutlass.utils.blackwell_helpers.make_smem_layout_b(tiled_mma: cute.TiledMma, mma_tiler_mnk: cute.Tile, b_dtype: Type[Numeric], num_stages: int, *, is_k_major: Optional[bool]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[cute.Layout, cute.ComposedLayout]` — function, line 780
  - Public imports: `cutlass.utils.make_smem_layout_b`
- `cutlass.utils.blackwell_helpers.get_smem_layout_atom_epi(layout: LayoutEnum, element_type: Type[Numeric], epi_tile: cute.Tile, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> SmemLayoutAtomKind` — function, line 839
  - Public imports: `cutlass.utils.get_smem_layout_atom_epi`
- `cutlass.utils.blackwell_helpers.make_smem_layout_epi(epi_dtype: Type[Numeric], epi_layout: LayoutEnum, epi_tile: cute.Tile, epi_stage: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[cute.Layout, cute.ComposedLayout]` — function, line 891
  - Public imports: `cutlass.utils.make_smem_layout_epi`
- `cutlass.utils.blackwell_helpers.make_trivial_tiled_mma(a_dtype: Type[Numeric], b_dtype: Type[Numeric], a_leading_mode: OperandMajorMode, b_leading_mode: OperandMajorMode, acc_dtype: Type[Numeric], cta_group: CtaGroup, mma_tiler_mn: Tuple[int, int], a_source: OperandSource=OperandSource.SMEM, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.TiledMma` — overload, line 1011
  - Public imports: `cutlass.utils.make_trivial_tiled_mma`
- `cutlass.utils.blackwell_helpers.make_trivial_tiled_mma(*args: Any, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> cute.TiledMma` — function, line 1043
  - Public imports: `cutlass.utils.make_trivial_tiled_mma`
- `cutlass.utils.blackwell_helpers.make_blockscaled_trivial_tiled_mma(a_dtype: Type[Numeric], b_dtype: Type[Numeric], a_leading_mode: OperandMajorMode, b_leading_mode: OperandMajorMode, sf_dtype: Type[Numeric], sf_vec_size: int, cta_group: CtaGroup, mma_tiler_mn: Tuple[int, int], a_source: OperandSource=OperandSource.SMEM, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.TiledMma` — overload, line 1183
  - Public imports: `cutlass.utils.make_blockscaled_trivial_tiled_mma`
- `cutlass.utils.blackwell_helpers.make_blockscaled_trivial_tiled_mma(*args: Any, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> cute.TiledMma` — function, line 1219
  - Public imports: `cutlass.utils.make_blockscaled_trivial_tiled_mma`
- `cutlass.utils.blackwell_helpers.cluster_shape_to_tma_atom_A(cluster_shape_mnk: cute.Shape, atom_thr_id: cute.Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[CopyBulkTensorTileG2SMulticastOp, CopyBulkTensorTileG2SOp]` — function, line 1355
  - Public imports: `cutlass.utils.cluster_shape_to_tma_atom_A`
- `cutlass.utils.blackwell_helpers.cluster_shape_to_tma_atom_B(cluster_shape_mnk: cute.Shape, atom_thr_id: cute.Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[CopyBulkTensorTileG2SMulticastOp, CopyBulkTensorTileG2SOp]` — function, line 1405
  - Public imports: `cutlass.utils.cluster_shape_to_tma_atom_B`
- `cutlass.utils.blackwell_helpers.cluster_shape_to_tma_atom_SFB(cluster_shape_mnk: cute.Shape, atom_thr_id: cute.Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[CopyBulkTensorTileG2SMulticastOp, CopyBulkTensorTileG2SOp]` — function, line 1455
  - Public imports: `cutlass.utils.cluster_shape_to_tma_atom_SFB`
- `cutlass.utils.blackwell_helpers.sm120_get_smem_store_op(layout_d: LayoutEnum, elem_ty_d: Type[Numeric], elem_ty_acc: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.CopyAtom` — function, line 1503
- `cutlass.utils.blackwell_helpers.get_permutation_mnk(tile_shape_mnk: cute.Shape, sf_vec_size: int, use_mxf8f6f4: bool, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[int, int, int]` — function, line 1548
  - Public imports: `cutlass.utils.get_permutation_mnk`
- `cutlass.utils.blackwell_helpers.sm103_make_blockscaled_trivial_tiled_mma(sf_dtype: Type[Numeric], sf_vec_size: int, cta_group: CtaGroup, mma_tiler_mn: Tuple[int, int], a_source: OperandSource=OperandSource.SMEM) -> cute.TiledMma` — function, line 1591
- `cutlass.utils.blackwell_helpers.sm120_get_smem_store_op(layout_d: LayoutEnum, elem_ty_d: Type[Numeric], elem_ty_acc: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.CopyAtom` — function, line 1639
- `cutlass.utils.blackwell_helpers.compute_epilogue_tile_size(cta_tile_m: int, cta_tile_n: int, use_2cta: bool, elem_width_d: int, elem_width_c: int | None=None, d_is_m_major: bool=True, c_is_m_major: bool=True) -> tuple[int, int]` — function, line 1684
- `cutlass.utils.blackwell_helpers.compute_acc_tmem_cols_per_stage(cta_tile_m: int, cta_tile_n: int, use_2cta: bool, mma_n: int, transform_a_source_is_tmem: bool) -> int` — function, line 1862
- `cutlass.utils.blackwell_helpers.thrfrg_SFA(sfa_tensor: cute.Tensor, tiled_mma: cute.TiledMma) -> cute.Tensor` — function, line 1956
- `cutlass.utils.blackwell_helpers.thrfrg_SFB(sfb_tensor: cute.Tensor, tiled_mma: cute.TiledMma) -> cute.Tensor` — function, line 2023
- `cutlass.utils.blackwell_helpers.partition_fragment_SFA(sfa_tensor: cute.Tensor, thr_mma: cute.ThrMma, tidx: int) -> cute.Tensor` — function, line 2087
- `cutlass.utils.blackwell_helpers.partition_fragment_SFB(sfb_tensor: cute.Tensor, thr_mma: cute.ThrMma, tidx: int) -> cute.Tensor` — function, line 2102
- `cutlass.utils.blackwell_helpers.get_layoutSFA_TV(tiled_mma: cute.TiledMma) -> cute.Layout` — function, line 2118
- `cutlass.utils.blackwell_helpers.get_layoutSFB_TV(tiled_mma: cute.TiledMma) -> cute.Layout` — function, line 2157

### `block.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.block.block_copy(tiled_copy: TiledCopy, src: Tensor, dst: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> None` — function, line 152
  - Public imports: `cutlass.utils.block_copy`

### `blockscaled_layout.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 11 example files; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.blockscaled_layout.BlockScaledBasicChunk.__post_init__(self) -> None` — dunder method, line 40
  - Public imports: `cutlass.utils.BlockScaledBasicChunk.__post_init__`
- `cutlass.utils.blockscaled_layout.BlockScaledBasicChunk.layout(self) -> cute.Layout` — method, line 55
  - Public imports: `cutlass.utils.BlockScaledBasicChunk.layout`
- `cutlass.utils.blockscaled_layout.tile_atom_to_shape_SF(Shape: cute.Shape, sf_vec_size: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 66
  - Public imports: `cutlass.utils.tile_atom_to_shape_SF`
- `cutlass.utils.blockscaled_layout.make_smem_layout_sf(tile_shape: cute.Tile, sf_vec_size: int, num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 90
- `cutlass.utils.blockscaled_layout.make_smem_layout_sfa(tiled_mma: cute.TiledMma, mma_tiler_mnk: cute.Tile, sf_vec_size: int, num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 131
  - Public imports: `cutlass.utils.make_smem_layout_sfa`
- `cutlass.utils.blockscaled_layout.make_smem_layout_sfb(tiled_mma: cute.TiledMma, mma_tiler_mnk: cute.Tile, sf_vec_size: int, num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 199
  - Public imports: `cutlass.utils.make_smem_layout_sfb`
- `cutlass.utils.blockscaled_layout.sm120_make_smem_layout_sfa(tiled_mma: cute.TiledMma, tile_shape_mnk: cute.Tile, sf_vec_size: int, num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 267
- `cutlass.utils.blockscaled_layout.sm120_make_smem_layout_sfb(tiled_mma: cute.TiledMma, tile_shape_mnk: cute.Tile, sf_vec_size: int, num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 347
- `cutlass.utils.blockscaled_layout.make_tmem_layout_sfa(tiled_mma: cute.TiledMma, mma_tiler_mnk: cute.Tile, sf_vec_size: int, smem_layout: cute.Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 438
  - Public imports: `cutlass.utils.make_tmem_layout_sfa`
- `cutlass.utils.blockscaled_layout.make_tmem_layout_sfb(tiled_mma: cute.TiledMma, mma_tiler_mnk: cute.Tile, sf_vec_size: int, smem_layout: cute.Layout, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 476
  - Public imports: `cutlass.utils.make_tmem_layout_sfb`
- `cutlass.utils.blockscaled_layout.Sm103BlockScaledBasicChunk.__post_init__(self) -> None` — dunder method, line 527
- `cutlass.utils.blockscaled_layout.Sm103BlockScaledBasicChunk.layout(self) -> cute.Layout` — method, line 542
- `cutlass.utils.blockscaled_layout.sm103_make_smem_layout_sfa(tiled_mma: cute.TiledMma, mma_tiler: cute.Tile, sf_vec_size: int, num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 547
- `cutlass.utils.blockscaled_layout.sm103_make_smem_layout_sfb(tiled_mma: cute.TiledMma, mma_tiler: cute.Tile, sf_vec_size: int, num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Layout` — function, line 596

### `distributed.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 1 example file; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.distributed.multimem_red_release_gpu_add1(lock_ptr: Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 104
- `cutlass.utils.distributed.multimem_red_release_sys_add1(lock_ptr: Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 123
- `cutlass.utils.distributed.multimem_red_relaxed_gpu_add1(lock_ptr: Pointer, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 142
- `cutlass.utils.distributed.multimem_red_relaxed_sys_add1(lock_ptr: Pointer, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 160
- `cutlass.utils.distributed.multimem_red_add1(lock_ptr: Pointer, *, order: str, scope: str, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 178
- `cutlass.utils.distributed.red_add1(lock_ptr: Pointer, *, order: str, scope: str, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 202
- `cutlass.utils.distributed.spin_lock_atom_cas_relaxed_wait(lock_ptr: Pointer, *, expected_val: Int32, reset_val: Int32, scope: Literal['gpu', 'sys'], loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 226
- `cutlass.utils.distributed.spin_lock_atom_cas_acquire_wait(lock_ptr: Pointer, *, expected_val: Int32, reset_val: Int32, scope: Literal['gpu', 'sys'], loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 252
- `cutlass.utils.distributed.spin_lock_ld_lt_relaxed_wait(lock_ptr: Pointer, *, expected_val: Int32, scope: Literal['gpu', 'sys'], loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 278
- `cutlass.utils.distributed.multimem_ld_reduce_128bit_base(mc_ptr: Pointer, *, ptx_string: str='', loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32, Int32]` — function, line 308
- `cutlass.utils.distributed.multimem_ld_reduce_64bit_base(mc_ptr: Pointer, *, ptx_string: str='', loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32]` — function, line 332
- `cutlass.utils.distributed.multimem_ld_reduce_32bit_base(mc_ptr: Pointer, *, ptx_string: str='', loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32]` — function, line 356
- `cutlass.utils.distributed.multimem_st_4xb32(mc_ptr: Pointer, x: Int32, y: Int32, z: Int32, w: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 447
- `cutlass.utils.distributed.multimem_st_2xb32(mc_ptr: Pointer, x: Int32, y: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 472
- `cutlass.utils.distributed.multimem_st_1xb32(mc_ptr: Pointer, x: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 495
- `cutlass.utils.distributed.multimem_ld_reduce(mc_ptr: Pointer, *, dtype: Type[Numeric], num_elements: int, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Tuple[Int32, Int32, Int32, Int32], Tuple[Int32, Int32], Tuple[Int32]]` — function, line 521
- `cutlass.utils.distributed.multimem_st(mc_ptr: Pointer, *regs: Int32, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 579

### `dynamic_persistent_tile_scheduler.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileSchedulerParams.__init__(problem_shape_ntile_mnl: cute.Shape, cluster_shape_mnk: cute.Shape, swizzle_size: int=1, raster_along_m: bool=True, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 43
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileSchedulerParams.__init__`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileSchedulerParams.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 144
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileSchedulerParams.__extract_mlir_values__`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileSchedulerParams.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'ClcDynamicPersistentTileSchedulerParams'` — dunder method, line 181
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileSchedulerParams.__new_from_mlir_values__`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileSchedulerParams.get_grid_shape(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Integer, Integer, Integer]` — method, line 226
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileSchedulerParams.get_grid_shape`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.__init__(params: ClcDynamicPersistentTileSchedulerParams, cta_id_in_cluster: cute.Coord, num_tiles_executed: Int32, clc_response_ptr: cute.Pointer, block_idx: Tuple[Integer, Integer, Integer])` — constructor, line 274
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.__init__`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 302
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.__extract_mlir_values__`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'ClcDynamicPersistentTileScheduler'` — dunder method, line 309
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.__new_from_mlir_values__`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.create(params: ClcDynamicPersistentTileSchedulerParams, block_idx: Tuple[Integer, Integer, Integer], grid_dim: Tuple[Integer, Integer, Integer], clc_response_ptr: cute.Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ClcDynamicPersistentTileScheduler'` — method, line 331
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.create`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.get_grid_shape(params: ClcDynamicPersistentTileSchedulerParams, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Integer, Integer, Integer]` — method, line 381
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.get_grid_shape`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.work_tile_info_from_clc_response(self, result_addr: cute.Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> WorkTileInfo` — method, line 445
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.work_tile_info_from_clc_response`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.get_current_work(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> WorkTileInfo` — method, line 470
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.get_current_work`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.initial_work_tile_info(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> WorkTileInfo` — method, line 481
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.initial_work_tile_info`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.advance_to_next_work(self, mbarrier_addr: cute.Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 501
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.advance_to_next_work`
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler.num_tiles_executed(self) -> Int32` — method, line 516
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler.num_tiles_executed`

### `grouped_gemm_persistent_tile_scheduler.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupSearchResult.__init__(group_idx: Int32, cta_tile_idx_m: Int32, cta_tile_idx_n: Int32, problem_shape_m: Int32, problem_shape_n: Int32, problem_shape_k: Int32, cta_tile_count_k: Int32)` — constructor, line 54
  - Public imports: `cutlass.utils.GroupSearchResult.__init__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupSearchResult.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 72
  - Public imports: `cutlass.utils.GroupSearchResult.__extract_mlir_values__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupSearchResult.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'GroupSearchResult'` — dunder method, line 82
  - Public imports: `cutlass.utils.GroupSearchResult.__new_from_mlir_values__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupedGemmGroupSearchState.__init__(start_group_idx: Int32, tile_count_prev_group: Int32, tile_count_searched: Int32, found: Boolean)` — constructor, line 102
  - Public imports: `cutlass.utils.GroupedGemmGroupSearchState.__init__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupedGemmGroupSearchState.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 114
  - Public imports: `cutlass.utils.GroupedGemmGroupSearchState.__extract_mlir_values__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupedGemmGroupSearchState.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'GroupedGemmGroupSearchState'` — dunder method, line 121
  - Public imports: `cutlass.utils.GroupedGemmGroupSearchState.__new_from_mlir_values__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.create_initial_search_state() -> GroupedGemmGroupSearchState` — function, line 138
  - Public imports: `cutlass.utils.create_initial_search_state`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupedWorkTileInfo.__init__(tile_idx: cute.Coord, is_valid_tile: Boolean, group_search_result: GroupSearchResult)` — constructor, line 165
  - Public imports: `cutlass.utils.GroupedWorkTileInfo.__init__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupedWorkTileInfo.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 174
  - Public imports: `cutlass.utils.GroupedWorkTileInfo.__extract_mlir_values__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupedWorkTileInfo.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'GroupedWorkTileInfo'` — dunder method, line 180
  - Public imports: `cutlass.utils.GroupedWorkTileInfo.__new_from_mlir_values__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler.__init__(params: PersistentTileSchedulerParams, num_persistent_clusters: Int32, current_work_linear_idx: Int32, cta_id_in_cluster: cute.Coord, num_tiles_executed: Int32, cluster_tile_shape_mnk: tuple[int, int, int], search_state: GroupedGemmGroupSearchState, group_count: int, problem_shape_mnkl: cute.Tensor, cached_problem_shape_0: cute.Tensor, cached_problem_shape_1: cute.Tensor)` — constructor, line 217
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler.__init__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 248
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler.__extract_mlir_values__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'StaticPersistentGroupTileScheduler'` — dunder method, line 260
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler.__new_from_mlir_values__`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler.create(params: PersistentTileSchedulerParams, block_idx: Tuple[Integer, Integer, Integer], grid_dim: Tuple[Integer, Integer, Integer], cluster_tile_shape_mnk: tuple[int, int, int], initial_search_state: GroupedGemmGroupSearchState, group_count: int, problem_shape_mnkl: cute.Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'StaticPersistentGroupTileScheduler'` — method, line 303
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler.create`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler.num_tiles_executed(self) -> Int32` — method, line 379
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler.num_tiles_executed`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler.num_tiles_executed(self, value: Int32) -> None` — method, line 384
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler.num_tiles_executed`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler.prefetch_problem_shapes(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 445
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler.prefetch_problem_shapes`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler.delinearize_z(self, cta_tile_coord: tuple, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'GroupedWorkTileInfo'` — method, line 691
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler.delinearize_z`
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler.get_current_work(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> WorkTileInfo` — method, line 765
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler.get_current_work`

### `grouped_gemm_tile_scheduler_helper.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupSearchResult.__init__(group_idx: Int32, cta_tile_idx_m: Int32, cta_tile_idx_n: Int32, problem_shape_m: Int32, problem_shape_n: Int32, problem_shape_k: Int32, cta_tile_count_k: Int32)` — constructor, line 46
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupSearchResult.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 64
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupSearchResult.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'GroupSearchResult'` — dunder method, line 74
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmGroupSearchState.__init__(start_group_idx: Int32, tile_count_prev_group: Int32, tile_count_searched: Int32)` — constructor, line 94
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmGroupSearchState.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 104
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmGroupSearchState.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'GroupedGemmGroupSearchState'` — dunder method, line 110
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.create_initial_search_state() -> GroupedGemmGroupSearchState` — function, line 125
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmTileSchedulerHelper.__init__(group_count: int, tile_sched_params: PersistentTileSchedulerParams, cluster_tile_shape_mnk: tuple[int, int, int], search_state: GroupedGemmGroupSearchState)` — constructor, line 153
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmTileSchedulerHelper.__extract_mlir_values__(self) -> List[ir.Value]` — dunder method, line 166
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmTileSchedulerHelper.__new_from_mlir_values__(self, values: List[ir.Value]) -> 'GroupedGemmTileSchedulerHelper'` — dunder method, line 171
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmTileSchedulerHelper.delinearize_z(self, cta_tile_coord: tuple, problem_shape_mnkl: cute.Tensor) -> GroupSearchResult` — method, line 193
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmTileSchedulerHelper.search_cluster_tile_count_k(self, cta_tile_coord: tuple, problem_shape_mnkl: cute.Tensor) -> Tuple[Int32, Int32]` — method, line 247

### `hardware_info.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 2 example files; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.hardware_info.HardwareInfo.__init__(device_id: int=0)` — constructor, line 33
  - Public imports: `cutlass.utils.HardwareInfo.__init__`
- `cutlass.utils.hardware_info.HardwareInfo.get_max_active_clusters(self, cluster_size: int, stream: driver.CUstream=None) -> int` — method, line 45
  - Public imports: `cutlass.utils.HardwareInfo.get_max_active_clusters`
- `cutlass.utils.hardware_info.HardwareInfo.get_l2_cache_size_in_bytes(self) -> int` — method, line 142
  - Public imports: `cutlass.utils.HardwareInfo.get_l2_cache_size_in_bytes`
- `cutlass.utils.hardware_info.HardwareInfo.get_device_multiprocessor_count(self) -> int` — method, line 150
  - Public imports: `cutlass.utils.HardwareInfo.get_device_multiprocessor_count`

### `hopper_helpers.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 6 example files; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.hopper_helpers.OperandSource = cutlass.cute.nvgpu.warpgroup.mma.OperandSource` — public alias, line 40
- `cutlass.utils.hopper_helpers.get_smem_store_op(layout_d: LayoutEnum, elem_ty_d: Type[Numeric], elem_ty_acc: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.CopyAtom` — function, line 44
- `cutlass.utils.hopper_helpers.sm90_get_smem_store_op = cutlass.utils.hopper_helpers.get_smem_store_op` — public alias, line 89
  - Public imports: `cutlass.utils.sm90_get_smem_store_op`
- `cutlass.utils.hopper_helpers.make_trivial_tiled_mma(a_dtype: Type[Numeric], b_dtype: Type[Numeric], a_leading_mode: OperandMajorMode, b_leading_mode: OperandMajorMode, acc_dtype: Type[Numeric], atom_layout_mnk: Tuple[int, int, int], tiler_mn: Tuple[int, int], a_source: OperandSource=OperandSource.SMEM, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.TiledMma` — function, line 92
  - Public imports: `cutlass.utils.sm90_make_trivial_tiled_mma`
- `cutlass.utils.hopper_helpers.get_smem_layout_atom(layout: LayoutEnum, element_type: Type[Numeric], major_mode_size: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'cute.nvgpu.warpgroup.SmemLayoutAtomKind'` — function, line 173
  - Public imports: `cutlass.utils.sm90_get_smem_layout_atom`
- `cutlass.utils.hopper_helpers.make_smem_layout_a(a_layout: LayoutEnum, mma_tiler_mnk: cute.Tile, a_dtype: Type[Numeric], num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[cute.Layout, cute.ComposedLayout]` — function, line 216
  - Public imports: `cutlass.utils.sm90_make_smem_layout_a`
- `cutlass.utils.hopper_helpers.make_smem_layout_b(b_layout: LayoutEnum, mma_tiler_mnk: cute.Tile, b_dtype: Type[Numeric], num_stages: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[cute.Layout, cute.ComposedLayout]` — function, line 273
  - Public imports: `cutlass.utils.sm90_make_smem_layout_b`
- `cutlass.utils.hopper_helpers.make_smem_layout_epi(epi_dtype: Type[Numeric], epi_layout: LayoutEnum, epi_tile: cute.Tile, epi_stage: int, smem_trg_shape: Optional[cute.Layout]=None, smem_order: Optional[tuple]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[cute.Layout, cute.ComposedLayout]` — function, line 329
  - Public imports: `cutlass.utils.sm90_make_smem_layout_epi`
- `cutlass.utils.hopper_helpers.compute_tile_shape_or_override(tile_shape_mnk: tuple[int, int, int], element_type: type[Numeric], is_cooperative: bool=False, epi_tile_override: Optional[tuple[int, int]]=None) -> tuple[int, int]` — function, line 400
  - Public imports: `cutlass.utils.compute_tile_shape_or_override`

### `layout.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.layout.LayoutEnum.mma_major_mode(self) -> OperandMajorMode` — method, line 22
  - Public imports: `cutlass.utils.LayoutEnum.mma_major_mode`
- `cutlass.utils.layout.LayoutEnum.sm90_mma_major_mode(self) -> OperandMajorMode` — method, line 27
  - Public imports: `cutlass.utils.LayoutEnum.sm90_mma_major_mode`
- `cutlass.utils.layout.LayoutEnum.is_k_major_a(self) -> bool` — method, line 32
  - Public imports: `cutlass.utils.LayoutEnum.is_k_major_a`
- `cutlass.utils.layout.LayoutEnum.is_m_major_a(self) -> bool` — method, line 35
  - Public imports: `cutlass.utils.LayoutEnum.is_m_major_a`
- `cutlass.utils.layout.LayoutEnum.is_n_major_b(self) -> bool` — method, line 38
  - Public imports: `cutlass.utils.LayoutEnum.is_n_major_b`
- `cutlass.utils.layout.LayoutEnum.is_k_major_b(self) -> bool` — method, line 41
  - Public imports: `cutlass.utils.LayoutEnum.is_k_major_b`
- `cutlass.utils.layout.LayoutEnum.is_n_major_c(self) -> bool` — method, line 44
  - Public imports: `cutlass.utils.LayoutEnum.is_n_major_c`
- `cutlass.utils.layout.LayoutEnum.is_m_major_c(self) -> bool` — method, line 47
  - Public imports: `cutlass.utils.LayoutEnum.is_m_major_c`
- `cutlass.utils.layout.LayoutEnum.from_tensor(tensor: cute.Tensor) -> 'LayoutEnum'` — method, line 51
  - Public imports: `cutlass.utils.LayoutEnum.from_tensor`

### `mixed_input_helpers.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 4 example files; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.mixed_input_helpers.scale_tma_partition(tCsS: cute.Tensor, tCgS: cute.Tensor, tma_atom_s: cute.CopyAtom, block_in_cluster_coord_vmnk: cute.Coord, scale_cta_layout: cute.Layout) -> tuple[cute.Tensor, cute.Tensor]` — function, line 44
  - Public imports: `cutlass.utils.scale_tma_partition`
- `cutlass.utils.mixed_input_helpers.transform_partition(transform_a_source: tcgen05.OperandSource, scale_mode: TransformMode, copy_atom_a_input: cute.CopyAtom, copy_atom_a_transform: cute.CopyAtom, sA_input: cute.Tensor, A_transform: cute.Tensor, transform_local_tidx: cutlass.Int32) -> tuple[Optional[cute.TiledCopy], Optional[cute.TiledCopy], cute.Tensor, cute.Tensor]` — function, line 104
  - Public imports: `cutlass.utils.transform_partition`
- `cutlass.utils.mixed_input_helpers.scale_partition(src_copy_a: cute.TiledCopy, tCsS: cute.Tensor, transform_local_tidx: cutlass.Int32, mma_dtype: type[cutlass.Numeric]) -> tuple[cute.TiledCopy, cute.Tensor, cute.Tensor, cute.Tensor]` — function, line 192
  - Public imports: `cutlass.utils.scale_partition`
- `cutlass.utils.mixed_input_helpers.epilog_gmem_copy_and_partition(c_dtype: type[cutlass.Numeric], tidx: cutlass.Int32, tma_atom_c: Optional[cute.CopyAtom], tiled_copy_t2r: Optional[cute.TiledCopy], gC_mnl_tma: Optional[cute.Tensor], gC_mnl_simt: Optional[cute.Tensor], epi_tile: cute.Tile, sC: cute.Tensor) -> tuple[Optional[cute.CopyAtom], Optional[cute.Tensor], Optional[cute.Tensor], Optional[cute.CopyAtom], Optional[cute.Tensor]]` — function, line 238
  - Public imports: `cutlass.utils.epilog_gmem_copy_and_partition`
- `cutlass.utils.mixed_input_helpers.epilog_smem_copy_and_partition(c_layout: LayoutEnum, c_dtype: type[cutlass.Numeric], acc_dtype: type[cutlass.Numeric], tiled_copy_t2r: cute.TiledCopy, tTR_rC: cute.Tensor, tidx: cutlass.Int32, sC: cute.Tensor) -> tuple[cute.TiledCopy, cute.Tensor, cute.Tensor]` — function, line 314
  - Public imports: `cutlass.utils.epilog_smem_copy_and_partition`
- `cutlass.utils.mixed_input_helpers.epilog_tmem_copy_and_partition(cta_tile_shape_mnk: tuple[int, int, int], c_layout: LayoutEnum, c_dtype: type[cutlass.Numeric], acc_dtype: type[cutlass.Numeric], tidx: cutlass.Int32, tAcc: cute.Tensor, gC_mnl: cute.Tensor, epi_tile: cute.Tile, use_2cta_instrs: Union[cutlass.Boolean, bool]) -> tuple[cute.TiledCopy, cute.Tensor, cute.Tensor]` — function, line 353
  - Public imports: `cutlass.utils.epilog_tmem_copy_and_partition`
- `cutlass.utils.mixed_input_helpers.get_gmem_layout_scale(scale_shape_mkl: tuple[int, int, int], scale_granularity_m: int, scale_granularity_k: int, scale_major_mode: cutlass.cute.nvgpu.OperandMajorMode) -> cute.Layout` — function, line 420
  - Public imports: `cutlass.utils.get_gmem_layout_scale`
- `cutlass.utils.mixed_input_helpers.get_smem_layout_scale(mma_tiler: tuple[int, int, int], use_2cta_instrs: bool, scale_granularity_m: int, scale_granularity_k: int, scale_major_mode: cutlass.cute.nvgpu.OperandMajorMode, a_scale_dtype: type[cutlass.Numeric], num_scale_load2trans_stage: int) -> tuple[tuple[int, int], cute.ComposedLayout, cute.ComposedLayout]` — function, line 460
  - Public imports: `cutlass.utils.get_smem_layout_scale`
- `cutlass.utils.mixed_input_helpers.compute_smem_layout(tiled_mma: cute.TiledMma, mma_tiler_mnk: tuple[int, int, int], a_dtype: type[cutlass.Numeric], b_dtype: type[cutlass.Numeric], load2trans_stage_count: int, trans2mma_stage_count: int) -> tuple[cute.ComposedLayout, cute.ComposedLayout, cute.ComposedLayout]` — function, line 535
  - Public imports: `cutlass.utils.compute_smem_layout`
- `cutlass.utils.mixed_input_helpers.get_transform_a_source(a_major_mode: cutlass.cute.nvgpu.OperandMajorMode) -> tcgen05.OperandSource` — function, line 590
  - Public imports: `cutlass.utils.get_transform_a_source`
- `cutlass.utils.mixed_input_helpers.get_tma_atom_kind(mcast: cutlass.Boolean, use_2cta_instrs: bool, is_b: bool) -> Union[cpasync.CopyBulkTensorTileG2SMulticastOp, cpasync.CopyBulkTensorTileG2SOp]` — function, line 602
  - Public imports: `cutlass.utils.get_tma_atom_kind`
- `cutlass.utils.mixed_input_helpers.get_copy_atom_a_transform(mma_dtype: type[cutlass.Numeric], use_2cta_instrs: bool, transform_a_source: tcgen05.OperandSource, a_smem_shape: cute.Shape, a_dtype: type[cutlass.Numeric]) -> cute.CopyAtom` — function, line 621
  - Public imports: `cutlass.utils.get_copy_atom_a_transform`
- `cutlass.utils.mixed_input_helpers.is_valid_scale_granularity(scale_granularity_m: int, scale_granularity_k: int, a_dtype: type[cutlass.Numeric], k: int, mma_tiler_k: int) -> bool` — function, line 647
  - Public imports: `cutlass.utils.is_valid_scale_granularity`
- `cutlass.utils.mixed_input_helpers.is_shuffle_a(a_major: str, k: int, a_dtype: type[cutlass.Numeric], mma_dtype: type[cutlass.Numeric], scale_granularity_k: int) -> bool` — function, line 671
  - Public imports: `cutlass.utils.is_shuffle_a`
- `cutlass.utils.mixed_input_helpers.is_valid_tensor_alignment(m: int, n: int, k: int, a_dtype: type[cutlass.Numeric], b_dtype: type[cutlass.Numeric], c_dtype: type[cutlass.Numeric], scale_dtype: type[cutlass.Numeric], a_major: str, b_major: str, c_major: str, mma_tiler_mnk: tuple[int, int, int], use_2cta_instrs: bool, cluster_shape_mn: tuple[int, int], scale_granularity_m: int, scale_granularity_k: int) -> bool` — function, line 693
  - Public imports: `cutlass.utils.is_valid_tensor_alignment`
- `cutlass.utils.mixed_input_helpers.is_valid_mma_tiler_and_cluster_shape(mma_tiler: tuple[int, int, int], cluster_shape_mn: tuple[int, int], use_2cta_instrs: bool) -> bool` — function, line 752
  - Public imports: `cutlass.utils.is_valid_mma_tiler_and_cluster_shape`
- `cutlass.utils.mixed_input_helpers.get_divisibility(contiguous_dim_size: int, upper_bound: int=128) -> int` — function, line 767
  - Public imports: `cutlass.utils.get_divisibility`
- `cutlass.utils.mixed_input_helpers.ContiguousGGSearchState.__init__(last_tile_count: cutlass.Int32, cur_boundary: cutlass.Int32, cur_tile_count: cutlass.Int32, cur_group_idx: cutlass.Int32, cur_offset: cutlass.Int32, cur_start: cutlass.Int32)` — constructor, line 801
- `cutlass.utils.mixed_input_helpers.ContiguousGGSearchState.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 817
- `cutlass.utils.mixed_input_helpers.ContiguousGGSearchState.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'ContiguousGGSearchState'` — dunder method, line 826
- `cutlass.utils.mixed_input_helpers.create_initial_contiguous_group_search_state() -> ContiguousGGSearchState` — function, line 845
  - Public imports: `cutlass.utils.create_initial_contiguous_group_search_state`
- `cutlass.utils.mixed_input_helpers.ContiguousGroupWorkTileInfo.__init__(group_count: int, cta_coord_m: cutlass.Int32, coord_n: cutlass.Int32, group_idx: cutlass.Int32, distance_to_boundary: cutlass.Int32)` — constructor, line 876
- `cutlass.utils.mixed_input_helpers.ContiguousGroupWorkTileInfo.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 890
- `cutlass.utils.mixed_input_helpers.ContiguousGroupWorkTileInfo.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'ContiguousGroupWorkTileInfo'` — dunder method, line 897
- `cutlass.utils.mixed_input_helpers.ContiguousGroupWorkTileInfo.is_valid_tile(self) -> Boolean` — method, line 916
- `cutlass.utils.mixed_input_helpers.contiguous_group_search(cluster_tile_shape_mnk: tuple[int, int, int], group_count: cutlass.Int32, linear_idx: cutlass.Int32, search_state: ContiguousGGSearchState, cumsum: cute.Tensor, search_mode: int) -> ContiguousGGSearchState` — function, line 921
  - Public imports: `cutlass.utils.contiguous_group_search`
- `cutlass.utils.mixed_input_helpers.make_contiguous_group_work_tile_info(group_count: int, sTile_info: cute.Tensor) -> ContiguousGroupWorkTileInfo` — function, line 969
  - Public imports: `cutlass.utils.make_contiguous_group_work_tile_info`
- `cutlass.utils.mixed_input_helpers.cvt_tensor_a(src: cute.Tensor, dtype: type[cutlass.Numeric], shuffle: bool) -> cute.TensorSSA` — function, line 982
  - Public imports: `cutlass.utils.cvt_tensor_a`
- `cutlass.utils.mixed_input_helpers.store_transformed_a(src_a: cute.Tensor, dst_a: cute.Tensor, copy_atom_a: Optional[cute.CopyAtom]) -> None` — function, line 1010
  - Public imports: `cutlass.utils.store_transformed_a`

### `smem_allocator.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.smem_allocator.SmemAllocator.capacity_in_bytes(compute_capability: Optional[str]=None) -> int` — method, line 79
  - Public imports: `cutlass.utils.SmemAllocator.capacity_in_bytes`
- `cutlass.utils.smem_allocator.SmemAllocator.__init__(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 99
  - Public imports: `cutlass.utils.SmemAllocator.__init__`
- `cutlass.utils.smem_allocator.SmemAllocator.allocate(self, size_or_type: int, byte_alignment: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method overload, line 120
  - Public imports: `cutlass.utils.SmemAllocator.allocate`
- `cutlass.utils.smem_allocator.SmemAllocator.allocate(self, size_or_type: Type[Numeric], byte_alignment: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method overload, line 130
  - Public imports: `cutlass.utils.SmemAllocator.allocate`
- `cutlass.utils.smem_allocator.SmemAllocator.allocate(self, size_or_type: cute.struct, byte_alignment: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method overload, line 140
  - Public imports: `cutlass.utils.SmemAllocator.allocate`
- `cutlass.utils.smem_allocator.SmemAllocator.allocate(self, size_or_type: Any, byte_alignment: int=1, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 150
  - Public imports: `cutlass.utils.SmemAllocator.allocate`
- `cutlass.utils.smem_allocator.SmemAllocator.allocate_array(self, element_type: Union[Type[Numeric],], num_elems: int=1, *, byte_alignment: int=1, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 231
  - Public imports: `cutlass.utils.SmemAllocator.allocate_array`
- `cutlass.utils.smem_allocator.SmemAllocator.allocate_tensor(self, element_type: Union[Type[Numeric],], layout: Union[int, cute.Layout, cute.ComposedLayout], byte_alignment: int=1, swizzle: Optional[cute.Swizzle]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Tensor` — method, line 274
  - Public imports: `cutlass.utils.SmemAllocator.allocate_tensor`
- `cutlass.utils.smem_allocator.get_smem_capacity_in_bytes = cutlass.utils.smem_allocator.SmemAllocator.capacity_in_bytes` — public alias, line 357
  - Public imports: `cutlass.utils.get_smem_capacity_in_bytes`

### `static_persistent_tile_scheduler.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.static_persistent_tile_scheduler.WorkTileInfo.__init__(tile_idx: cute.Coord, is_valid_tile: Boolean)` — constructor, line 42
  - Public imports: `cutlass.utils.WorkTileInfo.__init__`
- `cutlass.utils.static_persistent_tile_scheduler.WorkTileInfo.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 46
  - Public imports: `cutlass.utils.WorkTileInfo.__extract_mlir_values__`
- `cutlass.utils.static_persistent_tile_scheduler.WorkTileInfo.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'WorkTileInfo'` — dunder method, line 51
  - Public imports: `cutlass.utils.WorkTileInfo.__new_from_mlir_values__`
- `cutlass.utils.static_persistent_tile_scheduler.WorkTileInfo.is_valid_tile(self) -> Boolean` — method, line 58
  - Public imports: `cutlass.utils.WorkTileInfo.is_valid_tile`
- `cutlass.utils.static_persistent_tile_scheduler.WorkTileInfo.tile_idx(self) -> cute.Coord` — method, line 68
  - Public imports: `cutlass.utils.WorkTileInfo.tile_idx`
- `cutlass.utils.static_persistent_tile_scheduler.PersistentTileSchedulerParams.__init__(problem_shape_ntile_mnl: cute.Shape, cluster_shape_mnk: cute.Shape, swizzle_size: int=1, raster_along_m: bool=True, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 92
  - Public imports: `cutlass.utils.PersistentTileSchedulerParams.__init__`
- `cutlass.utils.static_persistent_tile_scheduler.PersistentTileSchedulerParams.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 212
  - Public imports: `cutlass.utils.PersistentTileSchedulerParams.__extract_mlir_values__`
- `cutlass.utils.static_persistent_tile_scheduler.PersistentTileSchedulerParams.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'PersistentTileSchedulerParams'` — dunder method, line 249
  - Public imports: `cutlass.utils.PersistentTileSchedulerParams.__new_from_mlir_values__`
- `cutlass.utils.static_persistent_tile_scheduler.PersistentTileSchedulerParams.get_grid_shape(self, max_active_clusters: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Integer, Integer, Integer]` — method, line 291
  - Public imports: `cutlass.utils.PersistentTileSchedulerParams.get_grid_shape`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler.__init__(params: PersistentTileSchedulerParams, num_persistent_clusters: Int32, current_work_linear_idx: Int32, cta_id_in_cluster: cute.Coord, num_tiles_executed: Int32)` — constructor, line 354
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler.__init__`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 382
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler.__extract_mlir_values__`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'StaticPersistentTileScheduler'` — dunder method, line 393
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler.__new_from_mlir_values__`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler.create(params: PersistentTileSchedulerParams, block_idx: Tuple[Integer, Integer, Integer], grid_dim: Tuple[Integer, Integer, Integer], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'StaticPersistentTileScheduler'` — method, line 424
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler.create`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler.get_grid_shape(params: PersistentTileSchedulerParams, max_active_clusters: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Integer, Integer, Integer]` — method, line 475
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler.get_grid_shape`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler.get_current_work(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> WorkTileInfo` — method, line 584
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler.get_current_work`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler.initial_work_tile_info(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> WorkTileInfo` — method, line 595
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler.initial_work_tile_info`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler.advance_to_next_work(self, *, advance_count: int=1, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 604
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler.advance_to_next_work`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler.num_tiles_executed(self) -> Int32` — method, line 617
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler.num_tiles_executed`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentRuntimeTileScheduler.__init__(params: PersistentTileSchedulerParams, num_persistent_clusters: Int32, current_work_linear_idx: Int32, cta_id_in_cluster: cute.Coord, num_tiles_executed: Int32, inner_mode: int=1)` — constructor, line 637
  - Public imports: `cutlass.utils.StaticPersistentRuntimeTileScheduler.__init__`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentRuntimeTileScheduler.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'StaticPersistentRuntimeTileScheduler'` — dunder method, line 675
  - Public imports: `cutlass.utils.StaticPersistentRuntimeTileScheduler.__new_from_mlir_values__`
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentRuntimeTileScheduler.create(params: PersistentTileSchedulerParams, block_idx: Tuple[Integer, Integer, Integer], grid_dim: Tuple[Integer, Integer, Integer], inner_mode: int=1, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'StaticPersistentRuntimeTileScheduler'` — method, line 707
  - Public imports: `cutlass.utils.StaticPersistentRuntimeTileScheduler.create`

### `tensormap_manager.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.tensormap_manager.TensorMapManager.get_tensormap_ptr(self, ptr: cute.Pointer, address_space: _cute_ir.AddressSpace=_cute_ir.AddressSpace.gmem, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 54
  - Public imports: `cutlass.utils.TensorMapManager.get_tensormap_ptr`
- `cutlass.utils.tensormap_manager.TensorMapManager.init_tensormap_from_atom(self, copy_atom: cute.CopyAtom, dst_ptr: cute.Pointer, warp_id: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 87
  - Public imports: `cutlass.utils.TensorMapManager.init_tensormap_from_atom`
- `cutlass.utils.tensormap_manager.TensorMapManager.fence_tensormap_initialization(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 106
  - Public imports: `cutlass.utils.TensorMapManager.fence_tensormap_initialization`
- `cutlass.utils.tensormap_manager.TensorMapManager.fence_tensormap_update(self, tensormap_ptr: cute.Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 118
  - Public imports: `cutlass.utils.TensorMapManager.fence_tensormap_update`
- `cutlass.utils.tensormap_manager.TensorMapManager.update_tensormap(self, tensor_gmem: Tuple[cute.Tensor, ...], tma_copy_atom: Tuple[cute.CopyAtom, ...], tensormap_gmem_ptr: Tuple[cute.Pointer, ...], warp_id: int, tensormap_smem_ptr: Tuple[cute.Pointer, ...], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 130
  - Public imports: `cutlass.utils.TensorMapManager.update_tensormap`

### `tmem_allocator.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.tmem_allocator.compute_tmem_cols_from_layout(layout: cute.Layout, dtype: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> int` — function, line 37
  - Public imports: `cutlass.utils.compute_tmem_cols_from_layout`
- `cutlass.utils.tmem_allocator.TmemBufferPool.__init__(base_ptr: cute.Pointer, total_cols: int)` — constructor, line 113
  - Public imports: `cutlass.utils.TmemBufferPool.__init__`
- `cutlass.utils.tmem_allocator.TmemBufferPool.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 130
  - Public imports: `cutlass.utils.TmemBufferPool.__extract_mlir_values__`
- `cutlass.utils.tmem_allocator.TmemBufferPool.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'TmemBufferPool'` — dunder method, line 133
  - Public imports: `cutlass.utils.TmemBufferPool.__new_from_mlir_values__`
- `cutlass.utils.tmem_allocator.TmemBufferPool.base_ptr(self) -> cute.Pointer` — method, line 141
  - Public imports: `cutlass.utils.TmemBufferPool.base_ptr`
- `cutlass.utils.tmem_allocator.TmemBufferPool.total_cols(self) -> int` — method, line 146
  - Public imports: `cutlass.utils.TmemBufferPool.total_cols`
- `cutlass.utils.tmem_allocator.TmemBufferPool.current_offset(self) -> int` — method, line 151
  - Public imports: `cutlass.utils.TmemBufferPool.current_offset`
- `cutlass.utils.tmem_allocator.TmemBufferPool.remaining_cols(self) -> int` — method, line 156
  - Public imports: `cutlass.utils.TmemBufferPool.remaining_cols`
- `cutlass.utils.tmem_allocator.TmemBufferPool.allocate(self, size: Union[int, cute.Layout], dtype: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 161
  - Public imports: `cutlass.utils.TmemBufferPool.allocate`
- `cutlass.utils.tmem_allocator.TmemBufferPool.allocate_tensor(self, layout: cute.Layout, dtype: Type[Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Tensor` — method, line 220
  - Public imports: `cutlass.utils.TmemBufferPool.allocate_tensor`
- `cutlass.utils.tmem_allocator.TmemAllocator.__init__(alloc_result_dst_smem_ptr: cute.Pointer, barrier_for_retrieve: pipeline.NamedBarrier, allocator_warp_id: int=0, is_two_cta: bool=False, num_allocated_columns: int=0, two_cta_tmem_dealloc_mbar_ptr: Optional[cute.Pointer]=None, *, arch: str='sm_100', initialize_mbarrier: bool=True, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 299
  - Public imports: `cutlass.utils.TmemAllocator.__init__`
- `cutlass.utils.tmem_allocator.TmemAllocator.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 360
  - Public imports: `cutlass.utils.TmemAllocator.__extract_mlir_values__`
- `cutlass.utils.tmem_allocator.TmemAllocator.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'TmemAllocator'` — dunder method, line 369
  - Public imports: `cutlass.utils.TmemAllocator.__new_from_mlir_values__`
- `cutlass.utils.tmem_allocator.TmemAllocator.check_valid_num_columns(self, num_columns: int) -> bool` — method, line 394
  - Public imports: `cutlass.utils.TmemAllocator.check_valid_num_columns`
- `cutlass.utils.tmem_allocator.TmemAllocator.allocate(self, num_columns: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 418
  - Public imports: `cutlass.utils.TmemAllocator.allocate`
- `cutlass.utils.tmem_allocator.TmemAllocator.wait_for_alloc(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 453
  - Public imports: `cutlass.utils.TmemAllocator.wait_for_alloc`
- `cutlass.utils.tmem_allocator.TmemAllocator.retrieve_ptr(self, dtype: Type[Numeric]=Float32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> cute.Pointer` — method, line 466
  - Public imports: `cutlass.utils.TmemAllocator.retrieve_ptr`
- `cutlass.utils.tmem_allocator.TmemAllocator.reserve(self, num_columns: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> TmemBufferPool` — method, line 487
  - Public imports: `cutlass.utils.TmemAllocator.reserve`
- `cutlass.utils.tmem_allocator.TmemAllocator.relinquish_alloc_permit(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 524
  - Public imports: `cutlass.utils.TmemAllocator.relinquish_alloc_permit`
- `cutlass.utils.tmem_allocator.TmemAllocator.free(self, tmem_ptr: cute.Pointer, num_columns: int=0, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 545
  - Public imports: `cutlass.utils.TmemAllocator.free`
- `cutlass.utils.tmem_allocator.get_num_tmem_alloc_cols(tmem_tensors: Union[cute.Tensor, List[cute.Tensor]], rounding: bool=True, *, arch: str='sm_100', loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> int` — function, line 641
  - Public imports: `cutlass.utils.get_num_tmem_alloc_cols`

## `cutlass/utils/gemm/`

### `sm100.py`

#### Kernel construction, scheduling, and pipeline helpers

**Traits:** Surface: direct kernel-authoring surface; Example usage: observed module import in 2 example files; Abstraction distance: 0 (direct); Stability: public; Blast radius: medium.

- `cutlass.utils.gemm.sm100.transform_partitioned_tensor_layout(tensor: cute.Tensor) -> cute.Tensor` — function, line 26
- `cutlass.utils.gemm.sm100.epilogue_tmem_copy_and_partition(gemm_kernel: Any, tidx: Int32, tAcc: cute.Tensor, tCgC: cute.Tensor, epi_tile: cute.Tile, use_2cta_instrs: Union[Boolean, bool]) -> Tuple[cute.TiledCopy, cute.Tensor, cute.Tensor]` — function, line 66
- `cutlass.utils.gemm.sm100.epilogue_smem_copy_and_partition(gemm_kernel: Any, tiled_copy_t2r: cute.TiledCopy, tTR_rC: cute.Tensor, tidx: Int32, sC: cute.Tensor) -> Tuple[cute.TiledCopy, cute.Tensor, cute.Tensor]` — function, line 130
- `cutlass.utils.gemm.sm100.epilogue_tma_store(gemm_kernel: Any, epi_tidx: Int32, warp_idx: Int32, tma_atom_c: cute.CopyAtom, tCtAcc_base: cute.Tensor, sC: cute.Tensor, tCgC_base: cute.Tensor, epi_tile: cute.Tile, num_tiles_executed: Int32, epilogue_op: Constexpr, mma_tile_coord_mnl: Tuple[Int32, Int32, Int32], acc_consumer_state: pipeline.PipelineState, acc_pipeline: pipeline.PipelineAsync, c_pipeline: pipeline.PipelineTmaStore) -> pipeline.PipelineState` — function, line 168
- `cutlass.utils.gemm.sm100.epilogue(gemm_kernel: Any, epi_tidx: Int32, tCtAcc_base: cute.Tensor, tCgC_base: cute.Tensor, epi_tile: cute.Tile, epilogue_op: Constexpr, mma_tile_coord_mnl: Tuple[Int32, Int32, Int32], acc_consumer_state: pipeline.PipelineState, acc_pipeline: pipeline.PipelineAsync, tCcC_base: Optional[cute.Tensor]=None, mC_mnl: Optional[cute.Tensor]=None, overlapping_accum: Constexpr=False) -> pipeline.PipelineState` — function, line 298

# Priority 2: Host, integration, and launch surface

## `cutlass/`

### `torch.py`

#### Torch host tensor and stream integration

**Traits:** Surface: host, integration, and launch surface; Example usage: observed module import in 63 example files; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.torch.dtype(ty: Type[Numeric]) -> 'torch.dtype'` — function, line 38
- `cutlass.torch.as_tensor(pointer: Any, shape: Any, torch_type: 'torch.dtype') -> 'torch.Tensor'` — function, line 65
- `cutlass.torch.create_and_permute_torch_tensor(shape: Tuple[int, ...], dtype: 'torch.dtype', permute_order: Optional[Tuple[int, ...]]=None, init_type: TensorInitType=TensorInitType.RANDOM, init_config: Optional[Union[RandomInitConfig, ScalarInitConfig, GaussianInitConfig]]=None, device: Optional[torch.device]=None) -> 'torch.Tensor'` — function, line 117
- `cutlass.torch.get_leading_dim(torch_tensor: torch.Tensor) -> int` — function, line 170
- `cutlass.torch.convert_cute_tensor(f32_torch_tensor: 'torch.Tensor', cute_tensor: Tensor, dtype: Type[Numeric], is_dynamic_layout: bool=True) -> Tensor` — function, line 180
- `cutlass.torch.default_stream() -> cuda.CUstream` — function, line 216
- `cutlass.torch.current_stream() -> cuda.CUstream` — function, line 225
- `cutlass.torch.matrix(l: int, mode0: int, mode1: int, is_mode0_major: bool, cutlass_dtype: Type[Numeric], init_type: TensorInitType=TensorInitType.RANDOM, init_config: Optional[Union[RandomInitConfig, ScalarInitConfig, GaussianInitConfig]]=None, device: Optional[torch.device]=None) -> torch.Tensor` — function, line 234
- `cutlass.torch.cute_tensor_like(data_ref: torch.Tensor, cutlass_dtype: Type[Numeric], is_dynamic_layout: bool, assumed_align: Optional[int]=None) -> tuple[Tensor, torch.Tensor]` — function, line 289
- `cutlass.torch.prepare_tensors_for_gemm(mnkl: Tuple[int, int, int, int] | Tuple[int, int, int], a_dtype: Type[Numeric], b_dtype: Type[Numeric], c_dtype: Type[Numeric]) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]` — function, line 340

## `cutlass/base_dsl/`

### `ffi.py`

#### Foreign-function integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.ffi.mangle(name: str) -> str` — function, line 76
- `cutlass.base_dsl.ffi.to_types(t: Any) -> set[Any]` — function, line 81
- `cutlass.base_dsl.ffi.default_name_mangler(self: 'FFI') -> str` — function, line 90
- `cutlass.base_dsl.ffi.type_is_concrete(typ: Any) -> bool` — function, line 110
- `cutlass.base_dsl.ffi.is_concrete(func: Any) -> bool` — function, line 125
- `cutlass.base_dsl.ffi.ExternCallHandler.__init__(func: Any, name: str, inline: bool, source: BitCode | None, name_mangler: Any, overloaded: bool | None, implicit_convert: Any)` — constructor, line 196
- `cutlass.base_dsl.ffi.ExternCallHandler.try_match(self, args: tuple[Any, ...], overload: Any) -> tuple[bool, list[Any] | None, list[Any] | None]` — method, line 236
- `cutlass.base_dsl.ffi.ExternCallHandler.__call__(self, *args: Any, **kwargs: Any) -> Any; operator ()` — dunder method, line 343
- `cutlass.base_dsl.ffi.extern(func: Any=None, *, name: str | None=None, inline: bool=True, source: BitCode | None=None, name_mangler: Any=None, overloaded: bool | None=None, implicit_convert: Any=None) -> Any` — function, line 385
- `cutlass.base_dsl.ffi.FFI.__init__(*, name: str | None, params_types: list[Any] | None=None, return_type: Any=None, inline: bool=True, source: Any=None, overloaded: bool=False, name_mangler: Any=None, implicit_convert: Any=None)` — constructor, line 496
- `cutlass.base_dsl.ffi.FFI.full_name(self) -> str | None` — method, line 559
- `cutlass.base_dsl.ffi.FFI.dynamic_params_types(self) -> list[Any]` — method, line 565
- `cutlass.base_dsl.ffi.FFI.__call__(self, *args: Any, **kwargs: Any) -> Any; operator ()` — dunder method, line 627

## `cutlass/base_dsl/export/`

### `c_header_generator.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.export.c_header_generator.CHeaderArguments.__bool__(self) -> bool; operator bool()` — dunder method, line 59
  - Public imports: `cutlass.base_dsl.export.CHeaderArguments.__bool__`
- `cutlass.base_dsl.export.c_header_generator.CHeaderArguments.__str__(self) -> str; operator str()` — dunder method, line 62
  - Public imports: `cutlass.base_dsl.export.CHeaderArguments.__str__`
- `cutlass.base_dsl.export.c_header_generator.CHeaderGenerator.__call__(self, symbol_prefix: str, export_module: ir.Module, args_spec: ExecutionArgs, function_name: str, kernel_info: dict[str, list[Any]], c_header_arguments: CHeaderArguments, dsl_name: str) -> str; operator (); operand types: symbol_prefix: str, export_module: ir.Module, args_spec: ExecutionArgs, function_name: str, kernel_info: dict[str, list[Any]], c_header_arguments: CHeaderArguments, dsl_name: str` — dunder method, line 311
  - Public imports: `cutlass.base_dsl.export.CHeaderGenerator.__call__`

### `export.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.export.export.get_export_module(ir_module: ir.Module, symbol_prefix: str, *, preserve_symbols: set[str] | None=None) -> ir.Module` — function, line 31
  - Public imports: `cutlass.base_dsl.export.get_export_module`
- `cutlass.base_dsl.export.export.SignatureProcessor.dumps(self, signature: inspect.Signature) -> bytes` — method, line 123
  - Public imports: `cutlass.base_dsl.export.SignatureProcessor.dumps`
- `cutlass.base_dsl.export.export.SignatureProcessor.loads(self, signature_bytes: bytes) -> inspect.Signature` — method, line 126
  - Public imports: `cutlass.base_dsl.export.SignatureProcessor.loads`
- `cutlass.base_dsl.export.export.encode_metadata_into_ir_module(prefix: str, ir_module: ir.Module, signature: inspect.Signature, function_name: str, kernel_info: dict, signature_processor: SignatureProcessor, object_file_version: str) -> ir.Module` — function, line 130
  - Public imports: `cutlass.base_dsl.export.encode_metadata_into_ir_module`
- `cutlass.base_dsl.export.export.decode_metadata_from_execution_engine(prefix: str, execution_engine: 'BinaryExecutionEngine', signature_processor: SignatureProcessor) -> tuple[inspect.Signature, str | None, dict, str | None]` — function, line 198
  - Public imports: `cutlass.base_dsl.export.decode_metadata_from_execution_engine`

### `external_binary_module.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.export.external_binary_module.LoadProvider.__init__(dsl: type[BaseDSL], signature_processor: SignatureProcessor, version_checker: Callable[..., Any], execution_engine_constructor: Callable[..., Any], jit_function_constructor: Callable[..., Any])` — constructor, line 50
  - Public imports: `cutlass.base_dsl.export.LoadProvider.__init__`
- `cutlass.base_dsl.export.external_binary_module.ExternalBinaryModule.__init__(file_path: str, enable_tvm_ffi: bool=False)` — constructor, line 71
  - Public imports: `cutlass.base_dsl.export.ExternalBinaryModule.__init__`
- `cutlass.base_dsl.export.external_binary_module.ExternalBinaryModule.__getattr__(self, function_prefix: str) -> Any` — dunder method, line 96
  - Public imports: `cutlass.base_dsl.export.ExternalBinaryModule.__getattr__`
- `cutlass.base_dsl.export.external_binary_module.ExternalBinaryModule.__getitem__(self, function_prefix: str) -> Any; operator []; operand types: function_prefix: str` — dunder method, line 156
  - Public imports: `cutlass.base_dsl.export.ExternalBinaryModule.__getitem__`

## `cutlass/base_dsl/runtime/`

### `cuda.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: observed module import in 1 example file; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.runtime.cuda.get_compute_capability_major_minor(device_id: int=0) -> tuple[int | None, int | None]` — function, line 102
- `cutlass.base_dsl.runtime.cuda.DeviceInfo.pretty_str(self) -> str` — method, line 180
- `cutlass.base_dsl.runtime.cuda.get_device_info() -> DeviceInfo` — function, line 223
- `cutlass.base_dsl.runtime.cuda.checkCudaErrors(result: Any) -> Any` — function, line 300
- `cutlass.base_dsl.runtime.cuda.get_current_device() -> Any` — function, line 327
- `cutlass.base_dsl.runtime.cuda.get_device(device_id: int) -> Any` — function, line 340
- `cutlass.base_dsl.runtime.cuda.initialize_cuda_context(device_id: int=0, flags: int=0) -> Any` — function, line 373
- `cutlass.base_dsl.runtime.cuda.device_primary_context_retain(device: Any) -> Any` — function, line 423
- `cutlass.base_dsl.runtime.cuda.device_primary_context_release(device: Any) -> None` — function, line 436
- `cutlass.base_dsl.runtime.cuda.DevicePrimaryContext.__init__(device: Any)` — constructor, line 453
- `cutlass.base_dsl.runtime.cuda.DevicePrimaryContext.__del__(self) -> None` — dunder method, line 457
- `cutlass.base_dsl.runtime.cuda.load_cubin_module(cubin_file: str) -> Any` — function, line 461
- `cutlass.base_dsl.runtime.cuda.unload_cubin_module(module: Any) -> None` — function, line 482
- `cutlass.base_dsl.runtime.cuda.load_cubin_module_data(cubin_data: bytes) -> Any` — function, line 493
- `cutlass.base_dsl.runtime.cuda.get_kernel_function(module: Any, kernel_name: str) -> Any` — function, line 510
- `cutlass.base_dsl.runtime.cuda.load_library(cubin_file: str) -> Any` — function, line 529
- `cutlass.base_dsl.runtime.cuda.unload_library(library: Any) -> None` — function, line 545
- `cutlass.base_dsl.runtime.cuda.load_library_data(cubin_data: bytes | int) -> Any` — function, line 557
- `cutlass.base_dsl.runtime.cuda.get_library_kernel(library: Any, kernel_name: str) -> Any` — function, line 577
- `cutlass.base_dsl.runtime.cuda.get_function_from_kernel(kernel: Any) -> Any` — function, line 596
- `cutlass.base_dsl.runtime.cuda.load_library_from_file(file_path: str | os.PathLike[str]) -> Any` — function, line 612
- `cutlass.base_dsl.runtime.cuda.launch_kernel(kernel: Any, grid_dims: tuple[int, int, int], block_dims: tuple[int, int, int], stream: Any, smem_size: int, kernel_args: Any | None=None) -> None` — function, line 637
- `cutlass.base_dsl.runtime.cuda.stream_sync(stream: Any) -> None` — function, line 685
- `cutlass.base_dsl.runtime.cuda.stream_create(id: int=0) -> Any` — function, line 696
- `cutlass.base_dsl.runtime.cuda.stream_destroy(stream: Any) -> None` — function, line 711
- `cutlass.base_dsl.runtime.cuda.context_destroy(context: Any) -> None` — function, line 722
- `cutlass.base_dsl.runtime.cuda.allocate(size_in_bytes: int, stream: Any | None=None) -> Any` — function, line 733
- `cutlass.base_dsl.runtime.cuda.deallocate(device_pointer: Any, stream: Any | None=None) -> None` — function, line 753
- `cutlass.base_dsl.runtime.cuda.memcpy_h2d(host_pointer: int, device_pointer: Any, size_in_bytes: int, stream: Any | None=None) -> None` — function, line 771
- `cutlass.base_dsl.runtime.cuda.memcpy_d2h(host_pointer: int, device_pointer: Any, size_in_bytes: int, stream: Any | None=None) -> None` — function, line 805
- `cutlass.base_dsl.runtime.cuda.default_stream() -> Any` — function, line 839
- `cutlass.base_dsl.runtime.cuda.get_driver_version() -> Any` — function, line 849
- `cutlass.base_dsl.runtime.cuda.set_kernel_attribute(kernel: Any, attribute: Any, value: int, device: Any | None=None) -> Any` — function, line 863
- `cutlass.base_dsl.runtime.cuda.get_device_attribute(attribute: Any, device_id: int=0) -> Any` — function, line 894

### `device_tensor.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.runtime.device_tensor.allocate(tensor: TensorDescriptor, stream: Any=None) -> None` — function, line 20
- `cutlass.base_dsl.runtime.device_tensor.deallocate(tensor: TensorDescriptor, stream: Any=None) -> None` — function, line 36
- `cutlass.base_dsl.runtime.device_tensor.copy_to_gpu(tensor: TensorDescriptor, do_allocate: bool=True, stream: Any=None) -> TensorDescriptor` — function, line 55
- `cutlass.base_dsl.runtime.device_tensor.copy_from_gpu(tensor: TensorDescriptor, do_deallocate: bool=True, stream: Any=None) -> None` — function, line 72
- `cutlass.base_dsl.runtime.device_tensor.to_gpu(tensor: Any, stream: Any=None) -> TensorDescriptor` — function, line 97
- `cutlass.base_dsl.runtime.device_tensor.from_gpu(tensor: Any, stream: Any=None) -> TensorDescriptor` — function, line 114

### `jit_arg_adapters.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.runtime.jit_arg_adapters.is_arg_annotation_constexpr(arg_annotation: Any, arg_name: str, arg_index: int, owning_func: Optional[Callable[..., Any]]) -> bool` — function, line 41
  - Public imports: `cutlass.cutlass_dsl.is_arg_annotation_constexpr`
- `cutlass.base_dsl.runtime.jit_arg_adapters.is_argument_constexpr(arg: Any, arg_annotation: Any, arg_name: str, arg_index: int, owning_func: Callable[..., Any]) -> bool` — function, line 78
  - Public imports: `cutlass.cutlass_dsl.is_argument_constexpr`
- `cutlass.base_dsl.runtime.jit_arg_adapters.JitArgAdapterRegistry.register_jit_arg_adapter(cls, *dargs: Any, **dkwargs: Any) -> Any` — method, line 123
  - Public imports: `cutlass.JitArgAdapterRegistry.register_jit_arg_adapter`, `cutlass.cutlass_dsl.JitArgAdapterRegistry.register_jit_arg_adapter`
- `cutlass.base_dsl.runtime.jit_arg_adapters.JitArgAdapterRegistry.get_registered_adapter(cls, arg: object) -> Any` — method, line 174
  - Public imports: `cutlass.JitArgAdapterRegistry.get_registered_adapter`, `cutlass.cutlass_dsl.JitArgAdapterRegistry.get_registered_adapter`
- `cutlass.base_dsl.runtime.jit_arg_adapters.JitArgAdapterRegistry.set_default_dataclass_adapter(cls, adapter: Callable[[object], Any]) -> None` — method, line 189
  - Public imports: `cutlass.JitArgAdapterRegistry.set_default_dataclass_adapter`, `cutlass.cutlass_dsl.JitArgAdapterRegistry.set_default_dataclass_adapter`
- `cutlass.base_dsl.runtime.jit_arg_adapters.DefaultDataclassAdapter.__init__(arg: object)` — constructor, line 201
  - Public imports: `cutlass.cutlass_dsl.DefaultDataclassAdapter.__init__`
- `cutlass.base_dsl.runtime.jit_arg_adapters.DefaultDataclassAdapter.__c_pointers__(self) -> list[Any]` — dunder method, line 218
  - Public imports: `cutlass.cutlass_dsl.DefaultDataclassAdapter.__c_pointers__`
- `cutlass.base_dsl.runtime.jit_arg_adapters.DefaultDataclassAdapter.__get_mlir_types__(self) -> list[Any]` — dunder method, line 221
  - Public imports: `cutlass.cutlass_dsl.DefaultDataclassAdapter.__get_mlir_types__`
- `cutlass.base_dsl.runtime.jit_arg_adapters.DefaultDataclassAdapter.__new_from_mlir_values__(self, values: list[Any]) -> Any` — dunder method, line 229
  - Public imports: `cutlass.cutlass_dsl.DefaultDataclassAdapter.__new_from_mlir_values__`
- `cutlass.base_dsl.runtime.jit_arg_adapters.DefaultDataclassAdapter.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 242
  - Public imports: `cutlass.cutlass_dsl.DefaultDataclassAdapter.__extract_mlir_values__`

### `stream_adapter.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.runtime.stream_adapter.StreamAdapter.__init__(arg: Any)` — constructor, line 31
- `cutlass.base_dsl.runtime.stream_adapter.StreamAdapter.__new_from_mlir_values__(self, values: list[Any]) -> Any` — dunder method, line 35
- `cutlass.base_dsl.runtime.stream_adapter.StreamAdapter.__c_pointers__(self) -> list[Any]` — dunder method, line 39
- `cutlass.base_dsl.runtime.stream_adapter.StreamAdapter.__get_mlir_types__(self) -> list[Any]` — dunder method, line 42

### `tensor_descriptor.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.__init__(tensor: Any)` — constructor, line 54
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.can_transformed_to_dlpack(dl_tensor: object) -> bool` — method, line 80
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.is_in_device(self) -> bool` — method, line 88
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.device_id(self) -> int` — method, line 93
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.pointer(self) -> Any` — method, line 100
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.element_type(self) -> type` — method, line 108
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.shape(self) -> tuple[int, ...]` — method, line 137
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.rank(self) -> int` — method, line 142
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.strides(self) -> tuple[int, ...]` — method, line 147
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.element_size_in_bytes(self) -> int` — method, line 152
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.size_in_bytes(self) -> int` — method, line 157
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.__str__(self) -> str; operator str(); semantic configuration: dtype_code == _dpack.DLDataTypeCode.kDLInt` — dunder method, line 170
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor.is_compatible(maybe_tensor_descriptor: object) -> bool` — method, line 197
- `cutlass.base_dsl.runtime.tensor_descriptor.from_tensor(tensor: Any) -> TensorDescriptor` — function, line 204
- `cutlass.base_dsl.runtime.tensor_descriptor.to_tensor(tensor_descriptor: TensorDescriptor) -> Any` — function, line 209

## `cutlass/base_dsl/tvm_ffi_builder/`

### `call_provider.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.tvm_ffi_builder.call_provider.NopCallProvider.__call__(self, current_block: ir.Block, context: CallContext) -> ir.Block; operator (); operand types: current_block: ir.Block, context: CallContext` — dunder method, line 38
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.NopCallProvider.__call__`
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider.__init__(target_func: str, include_num_args: bool=False, struct_call: bool=False, flatten_tuple_params: bool=True)` — constructor, line 67
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider.__init__`
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider.get_callee_struct_for_param_tensor(self, param: spec.Tensor, current_block: ir.Block, data: ir.Value, shape: list[ir.Value], strides: list[ir.Value], flatten_struct: ir.Type) -> ir.Type` — method, line 86
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider.get_callee_struct_for_param_tensor`
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider.pack_param_tensor(self, current_block: ir.Block, context: CallContext, param: spec.Tensor) -> tuple[ir.Type, ir.Value]` — method, line 98
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider.pack_param_tensor`
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider.pack_param_var(self, current_block: ir.Block, context: CallContext, param: spec.Var) -> tuple[ir.Type, ir.Value]` — method, line 161
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider.pack_param_var`
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider.pack_param_shape(self, current_block: ir.Block, context: CallContext, param: spec.Shape) -> tuple[ir.Type, ir.Value]` — method, line 171
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider.pack_param_shape`
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider.pack_params(self, current_block: ir.Block, context: CallContext) -> list[tuple[ir.Type, ir.Value]]` — method, line 183
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider.pack_params`
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider.generate_llvm_call(self, current_block: ir.Block, call_operands: list[ir.Value], context: CallContext) -> ir.Block` — method, line 221
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider.generate_llvm_call`
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider.load_to_call_operands(self, struct_type: Union[ir.Type, tuple[ir.Type]], alloca: Union[ir.Value, tuple[ir.Value]]) -> list[ir.Value]` — method, line 238
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider.load_to_call_operands`
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider.__call__(self, current_block: ir.Block, context: CallContext) -> ir.Block; operator (); operand types: current_block: ir.Block, context: CallContext` — dunder method, line 253
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider.__call__`

### `mlir_builder.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder.__init__()` — constructor, line 27
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder.ptr_type_with_address_space(self, address_space: Optional[int]=None) -> ir.Type` — method, line 43
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder.as_attr(self, tp: ir.Type) -> ir.TypeAttr` — method, line 51
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder.int_type(self, bits: int) -> ir.Type` — method, line 55
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder.uint_type(self, bits: int) -> ir.Type` — method, line 59
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder.struct_type(self, *, name: Optional[str]=None, fields: Sequence[ir.Type]=(), packed: bool=False) -> ir.Type` — method, line 63
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder.identified_struct_type(self, name: str) -> ir.Type` — method, line 94
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder.func_type(self, *, params: Sequence[ir.Type]=(), ret: ir.Type) -> ir.Type` — method, line 98
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder.global_dtor_entry_type(self) -> ir.Type` — method, line 117
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.__init__()` — constructor, line 136
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.integer_constant(self, tp: ir.Type, value: int) -> ir.Value` — method, line 145
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.i32(self, value: int) -> ir.Value` — method, line 149
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.ui32(self, value: int) -> ir.Value` — method, line 153
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.i1(self, value: int) -> ir.Value` — method, line 157
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.i8(self, value: int) -> ir.Value` — method, line 161
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.i16(self, value: int) -> ir.Value` — method, line 165
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.i64(self, value: int) -> ir.Value` — method, line 169
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.mul(self, lhs: ir.Value, rhs: ir.Value) -> ir.Value` — method, line 173
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.not_equal(self, lhs: ir.Value, rhs: ir.Value) -> ir.Value` — method, line 178
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.equal(self, lhs: ir.Value, rhs: ir.Value) -> ir.Value` — method, line 182
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.or_(self, lhs: ir.Value, rhs: ir.Value) -> ir.Value` — method, line 186
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.and_(self, lhs: ir.Value, rhs: ir.Value) -> ir.Value` — method, line 190
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.not_(self, value: ir.Value) -> ir.Value` — method, line 194
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.i64_divisible_const(self, value: ir.Value, align_const: int) -> ir.Value` — method, line 201
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.br(self, target_block: ir.Block, *, args: Optional[list[ir.Value]]=None) -> None` — method, line 236
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.address_of(self, name: str, tp: ir.Type) -> ir.Value` — method, line 256
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.getelementptr(self, ptr: ir.Value, constant_indices: Sequence[int], elem_type: ir.Type) -> ir.Value` — method, line 260
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.return_(self, ret: Optional[ir.Value]=None) -> None` — method, line 300
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.cond_br(self, cond: ir.Value, true_block: ir.Block, false_block: ir.Block, *, branch_weights: Optional[tuple[int, int]]=None, true_dest_operands: Sequence[ir.Value]=(), false_dest_operands: Sequence[ir.Value]=()) -> None` — method, line 304
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.define_global_string(self, content: str) -> str` — method, line 354
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.function(self, name: str, params_type: Sequence[ir.Type], ret_type: ir.Type, internal: bool=False, llvm_func_attrs: Sequence[str]=()) -> tuple[list[ir.Value], ir.Block]` — method, line 375
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.declare_extern_func(self, name: str, params: Sequence[ir.Type], ret: ir.Type) -> None` — method, line 411
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.create_alloca(self, entry_block: ir.Block, alloca_type: ir.Type, array_size: int) -> ir.Value` — method, line 422
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.pack_values_to_alloca(self, current_block: ir.Block, entry_block: ir.Block, values: Sequence[ir.Value]) -> tuple[ir.Type, ir.Value]` — method, line 435
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.find_operations_in_module(self, module: ir.Module, name: str) -> list[ir.Operation]` — method, line 475
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder.find_func_in_module(self, module: ir.Module, name: str) -> Optional[ir.Operation]` — method, line 485

### `spec.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.tvm_ffi_builder.spec.DefaultConfig.__init__(*, device_type: Optional[str]=None)` — constructor, line 32
- `cutlass.base_dsl.tvm_ffi_builder.spec.DefaultConfig.__enter__(self) -> 'DefaultConfig'; operator with` — dunder method, line 44
- `cutlass.base_dsl.tvm_ffi_builder.spec.DefaultConfig.__exit__(self, exc_type: Optional[type], exc_val: Optional[BaseException], exc_tb: Optional[object]) -> None; operator with; operand types: exc_type: Optional[type], exc_val: Optional[BaseException], exc_tb: Optional[object]` — dunder method, line 50
- `cutlass.base_dsl.tvm_ffi_builder.spec.DefaultConfig.current(cls) -> Optional['DefaultConfig']` — method, line 60
- `cutlass.base_dsl.tvm_ffi_builder.spec.Var.__init__(name: str, dtype: Union[str, 'tvm_ffi.dtype'], *, divisibility: Optional[int]=None)` — constructor, line 104
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.Var.__init__`
- `cutlass.base_dsl.tvm_ffi_builder.spec.Shape.__init__(name: str, shape: list[Union[int, Var]])` — constructor, line 141
- `cutlass.base_dsl.tvm_ffi_builder.spec.Tensor.__init__(name: str, shape: Sequence[Union[int, Var]], dtype: Union[str, 'tvm_ffi.dtype'], *, device_type: Optional[str]=None, device_id: Optional[Var]=None, strides: Optional[Sequence[Var]]=None, map_tensor_dtype_f4x2_to_f4: bool=False, data_alignment: Optional[int]=None)` — constructor, line 191
- `cutlass.base_dsl.tvm_ffi_builder.spec.Stream.__init__(name: str)` — constructor, line 251
- `cutlass.base_dsl.tvm_ffi_builder.spec.EnvStream.__init__(name: str)` — constructor, line 276
- `cutlass.base_dsl.tvm_ffi_builder.spec.DataPointer.__init__(name: str, address_space: Optional[int]=None)` — constructor, line 306
- `cutlass.base_dsl.tvm_ffi_builder.spec.ConstNone.__init__(name: str)` — constructor, line 330
- `cutlass.base_dsl.tvm_ffi_builder.spec.TupleParam.__init__(name: str, params: list[Param])` — constructor, line 353
- `cutlass.base_dsl.tvm_ffi_builder.spec.format_param_type(param: Param) -> str` — function, line 367
- `cutlass.base_dsl.tvm_ffi_builder.spec.signature(name: str, params: list[Param]) -> str` — function, line 421
- `cutlass.base_dsl.tvm_ffi_builder.spec.create_map_tensor_dtype_f4x2_to_f4_spec(f4_tensor_spec: Tensor) -> Tensor` — function, line 457

### `tvm_ffi_builder.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.ArgContext.get(self) -> list[str]` — method, line 46
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.ArgContext.get_field_name(self, field_suffix: str) -> str` — method, line 63
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.ArgContext.get_element_context(self, element_index: int) -> 'ArgContext'` — method, line 77
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.CallProvider.__call__(self, current_block: ir.Block, context: CallContext) -> ir.Block; operator (); operand types: current_block: ir.Block, context: CallContext` — dunder method, line 128
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.CallProvider.__call__`
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.__init__()` — constructor, line 180
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.get_object_cell_ptr(self, obj: ir.Value) -> ir.Value` — method, line 276
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_ffi_any_array_item_type_index(self, args: ir.Value, index: int) -> ir.Value` — method, line 296
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_ffi_any_array_item_v_int64(self, args: ir.Value, index: int) -> ir.Value` — method, line 330
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_ffi_any_array_item_v_float64(self, args: ir.Value, index: int) -> ir.Value` — method, line 348
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_ffi_any_array_item_v_ptr(self, args: ir.Value, index: int, address_space: Optional[int]=None) -> ir.Value` — method, line 366
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_shape_cell_data_ptr(self, shape_cell: ir.Value) -> ir.Value` — method, line 387
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_shape_cell_size_as_i64(self, shape_cell: ir.Value) -> ir.Value` — method, line 396
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_array_cell_data_ptr(self, array_cell: ir.Value) -> ir.Value` — method, line 406
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_array_cell_size_as_i64(self, array_cell: ir.Value) -> ir.Value` — method, line 415
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_i64_array_item(self, data: ir.Value, index: int) -> ir.Value` — method, line 424
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_data_ptr(self, dltensor: ir.Value) -> ir.Value` — method, line 435
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_device_type(self, dltensor: ir.Value) -> ir.Value` — method, line 446
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_device_id(self, dltensor: ir.Value) -> ir.Value` — method, line 457
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_dtype_code(self, dltensor: ir.Value) -> ir.Value` — method, line 468
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_dtype_bits(self, dltensor: ir.Value) -> ir.Value` — method, line 479
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_dtype_lanes(self, dltensor: ir.Value) -> ir.Value` — method, line 490
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_ndim(self, dltensor: ir.Value) -> ir.Value` — method, line 501
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_shape(self, dltensor: ir.Value) -> ir.Value` — method, line 512
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_strides(self, dltensor: ir.Value) -> ir.Value` — method, line 522
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.load_dltensor_byte_offset(self, dltensor: ir.Value) -> ir.Value` — method, line 532
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.downcast_i64_to_lower_bits(self, v_int64: ir.Value, target_dtype: 'tvm_ffi.dtype') -> ir.Value` — method, line 543
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.is_contiguous(self, expected_shape: list[Union[spec.Var, int]], loaded_shape: list[ir.Value], loaded_strides: list[ir.Value]) -> ir.Value` — method, line 573
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.get_or_create_set_raised_from_cstr_parts(self, num_parts: int) -> str` — method, line 620
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.raise_error_and_return(self, error_kind: str, error_message_parts: list[Union[str, ir.Value]]) -> None` — method, line 723
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder.check_condition(self, current_block: ir.Block, fcond: Callable[[], ir.Value], error_kind: str, error_message_parts: list[str]) -> ir.Block` — method, line 775
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.__init__(module: ir.Module)` — constructor, line 826
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.find_or_declare_extern_func(self, name: str, params: Sequence[ir.Type], ret: ir.Type) -> None` — method, line 835
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_int(self, current_block: ir.Block, param: spec.Var, args: ir.Value, arg_index: int, arg_context: ArgContext) -> ir.Block` — method, line 862
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_float(self, current_block: ir.Block, param: spec.Var, args: ir.Value, arg_index: int, arg_context: ArgContext) -> ir.Block` — method, line 910
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_opaque_handle(self, current_block: ir.Block, param: spec.Var, args: ir.Value, arg_index: int, arg_context: ArgContext, *, allow_int_as_ptr: bool=False, address_space: Optional[int]=None) -> ir.Block` — method, line 1019
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_const_none(self, current_block: ir.Block, param: spec.ConstNone, args: ir.Value, arg_index: int, arg_context: ArgContext) -> ir.Block` — method, line 1076
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.check_int_value_dtype_bound(self, current_block: ir.Block, value: ir.Value, dtype: 'tvm_ffi.dtype', error_msg_context: list[str]) -> ir.Block` — method, line 1109
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.check_int_value_divisibility(self, current_block: ir.Block, value: ir.Value, divisibility: int, error_msg_context: list[str], *, skip_check_predicate: Optional[ir.Value]=None) -> ir.Block` — method, line 1164
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.set_or_check_matched_var_binding(self, current_block: ir.Block, var: Union[spec.Var, int], value: ir.Value, error_msg_context: list[str], arg_field_name: str, *, skip_check_predicate: Optional[ir.Value]=None, skip_cast_and_check: bool=False) -> ir.Block` — method, line 1210
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.set_or_check_matched_var_binding_from_shape(self, current_block: ir.Block, var: Union[spec.Var, int], value: ir.Value, field_suffix: str, shape_index: int, arg_context: ArgContext, *, skip_check_predicate: Optional[ir.Value]=None) -> ir.Block` — method, line 1286
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_shape_from_ffi_array(self, current_block: ir.Block, param: spec.Shape, arg_context: ArgContext, array_cell: ir.Value) -> tuple[ir.Block, list[ir.Value]]` — method, line 1315
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_shape_from_ffi_shape(self, current_block: ir.Block, param: spec.Shape, arg_context: ArgContext, shape_cell: ir.Value) -> tuple[ir.Block, list[ir.Value]]` — method, line 1385
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_shape(self, current_block: ir.Block, param: spec.Shape, args: ir.Value, arg_index: int, arg_context: ArgContext) -> ir.Block` — method, line 1417
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_tensor_dltensor_ptr(self, current_block: ir.Block, param: spec.Tensor, args: ir.Value, arg_index: int, arg_context: ArgContext) -> tuple[ir.Block, ir.Value]` — method, line 1506
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_tensor(self, current_block: ir.Block, param: spec.Tensor, args: ir.Value, arg_index: int, arg_context: ArgContext) -> ir.Block` — method, line 1579
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_stream(self, current_block: ir.Block, param: spec.Stream, args: ir.Value, arg_index: int, arg_context: ArgContext) -> ir.Block` — method, line 1761
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_data_pointer(self, current_block: ir.Block, param: spec.DataPointer, args: ir.Value, arg_index: int, arg_context: ArgContext) -> ir.Block` — method, line 1780
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.find_env_stream(self, params: list[spec.Param]) -> Optional[ir.Value]` — method, line 1800
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.get_expected_num_args(self, params: list[spec.Param]) -> int` — method, line 1829
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param_tuple(self, current_block: ir.Block, param: spec.TupleParam, args: ir.Value, arg_index: int, arg_context: ArgContext) -> ir.Block` — method, line 1837
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.decode_param(self, current_block: ir.Block, param: spec.Param, args: ir.Value, arg_index: int, arg_context: ArgContext) -> ir.Block` — method, line 1899
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.setup_env_stream_params(self, current_block: ir.Block, params: list[spec.Param], env_stream: Optional[ir.Value]) -> ir.Block` — method, line 1979
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder.attach_ffi_func(self, symbol_name: str, params: Sequence[spec.Param], call_provider: CallProvider, fn_display_name: Optional[str]=None) -> None` — method, line 1999
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.attach_ffi_func(module: ir.Module, symbol_name: str, params: Sequence[spec.Param], call_provider: CallProvider, fn_display_name: Optional[str]=None) -> None` — function, line 2113
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.attach_ffi_func`
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.rename_tvm_ffi_function(module: ir.Module, old_name: str, new_name: str) -> None` — function, line 2140
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.rename_tvm_ffi_function`

## `cutlass/cute/`

### `ffi.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.cute.ffi.ffi(*, name: str | None=None, params_types: list | None=None, return_type: Optional[ir.Type]=None, inline: bool=True, source: str | None=None) -> FFI` — function, line 39
  - Public imports: `cutlass.cute.ffi`

### `runtime.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: observed module import in 75 example files; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.cute.runtime.make_fake_compact_tensor(dtype: Type[Numeric], shape: tuple[Union[int, SymInt], ...], *, stride_order: Optional[tuple[int, ...]]=None, memspace: AddressSpace=AddressSpace.gmem, assumed_align: Optional[int]=None, use_32bit_stride: bool=False) -> _FakeTensor` — function, line 587
- `cutlass.cute.runtime.make_fake_tensor(dtype: Type[Numeric], shape: tuple[Union[int, SymInt], ...], stride: tuple[Union[int, SymInt], ...], *, memspace: AddressSpace=AddressSpace.gmem, assumed_align: int | None=None) -> _FakeTensor` — function, line 674
- `cutlass.cute.runtime.make_fake_stream(*, use_tvm_ffi_env_stream: bool=False) -> _FakeStream` — function, line 734
- `cutlass.cute.runtime.from_dlpack(tensor_dlpack: object, assumed_align: Optional[int]=None, use_32bit_stride: bool=False, *, enable_tvm_ffi: bool=False, force_tf32: bool=False) -> Tensor` — function, line 749
- `cutlass.cute.runtime.make_ptr(dtype: Type[Numeric], value: Union[int, ctypes._Pointer], mem_space: AddressSpace=AddressSpace.generic, assumed_align: Optional[int]=None) -> Pointer` — function, line 809
- `cutlass.cute.runtime.nullptr(dtype: Type[Numeric], mem_space: AddressSpace=AddressSpace.generic, assumed_align: Optional[int]=None) -> Pointer` — function, line 864
- `cutlass.cute.runtime.TensorAdapter.__init__(arg: object)` — constructor, line 886
- `cutlass.cute.runtime.TensorAdapter.__new_from_mlir_values__(self, values: list[object]) -> object` — dunder method, line 891
- `cutlass.cute.runtime.TensorAdapter.__c_pointers__(self) -> list[int]` — dunder method, line 894
- `cutlass.cute.runtime.TensorAdapter.__get_mlir_types__(self) -> list[ir.Type]` — dunder method, line 899
- `cutlass.cute.runtime.find_runtime_libraries(*, enable_tvm_ffi: bool=True) -> List[str]` — function, line 905
- `cutlass.cute.runtime.load_module(file_path: str, *, enable_tvm_ffi: bool=False) -> ExternalBinaryModule` — function, line 948

### `testing.py`

#### Testing, visualization, and host tensor support

**Traits:** Surface: host, integration, and launch surface; Example usage: observed module import in 45 example files; Abstraction distance: host-side; Stability: public; Blast radius: narrow.

- `cutlass.cute.testing.CuptiProfiler.__init__(buffer_size: int=8 * 1024 * 1024)` — constructor, line 65
- `cutlass.cute.testing.CuptiProfiler.start(self) -> None` — method, line 104
- `cutlass.cute.testing.CuptiProfiler.stop(self) -> None` — method, line 136
- `cutlass.cute.testing.CuptiProfiler.get_duration(self) -> float` — method, line 152
- `cutlass.cute.testing.assert_(cond: object, msg: Optional[str]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 162
- `cutlass.cute.testing.RuntimeAssertion.__init__(num_assertions: int=1, device: Optional[str]=None, disable: bool=False, init_value: bool=False)` — constructor, line 331
- `cutlass.cute.testing.RuntimeAssertion.__c_pointers__(self) -> list[Any]` — dunder method, line 363
- `cutlass.cute.testing.RuntimeAssertion.__get_mlir_types__(self) -> list[Any]` — dunder method, line 369
- `cutlass.cute.testing.RuntimeAssertion.__new_from_mlir_values__(self, values: list[ir.Value]) -> _CompileTimeAssertion` — dunder method, line 375
- `cutlass.cute.testing.RuntimeAssertion.verify(self) -> None` — method, line 397
- `cutlass.cute.testing.RuntimeAssertion.__enter__(self) -> 'RuntimeAssertion'; operator with` — dunder method, line 411
- `cutlass.cute.testing.RuntimeAssertion.__exit__(self, exc_type: Optional[type[BaseException]], exc_val: Optional[BaseException], exc_tb: Optional[object]) -> None; operator with; operand types: exc_type: Optional[type[BaseException]], exc_val: Optional[BaseException], exc_tb: Optional[object]` — dunder method, line 415
- `cutlass.cute.testing.convert(src: Tensor, dst: Tensor) -> None` — function, line 617
- `cutlass.cute.testing.sample_pytest(rand_cfg: Optional[tuple[int, float]]=None) -> Callable[..., Any]` — function, line 652
- `cutlass.cute.testing.JitArguments.__init__(*args: Any, **kwargs: Any)` — constructor, line 698
- `cutlass.cute.testing.JitArguments.add_to_scope(self, references: Any) -> None` — method, line 703
- `cutlass.cute.testing.benchmark(callable: Callable, *, warmup_iterations: int=10, iterations: int=100, stream: Optional[cuda_driver.CUstream]=None, kernel_arguments: Optional[JitArguments]=None, workspace_generator: Optional[Callable[[], JitArguments]]=None, workspace_count: int=1, use_cuda_graphs: bool=False, use_cupti: bool=False) -> float` — function, line 777
- `cutlass.cute.testing.get_workspace_count(one_workspace_bytes: int, warmup_iterations: int, iterations: int) -> int` — function, line 1128
- `cutlass.cute.testing.autotune_jit.__init__(params_dict: Optional[Dict[str, List[Any]]]=None, update_on_change: Optional[List[str]]=None, warmup_iterations: int=10, iterations: int=100)` — constructor, line 1461
- `cutlass.cute.testing.autotune_jit.__call__(self, func: Callable[..., Any]) -> Callable[..., Any]; operator (); operand types: func: Callable[..., Any]` — dunder method, line 1490
- `cutlass.cute.testing.tune(func: Callable[..., Callable[[], Any]], params_dict: Optional[Dict[str, List[Any]]]=None, kernel_arguments: JitArguments=JitArguments(), warmup_iterations: int=10, iterations: int=100, stream: Optional[cuda_driver.CUstream]=None) -> Dict[str, Any]` — function, line 1515
- `cutlass.cute.testing.CantImplementError.__init__(message: Optional[str]=None)` — constructor, line 1631
- `cutlass.cute.testing.CantImplementError.__str__(self) -> str; operator str()` — dunder method, line 1635
- `cutlass.cute.testing.CantImplementError.__repr__(self) -> str; operator repr()` — dunder method, line 1638
- `cutlass.cute.testing.add_tensor_init_args(parser: argparse.ArgumentParser, supports_int_dtypes: bool=True) -> None` — function, line 1661
- `cutlass.cute.testing.validate_tensor_init_args(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None` — function, line 1698
- `cutlass.cute.testing.tensor_init_config_from_args(args: argparse.Namespace) -> TensorInitConfig` — function, line 1711
- `cutlass.cute.testing.should_use_normal_init(config: TensorInitConfig, dtype: Type[Numeric]) -> bool` — function, line 1720

## `cutlass/cute/export/`

### `aot_config.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.cute.export.aot_config.get_libdir() -> str` — function, line 38
- `cutlass.cute.export.aot_config.get_libs(enable_tvm_ffi: bool=False) -> str` — function, line 55
- `cutlass.cute.export.aot_config.get_lib_paths(enable_tvm_ffi: bool=False) -> list[str]` — function, line 81
- `cutlass.cute.export.aot_config.get_ldflags() -> str` — function, line 94
- `cutlass.cute.export.aot_config.main() -> None` — function, line 109

### `export.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.cute.export.export.CuteSignatureProcessor.dumps(self, signature: Signature) -> bytes` — method, line 37
- `cutlass.cute.export.export.CuteSignatureProcessor.loads(self, signature_bytes: bytes) -> Signature` — method, line 49

### `load.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.cute.export.load.version_checker(version: str) -> bool` — function, line 15

## `cutlass/cutlass_dsl/`

### `tvm_ffi_provider.py`

#### Host runtime, export, and integration

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.__init__(target_func: str, has_gpu_module: bool=True)` — constructor, line 38
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.get_callee_struct_for_param_tensor(self, param: spec.Tensor, current_block: ir.Block, data: ir.Value, shape: list[ir.Value], strides: list[ir.Value], flatten_struct: ir.Type) -> ir.Type` — method, line 45
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.pack_param_shape(self, current_block: ir.Block, context: CallContext, param: spec.Shape) -> tuple[tuple[ir.Type], tuple[ir.Value]]` — method, line 76
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.declare_extern_funcs(self, current_block: ir.Block, context: CallContext) -> ir.Block` — method, line 94
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.insert_lazy_init_cuda(self, current_block: ir.Block, context: CallContext) -> ir.Block` — method, line 127
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.append_unload_to_global_dtors(self, current_block: ir.Block, context: CallContext) -> ir.Block` — method, line 186
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.check_cuda_error(self, code: ir.Value, current_block: ir.Block, context: CallContext) -> ir.Block` — method, line 242
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.set_cuda_device_if_mismatch(self, current_block: ir.Block, context: CallContext, current_device: Optional[ir.Value], target_device: Optional[ir.Value]) -> ir.Block` — method, line 264
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.generate_llvm_call(self, current_block: ir.Block, call_operands: list[ir.Value], context: CallContext) -> ir.Block` — method, line 311
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.find_cuda_device_index_from_params(self, context: CallContext) -> Optional[ir.Value]` — method, line 371
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.create_shared_cuda_error_block(self, current_block: ir.Block, context: CallContext) -> ir.Block` — method, line 383
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider.__call__(self, current_block: ir.Block, context: CallContext) -> ir.Block; operator (); operand types: current_block: ir.Block, context: CallContext` — dunder method, line 411
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunctionBase.__init__(*args: Any, **kwargs: Any)` — constructor, line 494
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunctionBase.to(self, device: Optional[int]=None) -> JitExecutor` — method, line 501
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunctionBase.run_compiled_program(self, exe_args: list[Any]) -> int | None` — method, line 505
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunctionBase.export_to_c(self, object_file_path: str, function_name: Optional[str]=None, *, enable_pic: bool=True, export_only_tvm_ffi_symbols: bool=False) -> None` — method, line 509
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunction.__init__(*args: Any, **kwargs: Any)` — constructor, line 581
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunction.__call__(self, *args: Any) -> Any; operator ()` — dunder method, line 591
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunctionWithKwargs.__init__(*args: Any, **kwargs: Any)` — constructor, line 599
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunctionWithKwargs.__call__(self, *args: Any, **kwargs: Any) -> Any; operator ()` — dunder method, line 625
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunctionWithKwargs.__tvm_ffi_object__(self) -> Optional['tvm_ffi.Function']` — dunder method, line 631
- `cutlass.cutlass_dsl.tvm_ffi_provider.supports_kwargs_wrapper() -> bool` — function, line 635

## `cutlass/jax/`

### `compile.py`

#### JAX integration and launch support

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.jax.compile.Arg.get_static_flag(self, use_static_tensors: bool)` — method, line 52
- `cutlass.jax.compile.FunctionSpec.get_compile_args(self)` — method, line 74
- `cutlass.jax.compile.jit_wrapper(stream: cuda.CUstream, args: JaxArrayList, *, wrapped_fn: cutlass.Constexpr, spec: cutlass.Constexpr)` — function, line 106
- `cutlass.jax.compile.build_function_spec(ins, in_tree, outs, out_tree, input_spec, output_spec, input_output_aliases, compile_options, use_static_tensors, kwargs)` — function, line 140
- `cutlass.jax.compile.get_or_compile_kernel(fn, spec)` — function, line 212
- `cutlass.jax.compile.release_compile_cache()` — function, line 256
  - Public imports: `cutlass.jax.release_compile_cache`

### `ffi.py`

#### JAX integration and launch support

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.jax.ffi.get_cutlass_call_ffi_version() -> int` — function, line 63
  - Public imports: `cutlass.jax.get_cutlass_call_ffi_version`
- `cutlass.jax.ffi.get_cutlass_call_ffi_name(allow_cuda_graph: bool) -> str` — function, line 71
- `cutlass.jax.ffi.get_export_disabled_safety_checks() -> Sequence[jax.export.DisabledSafetyCheck]` — function, line 79
  - Public imports: `cutlass.jax.get_export_disabled_safety_checks`
- `cutlass.jax.ffi.find_cute_dsl_runtime_library() -> Optional[str]` — function, line 88
  - Public imports: `cutlass.jax.find_cute_dsl_runtime_library`
- `cutlass.jax.ffi.register_ffi(ffi_version: int=get_cutlass_call_ffi_version())` — function, line 131
  - Public imports: `cutlass.jax.register_ffi`
- `cutlass.jax.ffi.is_ffi_registered()` — function, line 184
  - Public imports: `cutlass.jax.is_ffi_registered`

### `primitive.py`

#### JAX integration and launch support

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.jax.primitive.cutlass_call(fn: Callable[..., None], *, output_shape_dtype: Any=None, input_spec: Any=None, output_spec: Any=None, input_mode: Any=None, output_mode: Any=None, input_output_aliases=None, allow_cuda_graph=True, compile_options=None, use_static_tensors=False, **kwargs)` — function, line 38
  - Public imports: `cutlass.jax.cutlass_call`
- `cutlass.jax.primitive.cutlass_call_inner_p_abstract(*_, output_shape_dtype_flat, **__)` — function, line 276
- `cutlass.jax.primitive.cutlass_call_inner_p_impl(*args_flat, fn, args_tree: Any, output_shape_dtype_flat: Any, output_tree: Any, input_spec_flat: Any, output_spec_flat: Any, input_output_aliases, allow_cuda_graph, compile_options, use_static_tensors, **kwargs)` — function, line 280

### `testing.py`

#### JAX integration and launch support

**Traits:** Surface: host, integration, and launch surface; Example usage: observed module import in 3 example files; Abstraction distance: host-side; Stability: public; Blast radius: narrow.

- `cutlass.jax.testing.reorder_modes(src: Sequence[str], target: Sequence[str]) -> tuple[int, ...]` — function, line 22
- `cutlass.jax.testing.gemm_a_major(d: str) -> str` — function, line 38
- `cutlass.jax.testing.gemm_a_mode(d: str) -> tuple[int, ...]` — function, line 47
- `cutlass.jax.testing.gemm_b_major(d: str) -> str` — function, line 52
- `cutlass.jax.testing.gemm_b_mode(d: str) -> tuple[int, ...]` — function, line 61
- `cutlass.jax.testing.gemm_c_major(d: str) -> str` — function, line 66
- `cutlass.jax.testing.gemm_c_mode(d: str) -> tuple[int, ...]` — function, line 75
- `cutlass.jax.testing.gemm_a_shape(l: int, m: int, k: int, major: str) -> tuple[int, ...]` — function, line 80
- `cutlass.jax.testing.gemm_b_shape(l: int, n: int, k: int, major: str) -> tuple[int, ...]` — function, line 87
- `cutlass.jax.testing.gemm_c_shape(l: int, m: int, n: int, major: str) -> tuple[int, ...]` — function, line 94
- `cutlass.jax.testing.get_gemm_shape_from_tensors(a: cute.Tensor, b: cute.Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> tuple[int, int, int, int]` — function, line 102
- `cutlass.jax.testing.create_tensor(shape, dtype, key, *, minval=-2.0, maxval=2.0, fill_value=None, fill_arange=False)` — function, line 116
- `cutlass.jax.testing.create_a_tensor(l, m, k, major, dtype, key, minval=-2.0, maxval=2.0, fill_value=None, fill_arange=False)` — function, line 134
- `cutlass.jax.testing.create_b_tensor(l, n, k, major, dtype, key, minval=-2.0, maxval=2.0, fill_value=None, fill_arange=False)` — function, line 159
- `cutlass.jax.testing.create_cd_tensor(l, m, n, major, dtype, key, *, minval=-2.0, maxval=2.0, fill_value=None, fill_arange=False)` — function, line 184
- `cutlass.jax.testing.gemm_reference_einsum(a, b, acc_dtype, c_dtype, a_major, b_major, c_major, sf_a=None, sf_b=None, precision='highest')` — function, line 210
- `cutlass.jax.testing.create_attn_tensors(b, s, hq, hkv, d, dtype, key, *, minval=-2.0, maxval=2.0, fill_value=None)` — function, line 246
- `cutlass.jax.testing.attn_ref(q, k, v, is_causal: bool)` — function, line 278

### `types.py`

#### JAX integration and launch support

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.jax.types.row_major_layout(shaped)` — function, line 140
- `cutlass.jax.types.default_tensor_mode(shaped)` — function, line 163
- `cutlass.jax.types.default_tensor_spec(shaped) -> TensorSpec` — function, line 182
- `cutlass.jax.types.cutlass_to_jax_layout_order(layout: Sequence[int] | None) -> Sequence[int] | None` — function, line 243
  - Public imports: `cutlass.jax.cutlass_to_jax_layout_order`
- `cutlass.jax.types.jax_to_cutlass_layout_order(layout: Sequence[int] | None) -> Sequence[int] | None` — function, line 268
  - Public imports: `cutlass.jax.jax_to_cutlass_layout_order`
- `cutlass.jax.types.jax_to_cutlass_dtype(dtype)` — function, line 298
  - Public imports: `cutlass.jax.jax_to_cutlass_dtype`
- `cutlass.jax.types.cutlass_to_jax_dtype(dtype)` — function, line 306
  - Public imports: `cutlass.jax.cutlass_to_jax_dtype`
- `cutlass.jax.types.from_dlpack(array, assumed_align: int=DEFAULT_CUTLASS_DEVICE_BUFFER_ALIGNMENT)` — function, line 313
  - Public imports: `cutlass.jax.from_dlpack`
- `cutlass.jax.types.JaxArray.__init__(dtype, shape, mem_space, assumed_align, order=None, mode=None, static=False, divisibility=None)` — constructor, line 362
  - Public imports: `cutlass.jax.JaxArray.__init__`
- `cutlass.jax.types.JaxArrayValue.__init__(ir_value, dtype, shape, mem_space, assumed_align, order, mode, static, divisibility=None)` — constructor, line 414
- `cutlass.jax.types.JaxArrayValue.__str__(self); operator str()` — dunder method, line 431
- `cutlass.jax.types.JaxArrayValue.__repr__(self); operator repr()` — dunder method, line 434
- `cutlass.jax.types.JaxArrayValue.get_tensor(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — method, line 556
- `cutlass.jax.types.JaxArrayValue.__extract_mlir_values__(self)` — dunder method, line 584
- `cutlass.jax.types.JaxArrayValue.__new_from_mlir_values__(self, values)` — dunder method, line 587
- `cutlass.jax.types.JaxTracedArray.__str__(self); operator str()` — dunder method, line 607
- `cutlass.jax.types.JaxTracedArray.__repr__(self); operator repr()` — dunder method, line 610
- `cutlass.jax.types.JaxTracedArray.__get_mlir_types__(self)` — dunder method, line 613
- `cutlass.jax.types.JaxTracedArray.__new_from_mlir_values__(self, values)` — dunder method, line 617
- `cutlass.jax.types.JaxTracedArray.__c_pointers__(self)` — dunder method, line 630
- `cutlass.jax.types.JaxArrayList.__init__(arrays: Sequence[JaxArray])` — constructor, line 640
- `cutlass.jax.types.JaxArrayList.__getitem__(self, idx); operator []; operand types: idx: unspecified` — dunder method, line 643
- `cutlass.jax.types.JaxArrayList.__len__(self); operator len()` — dunder method, line 646
- `cutlass.jax.types.JaxArrayList.__iter__(self); operator iter()` — dunder method, line 649
- `cutlass.jax.types.JaxArrayList.__c_pointers__(self)` — dunder method, line 652
- `cutlass.jax.types.JaxArrayList.__get_mlir_types__(self)` — dunder method, line 655
- `cutlass.jax.types.JaxArrayList.__extract_mlir_values__(self)` — dunder method, line 658
- `cutlass.jax.types.JaxArrayList.__new_from_mlir_values__(self, values)` — dunder method, line 661

## `cutlass/utils/`

### `print_latex.py`

#### Testing, visualization, and host tensor support

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: narrow.

- `cutlass.utils.print_latex.tikz_color_bwx8(idx: int) -> str` — function, line 29
- `cutlass.utils.print_latex.tikz_color_white(idx: int) -> str` — function, line 43
- `cutlass.utils.print_latex.tikz_color_tv(tid: int, vid: int) -> str` — function, line 47
- `cutlass.utils.print_latex.print_latex(x: Union[Layout, ComposedLayout], *, color: Callable=tikz_color_bwx8) -> None` — function, line 61
  - Public imports: `cutlass.utils.print_latex`
- `cutlass.utils.print_latex.print_latex_tv(layout_tv: Union[Layout, ComposedLayout], tile_mn: Union[IntTuple, Layout], *, color: Callable=tikz_color_tv) -> None` — function, line 111
  - Public imports: `cutlass.utils.print_latex_tv`

### `tensor_helpers.py`

#### Testing, visualization, and host tensor support

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.utils.tensor_helpers.is_fp8_dtype(dtype: Type[Numeric]) -> bool` — function, line 23
  - Public imports: `cutlass.utils.is_fp8_dtype`
- `cutlass.utils.tensor_helpers.create_cute_tensor_for_fp8(storage_tensor: Any, dtype: Type[Numeric], leading_dim: int, source_f32_tensor: Optional[Any]=None) -> cute.Tensor` — function, line 32
  - Public imports: `cutlass.utils.create_cute_tensor_for_fp8`

## `cutlass/utils/gemm/`

### `tensor_utils.py`

#### Testing, visualization, and host tensor support

**Traits:** Surface: host, integration, and launch surface; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: host-side; Stability: public; Blast radius: medium.

- `cutlass.utils.gemm.tensor_utils.create_gemm_tensor_torch(M_or_N: int, K_or_N: int, L: int, major_mode: cute.nvgpu.OperandMajorMode, dtype: torch.dtype) -> torch.Tensor` — function, line 48
- `cutlass.utils.gemm.tensor_utils.get_gemm_tensor(torch_tensor: torch.Tensor, major_mode: cute.nvgpu.OperandMajorMode, dtype: torch.dtype) -> cute.Tensor` — function, line 113
- `cutlass.utils.gemm.tensor_utils.get_gemm_tensors(M: int, N: int, K: int, L: int, majors: tuple[cute.nvgpu.OperandMajorMode, cute.nvgpu.OperandMajorMode, cute.nvgpu.OperandMajorMode], dtypes: tuple[torch.dtype, torch.dtype, torch.dtype]) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, cute.Tensor, cute.Tensor, cute.Tensor]` — function, line 163
- `cutlass.utils.gemm.tensor_utils.create_scale_factor_tensor(MN: int, K: int, L: int, sf_vec_size: int, sf_dtype: Type[Numeric]) -> Tuple[torch.Tensor, cute.Tensor]` — function, line 215
- `cutlass.utils.gemm.tensor_utils.decode_float4e2m1fn(u8: torch.Tensor) -> torch.Tensor` — function, line 329

# Priority 3: Low-level device primitives

## `cutlass/cute/arch/`

### `clc.py`

#### Low-level architecture primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.arch.clc.issue_clc_query(mbar_ptr: Pointer, clc_response_ptr: Pointer, multicast: bool=True, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 23
  - Public imports: `cutlass.cute.arch.issue_clc_query`
- `cutlass.cute.arch.clc.clc_response(result_addr: Pointer, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32, Int32]` — function, line 60
  - Public imports: `cutlass.cute.arch.clc_response`

### `elect.py`

#### Low-level architecture primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.arch.elect.make_warp_uniform(value: Int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 24
  - Public imports: `cutlass.cute.arch.make_warp_uniform`
- `cutlass.cute.arch.elect.IfOpRegion.__init__(block: ir.Block, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 52
  - Public imports: `cutlass.cute.arch.IfOpRegion.__init__`
- `cutlass.cute.arch.elect.IfOpRegion.__enter__(self) -> ir.BlockArgumentList; operator with` — dunder method, line 64
  - Public imports: `cutlass.cute.arch.IfOpRegion.__enter__`
- `cutlass.cute.arch.elect.IfOpRegion.__exit__(self, exc_type: Optional[type[BaseException]], exc_value: Optional[BaseException], traceback: object) -> None; operator with; operand types: exc_type: Optional[type[BaseException]], exc_value: Optional[BaseException], traceback: object` — dunder method, line 68
  - Public imports: `cutlass.cute.arch.IfOpRegion.__exit__`
- `cutlass.cute.arch.elect.elect_one(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> IfOpRegion` — function, line 79
  - Public imports: `cutlass.cute.arch.elect_one`

### `mbar.py`

#### Low-level architecture primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.arch.mbar.mbarrier_init(mbar_ptr: Pointer, cnt: Int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 27
  - Public imports: `cutlass.cute.arch.mbarrier_init`
- `cutlass.cute.arch.mbar.mbarrier_init_fence(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 67
  - Public imports: `cutlass.cute.arch.mbarrier_init_fence`
- `cutlass.cute.arch.mbar.mbarrier_arrive_and_expect_tx(mbar_ptr: Pointer, bytes: Int, peer_cta_rank_in_cluster: Optional[Int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 79
  - Public imports: `cutlass.cute.arch.mbarrier_arrive_and_expect_tx`
- `cutlass.cute.arch.mbar.mbarrier_expect_tx(mbar_ptr: Pointer, bytes: Int, peer_cta_rank_in_cluster: Optional[Int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 148
  - Public imports: `cutlass.cute.arch.mbarrier_expect_tx`
- `cutlass.cute.arch.mbar.mbarrier_wait(mbar_ptr: Pointer, phase: Int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 215
  - Public imports: `cutlass.cute.arch.mbarrier_wait`
- `cutlass.cute.arch.mbar.mbarrier_try_wait(mbar_ptr: Pointer, phase: Int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 246
  - Public imports: `cutlass.cute.arch.mbarrier_try_wait`
- `cutlass.cute.arch.mbar.mbarrier_conditional_try_wait(cond: Boolean, mbar_ptr: Pointer, phase: Int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 277
  - Public imports: `cutlass.cute.arch.mbarrier_conditional_try_wait`
- `cutlass.cute.arch.mbar.mbarrier_arrive(mbar_ptr: Pointer, peer_cta_rank_in_cluster: Optional[Int]=None, arrive_count: Int=1, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 309
  - Public imports: `cutlass.cute.arch.mbarrier_arrive`
- `cutlass.cute.arch.mbar.cp_async_mbarrier_arrive_noinc(mbar_ptr: Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 355
  - Public imports: `cutlass.cute.arch.cp_async_mbarrier_arrive_noinc`

### `numeric_conversion.py`

#### Low-level architecture primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.arch.numeric_conversion.cvt_i8_bf16_intrinsic(vec_i8: ir.Value, length: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 39
  - Public imports: `cutlass.cute.arch.cvt_i8_bf16_intrinsic`
- `cutlass.cute.arch.numeric_conversion.cvt_i4_bf16_intrinsic(vec_i4: ir.Value, length: int, *, with_shuffle: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 150
  - Public imports: `cutlass.cute.arch.cvt_i4_bf16_intrinsic`
- `cutlass.cute.arch.numeric_conversion.sext_unpacked_i4_i8_intrinsic(vec_unpacked_i4: ir.Value, length: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 252
  - Public imports: `cutlass.cute.arch.sext_unpacked_i4_i8_intrinsic`

### `nvvm_wrappers.py`

#### Low-level architecture primitives

**Traits:** Surface: low-level device primitives; Example usage: observed module import in 2 example files; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.arch.nvvm_wrappers.lane_idx(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 232
  - Public imports: `cutlass.cute.arch.lane_idx`
- `cutlass.cute.arch.nvvm_wrappers.warp_idx(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 242
  - Public imports: `cutlass.cute.arch.warp_idx`
- `cutlass.cute.arch.nvvm_wrappers.physical_warp_id(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 259
  - Public imports: `cutlass.cute.arch.physical_warp_id`
- `cutlass.cute.arch.nvvm_wrappers.thread_idx(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32]` — function, line 271
  - Public imports: `cutlass.cute.arch.thread_idx`
- `cutlass.cute.arch.nvvm_wrappers.block_dim(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32]` — function, line 285
  - Public imports: `cutlass.cute.arch.block_dim`
- `cutlass.cute.arch.nvvm_wrappers.block_idx(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32]` — function, line 299
  - Public imports: `cutlass.cute.arch.block_idx`
- `cutlass.cute.arch.nvvm_wrappers.grid_dim(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32]` — function, line 313
  - Public imports: `cutlass.cute.arch.grid_dim`
- `cutlass.cute.arch.nvvm_wrappers.cluster_idx(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32]` — function, line 327
  - Public imports: `cutlass.cute.arch.cluster_idx`
- `cutlass.cute.arch.nvvm_wrappers.cluster_dim(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32]` — function, line 341
  - Public imports: `cutlass.cute.arch.cluster_dim`
- `cutlass.cute.arch.nvvm_wrappers.block_in_cluster_idx(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32]` — function, line 355
  - Public imports: `cutlass.cute.arch.block_in_cluster_idx`
- `cutlass.cute.arch.nvvm_wrappers.block_in_cluster_dim(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Int32, Int32, Int32]` — function, line 369
  - Public imports: `cutlass.cute.arch.block_in_cluster_dim`
- `cutlass.cute.arch.nvvm_wrappers.cluster_size(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 383
  - Public imports: `cutlass.cute.arch.cluster_size`
- `cutlass.cute.arch.nvvm_wrappers.block_idx_in_cluster(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 393
  - Public imports: `cutlass.cute.arch.block_idx_in_cluster`
- `cutlass.cute.arch.nvvm_wrappers.dynamic_smem_size(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 403
  - Public imports: `cutlass.cute.arch.dynamic_smem_size`
- `cutlass.cute.arch.nvvm_wrappers.shuffle_sync_op(value: Union[Numeric, 'TensorSSA'], offset: Int, mask: Int=FULL_MASK, mask_and_clamp: Int=WARP_SIZE - 1, kind: nvvm.ShflKind=nvvm.ShflKind.idx, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Numeric, 'TensorSSA']` — function, line 425
  - Public imports: `cutlass.cute.arch.shuffle_sync_op`
- `cutlass.cute.arch.nvvm_wrappers.warp_reduction(val: Numeric, op: Callable, *, threads_in_group: int=32, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 572
  - Public imports: `cutlass.cute.arch.warp_reduction`
- `cutlass.cute.arch.nvvm_wrappers.barrier(*, barrier_id: Optional[Int]=None, number_of_threads: Optional[Int]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 615
  - Public imports: `cutlass.cute.arch.barrier`
- `cutlass.cute.arch.nvvm_wrappers.barrier_arrive(*, barrier_id: Optional[Int]=None, number_of_threads: Optional[Int]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 658
  - Public imports: `cutlass.cute.arch.barrier_arrive`
- `cutlass.cute.arch.nvvm_wrappers.sync_threads(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 698
  - Public imports: `cutlass.cute.arch.sync_threads`
- `cutlass.cute.arch.nvvm_wrappers.sync_warp(mask: Int=FULL_MASK, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 708
  - Public imports: `cutlass.cute.arch.sync_warp`
- `cutlass.cute.arch.nvvm_wrappers.fence_acq_rel_cta(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 721
  - Public imports: `cutlass.cute.arch.fence_acq_rel_cta`
- `cutlass.cute.arch.nvvm_wrappers.fence_acq_rel_cluster(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 733
  - Public imports: `cutlass.cute.arch.fence_acq_rel_cluster`
- `cutlass.cute.arch.nvvm_wrappers.fence_acq_rel_gpu(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 745
  - Public imports: `cutlass.cute.arch.fence_acq_rel_gpu`
- `cutlass.cute.arch.nvvm_wrappers.fence_acq_rel_sys(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 757
  - Public imports: `cutlass.cute.arch.fence_acq_rel_sys`
- `cutlass.cute.arch.nvvm_wrappers.cp_async_commit_group(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 769
  - Public imports: `cutlass.cute.arch.cp_async_commit_group`
- `cutlass.cute.arch.nvvm_wrappers.cp_async_wait_group(n: Int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 781
  - Public imports: `cutlass.cute.arch.cp_async_wait_group`
- `cutlass.cute.arch.nvvm_wrappers.cp_async_bulk_commit_group(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 793
  - Public imports: `cutlass.cute.arch.cp_async_bulk_commit_group`
- `cutlass.cute.arch.nvvm_wrappers.cp_async_bulk_wait_group(group: Int, *, read: Optional[bool]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 805
  - Public imports: `cutlass.cute.arch.cp_async_bulk_wait_group`
- `cutlass.cute.arch.nvvm_wrappers.cluster_wait(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 821
  - Public imports: `cutlass.cute.arch.cluster_wait`
- `cutlass.cute.arch.nvvm_wrappers.cluster_arrive(*, aligned: Optional[bool]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 831
  - Public imports: `cutlass.cute.arch.cluster_arrive`
- `cutlass.cute.arch.nvvm_wrappers.cluster_arrive_relaxed(*, aligned: Optional[bool]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 844
  - Public imports: `cutlass.cute.arch.cluster_arrive_relaxed`
- `cutlass.cute.arch.nvvm_wrappers.fence_proxy(kind: Literal['alias', 'async', 'async.global', 'async.shared', 'tensormap', 'generic'], *, space: Optional[Literal['cta', 'cluster']]=None, use_intrinsic: Optional[bool]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 857
  - Public imports: `cutlass.cute.arch.fence_proxy`
- `cutlass.cute.arch.nvvm_wrappers.vote_sync_op(pred: Boolean, kind: Literal['any', 'all', 'uni', 'ballot'], mask: Int=FULL_MASK, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Boolean]` — function, line 905
  - Public imports: `cutlass.cute.arch.vote_sync_op`
- `cutlass.cute.arch.nvvm_wrappers.vote_ballot_sync(pred: Boolean, mask: Int=FULL_MASK, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 967
  - Public imports: `cutlass.cute.arch.vote_ballot_sync`
- `cutlass.cute.arch.nvvm_wrappers.vote_any_sync(pred: Boolean, mask: Int=FULL_MASK, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 992
  - Public imports: `cutlass.cute.arch.vote_any_sync`
- `cutlass.cute.arch.nvvm_wrappers.vote_all_sync(pred: Boolean, mask: Int=FULL_MASK, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 1017
  - Public imports: `cutlass.cute.arch.vote_all_sync`
- `cutlass.cute.arch.nvvm_wrappers.vote_uni_sync(pred: Boolean, mask: Int=FULL_MASK, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Boolean` — function, line 1042
  - Public imports: `cutlass.cute.arch.vote_uni_sync`
- `cutlass.cute.arch.nvvm_wrappers.popc(value: Numeric, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 1065
  - Public imports: `cutlass.cute.arch.popc`
- `cutlass.cute.arch.nvvm_wrappers.fence_view_async_tmem_op(kind: Literal['load', 'store'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 1080
  - Public imports: `cutlass.cute.arch.fence_view_async_tmem_op`
- `cutlass.cute.arch.nvvm_wrappers.fence_view_async_shared(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 1131
  - Public imports: `cutlass.cute.arch.fence_view_async_shared`
- `cutlass.cute.arch.nvvm_wrappers.setmaxregister_increase(reg_count: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 1151
  - Public imports: `cutlass.cute.arch.setmaxregister_increase`
- `cutlass.cute.arch.nvvm_wrappers.setmaxregister_decrease(reg_count: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 1163
  - Public imports: `cutlass.cute.arch.setmaxregister_decrease`
- `cutlass.cute.arch.nvvm_wrappers.calc_packed_f32x2_op(src_a: Tuple[Float32, Float32], src_b: Tuple[Float32, Float32], src_c: Optional[Tuple[Float32, Float32]], calc_func: Callable, *, rnd: Optional[Literal['rn', 'rz', 'rm', 'rp', 'none']]='rn', ftz: Optional[bool]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Float32, Float32]` — function, line 1201
  - Public imports: `cutlass.cute.arch.calc_packed_f32x2_op`
- `cutlass.cute.arch.nvvm_wrappers.fmax(a: Union[float, Float32], b: Union[float, Float32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Float32` — function, line 1272
  - Public imports: `cutlass.cute.arch.fmax`
- `cutlass.cute.arch.nvvm_wrappers.fmin(a: Union[float, Float32], b: Union[float, Float32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Float32` — function, line 1301
  - Public imports: `cutlass.cute.arch.fmin`
- `cutlass.cute.arch.nvvm_wrappers.rcp_approx(a: Union[float, Float32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Float32` — function, line 1330
  - Public imports: `cutlass.cute.arch.rcp_approx`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i8_bf16(src_i8: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1366
  - Public imports: `cutlass.cute.arch.cvt_i8_bf16`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i8x2_to_bf16x2(src_vec2: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1392
  - Public imports: `cutlass.cute.arch.cvt_i8x2_to_bf16x2`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i8x4_to_bf16x4(src_vec4: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1419
  - Public imports: `cutlass.cute.arch.cvt_i8x4_to_bf16x4`
- `cutlass.cute.arch.nvvm_wrappers.cvt_f32x2_bf16x2(src_vec2: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1465
  - Public imports: `cutlass.cute.arch.cvt_f32x2_bf16x2`
- `cutlass.cute.arch.nvvm_wrappers.cvt_f32_bf16(src_f32: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1496
  - Public imports: `cutlass.cute.arch.cvt_f32_bf16`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i8x4_to_f32x4(src_vec4: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1515
  - Public imports: `cutlass.cute.arch.cvt_i8x4_to_f32x4`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i8x2_to_f32x2(src_vec2: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1634
  - Public imports: `cutlass.cute.arch.cvt_i8x2_to_f32x2`
- `cutlass.cute.arch.nvvm_wrappers.prmt(src: Int, src_reg_shifted: Int, prmt_indices: Int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1702
  - Public imports: `cutlass.cute.arch.prmt`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i4_bf16(src_i4: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1727
  - Public imports: `cutlass.cute.arch.cvt_i4_bf16`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i4_to_bf16_with_shuffle_impl(src_i32: ir.Value, num_elts: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1751
  - Public imports: `cutlass.cute.arch.cvt_i4_to_bf16_with_shuffle_impl`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i4_to_bf16_impl(src_i32: ir.Value, num_elts: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1854
  - Public imports: `cutlass.cute.arch.cvt_i4_to_bf16_impl`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i4x2_to_bf16x2(src_vec2: ir.Value, *, with_shuffle: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1943
  - Public imports: `cutlass.cute.arch.cvt_i4x2_to_bf16x2`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i4x4_to_bf16x4(src_vec4: ir.Value, *, with_shuffle: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1962
  - Public imports: `cutlass.cute.arch.cvt_i4x4_to_bf16x4`
- `cutlass.cute.arch.nvvm_wrappers.cvt_i4x8_to_bf16x8(src_vec8: ir.Value, *, with_shuffle: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1981
  - Public imports: `cutlass.cute.arch.cvt_i4x8_to_bf16x8`
- `cutlass.cute.arch.nvvm_wrappers.sext_unpacked_i4x4_to_i8x4(src_vec4: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 1999
  - Public imports: `cutlass.cute.arch.sext_unpacked_i4x4_to_i8x4`
- `cutlass.cute.arch.nvvm_wrappers.log2_of_pow2_int(a: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 2013
  - Public imports: `cutlass.cute.arch.log2_of_pow2_int`
- `cutlass.cute.arch.nvvm_wrappers.griddepcontrol_wait(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 2071
  - Public imports: `cutlass.cute.arch.griddepcontrol_wait`
- `cutlass.cute.arch.nvvm_wrappers.griddepcontrol_launch_dependents(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 2093
  - Public imports: `cutlass.cute.arch.griddepcontrol_launch_dependents`
- `cutlass.cute.arch.nvvm_wrappers.warp_redux_sync(value: Numeric, kind: Literal['fmax', 'fmin', 'max', 'min', 'umax', 'umin', 'add', 'xor', 'or', 'and'], mask_and_clamp: Int=FULL_MASK, *, abs: Optional[bool]=None, nan: Optional[bool]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 2219
  - Public imports: `cutlass.cute.arch.warp_redux_sync`
- `cutlass.cute.arch.nvvm_wrappers.atomic_add(ptr: Union[ir.Value, Pointer], val: Union[Numeric, ir.Value], *, sem: Optional[Literal['relaxed', 'release', 'acquire', 'acq_rel']]=None, scope: Optional[Literal['gpu', 'cta', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Numeric, ir.Value]` — function, line 2434
  - Public imports: `cutlass.cute.arch.atomic_add`
- `cutlass.cute.arch.nvvm_wrappers.atomic_and(ptr: Union[ir.Value, Pointer], val: Numeric, *, sem: Optional[Literal['relaxed', 'release', 'acquire', 'acq_rel']]=None, scope: Optional[Literal['gpu', 'cta', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 2461
  - Public imports: `cutlass.cute.arch.atomic_and`
- `cutlass.cute.arch.nvvm_wrappers.atomic_or(ptr: Union[ir.Value, Pointer], val: Numeric, *, sem: Optional[Literal['relaxed', 'release', 'acquire', 'acq_rel']]=None, scope: Optional[Literal['gpu', 'cta', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 2488
  - Public imports: `cutlass.cute.arch.atomic_or`
- `cutlass.cute.arch.nvvm_wrappers.atomic_xor(ptr: Union[ir.Value, Pointer], val: Numeric, *, sem: Optional[Literal['relaxed', 'release', 'acquire', 'acq_rel']]=None, scope: Optional[Literal['gpu', 'cta', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 2515
  - Public imports: `cutlass.cute.arch.atomic_xor`
- `cutlass.cute.arch.nvvm_wrappers.atomic_max(ptr: Union[ir.Value, Pointer], val: Numeric, *, sem: Optional[Literal['relaxed', 'release', 'acquire', 'acq_rel']]=None, scope: Optional[Literal['gpu', 'cta', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 2542
  - Public imports: `cutlass.cute.arch.atomic_max`
- `cutlass.cute.arch.nvvm_wrappers.atomic_min(ptr: Union[ir.Value, Pointer], val: Numeric, *, sem: Optional[Literal['relaxed', 'release', 'acquire', 'acq_rel']]=None, scope: Optional[Literal['gpu', 'cta', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 2569
  - Public imports: `cutlass.cute.arch.atomic_min`
- `cutlass.cute.arch.nvvm_wrappers.atomic_exch(ptr: Union[ir.Value, Pointer], val: Numeric, *, sem: Optional[Literal['relaxed', 'release', 'acquire', 'acq_rel']]=None, scope: Optional[Literal['gpu', 'cta', 'cluster', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 2596
  - Public imports: `cutlass.cute.arch.atomic_exch`
- `cutlass.cute.arch.nvvm_wrappers.atomic_fmax(ptr: Union[ir.Value, Pointer], val: Float32, *, sign_bit: Optional[bool]=None, sem: Optional[Literal['relaxed', 'release', 'acquire', 'acq_rel']]=None, scope: Optional[Literal['gpu', 'cta', 'cluster', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Float32` — function, line 2624
  - Public imports: `cutlass.cute.arch.atomic_fmax`
- `cutlass.cute.arch.nvvm_wrappers.atomic_cas(ptr: Union[ir.Value, Pointer], *, cmp: Numeric, val: Numeric, sem: Optional[Literal['relaxed', 'release', 'acquire', 'acq_rel']]=None, scope: Optional[Literal['gpu', 'cta', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Numeric` — function, line 2709
  - Public imports: `cutlass.cute.arch.atomic_cas`
- `cutlass.cute.arch.nvvm_wrappers.store(ptr: Union[ir.Value, Pointer], val: Union[Numeric, ir.Value], *, level1_eviction_priority: Optional[Literal['evict_normal', 'evict_first', 'evict_last', 'evict_no_allocate', 'evict_unchanged']]=None, cop: Optional[Literal['wb', 'cg', 'cs', 'wt']]=None, ss: Optional[Literal['cta', 'cluster']]=None, sem: Optional[Literal['relaxed', 'release']]=None, scope: Optional[Literal['gpu', 'cta', 'cluster', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 2788
  - Public imports: `cutlass.cute.arch.store`
- `cutlass.cute.arch.nvvm_wrappers.load(ptr: Union[ir.Value, Pointer], dtype: Union[type[Numeric], ir.VectorType], *, sem: Optional[Literal['relaxed', 'acquire']]=None, scope: Optional[Literal['gpu', 'cta', 'cluster', 'sys']]=None, level1_eviction_priority: Optional[Literal['evict_normal', 'evict_first', 'evict_last', 'evict_no_allocate', 'evict_unchanged']]=None, cop: Optional[Literal['ca', 'cg', 'cs', 'lu', 'cv']]=None, ss: Optional[Literal['cta', 'cluster']]=None, level_prefetch_size: Optional[Literal['size_64b', 'size_128b', 'size_256b']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Numeric, ir.Value]` — function, line 2881
  - Public imports: `cutlass.cute.arch.load`
- `cutlass.cute.arch.nvvm_wrappers.red(ptr: Union[ir.Value, Pointer], val: Union[Numeric, ir.Value], *, op: Literal['add', 'min', 'max', 'umin', 'umax', 'and', 'or', 'xor'], dtype: Union[Literal['b32', 'b64', 'u32', 'u64', 's32', 's64', 'f32', 'f64', 'f16', 'f16x2', 'bf16', 'bf16x2'], type[Numeric]], sem: Optional[Literal['relaxed', 'release']]=None, scope: Optional[Literal['gpu', 'cta', 'cluster', 'sys']]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 2993
  - Public imports: `cutlass.cute.arch.red`
- `cutlass.cute.arch.nvvm_wrappers.cvt_f4e2m1_f16(src: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 3143
  - Public imports: `cutlass.cute.arch.cvt_f4e2m1_f16`
- `cutlass.cute.arch.nvvm_wrappers.cvt_f4e2m1x2_to_f16x2(src_vec2: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 3164
  - Public imports: `cutlass.cute.arch.cvt_f4e2m1x2_to_f16x2`
- `cutlass.cute.arch.nvvm_wrappers.cvt_f4e2m1x4_to_f16x4(src_vec4: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 3190
  - Public imports: `cutlass.cute.arch.cvt_f4e2m1x4_to_f16x4`
- `cutlass.cute.arch.nvvm_wrappers.cvt_f4e2m1x8_to_f16x8(src_vec8: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 3220
  - Public imports: `cutlass.cute.arch.cvt_f4e2m1x8_to_f16x8`
- `cutlass.cute.arch.nvvm_wrappers.smid(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 3256
  - Public imports: `cutlass.cute.arch.smid`
- `cutlass.cute.arch.nvvm_wrappers.nsmid(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 3274
  - Public imports: `cutlass.cute.arch.nsmid`
- `cutlass.cute.arch.nvvm_wrappers.clock(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 3292
  - Public imports: `cutlass.cute.arch.clock`
- `cutlass.cute.arch.nvvm_wrappers.clock64(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int64` — function, line 3310
  - Public imports: `cutlass.cute.arch.clock64`
- `cutlass.cute.arch.nvvm_wrappers.match_sync(mask: Union[int, Int32, Uint32, Int64, Uint64], value: Union[int, Int32, Uint32, Int64, Uint64], kind: Literal['any', 'all']='any', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — function, line 3328
  - Public imports: `cutlass.cute.arch.match_sync`
- `cutlass.cute.arch.nvvm_wrappers.clz(value: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — function, line 3393
  - Public imports: `cutlass.cute.arch.clz`
- `cutlass.cute.arch.nvvm_wrappers.bfind(value: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — function, line 3441
  - Public imports: `cutlass.cute.arch.bfind`
- `cutlass.cute.arch.nvvm_wrappers.brev(value: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — overload, line 3503
  - Public imports: `cutlass.cute.arch.brev`
- `cutlass.cute.arch.nvvm_wrappers.brev(value: Uint32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — overload, line 3512
  - Public imports: `cutlass.cute.arch.brev`
- `cutlass.cute.arch.nvvm_wrappers.brev(value: Int64, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int64` — overload, line 3521
  - Public imports: `cutlass.cute.arch.brev`
- `cutlass.cute.arch.nvvm_wrappers.brev(value: Uint64, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint64` — overload, line 3530
  - Public imports: `cutlass.cute.arch.brev`
- `cutlass.cute.arch.nvvm_wrappers.brev(value: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 3539
  - Public imports: `cutlass.cute.arch.brev`
- `cutlass.cute.arch.nvvm_wrappers.bfe(value: Int32, start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — overload, line 3591
  - Public imports: `cutlass.cute.arch.bfe`
- `cutlass.cute.arch.nvvm_wrappers.bfe(value: Uint32, start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — overload, line 3602
  - Public imports: `cutlass.cute.arch.bfe`
- `cutlass.cute.arch.nvvm_wrappers.bfe(value: Int64, start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int64` — overload, line 3613
  - Public imports: `cutlass.cute.arch.bfe`
- `cutlass.cute.arch.nvvm_wrappers.bfe(value: Uint64, start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint64` — overload, line 3624
  - Public imports: `cutlass.cute.arch.bfe`
- `cutlass.cute.arch.nvvm_wrappers.bfe(value: Union[Int32, Uint32, Int64, Uint64], start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 3635
  - Public imports: `cutlass.cute.arch.bfe`
- `cutlass.cute.arch.nvvm_wrappers.bfi(replacement: Int32, value: Int32, start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — overload, line 3720
  - Public imports: `cutlass.cute.arch.bfi`
- `cutlass.cute.arch.nvvm_wrappers.bfi(replacement: Uint32, value: Uint32, start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — overload, line 3732
  - Public imports: `cutlass.cute.arch.bfi`
- `cutlass.cute.arch.nvvm_wrappers.bfi(replacement: Int64, value: Int64, start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int64` — overload, line 3744
  - Public imports: `cutlass.cute.arch.bfi`
- `cutlass.cute.arch.nvvm_wrappers.bfi(replacement: Uint64, value: Uint64, start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint64` — overload, line 3756
  - Public imports: `cutlass.cute.arch.bfi`
- `cutlass.cute.arch.nvvm_wrappers.bfi(replacement: Union[Int32, Uint32, Int64, Uint64], value: Union[Int32, Uint32, Int64, Uint64], start: Union[int, Int32, Uint32], length: Union[int, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 3768
  - Public imports: `cutlass.cute.arch.bfi`
- `cutlass.cute.arch.nvvm_wrappers.mul_hi(a: Int32, b: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — overload, line 3842
  - Public imports: `cutlass.cute.arch.mul_hi`
- `cutlass.cute.arch.nvvm_wrappers.mul_hi(a: Uint32, b: Uint32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — overload, line 3852
  - Public imports: `cutlass.cute.arch.mul_hi`
- `cutlass.cute.arch.nvvm_wrappers.mul_hi(a: Int64, b: Int64, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int64` — overload, line 3862
  - Public imports: `cutlass.cute.arch.mul_hi`
- `cutlass.cute.arch.nvvm_wrappers.mul_hi(a: Uint64, b: Uint64, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint64` — overload, line 3872
  - Public imports: `cutlass.cute.arch.mul_hi`
- `cutlass.cute.arch.nvvm_wrappers.mul_hi(a: Union[Int32, Uint32, Int64, Uint64], b: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 3882
  - Public imports: `cutlass.cute.arch.mul_hi`
- `cutlass.cute.arch.nvvm_wrappers.mul_wide(a: Int16, b: Int16, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — overload, line 3949
  - Public imports: `cutlass.cute.arch.mul_wide`
- `cutlass.cute.arch.nvvm_wrappers.mul_wide(a: Uint16, b: Uint16, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — overload, line 3959
  - Public imports: `cutlass.cute.arch.mul_wide`
- `cutlass.cute.arch.nvvm_wrappers.mul_wide(a: Int32, b: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int64` — overload, line 3969
  - Public imports: `cutlass.cute.arch.mul_wide`
- `cutlass.cute.arch.nvvm_wrappers.mul_wide(a: Uint32, b: Uint32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint64` — overload, line 3979
  - Public imports: `cutlass.cute.arch.mul_wide`
- `cutlass.cute.arch.nvvm_wrappers.mul_wide(a: Union[Int16, Uint16, Int32, Uint32], b: Union[Int16, Uint16, Int32, Uint32], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 3989
  - Public imports: `cutlass.cute.arch.mul_wide`
- `cutlass.cute.arch.nvvm_wrappers.mul24(a: Int32, b: Int32, hi: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — overload, line 4059
  - Public imports: `cutlass.cute.arch.mul24`
- `cutlass.cute.arch.nvvm_wrappers.mul24(a: Uint32, b: Uint32, hi: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — overload, line 4070
  - Public imports: `cutlass.cute.arch.mul24`
- `cutlass.cute.arch.nvvm_wrappers.mul24(a: Union[Int32, Uint32], b: Union[Int32, Uint32], hi: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32]` — function, line 4081
  - Public imports: `cutlass.cute.arch.mul24`
- `cutlass.cute.arch.nvvm_wrappers.mad24(a: Int32, b: Int32, c: Int32, hi: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — overload, line 4144
  - Public imports: `cutlass.cute.arch.mad24`
- `cutlass.cute.arch.nvvm_wrappers.mad24(a: Uint32, b: Uint32, c: Uint32, hi: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — overload, line 4156
  - Public imports: `cutlass.cute.arch.mad24`
- `cutlass.cute.arch.nvvm_wrappers.mad24(a: Union[Int32, Uint32], b: Union[Int32, Uint32], c: Union[Int32, Uint32], hi: bool=False, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32]` — function, line 4168
  - Public imports: `cutlass.cute.arch.mad24`
- `cutlass.cute.arch.nvvm_wrappers.add_cc(a: Union[Int32, Uint32, Int64, Uint64], b: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 4234
  - Public imports: `cutlass.cute.arch.add_cc`
- `cutlass.cute.arch.nvvm_wrappers.addc(a: Union[Int32, Uint32, Int64, Uint64], b: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 4291
  - Public imports: `cutlass.cute.arch.addc`
- `cutlass.cute.arch.nvvm_wrappers.sub_cc(a: Union[Int32, Uint32, Int64, Uint64], b: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 4348
  - Public imports: `cutlass.cute.arch.sub_cc`
- `cutlass.cute.arch.nvvm_wrappers.subc(a: Union[Int32, Uint32, Int64, Uint64], b: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 4405
  - Public imports: `cutlass.cute.arch.subc`
- `cutlass.cute.arch.nvvm_wrappers.mad_cc(a: Union[Int32, Uint32, Int64, Uint64], b: Union[Int32, Uint32, Int64, Uint64], c: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 4462
  - Public imports: `cutlass.cute.arch.mad_cc`
- `cutlass.cute.arch.nvvm_wrappers.madc(a: Union[Int32, Uint32, Int64, Uint64], b: Union[Int32, Uint32, Int64, Uint64], c: Union[Int32, Uint32, Int64, Uint64], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32, Int64, Uint64]` — function, line 4538
  - Public imports: `cutlass.cute.arch.madc`
- `cutlass.cute.arch.nvvm_wrappers.activemask(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — function, line 4610
  - Public imports: `cutlass.cute.arch.activemask`
- `cutlass.cute.arch.nvvm_wrappers.lanemask_lt(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — function, line 4640
  - Public imports: `cutlass.cute.arch.lanemask_lt`
- `cutlass.cute.arch.nvvm_wrappers.lanemask_le(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — function, line 4671
  - Public imports: `cutlass.cute.arch.lanemask_le`
- `cutlass.cute.arch.nvvm_wrappers.lanemask_eq(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — function, line 4702
  - Public imports: `cutlass.cute.arch.lanemask_eq`
- `cutlass.cute.arch.nvvm_wrappers.lanemask_ge(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — function, line 4733
  - Public imports: `cutlass.cute.arch.lanemask_ge`
- `cutlass.cute.arch.nvvm_wrappers.lanemask_gt(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — function, line 4764
  - Public imports: `cutlass.cute.arch.lanemask_gt`
- `cutlass.cute.arch.nvvm_wrappers.add_sat_int(a: Int32, b: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 4795
  - Public imports: `cutlass.cute.arch.add_sat_int`
- `cutlass.cute.arch.nvvm_wrappers.sub_sat_int(a: Int32, b: Int32, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — function, line 4839
  - Public imports: `cutlass.cute.arch.sub_sat_int`
- `cutlass.cute.arch.nvvm_wrappers.lop3(a: Int32, b: Int32, c: Int32, lut: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — overload, line 4883
  - Public imports: `cutlass.cute.arch.lop3`
- `cutlass.cute.arch.nvvm_wrappers.lop3(a: Uint32, b: Uint32, c: Uint32, lut: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — overload, line 4895
  - Public imports: `cutlass.cute.arch.lop3`
- `cutlass.cute.arch.nvvm_wrappers.lop3(a: Union[Int32, Uint32], b: Union[Int32, Uint32], c: Union[Int32, Uint32], lut: int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32]` — function, line 4907
  - Public imports: `cutlass.cute.arch.lop3`
- `cutlass.cute.arch.nvvm_wrappers.shf(a: Int32, b: Int32, shift: Union[int, Int32, Uint32], kind: Literal['l', 'r', 'clamp']='l', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int32` — overload, line 4968
  - Public imports: `cutlass.cute.arch.shf`
- `cutlass.cute.arch.nvvm_wrappers.shf(a: Uint32, b: Uint32, shift: Union[int, Int32, Uint32], kind: Literal['l', 'r', 'clamp']='l', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Uint32` — overload, line 4980
  - Public imports: `cutlass.cute.arch.shf`
- `cutlass.cute.arch.nvvm_wrappers.shf(a: Union[Int32, Uint32], b: Union[Int32, Uint32], shift: Union[int, Int32, Uint32], kind: Literal['l', 'r', 'clamp_left', 'clamp_right']='l', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Int32, Uint32]` — function, line 4992
  - Public imports: `cutlass.cute.arch.shf`
- `cutlass.cute.arch.nvvm_wrappers.prefetch(addr: Any, *, cache_level: Optional[Literal['L1', 'L2']]=None, evict_priority: Optional[Any]=None, predicate: Optional[Any]=None, tensormap: Optional[bool]=None, uniform: Optional[bool]=None, in_param_space: Optional[bool]=None, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 5070
  - Public imports: `cutlass.cute.arch.prefetch`

### `smem.py`

#### Low-level architecture primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.arch.smem.alloc_smem(element_type: Type[Numeric], size_in_elems: int, alignment: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Pointer` — function, line 25
  - Public imports: `cutlass.cute.arch.alloc_smem`
- `cutlass.cute.arch.smem.get_dyn_smem(element_type: Type[Numeric], alignment: Optional[int]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Pointer` — function, line 66
  - Public imports: `cutlass.cute.arch.get_dyn_smem`
- `cutlass.cute.arch.smem.get_dyn_smem_size(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> int` — function, line 101
  - Public imports: `cutlass.cute.arch.get_dyn_smem_size`
- `cutlass.cute.arch.smem.map_dsmem_ptr(smem_ptr: Pointer, cta_rank_in_cluster: Int, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Pointer` — function, line 115
  - Public imports: `cutlass.cute.arch.map_dsmem_ptr`

### `tmem.py`

#### Low-level architecture primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.arch.tmem.get_max_tmem_alloc_cols(compute_capability: str) -> int` — function, line 43
  - Public imports: `cutlass.cute.arch.get_max_tmem_alloc_cols`
- `cutlass.cute.arch.tmem.get_min_tmem_alloc_cols(compute_capability: str) -> int` — function, line 60
  - Public imports: `cutlass.cute.arch.get_min_tmem_alloc_cols`
- `cutlass.cute.arch.tmem.retrieve_tmem_ptr(element_type: Type[Numeric], alignment: int, ptr_to_buffer_holding_addr: Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Pointer` — function, line 79
  - Public imports: `cutlass.cute.arch.retrieve_tmem_ptr`
- `cutlass.cute.arch.tmem.alloc_tmem(num_columns: Int, smem_ptr_to_write_address: Pointer, is_two_cta: Optional[bool]=None, *, arch: str='sm_100', loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 117
  - Public imports: `cutlass.cute.arch.alloc_tmem`
- `cutlass.cute.arch.tmem.relinquish_tmem_alloc_permit(is_two_cta: Optional[bool]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 163
  - Public imports: `cutlass.cute.arch.relinquish_tmem_alloc_permit`
- `cutlass.cute.arch.tmem.dealloc_tmem(tmem_ptr: Pointer, num_columns: Int, is_two_cta: Optional[bool]=None, *, arch: str='sm_100', loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 179
  - Public imports: `cutlass.cute.arch.dealloc_tmem`

## `cutlass/cute/nvgpu/`

### `common.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.common.OperandMajorMode.__str__(self) -> str; operator str()` — dunder method, line 61
  - Public imports: `cutlass.cute.nvgpu.OperandMajorMode.__str__`
- `cutlass.cute.nvgpu.common.OperandMajorMode.__repr__(self) -> str; operator repr()` — dunder method, line 64
  - Public imports: `cutlass.cute.nvgpu.OperandMajorMode.__repr__`
- `cutlass.cute.nvgpu.common.OperandMajorMode.__eq__(self, other: object) -> bool; operator ==; operand types: other: object` — dunder method, line 67
  - Public imports: `cutlass.cute.nvgpu.OperandMajorMode.__eq__`
- `cutlass.cute.nvgpu.common.OperandMajorMode.__ne__(self, other: object) -> bool; operator !=; operand types: other: object` — dunder method, line 74
  - Public imports: `cutlass.cute.nvgpu.OperandMajorMode.__ne__`
- `cutlass.cute.nvgpu.common.OperandMajorMode.__hash__(self) -> int; operator hash()` — dunder method, line 77
  - Public imports: `cutlass.cute.nvgpu.OperandMajorMode.__hash__`
- `cutlass.cute.nvgpu.common.OutputMajorMode.__str__(self) -> str; operator str()` — dunder method, line 104
  - Public imports: `cutlass.cute.nvgpu.OutputMajorMode.__str__`
- `cutlass.cute.nvgpu.common.OutputMajorMode.__repr__(self) -> str; operator repr()` — dunder method, line 107
  - Public imports: `cutlass.cute.nvgpu.OutputMajorMode.__repr__`
- `cutlass.cute.nvgpu.common.normalize_field_to_ir_name(field: Any, admissible_fields: Any) -> str` — function, line 111
  - Public imports: `cutlass.cute.nvgpu.normalize_field_to_ir_name`
- `cutlass.cute.nvgpu.common.OpError.__init__(op: Union[atom.Op, atom.Trait], message: str, suggestion: Optional[str]=None)` — constructor, line 142
  - Public imports: `cutlass.cute.nvgpu.OpError.__init__`
- `cutlass.cute.nvgpu.common.MmaUniversalOp.__post_init__(self) -> None` — dunder method, line 179
  - Public imports: `cutlass.cute.nvgpu.MmaUniversalOp.__post_init__`
- `cutlass.cute.nvgpu.common.MmaUniversalOp.__str__(self) -> str; operator str()` — dunder method, line 186
  - Public imports: `cutlass.cute.nvgpu.MmaUniversalOp.__str__`
- `cutlass.cute.nvgpu.common.MemoryOrder.__str__(self) -> str; operator str()` — dunder method, line 249
  - Public imports: `cutlass.cute.nvgpu.MemoryOrder.__str__`
- `cutlass.cute.nvgpu.common.MemoryOrder.__repr__(self) -> str; operator repr()` — dunder method, line 252
  - Public imports: `cutlass.cute.nvgpu.MemoryOrder.__repr__`
- `cutlass.cute.nvgpu.common.MemoryScope.__str__(self) -> str; operator str()` — dunder method, line 265
  - Public imports: `cutlass.cute.nvgpu.MemoryScope.__str__`
- `cutlass.cute.nvgpu.common.MemoryScope.__repr__(self) -> str; operator repr()` — dunder method, line 268
  - Public imports: `cutlass.cute.nvgpu.MemoryScope.__repr__`
- `cutlass.cute.nvgpu.common.L2PrefetchSize.__str__(self) -> str; operator str()` — dunder method, line 282
  - Public imports: `cutlass.cute.nvgpu.L2PrefetchSize.__str__`
- `cutlass.cute.nvgpu.common.L2PrefetchSize.__repr__(self) -> str; operator repr()` — dunder method, line 285
  - Public imports: `cutlass.cute.nvgpu.L2PrefetchSize.__repr__`
- `cutlass.cute.nvgpu.common.CacheEvictionPriority.__str__(self) -> str; operator str()` — dunder method, line 299
  - Public imports: `cutlass.cute.nvgpu.CacheEvictionPriority.__str__`
- `cutlass.cute.nvgpu.common.CacheEvictionPriority.__repr__(self) -> str; operator repr()` — dunder method, line 302
  - Public imports: `cutlass.cute.nvgpu.CacheEvictionPriority.__repr__`
- `cutlass.cute.nvgpu.common.LoadCacheMode.__str__(self) -> str; operator str()` — dunder method, line 316
  - Public imports: `cutlass.cute.nvgpu.LoadCacheMode.__str__`
- `cutlass.cute.nvgpu.common.LoadCacheMode.__repr__(self) -> str; operator repr()` — dunder method, line 319
  - Public imports: `cutlass.cute.nvgpu.LoadCacheMode.__repr__`
- `cutlass.cute.nvgpu.common.StoreCacheMode.__str__(self) -> str; operator str()` — dunder method, line 333
  - Public imports: `cutlass.cute.nvgpu.StoreCacheMode.__str__`
- `cutlass.cute.nvgpu.common.StoreCacheMode.__repr__(self) -> str; operator repr()` — dunder method, line 336
  - Public imports: `cutlass.cute.nvgpu.StoreCacheMode.__repr__`
- `cutlass.cute.nvgpu.common.SharedSpace.__str__(self) -> str; operator str()` — dunder method, line 347
  - Public imports: `cutlass.cute.nvgpu.SharedSpace.__str__`
- `cutlass.cute.nvgpu.common.SharedSpace.__repr__(self) -> str; operator repr()` — dunder method, line 350
  - Public imports: `cutlass.cute.nvgpu.SharedSpace.__repr__`
- `cutlass.cute.nvgpu.common.CopyUniversalOp.__str__(self) -> str; operator str()` — dunder method, line 400
  - Public imports: `cutlass.cute.nvgpu.CopyUniversalOp.__str__`
- `cutlass.cute.nvgpu.common.CopyG2ROp.__str__(self) -> str; operator str()` — dunder method, line 476
  - Public imports: `cutlass.cute.nvgpu.CopyG2ROp.__str__`
- `cutlass.cute.nvgpu.common.CopyG2RTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, cache_policy: Optional[Int64]=None, **kwargs: Any) -> ir.Value` — method, line 514
  - Public imports: `cutlass.cute.nvgpu.CopyG2RTrait.unpack`
- `cutlass.cute.nvgpu.common.CopyR2GOp.__str__(self) -> str; operator str()` — dunder method, line 559
  - Public imports: `cutlass.cute.nvgpu.CopyR2GOp.__str__`
- `cutlass.cute.nvgpu.common.CopyR2GTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, cache_policy: Optional[Int64]=None, **kwargs: Any) -> ir.Value` — method, line 593
  - Public imports: `cutlass.cute.nvgpu.CopyR2GTrait.unpack`
- `cutlass.cute.nvgpu.common.CopyS2ROp.__str__(self) -> str; operator str()` — dunder method, line 646
  - Public imports: `cutlass.cute.nvgpu.CopyS2ROp.__str__`
- `cutlass.cute.nvgpu.common.CopyR2SOp.__str__(self) -> str; operator str()` — dunder method, line 700
  - Public imports: `cutlass.cute.nvgpu.CopyR2SOp.__str__`

## `cutlass/cute/nvgpu/cpasync/`

### `copy.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.cpasync.copy.CopyG2SOp.__init__(cache_mode: LoadCacheMode_ | LoadCacheMode=LoadCacheMode_.ALWAYS)` — constructor, line 79
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyG2SOp.__init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyG2SOp.__str__(self) -> str; operator str(); semantic configuration: self.cache_mode != LoadCacheMode_.ALWAYS` — dunder method, line 91
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyG2SOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileG2SOp.__post_init__(self) -> None` — dunder method, line 203
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileG2SOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileG2SOp.__str__(self) -> str; operator str()` — dunder method, line 223
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileG2SOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileG2SNonExecTrait.with_(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> 'CopyBulkTensorTileG2STrait'` — method, line 254
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileG2SNonExecTrait.with_`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileG2SNonExecTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, tma_bar_ptr: Optional[Pointer]=None, tma_desc_ptr: Optional[Pointer]=None, cache_policy: Optional[Int64]=None, **kwargs: Any) -> ir.Value` — method, line 263
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileG2SNonExecTrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColG2SOp.__post_init__(self) -> None` — dunder method, line 327
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColG2SOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColG2SOp.__str__(self) -> str; operator str()` — dunder method, line 347
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColG2SOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColG2SNonExecTrait.with_(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> 'CopyBulkTensorIm2ColG2STrait'` — method, line 378
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColG2SNonExecTrait.with_`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColG2SNonExecTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, tma_bar_ptr: Optional[Pointer]=None, tma_desc_ptr: Optional[Pointer]=None, cache_policy: Optional[Int64]=None, **kwargs: Any) -> ir.Value` — method, line 387
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColG2SNonExecTrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColG2SMulticastOp.__post_init__(self) -> None` — dunder method, line 461
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColG2SMulticastOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColG2SMulticastOp.__str__(self) -> str; operator str()` — dunder method, line 481
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColG2SMulticastOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColG2SMulticastNonExecTrait.with_(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> 'CopyBulkTensorIm2ColG2SMulticastTrait'` — method, line 509
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColG2SMulticastNonExecTrait.with_`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColG2SMulticastNonExecTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, tma_bar_ptr: Optional[Pointer]=None, mcast_mask: Any=None, tma_desc_ptr: Any=None, cache_policy: Optional[Int64]=None) -> ir.Value` — method, line 520
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColG2SMulticastNonExecTrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColS2GOp.__post_init__(self) -> None` — dunder method, line 598
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColS2GOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColS2GOp.__str__(self) -> str; operator str()` — dunder method, line 608
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColS2GOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColS2GNonExecTrait.with_(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> 'CopyBulkTensorIm2ColS2GTrait'` — method, line 625
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColS2GNonExecTrait.with_`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorIm2ColS2GNonExecTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, tma_desc_ptr: Optional[Pointer]=None, cache_policy: Optional[Int64]=None) -> ir.Value` — method, line 634
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorIm2ColS2GNonExecTrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileG2SMulticastOp.__post_init__(self) -> None` — dunder method, line 714
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileG2SMulticastOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileG2SMulticastOp.__str__(self) -> str; operator str()` — dunder method, line 734
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileG2SMulticastOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileG2SMulticastNonExecTrait.with_(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> 'CopyBulkTensorTileG2SMulticastTrait'` — method, line 762
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileG2SMulticastNonExecTrait.with_`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileG2SMulticastNonExecTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, tma_bar_ptr: Optional[Pointer]=None, mcast_mask: Any=None, tma_desc_ptr: Any=None, cache_policy: Optional[Int64]=None) -> ir.Value` — method, line 773
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileG2SMulticastNonExecTrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileS2GOp.__post_init__(self) -> None` — dunder method, line 875
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileS2GOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileS2GOp.__str__(self) -> str; operator str()` — dunder method, line 885
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileS2GOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileS2GNonExecTrait.with_(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> 'CopyBulkTensorTileS2GTrait'` — method, line 902
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileS2GNonExecTrait.with_`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkTensorTileS2GNonExecTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, tma_desc_ptr: Optional[Pointer]=None, cache_policy: Optional[Int64]=None) -> ir.Value` — method, line 911
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkTensorTileS2GNonExecTrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyReduceBulkTensorTileS2GOp.__post_init__(self) -> None` — dunder method, line 962
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyReduceBulkTensorTileS2GOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyReduceBulkTensorTileS2GOp.__str__(self) -> str; operator str()` — dunder method, line 1004
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyReduceBulkTensorTileS2GOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyReduceBulkTensorTileS2GNonExecTrait.with_(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, **kwargs: Any) -> 'CopyReduceBulkTensorTileS2GTrait'` — method, line 1034
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyReduceBulkTensorTileS2GNonExecTrait.with_`
- `cutlass.cute.nvgpu.cpasync.copy.CopyReduceBulkTensorTileS2GNonExecTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, tma_desc_ptr: Optional[Pointer]=None, cache_policy: Optional[Int64]=None) -> ir.Value` — method, line 1043
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyReduceBulkTensorTileS2GNonExecTrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkG2SOp.__post_init__(self) -> None` — dunder method, line 1095
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkG2SOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkG2SOp.__str__(self) -> str; operator str()` — dunder method, line 1105
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkG2SOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkG2STrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, mbar_ptr: Optional[Pointer]=None, cache_policy: Optional[Int64]=None, **kwargs: Any) -> ir.Value` — method, line 1132
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkG2STrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkG2SMulticastOp.__post_init__(self) -> None` — dunder method, line 1185
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkG2SMulticastOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkG2SMulticastOp.__str__(self) -> str; operator str()` — dunder method, line 1195
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkG2SMulticastOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkG2SMulticastTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, mbar_ptr: Optional[Pointer]=None, mcast_mask: Optional[Integer]=None, cache_policy: Optional[Int64]=None, **kwargs: Any) -> ir.Value` — method, line 1222
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkG2SMulticastTrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkS2GOp.__post_init__(self) -> None` — dunder method, line 1284
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkS2GOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkS2GOp.__str__(self) -> str; operator str()` — dunder method, line 1294
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkS2GOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkS2GByteMaskOp.__post_init__(self) -> None` — dunder method, line 1337
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkS2GByteMaskOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkS2GByteMaskOp.__str__(self) -> str; operator str()` — dunder method, line 1347
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkS2GByteMaskOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkS2GByteMaskTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, byte_mask: Any=None, **kwargs: Any) -> ir.Value` — method, line 1372
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkS2GByteMaskTrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkS2SOp.__post_init__(self) -> None` — dunder method, line 1416
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkS2SOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkS2SOp.__str__(self) -> str; operator str()` — dunder method, line 1426
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkS2SOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyBulkS2STrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, mbar_ptr: Optional[Pointer]=None, cta_rank: Optional[Integer]=None, **kwargs: Any) -> ir.Value` — method, line 1451
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyBulkS2STrait.unpack`
- `cutlass.cute.nvgpu.cpasync.copy.CopyDsmemStoreOp.__post_init__(self) -> None` — dunder method, line 1505
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyDsmemStoreOp.__post_init__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyDsmemStoreOp.__str__(self) -> str; operator str()` — dunder method, line 1515
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyDsmemStoreOp.__str__`
- `cutlass.cute.nvgpu.cpasync.copy.CopyDsmemStoreTrait.unpack(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None, mbar_ptr: Optional[Pointer]=None, **kwargs: Any) -> ir.Value` — method, line 1545
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyDsmemStoreTrait.unpack`

### `helpers.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.__init__(copy_atom: atom.CopyAtom, tma_tensor: Any, smem_layout: Any=None)` — constructor, line 79
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.__init__`
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.atom(self) -> atom.CopyAtom` — method, line 87
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.atom`
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.tma_tensor(self) -> Any` — method, line 92
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.tma_tensor`
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.smem_layout(self) -> Any` — method, line 97
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.smem_layout`
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.__iter__(self) -> Iterator[Any]; operator iter()` — dunder method, line 101
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.__iter__`
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.__getitem__(self, index: int) -> Any; operator []; operand types: index: int` — dunder method, line 110
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.__getitem__`
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.__len__(self) -> int; operator len()` — dunder method, line 118
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.__len__`
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.__extract_mlir_values__(self) -> List[Any]` — dunder method, line 122
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.__extract_mlir_values__`
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.__extract_mlir_attributes__(self) -> List[Any]` — dunder method, line 129
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.__extract_mlir_attributes__`
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo.__new_from_mlir_values__(self, values: List[Any]) -> 'TmaInfo'` — dunder method, line 136
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo.__new_from_mlir_values__`
- `cutlass.cute.nvgpu.cpasync.helpers.tma_partition(atom: atom.CopyAtom, cta_coord: Coord, cta_layout: Layout, smem_tensor: Tensor, gmem_tensor: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tuple[Tensor, Tensor]` — function, line 570
  - Public imports: `cutlass.cute.nvgpu.cpasync.tma_partition`
- `cutlass.cute.nvgpu.cpasync.helpers.prefetch_descriptor(tma_atom: atom.CopyAtom, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 631
  - Public imports: `cutlass.cute.nvgpu.cpasync.prefetch_descriptor`
- `cutlass.cute.nvgpu.cpasync.helpers.copy_tensormap(tma_atom: atom.CopyAtom, tensormap_ptr: Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 644
  - Public imports: `cutlass.cute.nvgpu.cpasync.copy_tensormap`
- `cutlass.cute.nvgpu.cpasync.helpers.update_tma_descriptor(tma_atom: atom.CopyAtom, gmem_tensor: Tensor, tma_desc_ptr: Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 666
  - Public imports: `cutlass.cute.nvgpu.cpasync.update_tma_descriptor`
- `cutlass.cute.nvgpu.cpasync.helpers.fence_tma_desc_acquire(tma_desc_ptr: Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 703
  - Public imports: `cutlass.cute.nvgpu.cpasync.fence_tma_desc_acquire`
- `cutlass.cute.nvgpu.cpasync.helpers.cp_fence_tma_desc_release(tma_desc_global_ptr: Pointer, tma_desc_shared_ptr: Pointer, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 729
  - Public imports: `cutlass.cute.nvgpu.cpasync.cp_fence_tma_desc_release`
- `cutlass.cute.nvgpu.cpasync.helpers.fence_tma_desc_release(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 759
  - Public imports: `cutlass.cute.nvgpu.cpasync.fence_tma_desc_release`

## `cutlass/cute/nvgpu/tcgen05/`

### `copy.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.tcgen05.copy.TmemLoadRedOp.__str__(self) -> str; operator str()` — dunder method, line 39
  - Public imports: `cutlass.cute.nvgpu.tcgen05.TmemLoadRedOp.__str__`
- `cutlass.cute.nvgpu.tcgen05.copy.TmemLoadRedOp.__repr__(self) -> str; operator repr()` — dunder method, line 42
  - Public imports: `cutlass.cute.nvgpu.tcgen05.TmemLoadRedOp.__repr__`
- `cutlass.cute.nvgpu.tcgen05.copy.Repetition.__str__(self) -> str; operator str()` — dunder method, line 60
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Repetition.__str__`
- `cutlass.cute.nvgpu.tcgen05.copy.Repetition.__repr__(self) -> str; operator repr()` — dunder method, line 63
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Repetition.__repr__`
- `cutlass.cute.nvgpu.tcgen05.copy.Pack.__str__(self) -> str; operator str()` — dunder method, line 75
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Pack.__str__`
- `cutlass.cute.nvgpu.tcgen05.copy.Pack.__repr__(self) -> str; operator repr()` — dunder method, line 78
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Pack.__repr__`
- `cutlass.cute.nvgpu.tcgen05.copy.Unpack.__str__(self) -> str; operator str()` — dunder method, line 90
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Unpack.__str__`
- `cutlass.cute.nvgpu.tcgen05.copy.Unpack.__repr__(self) -> str; operator repr()` — dunder method, line 93
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Unpack.__repr__`
- `cutlass.cute.nvgpu.tcgen05.copy.Ld16x128bOp.__post_init__(self) -> None` — dunder method, line 228
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Ld16x128bOp.__post_init__`
- `cutlass.cute.nvgpu.tcgen05.copy.Ld16x256bOp.__post_init__(self) -> None` — dunder method, line 291
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Ld16x256bOp.__post_init__`
- `cutlass.cute.nvgpu.tcgen05.copy.St16x128bOp.__post_init__(self) -> None` — dunder method, line 645
  - Public imports: `cutlass.cute.nvgpu.tcgen05.St16x128bOp.__post_init__`
- `cutlass.cute.nvgpu.tcgen05.copy.St16x256bOp.__post_init__(self) -> None` — dunder method, line 685
  - Public imports: `cutlass.cute.nvgpu.tcgen05.St16x256bOp.__post_init__`

### `helpers.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.tcgen05.helpers.tile_to_mma_shape(atom: Layout, mma_tile_shape: Shape, order: Optional[IntTuple]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Layout` — overload, line 127
  - Public imports: `cutlass.cute.nvgpu.tcgen05.tile_to_mma_shape`
- `cutlass.cute.nvgpu.tcgen05.helpers.tile_to_mma_shape(atom: ComposedLayout, mma_tile_shape: Shape, order: Optional[IntTuple]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ComposedLayout` — overload, line 138
  - Public imports: `cutlass.cute.nvgpu.tcgen05.tile_to_mma_shape`
- `cutlass.cute.nvgpu.tcgen05.helpers.tile_to_mma_shape(atom: Union[Layout, ComposedLayout], mma_tile_shape: Shape, order: Optional[IntTuple]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Union[Layout, ComposedLayout]` — function, line 149
  - Public imports: `cutlass.cute.nvgpu.tcgen05.tile_to_mma_shape`
- `cutlass.cute.nvgpu.tcgen05.helpers.commit(mbar_ptr: core.Pointer, mask: Any=None, cta_group: CtaGroup=CtaGroup.ONE, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 187
  - Public imports: `cutlass.cute.nvgpu.tcgen05.commit`
- `cutlass.cute.nvgpu.tcgen05.helpers.int_to_smem_descriptor(i: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 238
  - Public imports: `cutlass.cute.nvgpu.tcgen05.int_to_smem_descriptor`
- `cutlass.cute.nvgpu.tcgen05.helpers.smem_descriptor_to_int(desc: ir.Value, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int64` — function, line 248
  - Public imports: `cutlass.cute.nvgpu.tcgen05.smem_descriptor_to_int`
- `cutlass.cute.nvgpu.tcgen05.helpers.is_tmem_load(atom: CopyAtom) -> bool` — function, line 266
  - Public imports: `cutlass.cute.nvgpu.tcgen05.is_tmem_load`
- `cutlass.cute.nvgpu.tcgen05.helpers.is_tmem_store(atom: CopyAtom) -> bool` — function, line 282
  - Public imports: `cutlass.cute.nvgpu.tcgen05.is_tmem_store`
- `cutlass.cute.nvgpu.tcgen05.helpers.get_tmem_copy_properties(atom: CopyAtom) -> Tuple[int, int, int, Union[Pack, Unpack]]` — function, line 298
  - Public imports: `cutlass.cute.nvgpu.tcgen05.get_tmem_copy_properties`
- `cutlass.cute.nvgpu.tcgen05.helpers.find_tmem_tensor_col_offset(tmem_tensor: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Int` — function, line 325
  - Public imports: `cutlass.cute.nvgpu.tcgen05.find_tmem_tensor_col_offset`
- `cutlass.cute.nvgpu.tcgen05.helpers.get_s2t_smem_desc_tensor(atom: CopyAtom, smem_tensor: Tensor, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Tensor` — function, line 389
  - Public imports: `cutlass.cute.nvgpu.tcgen05.get_s2t_smem_desc_tensor`

### `mma.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.tcgen05.mma.OperandSource.__str__(self) -> str; operator str()` — dunder method, line 128
  - Public imports: `cutlass.cute.nvgpu.tcgen05.OperandSource.__str__`
- `cutlass.cute.nvgpu.tcgen05.mma.OperandSource.__repr__(self) -> str; operator repr()` — dunder method, line 131
  - Public imports: `cutlass.cute.nvgpu.tcgen05.OperandSource.__repr__`
- `cutlass.cute.nvgpu.tcgen05.mma.CtaGroup.__str__(self) -> str; operator str()` — dunder method, line 146
  - Public imports: `cutlass.cute.nvgpu.tcgen05.CtaGroup.__str__`
- `cutlass.cute.nvgpu.tcgen05.mma.CtaGroup.__repr__(self) -> str; operator repr()` — dunder method, line 149
  - Public imports: `cutlass.cute.nvgpu.tcgen05.CtaGroup.__repr__`
- `cutlass.cute.nvgpu.tcgen05.mma.Field.__str__(self) -> str; operator str()` — dunder method, line 163
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Field.__str__`
- `cutlass.cute.nvgpu.tcgen05.mma.Field.__repr__(self) -> str; operator repr()` — dunder method, line 166
  - Public imports: `cutlass.cute.nvgpu.tcgen05.Field.__repr__`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaOp.__post_init__(self) -> None` — dunder method, line 190
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaOp.__post_init__`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaOp.__str__(self) -> str; operator str()` — dunder method, line 280
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaOp.__str__`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaTraits.set(self, field: Any, value: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 333
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaTraits.set`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaTraits.get(self, field: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 354
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaTraits.get`
- `cutlass.cute.nvgpu.tcgen05.mma.BlockScaledMmaOp.__post_init__(self) -> None` — dunder method, line 392
  - Public imports: `cutlass.cute.nvgpu.tcgen05.BlockScaledMmaOp.__post_init__`
- `cutlass.cute.nvgpu.tcgen05.mma.BlockScaledMmaOp.__str__(self) -> str; operator str()` — dunder method, line 474
  - Public imports: `cutlass.cute.nvgpu.tcgen05.BlockScaledMmaOp.__str__`
- `cutlass.cute.nvgpu.tcgen05.mma.BlockScaledMmaTraits.set(self, field: Any, value: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 535
  - Public imports: `cutlass.cute.nvgpu.tcgen05.BlockScaledMmaTraits.set`
- `cutlass.cute.nvgpu.tcgen05.mma.BlockScaledMmaTraits.get(self, field: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 578
  - Public imports: `cutlass.cute.nvgpu.tcgen05.BlockScaledMmaTraits.get`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaTF32Op.__init__(instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 632
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaTF32Op.__init__`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaF16BF16Op.__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 732
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaF16BF16Op.__init__`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaI8Op.__init__(ab_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 847
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaI8Op.__init__`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaF8F6F4Op.__init__(a_dtype: Type[Numeric], b_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 1070
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaF8F6F4Op.__init__`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaMXF8F6F4Op.__init__(a_dtype: Type[Numeric], b_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 1309
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaMXF8F6F4Op.__init__`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaMXF4Op.__init__(instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource)` — constructor, line 1434
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaMXF4Op.__init__`
- `cutlass.cute.nvgpu.tcgen05.mma.MmaMXF4NVF4Op.__init__(sf_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource)` — constructor, line 1541
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaMXF4NVF4Op.__init__`
- `cutlass.cute.nvgpu.tcgen05.mma.SM103MmaMXF4Op.__init__(instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource)` — constructor, line 1656
  - Public imports: `cutlass.cute.nvgpu.tcgen05.SM103MmaMXF4Op.__init__`
- `cutlass.cute.nvgpu.tcgen05.mma.SM103MmaMXF4NVF4Op.__init__(sf_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource)` — constructor, line 1761
  - Public imports: `cutlass.cute.nvgpu.tcgen05.SM103MmaMXF4NVF4Op.__init__`

## `cutlass/cute/nvgpu/warp/`

### `copy.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.warp.copy.BaseOp.__post_init__(self) -> None` — dunder method, line 36
  - Public imports: `cutlass.cute.nvgpu.warp.BaseOp.__post_init__`
- `cutlass.cute.nvgpu.warp.copy.BaseOp.__str__(self) -> str; operator str()` — dunder method, line 43
  - Public imports: `cutlass.cute.nvgpu.warp.BaseOp.__str__`
- `cutlass.cute.nvgpu.warp.copy.LdMatrix8x8x16bOp.__post_init__(self) -> None` — dunder method, line 64
  - Public imports: `cutlass.cute.nvgpu.warp.LdMatrix8x8x16bOp.__post_init__`
- `cutlass.cute.nvgpu.warp.copy.LdMatrix8x16x8bOp.__post_init__(self) -> None` — dunder method, line 110
  - Public imports: `cutlass.cute.nvgpu.warp.LdMatrix8x16x8bOp.__post_init__`
- `cutlass.cute.nvgpu.warp.copy.LdMatrix16x8x8bOp.__post_init__(self) -> None` — dunder method, line 166
  - Public imports: `cutlass.cute.nvgpu.warp.LdMatrix16x8x8bOp.__post_init__`
- `cutlass.cute.nvgpu.warp.copy.LdMatrix16x16x8bOp.__post_init__(self) -> None` — dunder method, line 219
  - Public imports: `cutlass.cute.nvgpu.warp.LdMatrix16x16x8bOp.__post_init__`
- `cutlass.cute.nvgpu.warp.copy.StMatrix8x8x16bOp.__post_init__(self) -> None` — dunder method, line 270
  - Public imports: `cutlass.cute.nvgpu.warp.StMatrix8x8x16bOp.__post_init__`
- `cutlass.cute.nvgpu.warp.copy.StMatrix16x8x8bOp.__post_init__(self) -> None` — dunder method, line 313
  - Public imports: `cutlass.cute.nvgpu.warp.StMatrix16x8x8bOp.__post_init__`

### `mma.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.warp.mma.MmaF16BF16Op.__post_init__(self) -> None` — dunder method, line 69
  - Public imports: `cutlass.cute.nvgpu.warp.MmaF16BF16Op.__post_init__`
- `cutlass.cute.nvgpu.warp.mma.MmaF16BF16Op.__str__(self) -> str; operator str()` — dunder method, line 107
  - Public imports: `cutlass.cute.nvgpu.warp.MmaF16BF16Op.__str__`
- `cutlass.cute.nvgpu.warp.mma.MmaFP8Op.__post_init__(self) -> None` — dunder method, line 151
  - Public imports: `cutlass.cute.nvgpu.warp.MmaFP8Op.__post_init__`
- `cutlass.cute.nvgpu.warp.mma.MmaFP8Op.__str__(self) -> str; operator str()` — dunder method, line 184
  - Public imports: `cutlass.cute.nvgpu.warp.MmaFP8Op.__str__`
- `cutlass.cute.nvgpu.warp.mma.MmaSM120BlockScaledOp.__post_init__(self) -> None` — dunder method, line 232
  - Public imports: `cutlass.cute.nvgpu.warp.MmaSM120BlockScaledOp.__post_init__`
- `cutlass.cute.nvgpu.warp.mma.MmaSM120BlockScaledOp.__str__(self) -> str; operator str()` — dunder method, line 293
  - Public imports: `cutlass.cute.nvgpu.warp.MmaSM120BlockScaledOp.__str__`
- `cutlass.cute.nvgpu.warp.mma.Field.__str__(self) -> str; operator str()` — dunder method, line 331
  - Public imports: `cutlass.cute.nvgpu.warp.Field.__str__`
- `cutlass.cute.nvgpu.warp.mma.Field.__repr__(self) -> str; operator repr()` — dunder method, line 334
  - Public imports: `cutlass.cute.nvgpu.warp.Field.__repr__`
- `cutlass.cute.nvgpu.warp.mma.MmaBlockScaledTrait.set(self, field: Any, value: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 347
  - Public imports: `cutlass.cute.nvgpu.warp.MmaBlockScaledTrait.set`
- `cutlass.cute.nvgpu.warp.mma.MmaBlockScaledTrait.get(self, field: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 372
  - Public imports: `cutlass.cute.nvgpu.warp.MmaBlockScaledTrait.get`
- `cutlass.cute.nvgpu.warp.mma.MmaMXF4Op.__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], sf_type: Type[Numeric])` — constructor, line 401
  - Public imports: `cutlass.cute.nvgpu.warp.MmaMXF4Op.__init__`
- `cutlass.cute.nvgpu.warp.mma.MmaMXF4NVF4Op.__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], sf_type: Type[Numeric])` — constructor, line 458
  - Public imports: `cutlass.cute.nvgpu.warp.MmaMXF4NVF4Op.__init__`
- `cutlass.cute.nvgpu.warp.mma.MmaMXF8Op.__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], sf_type: Type[Numeric])` — constructor, line 515
  - Public imports: `cutlass.cute.nvgpu.warp.MmaMXF8Op.__init__`
- `cutlass.cute.nvgpu.warp.mma.MmaMXF8F6F4Op.__post_init__(self) -> None` — dunder method, line 602
  - Public imports: `cutlass.cute.nvgpu.warp.MmaMXF8F6F4Op.__post_init__`
- `cutlass.cute.nvgpu.warp.mma.MmaMXF8F6F4Op.__str__(self) -> str; operator str()` — dunder method, line 654
  - Public imports: `cutlass.cute.nvgpu.warp.MmaMXF8F6F4Op.__str__`

## `cutlass/cute/nvgpu/warpgroup/`

### `helpers.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.warpgroup.helpers.fence(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 94
  - Public imports: `cutlass.cute.nvgpu.warpgroup.fence`
- `cutlass.cute.nvgpu.warpgroup.helpers.commit_group(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 104
  - Public imports: `cutlass.cute.nvgpu.warpgroup.commit_group`
- `cutlass.cute.nvgpu.warpgroup.helpers.wait_group(group: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — function, line 114
  - Public imports: `cutlass.cute.nvgpu.warpgroup.wait_group`

### `mma.py`

#### Low-level NVIDIA GPU primitives

**Traits:** Surface: low-level device primitives; Example usage: indirect or re-exported; no exact module import observed; Abstraction distance: 0–1 (direct low-level); Stability: public; Blast radius: narrow to medium.

- `cutlass.cute.nvgpu.warpgroup.mma.OperandSource.__str__(self) -> str; operator str()` — dunder method, line 114
  - Public imports: `cutlass.cute.nvgpu.warpgroup.OperandSource.__str__`
- `cutlass.cute.nvgpu.warpgroup.mma.OperandSource.__repr__(self) -> str; operator repr()` — dunder method, line 117
  - Public imports: `cutlass.cute.nvgpu.warpgroup.OperandSource.__repr__`
- `cutlass.cute.nvgpu.warpgroup.mma.Field.__str__(self) -> str; operator str()` — dunder method, line 131
  - Public imports: `cutlass.cute.nvgpu.warpgroup.Field.__str__`
- `cutlass.cute.nvgpu.warpgroup.mma.Field.__repr__(self) -> str; operator repr()` — dunder method, line 134
  - Public imports: `cutlass.cute.nvgpu.warpgroup.Field.__repr__`
- `cutlass.cute.nvgpu.warpgroup.mma.MmaOp.__post_init__(self) -> None` — dunder method, line 151
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaOp.__post_init__`
- `cutlass.cute.nvgpu.warpgroup.mma.MmaOp.__str__(self) -> str; operator str()` — dunder method, line 213
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaOp.__str__`
- `cutlass.cute.nvgpu.warpgroup.mma.MmaTraits.set(self, field: Any, value: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 274
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaTraits.set`
- `cutlass.cute.nvgpu.warpgroup.mma.MmaTraits.get(self, field: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 298
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaTraits.get`
- `cutlass.cute.nvgpu.warpgroup.mma.MmaF16BF16Op.__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 329
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaF16BF16Op.__init__`
- `cutlass.cute.nvgpu.warpgroup.mma.MmaF8Op.__init__(a_dtype: Type[Numeric], b_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 418
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaF8Op.__init__`
- `cutlass.cute.nvgpu.warpgroup.mma.MmaI8Op.__init__(a_dtype: Type[Numeric], b_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 507
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaI8Op.__init__`

# Priority 4: Framework and compiler internals

## `cutlass/`

### `_pth_hook.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: medium.

- `cutlass._pth_hook.setup(cutlass_source_dir: str | Path, vendored_mlir_dir: str | Path, lib_so_path: str | Path, finder_module_path: str | Path, root_dir: str | Path | None=None) -> None` — function, line 17

### `impl_utils.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: medium.

- `cutlass.impl_utils.check_value_in(value: Any, possible_values: list, value_description: str, prefix: str='') -> None` — function, line 15
- `cutlass.impl_utils.check_type_in(ty: Any, possible_types: list, type_description: str, prefix: str='') -> None` — function, line 26

## `cutlass/base_dsl/`

### `arch.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: observed module import in 1 example file; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.arch.ArchMeta.__new__(mcs, name: str, bases: tuple[type, ...], namespace: dict[str, Any])` — constructor, line 28
- `cutlass.base_dsl.arch.ArchMeta.__getattribute__(cls, name: str) -> Any` — dunder method, line 50
- `cutlass.base_dsl.arch.ArchMeta.__getitem__(cls, name: str) -> 'Arch'; operator []; operand types: name: str` — dunder method, line 58
- `cutlass.base_dsl.arch.Arch.__init__(major: int, minor: int, suffix: str)` — constructor, line 95
  - Public imports: `cutlass.cutlass_dsl.Arch.__init__`
- `cutlass.base_dsl.arch.Arch.AmpereArchs(cls) -> tuple['Arch', ...]` — method, line 102
  - Public imports: `cutlass.cutlass_dsl.Arch.AmpereArchs`
- `cutlass.base_dsl.arch.Arch.AdaArchs(cls) -> tuple['Arch', ...]` — method, line 106
  - Public imports: `cutlass.cutlass_dsl.Arch.AdaArchs`
- `cutlass.base_dsl.arch.Arch.HopperArchs(cls) -> tuple['Arch', ...]` — method, line 110
  - Public imports: `cutlass.cutlass_dsl.Arch.HopperArchs`
- `cutlass.base_dsl.arch.Arch.BlackwellArchs(cls) -> tuple['Arch', ...]` — method, line 114
  - Public imports: `cutlass.cutlass_dsl.Arch.BlackwellArchs`
- `cutlass.base_dsl.arch.Arch.__str__(self) -> str; operator str()` — dunder method, line 136
  - Public imports: `cutlass.cutlass_dsl.Arch.__str__`
- `cutlass.base_dsl.arch.Arch.__repr__(self) -> str; operator repr()` — dunder method, line 139
  - Public imports: `cutlass.cutlass_dsl.Arch.__repr__`
- `cutlass.base_dsl.arch.Arch.from_string(cls, arch_str: str) -> 'Arch'` — method, line 143
  - Public imports: `cutlass.cutlass_dsl.Arch.from_string`
- `cutlass.base_dsl.arch.Arch.to_string(self) -> str` — method, line 146
  - Public imports: `cutlass.cutlass_dsl.Arch.to_string`
- `cutlass.base_dsl.arch.Arch.filter(cls, criterion: Callable[['Arch'], bool]) -> list['Arch']` — method, line 150
  - Public imports: `cutlass.cutlass_dsl.Arch.filter`
- `cutlass.base_dsl.arch.Arch.is_family_of(self, arch: 'Arch') -> bool` — method, line 156
  - Public imports: `cutlass.cutlass_dsl.Arch.is_family_of`
- `cutlass.base_dsl.arch.Arch.__lt__(self, other: object) -> bool; operator <; operand types: other: object` — dunder method, line 179
  - Public imports: `cutlass.cutlass_dsl.Arch.__lt__`
- `cutlass.base_dsl.arch.Arch.__le__(self, other: object) -> bool; operator <=; operand types: other: object` — dunder method, line 184
  - Public imports: `cutlass.cutlass_dsl.Arch.__le__`
- `cutlass.base_dsl.arch.Arch.__gt__(self, other: object) -> bool; operator >; operand types: other: object` — dunder method, line 189
  - Public imports: `cutlass.cutlass_dsl.Arch.__gt__`
- `cutlass.base_dsl.arch.Arch.__ge__(self, other: object) -> bool; operator >=; operand types: other: object` — dunder method, line 194
  - Public imports: `cutlass.cutlass_dsl.Arch.__ge__`

### `ast_helpers.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.ast_helpers.Executor.__init__()` — constructor, line 49
- `cutlass.base_dsl.ast_helpers.Executor.set_functions(self, *, is_dynamic_expression: Callable[..., Any], loop_execute_range_dynamic: Callable[..., Any], if_dynamic: Callable[..., Any], while_dynamic: Callable[..., Any], compare_executor: Callable[..., Any], builtin_redirector: Callable[..., Any]=_default_builtin_redirector, ifexp_dynamic: Callable[..., Any] | None=None) -> None` — method, line 63
- `cutlass.base_dsl.ast_helpers.Executor.convert_to_list(x: Any) -> list[Any]` — method, line 83
- `cutlass.base_dsl.ast_helpers.Executor.converge_ret_val(res: Any) -> Any` — method, line 96
- `cutlass.base_dsl.ast_helpers.Executor.for_execute(self, func: Callable[..., Any], start: Any, stop: Any, step: Any, write_args: list[Any]=[], full_write_args_count: int=0, write_args_names: list[str]=[], unroll: int=-1, unroll_full: bool=False, prefetch_stages: int | None=None, vectorize: int | None=None, at_least_once: bool=False) -> Any` — method, line 108
- `cutlass.base_dsl.ast_helpers.Executor.if_execute(self, pred: Any, then_block: Callable[..., Any], else_block: Callable[..., Any] | None=None, write_args: list[Any]=[], full_write_args_count: int=0, write_args_names: list[str]=[]) -> Any` — method, line 143
- `cutlass.base_dsl.ast_helpers.Executor.while_execute(self, while_before_block: Callable[..., Any], while_after_block: Callable[..., Any], write_args: list[Any]=[], full_write_args_count: int=0, write_args_names: list[str]=[]) -> Any` — method, line 164
- `cutlass.base_dsl.ast_helpers.Executor.ifexp_execute(self, pred: Any, block_args: tuple[Any, ...], then_block: Callable[..., Any], else_block: Callable[..., Any]) -> Any` — method, line 183
- `cutlass.base_dsl.ast_helpers.loop_selector(start: Any, stop: Any, step: Any, *, write_args: list[Any]=[], full_write_args_count: int=0, write_args_names: list[str]=[], unroll: int=-1, unroll_full: bool=False, prefetch_stages: int | None=None, vectorize: int | None=None, at_least_once: bool=False) -> Callable[..., Any]` — function, line 201
  - Public imports: `cutlass.cutlass_dsl.loop_selector`
- `cutlass.base_dsl.ast_helpers.if_selector(pred: Any, write_args: list[Any]=[]) -> Callable[..., Any]` — function, line 260
  - Public imports: `cutlass.cutlass_dsl.if_selector`
- `cutlass.base_dsl.ast_helpers.while_selector(*, write_args: list[Any]=[]) -> Callable[..., Any]` — function, line 275
  - Public imports: `cutlass.cutlass_dsl.while_selector`
- `cutlass.base_dsl.ast_helpers.while_executor(while_before_block: Callable[..., Any], while_after_block: Callable[..., Any], write_args: list[Any]=[], full_write_args_count: int=0, write_args_names: list[str]=[]) -> Any` — function, line 282
  - Public imports: `cutlass.cutlass_dsl.while_executor`
- `cutlass.base_dsl.ast_helpers.if_executor(pred: Any, then_block: Callable[..., Any], else_block: Callable[..., Any] | None=None, write_args: list[Any]=[], full_write_args_count: int=0, write_args_names: list[str]=[]) -> Any` — function, line 298
  - Public imports: `cutlass.cutlass_dsl.if_executor`
- `cutlass.base_dsl.ast_helpers.ifExp_executor(*, pred: Any, block_args: tuple[Any, ...], then_block: Callable[..., Any], else_block: Callable[..., Any]) -> Any` — function, line 316
- `cutlass.base_dsl.ast_helpers.range.__new__(stop: Any, unroll: int=0, unroll_full: bool=False, prefetch_stages: int | None=None, vectorize: int | None=None, at_least_once: bool=False)` — constructor overload, line 355
  - Public imports: `cutlass.cutlass_dsl.range.__new__`, `cutlass.range.__new__`
- `cutlass.base_dsl.ast_helpers.range.__new__(start: Any, stop: Any, step: Any, unroll: int=0, unroll_full: bool=False, prefetch_stages: int | None=None, vectorize: int | None=None, at_least_once: bool=False)` — constructor overload, line 366
  - Public imports: `cutlass.cutlass_dsl.range.__new__`, `cutlass.range.__new__`
- `cutlass.base_dsl.ast_helpers.range.__new__(*args: Any, **kwargs: Any)` — constructor, line 378
  - Public imports: `cutlass.cutlass_dsl.range.__new__`, `cutlass.range.__new__`
- `cutlass.base_dsl.ast_helpers.range.__iter__(self) -> Iterator[int]; operator iter()` — dunder method, line 381
  - Public imports: `cutlass.cutlass_dsl.range.__iter__`, `cutlass.range.__iter__`
- `cutlass.base_dsl.ast_helpers.assert_executor(test: Any, msg: str | None=None) -> None` — function, line 441
  - Public imports: `cutlass.cutlass_dsl.assert_executor`
- `cutlass.base_dsl.ast_helpers.bool_cast(value: Any) -> bool` — function, line 465
  - Public imports: `cutlass.cutlass_dsl.bool_cast`
- `cutlass.base_dsl.ast_helpers.compare_executor(left: Any, comparators: list[Any], ops: list[Any]) -> Any` — function, line 474
  - Public imports: `cutlass.cutlass_dsl.compare_executor`
- `cutlass.base_dsl.ast_helpers.DSLOptimizationWarning.__init__(message: str)` — constructor, line 503
- `cutlass.base_dsl.ast_helpers.DSLOptimizationWarning.__str__(self) -> str; operator str()` — dunder method, line 507
- `cutlass.base_dsl.ast_helpers.range_value_check(*args: Any) -> tuple[int, int, int]` — function, line 511
  - Public imports: `cutlass.cutlass_dsl.range_value_check`
- `cutlass.base_dsl.ast_helpers.cf_symbol_check(symbol: Any) -> None` — function, line 557
  - Public imports: `cutlass.cutlass_dsl.cf_symbol_check`
- `cutlass.base_dsl.ast_helpers.redirect_builtin_function(fcn: Any) -> Any` — function, line 582
  - Public imports: `cutlass.cutlass_dsl.redirect_builtin_function`
- `cutlass.base_dsl.ast_helpers.copy_members(dest: object, src: object) -> None` — function, line 601
  - Public imports: `cutlass.cutlass_dsl.copy_members`
- `cutlass.base_dsl.ast_helpers.get_locals_or_none(locals: dict[str, Any], symbols: list[str]) -> list[Any]` — function, line 624
  - Public imports: `cutlass.cutlass_dsl.get_locals_or_none`
- `cutlass.base_dsl.ast_helpers.closure_check(closures: list[Any], _visited: set[tuple[str, int]] | None=None) -> None` — function, line 639
  - Public imports: `cutlass.cutlass_dsl.closure_check`
- `cutlass.base_dsl.ast_helpers.FormattedValue.to_str(self) -> tuple[str, Any | None]` — method, line 691
  - Public imports: `cutlass.cutlass_dsl.FormattedValue.to_str`
- `cutlass.base_dsl.ast_helpers.fstring_decompose(joinedStrComponent: list[str | FormattedValue]) -> tuple[Any, ...]` — function, line 738
  - Public imports: `cutlass.cutlass_dsl.fstring_decompose`

### `ast_preprocessor.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.ast_preprocessor.OrderedSet.__init__(iterable: Iterable[str] | None=None)` — constructor, line 60
- `cutlass.base_dsl.ast_preprocessor.OrderedSet.add(self, item: str) -> None` — method, line 63
- `cutlass.base_dsl.ast_preprocessor.OrderedSet.__iter__(self) -> Iterator[str]; operator iter()` — dunder method, line 66
- `cutlass.base_dsl.ast_preprocessor.OrderedSet.__contains__(self, item: object) -> bool; operator in; operand types: item: object` — dunder method, line 69
- `cutlass.base_dsl.ast_preprocessor.OrderedSet.__and__(self, other: 'OrderedSet') -> 'OrderedSet'; operator &; operand types: other: 'OrderedSet'` — dunder method, line 72
- `cutlass.base_dsl.ast_preprocessor.OrderedSet.__or__(self, other: 'OrderedSet') -> 'OrderedSet'; operator |; operand types: other: 'OrderedSet'` — dunder method, line 75
- `cutlass.base_dsl.ast_preprocessor.OrderedSet.__sub__(self, other: 'OrderedSet') -> 'OrderedSet'; operator -; operand types: other: 'OrderedSet'` — dunder method, line 80
- `cutlass.base_dsl.ast_preprocessor.OrderedSet.__bool__(self) -> bool; operator bool()` — dunder method, line 83
- `cutlass.base_dsl.ast_preprocessor.OrderedSet.intersections(self, others: list[set[str]]) -> 'OrderedSet'` — method, line 86
- `cutlass.base_dsl.ast_preprocessor.ScopeManager.create(cls) -> 'ScopeManager'` — method, line 151
- `cutlass.base_dsl.ast_preprocessor.ScopeManager.add_to_scope(self, name: str) -> None` — method, line 154
- `cutlass.base_dsl.ast_preprocessor.ScopeManager.add_to_callables(self, name: str) -> None` — method, line 159
- `cutlass.base_dsl.ast_preprocessor.ScopeManager.get_active_symbols(self) -> list[set[str]]` — method, line 164
- `cutlass.base_dsl.ast_preprocessor.ScopeManager.get_active_callables(self) -> list[set[str]]` — method, line 167
- `cutlass.base_dsl.ast_preprocessor.ScopeManager.enter_local_scope(self) -> Generator[None, None, None]` — method, line 171
- `cutlass.base_dsl.ast_preprocessor.ScopeManager.enter_control_flow_scope(self) -> Generator[None, None, None]` — method, line 198
- `cutlass.base_dsl.ast_preprocessor.Region.__init__(session_data: 'SessionData', *, owning_node: ast.stmt | None=None, new_value: list[ast.stmt] | None=None)` — constructor, line 255
- `cutlass.base_dsl.ast_preprocessor.Region.__enter__(self) -> 'Region'; operator with` — dunder method, line 266
- `cutlass.base_dsl.ast_preprocessor.Region.__exit__(self, exc_type: type[BaseException] | None, exc_value: BaseException | None, traceback: types.TracebackType | None) -> None; operator with; operand types: exc_type: type[BaseException] | None, exc_value: BaseException | None, traceback: types.TracebackType | None` — dunder method, line 273
- `cutlass.base_dsl.ast_preprocessor.Region.append_new_stmts(self, stmts: list[ast.stmt]) -> None` — method, line 284
- `cutlass.base_dsl.ast_preprocessor.SessionData.set_current_class_name(self, class_name: str) -> Generator[None, None, None]` — method, line 319
- `cutlass.base_dsl.ast_preprocessor.SessionData.set_current_function_name(self, function_name: str) -> Generator[None, None, None]` — method, line 326
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.generic_visit(self, node: ast.AST) -> ast.AST` — method, line 411
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.__init__(client_module_name: list[str])` — constructor, line 446
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.get_session(self) -> Generator['DSLPreprocessor', None, None]` — method, line 455
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.session_data(self) -> SessionData` — method, line 463
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.try_import_first_and_then_local_import(self, module_path: str) -> ModuleType` — method, line 583
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.exec_import(self, import_info: ImportInfo, exec_globals: dict[str, Any]) -> None` — method, line 606
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.exec_imports(self, import_infos: list[ImportInfo | TryImportInfo], exec_globals: dict[str, Any]) -> None` — method, line 630
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.exec(self, function_name: str, original_function: Callable[..., Any], code_object: types.CodeType, exec_globals: dict[str, Any]) -> Callable[..., Any] | None` — method, line 653
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.print_ast(transformed_tree: ast.AST | None=None) -> None` — method, line 676
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.make_func_param_name(self, base_name: str, used_names: Iterable[str]) -> str` — method, line 682
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.transform_function(self, func_name: str, function_pointer: Callable[..., Any]) -> list[ast.stmt]` — method, line 733
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.check_early_exit(self, tree: ast.AST, kind: str) -> None` — method, line 858
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.is_node_constexpr(self, node: ast.If | ast.While) -> bool` — method, line 929
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.transform(self, original_function: Callable[..., Any], exec_globals: dict[str, Any], callee_rewrite: bool=False) -> ast.Module` — method, line 968
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.analyze_region_variables(self, node: ast.For | ast.If | ast.While, active_symbols: list[set[str]], active_callables: list[set[str]]) -> tuple[list[str], int, list[str]]` — method, line 991
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.extract_range_args(self, iter_node: ast.Call) -> tuple[ast.expr, ast.expr, ast.expr, bool]` — method, line 1105
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.extract_unroll_args(self, iter_node: ast.Call) -> tuple[ast.expr, ast.expr]` — method, line 1131
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.issue_deprecation_warning(self, *, message: str, category: type[Warning], filename: str, lineno: int) -> None` — method, line 1138
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.extract_prefetch_stages_args(self, iter_node: ast.Call) -> ast.expr` — method, line 1147
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.extract_vectorize_args(self, iter_node: ast.Call) -> ast.expr` — method, line 1159
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.extract_at_least_once_args(self, iter_node: ast.Call) -> ast.expr` — method, line 1163
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.create_loop_function(self, func_name: str, node: ast.For, start: ast.expr, stop: ast.expr, step: ast.expr, unroll: ast.expr, unroll_full: ast.expr, prefetch_stages: ast.expr, vectorize: ast.expr, at_least_once: ast.expr, write_args: list[str], full_write_args_count: int) -> ast.FunctionDef` — method, line 1167
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_BoolOp(self, node: ast.BoolOp) -> ast.expr` — method, line 1266
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_UnaryOp(self, node: ast.UnaryOp) -> ast.expr` — method, line 1358
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_For(self, node: ast.For) -> ast.For | list[ast.stmt]` — method, line 1419
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.transform_for_loop(self, node: ast.For, active_symbols: list[set[str]], active_callables: list[set[str]]) -> list[ast.stmt]` — method, line 1630
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Assert(self, node: ast.Assert) -> ast.Expr` — method, line 1753
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.processFormattedValue(self, node: ast.FormattedValue) -> ast.Call` — method, line 1776
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.processFString(self, node: ast.Call) -> ast.Call` — method, line 1806
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Call(self, node: ast.Call) -> ast.Call` — method, line 1839
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_ClassDef(self, node: ast.ClassDef) -> ast.AST` — method, line 1947
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Assign(self, node: ast.Assign) -> ast.stmt | list[ast.stmt]` — method, line 1959
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_AugAssign(self, node: ast.AugAssign) -> ast.AugAssign | list[ast.stmt]` — method, line 1965
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Return(self, node: ast.Return) -> ast.stmt | list[ast.stmt]` — method, line 1970
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Expr(self, node: ast.Expr) -> ast.stmt | list[ast.stmt]` — method, line 1974
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AnnAssign` — method, line 1978
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Name(self, node: ast.Name) -> ast.Name | ast.Call` — method, line 1983
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.get_dsl_decorator_index(self, decorator_list: list[ast.expr]) -> Any` — method, line 2004
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.check_decorator(self, node: ast.AST) -> bool` — method, line 2040
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.remove_dsl_decorator(self, decorator_list: list[ast.expr]) -> list[ast.expr]` — method, line 2064
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Global(self, node: ast.Global) -> None` — method, line 2087
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Nonlocal(self, node: ast.Nonlocal) -> ast.Nonlocal` — method, line 2093
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef` — method, line 2109
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_With(self, node: ast.With) -> ast.AST` — method, line 2142
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_While(self, node: ast.While) -> ast.While | list[ast.stmt]` — method, line 2148
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.create_cf_call(self, func_name: str, yield_args: list[str], node: ast.stmt) -> list[ast.stmt]` — method, line 2179
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_DictComp(self, node: ast.DictComp) -> ast.DictComp` — method, line 2251
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Lambda(self, node: ast.Lambda) -> ast.Lambda` — method, line 2258
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_ListComp(self, node: ast.ListComp) -> ast.ListComp` — method, line 2271
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_GeneratorExp(self, node: ast.GeneratorExp) -> ast.GeneratorExp` — method, line 2276
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_SetComp(self, node: ast.SetComp) -> ast.SetComp` — method, line 2281
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_IfExp(self, node: ast.IfExp) -> ast.Call` — method, line 2286
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.compare_ops_to_str(self, node: ast.Compare) -> ast.List` — method, line 2402
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_Compare(self, node: ast.Compare) -> ast.Call` — method, line 2408
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.visit_If(self, node: ast.If) -> ast.If | list[ast.stmt]` — method, line 2432
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.generate_get_locals_or_none_call(self, write_args: list[str]) -> ast.Call` — method, line 2463
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.create_if_function(self, func_name: str, node: ast.If, write_args: list[str], full_write_args_count: int) -> ast.FunctionDef` — method, line 2478
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor.create_while_function(self, func_name: str, node: ast.While, write_args: list[str], full_write_args_count: int) -> ast.FunctionDef` — method, line 2711

### `cache_helpers.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.cache_helpers.get_current_user() -> str` — function, line 44
- `cutlass.base_dsl.cache_helpers.normalize_path(path: str | Path) -> Path` — function, line 60
- `cutlass.base_dsl.cache_helpers.get_default_generated_ir_path(dsl_name: str='CUTE_DSL') -> str` — function, line 67
- `cutlass.base_dsl.cache_helpers.get_default_file_dump_root() -> Path` — function, line 96
- `cutlass.base_dsl.cache_helpers.write_bytecode_with_crc32(f: io.BufferedIOBase, module: ir.Module) -> None` — function, line 104
- `cutlass.base_dsl.cache_helpers.read_bytecode_and_check_crc32(f: io.BufferedReader) -> ir.Module` — function, line 121
- `cutlass.base_dsl.cache_helpers.load_ir(file: str, asBytecode: bool=False, bytecode_reader: Callable[..., Any] | None=None) -> tuple[str, ir.Module]` — function, line 147
- `cutlass.base_dsl.cache_helpers.make_unique_filename(fpath: Path, new_ext: str | None=None) -> Path` — function, line 174
- `cutlass.base_dsl.cache_helpers.save_ir(dsl_name: str, module: ir.Module, fname: str, output_dir: str | None=None, as_bytecode: bool=False, bytecode_writer: Callable[..., Any] | None=None, enable_debug_info: bool=True) -> Path` — function, line 193
- `cutlass.base_dsl.cache_helpers.load_cache_from_path(dsl_name: str, file: str, path: str | None=None, bytecode_reader: Callable[..., Any] | None=None) -> JitCompiledFunction | None` — function, line 250
- `cutlass.base_dsl.cache_helpers.dump_cache_to_path(dsl_name: str, jit_function: JitCompiledFunction, file: str, path: str | None=None, bytecode_writer: Callable[..., Any] | None=None) -> None` — function, line 290
- `cutlass.base_dsl.cache_helpers.JitCacheDict.__init__(max_elems: int | None=None)` — constructor, line 330
- `cutlass.base_dsl.cache_helpers.JitCacheDict.get(self, key: Any) -> Any | None` — method, line 348
- `cutlass.base_dsl.cache_helpers.JitCacheDict.set(self, key: Any, value: Any, funcBody: Any=None) -> None` — method, line 388
- `cutlass.base_dsl.cache_helpers.JitCacheDict.__contains__(self, key: str) -> bool; operator in; operand types: key: str` — dunder method, line 453
- `cutlass.base_dsl.cache_helpers.JitCacheDict.__len__(self) -> int; operator len()` — dunder method, line 464
- `cutlass.base_dsl.cache_helpers.JitCacheDict.delete(self, key: Any) -> None` — method, line 473
- `cutlass.base_dsl.cache_helpers.JitCacheDict.clear(self) -> None` — method, line 493

### `common.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.common.register_env_manager(env_manager: Any) -> None` — function, line 33
- `cutlass.base_dsl.common.DSLBaseError.__init__(message: str, line: Optional[int]=None, snippet: Optional[str]=None, filename: Optional[str]=None, error_code: Optional[Union[str, int]]=None, context: Optional[Union[Dict[str, Any], str]]=None, suggestion: Union[str, list[str], tuple[str, ...], None]=None, cause: Optional[BaseException]=None)` — constructor, line 98
- `cutlass.base_dsl.common.DSLCudaRuntimeError.__init__(error_code: int, error_name: Union[str, bytes])` — constructor, line 342
- `cutlass.base_dsl.common.translate_mlir_nanobind_error(exc: BaseException) -> str` — function, line 373
- `cutlass.base_dsl.common.DSLUserCodeError.__init__(message: str, filename: Optional[str]=None, lineno: Optional[int]=None, col_offset: Optional[int]=None, cause: Optional[BaseException]=None, suggestion: Optional[Union[str, list]]=None, context: Optional[Union[Dict[str, Any], str]]=None)` — constructor, line 445
- `cutlass.base_dsl.common.DSLOperationBuildError.__init__(message: str, cause: Optional[BaseException]=None, frameInfo: Optional[inspect.Traceback]=None, auto_translate: bool=True)` — constructor, line 539
- `cutlass.base_dsl.common.DSLCudaVersion.__init__(version: str)` — constructor, line 690
  - Public imports: `cutlass.DSLCudaVersion.__init__`, `cutlass.base_dsl.DSLCudaVersion.__init__`, `cutlass.cutlass_dsl.DSLCudaVersion.__init__`
- `cutlass.base_dsl.common.DSLCudaVersion.__eq__(self, other: object) -> bool; operator ==; operand types: other: object` — dunder method, line 695
  - Public imports: `cutlass.DSLCudaVersion.__eq__`, `cutlass.base_dsl.DSLCudaVersion.__eq__`, `cutlass.cutlass_dsl.DSLCudaVersion.__eq__`
- `cutlass.base_dsl.common.DSLCudaVersion.__lt__(self, other: 'DSLCudaVersion') -> bool; operator <; operand types: other: 'DSLCudaVersion'` — dunder method, line 700
  - Public imports: `cutlass.DSLCudaVersion.__lt__`, `cutlass.base_dsl.DSLCudaVersion.__lt__`, `cutlass.cutlass_dsl.DSLCudaVersion.__lt__`
- `cutlass.base_dsl.common.target_version(exact_version: Optional[Union[DSLCudaVersion, str]]=None, *, min_version: Optional[Union[DSLCudaVersion, str]]=None, max_version: Optional[Union[DSLCudaVersion, str]]=None) -> bool` — function, line 726
  - Public imports: `cutlass.base_dsl.target_version`, `cutlass.cutlass_dsl.target_version`, `cutlass.target_version`

### `compiler.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.compiler.CompilationError.__init__(message: str, nvvm_error: str | None=None, ir_context: str | None=None, arch: str | None=None)` — constructor, line 50
- `cutlass.base_dsl.compiler.CompilationError.__str__(self) -> str; operator str()` — dunder method, line 66
- `cutlass.base_dsl.compiler.CompilationError.__repr__(self) -> str; operator repr()` — dunder method, line 70
- `cutlass.base_dsl.compiler.Compiler.__init__(passmanager: Any, execution_engine: Any)` — constructor, line 96
- `cutlass.base_dsl.compiler.Compiler.compile(self, module: ir.Module, pipeline: str, arch: str='', enable_debug_info: bool=False, enable_verifier: bool=False) -> None` — method, line 132
- `cutlass.base_dsl.compiler.Compiler.jit(self, module: ir.Module, opt_level: int=2, shared_libs: collections.abc.Sequence[str]=()) -> Any` — method, line 164
- `cutlass.base_dsl.compiler.Compiler.compile_and_jit(self, module: ir.Module, pipeline: str, shared_libs: collections.abc.Sequence[str]=(), opt_level: int=2, arch: str='', enable_debug_info: bool=False) -> Any` — method, line 175
- `cutlass.base_dsl.compiler.PostCompileHookContext.__init__(compiler: Compiler, hook: collections.abc.Callable[[Any], None])` — constructor, line 198
- `cutlass.base_dsl.compiler.PostCompileHookContext.__enter__(self) -> 'PostCompileHookContext'; operator with` — dunder method, line 207
- `cutlass.base_dsl.compiler.PostCompileHookContext.__exit__(self, exc_type: type[BaseException] | None, exc_value: BaseException | None, traceback: types.TracebackType | None) -> None; operator with; operand types: exc_type: type[BaseException] | None, exc_value: BaseException | None, traceback: types.TracebackType | None` — dunder method, line 212
- `cutlass.base_dsl.compiler.CompileOption.__init__(val: Any)` — constructor, line 228
- `cutlass.base_dsl.compiler.CompileOption.serialize(self) -> str` — method, line 231
- `cutlass.base_dsl.compiler.CompileOption.value(self) -> Any` — method, line 235
- `cutlass.base_dsl.compiler.CompileOption.value(self, value: Any) -> None` — method, line 239
- `cutlass.base_dsl.compiler.BooleanCompileOption.__init__(val: bool=True)` — constructor, line 244
- `cutlass.base_dsl.compiler.BooleanCompileOption.serialize(self) -> str` — method, line 247
- `cutlass.base_dsl.compiler.StringCompileOption.serialize(self) -> str` — method, line 252
- `cutlass.base_dsl.compiler.BooleanBasedFileDumpOption.__init__(val: bool=True)` — constructor, line 260
- `cutlass.base_dsl.compiler.BooleanBasedFileDumpOption.dump_path(self) -> str` — method, line 265
- `cutlass.base_dsl.compiler.BooleanBasedFileDumpOption.dump_path(self, path: str) -> None` — method, line 269
- `cutlass.base_dsl.compiler.BooleanBasedFileDumpOption.serialize(self) -> str` — method, line 272
- `cutlass.base_dsl.compiler.EmptyCompileOption.serialize(self) -> str` — method, line 282
- `cutlass.base_dsl.compiler.CompileOptions.__init__(options: 'CompileOption | tuple[CompileOption, ...] | None'=None)` — constructor, line 365
- `cutlass.base_dsl.compiler.CompileOptions.apply_envar_settings(self, envar: EnvironmentVarManager, function_name: str) -> None` — method, line 398
- `cutlass.base_dsl.compiler.CompileOptions.generate_line_info(self) -> bool` — method, line 440
- `cutlass.base_dsl.compiler.CompileOptions.gpu_arch(self) -> str` — method, line 444
- `cutlass.base_dsl.compiler.CompileOptions.dump_ptx_path(self) -> str | None` — method, line 448
- `cutlass.base_dsl.compiler.CompileOptions.full_ptx_path(self) -> str | None` — method, line 452
- `cutlass.base_dsl.compiler.CompileOptions.dump_cubin_path(self) -> str | None` — method, line 460
- `cutlass.base_dsl.compiler.CompileOptions.full_cubin_path(self) -> str | None` — method, line 468
- `cutlass.base_dsl.compiler.CompileOptions.enable_tvm_ffi(self) -> bool` — method, line 476
- `cutlass.base_dsl.compiler.CompileOptions.to_str(self) -> str` — method, line 487
- `cutlass.base_dsl.compiler.CompileCallable.__init__(options: Any=None)` — constructor, line 561
  - Public imports: `cutlass.cutlass_dsl.CompileCallable.__init__`
- `cutlass.base_dsl.compiler.CompileCallable.__getitem__(self, options: Any) -> 'CompileCallable'; operator []; operand types: options: Any` — dunder method, line 574
  - Public imports: `cutlass.cutlass_dsl.CompileCallable.__getitem__`
- `cutlass.base_dsl.compiler.CompileCallable.__call__(self, *args: Any, **kwargs: Any) -> Any; operator ()` — dunder method, line 581
  - Public imports: `cutlass.cutlass_dsl.CompileCallable.__call__`

### `dsl.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.dsl.is_dynamic_expression(value: object) -> bool` — function, line 93
  - Public imports: `cutlass.base_dsl.is_dynamic_expression`
- `cutlass.base_dsl.dsl.set_dynamic_debug(enabled: bool, max_depth: int | None=None) -> None` — function, line 271
  - Public imports: `cutlass.base_dsl.set_dynamic_debug`
- `cutlass.base_dsl.dsl.get_dynamic_debug() -> tuple[bool, int | None, int]` — function, line 284
  - Public imports: `cutlass.base_dsl.get_dynamic_debug`
- `cutlass.base_dsl.dsl.should_print_dynamic_debug() -> bool` — function, line 298
  - Public imports: `cutlass.base_dsl.should_print_dynamic_debug`
- `cutlass.base_dsl.dsl.get_dynamic_debug_level() -> int` — function, line 308
  - Public imports: `cutlass.base_dsl.get_dynamic_debug_level`
- `cutlass.base_dsl.dsl.dynamic_debug_level.__enter__(self) -> None; operator with` — dunder method, line 329
  - Public imports: `cutlass.base_dsl.dynamic_debug_level.__enter__`
- `cutlass.base_dsl.dsl.dynamic_debug_level.__exit__(self, *args: object) -> None; operator with` — dunder method, line 332
  - Public imports: `cutlass.base_dsl.dynamic_debug_level.__exit__`
- `cutlass.base_dsl.dsl.reset_dynamic_debug_depth() -> None` — function, line 336
  - Public imports: `cutlass.base_dsl.reset_dynamic_debug_depth`
- `cutlass.base_dsl.dsl.debug_print_mlir_values(obj: object, indent: int=0, name: str | None=None, types_only: bool=False) -> str` — function, line 341
  - Public imports: `cutlass.base_dsl.debug_print_mlir_values`
- `cutlass.base_dsl.dsl.extract_mlir_attributes(obj: object) -> list[Any]` — function, line 410
  - Public imports: `cutlass.base_dsl.extract_mlir_attributes`
- `cutlass.base_dsl.dsl.DSLSingletonMeta.__call__(cls, *args: Any, **kwargs: Any) -> Any; operator ()` — dunder method, line 554
  - Public imports: `cutlass.base_dsl.DSLSingletonMeta.__call__`
- `cutlass.base_dsl.dsl.DSLSingletonMeta.clear_instances(cls) -> None` — method, line 570
  - Public imports: `cutlass.base_dsl.DSLSingletonMeta.clear_instances`
- `cutlass.base_dsl.dsl.BaseDSL.__init__(*, name: str, dsl_package_name: list[str], compiler_provider: Any, pass_sm_arch_name: str, device_compilation_only: bool=False, preprocess: bool=False)` — constructor, line 604
  - Public imports: `cutlass.base_dsl.BaseDSL.__init__`
- `cutlass.base_dsl.dsl.BaseDSL.print_warning_once(self, message: str) -> None` — method, line 712
  - Public imports: `cutlass.base_dsl.BaseDSL.print_warning_once`
- `cutlass.base_dsl.dsl.BaseDSL.print_warning(self, message: str) -> None` — method, line 716
  - Public imports: `cutlass.base_dsl.BaseDSL.print_warning`
- `cutlass.base_dsl.dsl.BaseDSL.jit_runner(cls: type['BaseDSL'], executor_name: str, frame: Any, *dargs: Any, **dkwargs: Any) -> Any` — method, line 770
  - Public imports: `cutlass.base_dsl.BaseDSL.jit_runner`
- `cutlass.base_dsl.dsl.BaseDSL.jit(cls, *dargs: Any, **dkwargs: Any) -> Any` — method, line 818
  - Public imports: `cutlass.base_dsl.BaseDSL.jit`
- `cutlass.base_dsl.dsl.BaseDSL.kernel(cls, *dargs: Any, **dkwargs: Any) -> Any` — method, line 826
  - Public imports: `cutlass.base_dsl.BaseDSL.kernel`
- `cutlass.base_dsl.dsl.BaseDSL.mangle_name(self, function_name: str, args: tuple[Any, ...], sig: inspect.Signature) -> str` — method, line 857
  - Public imports: `cutlass.base_dsl.BaseDSL.mangle_name`
- `cutlass.base_dsl.dsl.BaseDSL.generate_execution_arguments(self, args: tuple[Any, ...], kwonlyargs: dict[str, Any], fop: Any, sig: inspect.Signature) -> tuple[list[Any], dict[str, Any]]` — method, line 921
  - Public imports: `cutlass.base_dsl.BaseDSL.generate_execution_arguments`
- `cutlass.base_dsl.dsl.BaseDSL.generate_mlir_function_types(self, func: Any, function_name: str, args: tuple[Any, ...] | list[Any], kwonlyargs: dict[str, Any], sig: inspect.Signature, compile_only: bool=False) -> tuple[list[Any], list[Any], list[Any]]` — method, line 1190
  - Public imports: `cutlass.base_dsl.BaseDSL.generate_mlir_function_types`
- `cutlass.base_dsl.dsl.BaseDSL.diagnostic(self) -> None` — method, line 1278
  - Public imports: `cutlass.base_dsl.BaseDSL.diagnostic`
- `cutlass.base_dsl.dsl.BaseDSL.get_location_from_frame(frame: Any) -> DSLLocation` — method, line 1311
  - Public imports: `cutlass.base_dsl.BaseDSL.get_location_from_frame`
- `cutlass.base_dsl.dsl.BaseDSL.get_ir_location(self, location: DSLLocation | None=None) -> Any` — method, line 1319
  - Public imports: `cutlass.base_dsl.BaseDSL.get_ir_location`
- `cutlass.base_dsl.dsl.BaseDSL.compile_and_jit(self, module: ir.Module, pipeline: str, shared_libs: list[str], function_name: str='') -> Any` — method, line 1341
  - Public imports: `cutlass.base_dsl.BaseDSL.compile_and_jit`
- `cutlass.base_dsl.dsl.BaseDSL.preprocess_pipeline(self, pipeline: str, arch: str) -> str` — method, line 1386
  - Public imports: `cutlass.base_dsl.BaseDSL.preprocess_pipeline`
- `cutlass.base_dsl.dsl.BaseDSL.get_shared_libs(self) -> list` — method, line 1407
  - Public imports: `cutlass.base_dsl.BaseDSL.get_shared_libs`
- `cutlass.base_dsl.dsl.BaseDSL.get_version(self) -> 'hashlib._Hash'` — method, line 1439
  - Public imports: `cutlass.base_dsl.BaseDSL.get_version`
- `cutlass.base_dsl.dsl.BaseDSL.get_module_hash(self, module: ir.Module, function_name: str) -> str` — method, line 1444
  - Public imports: `cutlass.base_dsl.BaseDSL.get_module_hash`
- `cutlass.base_dsl.dsl.BaseDSL.build_module(self, module: ir.Module, function_name: str) -> ir.Module` — method, line 1463
  - Public imports: `cutlass.base_dsl.BaseDSL.build_module`
- `cutlass.base_dsl.dsl.BaseDSL.get_return_types(self) -> list[Any]` — method, line 1507
  - Public imports: `cutlass.base_dsl.BaseDSL.get_return_types`
- `cutlass.base_dsl.dsl.BaseDSL.generate_default_return_values(self, ip: Any=None) -> list[Any]` — method, line 1513
  - Public imports: `cutlass.base_dsl.BaseDSL.generate_default_return_values`
- `cutlass.base_dsl.dsl.BaseDSL.generate_original_ir(self, ir: Any, func: Any, funcBody: Callable[..., Any], function_name: str, func_types: list[Any], gpu_module_attrs: dict[str, Any], args: tuple[Any, ...], kwonlyargs: dict[str, Any], sig: inspect.Signature, location: DSLLocation | None=None) -> tuple[ir.Module, str, Any]` — method, line 1519
  - Public imports: `cutlass.base_dsl.BaseDSL.generate_original_ir`
- `cutlass.base_dsl.dsl.BaseDSL.compile_and_cache(self, module: ir.Module, module_hash: str, function_name: str, pipeline: str | None, sig: inspect.Signature, no_cache: bool, no_jit_engine: bool, func_type: type[JitCompiledFunction]=JitCompiledFunction, *, full_args: Any=None, full_kwargs: Any=None, dynamic_args: Any=None, dynamic_kwargs: Any=None, original_function_name: str | None=None, funcBody: Callable[..., Any] | None=None) -> JitCompiledFunction` — method, line 1586
  - Public imports: `cutlass.base_dsl.BaseDSL.compile_and_cache`
- `cutlass.base_dsl.dsl.BaseDSL.post_compilation_cleanup(self) -> None` — method, line 1725
  - Public imports: `cutlass.base_dsl.BaseDSL.post_compilation_cleanup`
- `cutlass.base_dsl.dsl.BaseDSL.extract_dynamic_args(self, funcBody: Callable[..., Any], args: tuple[Any, ...], kwonlyargs: dict[str, Any], sig: inspect.Signature) -> tuple[list[Any], OrderedDict[str, Any]]` — method, line 1737
  - Public imports: `cutlass.base_dsl.BaseDSL.extract_dynamic_args`
- `cutlass.base_dsl.dsl.BaseDSL.generate_mlir(self, funcBody: Callable[..., Any], function_name: str, gpu_module_attrs: dict[str, Any], args: tuple[Any, ...], kwonlyargs: dict[str, Any], sig: inspect.Signature, pipeline: str | None, no_cache: bool, no_jit_engine: bool, compile_only: bool, location: DSLLocation | None=None) -> Any` — method, line 1771
  - Public imports: `cutlass.base_dsl.BaseDSL.generate_mlir`
- `cutlass.base_dsl.dsl.BaseDSL.run_preprocessor(self, original_function: Any, callee_rewrite: bool=False) -> Any` — method, line 1932
  - Public imports: `cutlass.base_dsl.BaseDSL.run_preprocessor`
- `cutlass.base_dsl.dsl.BaseDSL.enter_gpu_module(module: Any) -> Any` — method, line 2239
  - Public imports: `cutlass.base_dsl.BaseDSL.enter_gpu_module`
- `cutlass.base_dsl.dsl.BaseDSL.generate_kernel_operands_and_types(self, kernel_func: Callable[..., Any], kernel_name: str, signature: inspect.Signature, args: tuple[Any, ...], kwargs: dict[str, Any]) -> tuple[list[Any], list[Any], list[Any]]` — method, line 2341
  - Public imports: `cutlass.base_dsl.BaseDSL.generate_kernel_operands_and_types`
- `cutlass.base_dsl.dsl.BaseDSL.kernel_launcher(self, *dargs: Any, **dkwargs: Any) -> Any` — method, line 2381
  - Public imports: `cutlass.base_dsl.BaseDSL.kernel_launcher`
- `cutlass.base_dsl.dsl.BaseDSL.get_arch_enum(self) -> 'Arch'` — method, line 2547
  - Public imports: `cutlass.base_dsl.BaseDSL.get_arch_enum`
- `cutlass.base_dsl.dsl.BaseDSL.check_arch(self, criterion: Callable[['Arch'], bool]) -> None` — method, line 2556
  - Public imports: `cutlass.base_dsl.BaseDSL.check_arch`

### `env_manager.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.env_manager.is_cutlass_family_dsl_prefix(prefix: str) -> bool` — function, line 62
- `cutlass.base_dsl.env_manager.get_str_env_var(var_name: str, default_value: str | None=None) -> str | None` — function, line 102
  - Public imports: `cutlass.base_dsl.get_str_env_var`, `cutlass.cutlass_dsl.get_str_env_var`
- `cutlass.base_dsl.env_manager.get_bool_env_var(var_name: str, default_value: bool=False) -> bool` — function, line 112
- `cutlass.base_dsl.env_manager.get_int_env_var(var_name: str, default_value: int=0) -> int` — function, line 125
- `cutlass.base_dsl.env_manager.get_int_or_none_env_var(var_name: str, default_value: int | None=None) -> int | None` — function, line 136
- `cutlass.base_dsl.env_manager.has_env_var(var_name: str) -> bool` — function, line 159
- `cutlass.base_dsl.env_manager.detect_gpu_arch(prefix: str) -> str` — function, line 167
  - Public imports: `cutlass.base_dsl.detect_gpu_arch`, `cutlass.cutlass_dsl.detect_gpu_arch`
- `cutlass.base_dsl.env_manager.find_libs_in_ancestors(start: str | Path, target_libs: set[str], lib_folder_guesses: list[str]) -> list[str] | None` — function, line 193
- `cutlass.base_dsl.env_manager.get_prefix_dsl_libs(prefix: str) -> str | None` — function, line 287
- `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__(prefix: str='DSL')` — constructor, line 347
- `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__(prefix: str='DSL')` — constructor, line 412

### `jit_executor.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.jit_executor.get_escaped_cubin_bytes(cubin_data: bytes) -> bytes` — function, line 59
- `cutlass.base_dsl.jit_executor.walk_module_and_get_cubin_data(module: ir.Module, sym: str, callback: Callable[[str, str, bytes], None]) -> None` — function, line 84
- `cutlass.base_dsl.jit_executor.load_kernels_from_ir_module(module: ir.Module, kernel_info: dict[str, Any] | None) -> list[CudaModuleAndKernel]` — function, line 113
- `cutlass.base_dsl.jit_executor.ExecutionArgs.__init__(signature: inspect.Signature, function_name: str)` — constructor, line 177
- `cutlass.base_dsl.jit_executor.ExecutionArgs.get_rectified_args(self, args: tuple[Any, ...], kwargs: dict[str, Any]) -> list[Any]` — method, line 233
- `cutlass.base_dsl.jit_executor.ExecutionArgs.generate_execution_args(self, args: tuple[Any, ...], kwargs: dict[str, Any]) -> tuple[list[Any], list[Any]]` — method, line 306
- `cutlass.base_dsl.jit_executor.ExecutionArgs.get_kwargs_wrapper_spec(self, exclude_arg_names: Sequence[str]=()) -> KwargsWrapperSpec` — method, line 368
- `cutlass.base_dsl.jit_executor.ExecutionArgs.get_rectified_args_from_original_args(self, full_args: Sequence[Any], full_kwargs: dict[str, Any]) -> tuple[Any]` — method, line 404
- `cutlass.base_dsl.jit_executor.ExecutionArgs.filter_runtime_signature(self, sig: inspect.Signature) -> inspect.Signature` — method, line 464
- `cutlass.base_dsl.jit_executor.ExecutionArgs.get_constexpr_args(self) -> list[dict[str, Any]]` — method, line 483
- `cutlass.base_dsl.jit_executor.JitExecuteContext.__init__(module: 'JitModule', kernel_fns: list[Any] | None=None, context: cuda_helpers.DevicePrimaryContext | None=None)` — constructor, line 504
- `cutlass.base_dsl.jit_executor.JitModule.__init__(engine: Any, capi_func: Any, execution_args: ExecutionArgs, modules: list[CudaModuleAndKernel])` — constructor, line 521
- `cutlass.base_dsl.jit_executor.JitModule.get_device_execute_context(self, device: Any=None) -> JitExecuteContext` — method, line 534
- `cutlass.base_dsl.jit_executor.JitModule.unload(self) -> None` — method, line 571
- `cutlass.base_dsl.jit_executor.JitModule.__del__(self) -> None` — dunder method, line 581
- `cutlass.base_dsl.jit_executor.JitExecutor.__init__(jit_module: JitModule | Any, exec_context: JitExecuteContext | None, jit_time_profiling: bool)` — constructor, line 592
- `cutlass.base_dsl.jit_executor.JitExecutor.generate_execution_args(self, *args: Any, **kwargs: Any) -> tuple[list[Any], list[Any]]` — method, line 673
- `cutlass.base_dsl.jit_executor.JitExecutor.run_compiled_program(self, exe_args: list[Any]) -> int | None` — method, line 678
- `cutlass.base_dsl.jit_executor.JitExecutor.__call__(self, *args: Any, **kwargs: Any) -> int | None; operator ()` — dunder method, line 700
- `cutlass.base_dsl.jit_executor.JitFunctionArtifacts.__post_init__(self) -> None` — dunder method, line 713
- `cutlass.base_dsl.jit_executor.AuxRuntimeFunc.__init__(func_ptr: int, execution_args: ExecutionArgs)` — constructor, line 757
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.__init__(ir_module: ir.Module, engine: Any, capi_func: Any, signature: inspect.Signature | None, function_name: str, kernel_info: dict[str, Any] | None, jit_time_profiling: bool, jit_function_artifacts: JitFunctionArtifacts | None, prefix: str | None=None, load_from_binary: bool=False, dynamic_args: tuple[Any]=tuple[Any](), dynamic_kwargs: dict[str, Any]=dict[str, Any](), has_gpu_module: bool=True)` — constructor, line 770
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.__ptx__(self) -> str | None` — dunder method, line 816
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.__cubin__(self) -> str | bytes | None` — dunder method, line 821
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.__mlir__(self) -> str | None` — dunder method, line 826
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.to(self, device: Any=None) -> JitExecutor` — method, line 869
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.generate_execution_args(self, *args: Any, **kwargs: Any) -> tuple[list[Any], list[Any]]` — method, line 897
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.get_aux_func(self, func_class: type[AuxRuntimeFunc], kernel: Callable[..., Any]) -> AuxRuntimeFunc` — method, line 902
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.__call__(self, *args: Any, **kwargs: Any) -> int | None; operator ()` — dunder method, line 962
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.run_compiled_program(self, exe_args: list[Any]) -> int | None` — method, line 977
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.dump_to_object(self, function_prefix: str) -> bytes` — method, line 1033
- `cutlass.base_dsl.jit_executor.JitCompiledFunction.export_to_c(self, file_path: str, file_name: str, function_prefix: str='') -> None` — method, line 1109

### `leaf_utils.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.leaf_utils.is_frozen_dataclass(obj_or_cls: Any) -> bool` — function, line 24
- `cutlass.base_dsl.leaf_utils.LeafInfo.__init__(obj: Any, parent: Any, key: Any, key_type: str, path: str)` — constructor, line 166
- `cutlass.base_dsl.leaf_utils.LeafInfo.get_ir_values(self) -> list[ir.Value]` — method, line 174
- `cutlass.base_dsl.leaf_utils.LeafInfo.get_ir_value(self) -> ir.Value | None` — method, line 188
- `cutlass.base_dsl.leaf_utils.LeafInfo.set_ir_values(self, new_vals: list[ir.Value]) -> None` — method, line 193
- `cutlass.base_dsl.leaf_utils.LeafInfo.set_ir_value(self, new_val: ir.Value) -> None` — method, line 253
- `cutlass.base_dsl.leaf_utils.LeafInfo.__repr__(self) -> str; operator repr()` — dunder method, line 267
- `cutlass.base_dsl.leaf_utils.gather_leaves(objects: list[Any]) -> tuple[list[ir.Value], list[LeafInfo], list[tuple[Any, ...]]]` — function, line 276
- `cutlass.base_dsl.leaf_utils.inject_leaves(leaf_infos: list[LeafInfo], new_values: list[Any], immutable_proxies: list[tuple[Any, ...]] | None=None) -> None` — function, line 400
- `cutlass.base_dsl.leaf_utils.print_leaves_debug(leaf_infos: list[LeafInfo], label: str='', prefix: str='CUTE_DSL') -> None` — function, line 484
- `cutlass.base_dsl.leaf_utils.TraversableLeafMixin.__extract_mlir_values__(self) -> dict` — dunder method, line 569
- `cutlass.base_dsl.leaf_utils.TraversableLeafMixin.__new_from_mlir_values__(self, values: dict[str, Any]) -> 'TraversableLeafMixin'` — dunder method, line 593

### `typing.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: observed module import in 3 example files; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.typing.DynamicExpression.__extract_mlir_values__(self) -> list[ir.Value]` — dunder method, line 101
- `cutlass.base_dsl.typing.DynamicExpression.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'DynamicExpression'` — dunder method, line 109
- `cutlass.base_dsl.typing.JitArgument.__c_pointers__(self) -> list[ctypes.c_void_p]` — dunder method, line 192
- `cutlass.base_dsl.typing.JitArgument.__get_mlir_types__(self) -> list[ir.Type]` — dunder method, line 201
- `cutlass.base_dsl.typing.JitArgument.__new_from_mlir_values__(self, values: list[ir.Value]) -> 'JitArgument'` — dunder method, line 210
- `cutlass.base_dsl.typing.get_c_pointers(obj: Any) -> list[ctypes.c_void_p]` — function, line 222
- `cutlass.base_dsl.typing.get_mlir_types(obj: Any) -> list[ir.Type]` — function, line 239
- `cutlass.base_dsl.typing.implements_jit_argument(obj: Any, *, partial: bool=False) -> bool` — function, line 260
- `cutlass.base_dsl.typing.implements_dynamic_expression(obj: Any, *, partial: bool=False) -> bool` — function, line 272
- `cutlass.base_dsl.typing.DslType.__new__(name: str, bases: tuple, attrs: dict, is_abstract: bool=False, **kwargs: Any)` — constructor, line 321
- `cutlass.base_dsl.typing.DslType.is_abstract(cls) -> bool` — method, line 336
- `cutlass.base_dsl.typing.NumericMeta.__new__(name: str, bases: tuple, attrs: dict, width: int=8, np_dtype: Optional[type]=None, mlir_type: Optional[Callable[[], ir.Type]]=None, is_abstract: bool=False, **kwargs: Any)` — constructor, line 368
- `cutlass.base_dsl.typing.NumericMeta.numpy_dtype(cls) -> Optional[type]` — method, line 408
- `cutlass.base_dsl.typing.NumericMeta.is_integer(cls) -> bool` — method, line 412
- `cutlass.base_dsl.typing.NumericMeta.is_float(cls) -> bool` — method, line 415
- `cutlass.base_dsl.typing.NumericMeta.is_same_kind(cls, other: Type) -> bool` — method, line 417
- `cutlass.base_dsl.typing.NumericMeta.isinstance(cls, value: Any) -> bool` — method, line 420
- `cutlass.base_dsl.typing.NumericMeta.from_python(value: Union[bool, int, float]) -> Type['Numeric']` — method, line 444
- `cutlass.base_dsl.typing.NumericMeta.mlir_type(cls) -> ir.Type` — method, line 459
- `cutlass.base_dsl.typing.IntegerMeta.__new__(name: str, bases: tuple, attrs: dict, width: int=32, signed: bool=True, mlir_type: Optional[Callable[[], ir.Type]]=None, is_abstract: bool=False)` — constructor, line 519
- `cutlass.base_dsl.typing.IntegerMeta.__str__(cls) -> str; operator str()` — dunder method, line 559
- `cutlass.base_dsl.typing.IntegerMeta.is_integer(cls) -> bool` — method, line 563
- `cutlass.base_dsl.typing.IntegerMeta.is_float(cls) -> bool` — method, line 567
- `cutlass.base_dsl.typing.IntegerMeta.zero(cls) -> int` — method, line 571
- `cutlass.base_dsl.typing.IntegerMeta.min(cls) -> int` — method, line 575
- `cutlass.base_dsl.typing.IntegerMeta.max(cls) -> int` — method, line 582
- `cutlass.base_dsl.typing.IntegerMeta.recast_width(cls, width: int) -> Type['Integer']` — method, line 588
- `cutlass.base_dsl.typing.FloatMeta.__new__(name: str, bases: tuple, attrs: dict, width: int=32, mlir_type: Optional[Callable[[], ir.Type]]=None, is_abstract: bool=False)` — constructor, line 621
- `cutlass.base_dsl.typing.FloatMeta.__str__(cls) -> str; operator str()` — dunder method, line 650
- `cutlass.base_dsl.typing.FloatMeta.is_integer(cls) -> bool` — method, line 654
- `cutlass.base_dsl.typing.FloatMeta.is_float(cls) -> bool` — method, line 658
- `cutlass.base_dsl.typing.FloatMeta.zero(cls) -> float` — method, line 662
- `cutlass.base_dsl.typing.FloatMeta.inf(cls) -> float` — method, line 666
- `cutlass.base_dsl.typing.FloatMeta.nan(cls) -> float` — method, line 670
- `cutlass.base_dsl.typing.FloatMeta.exponent_width(cls) -> int` — method, line 674
- `cutlass.base_dsl.typing.FloatMeta.mantissa_width(cls) -> int` — method, line 678
- `cutlass.base_dsl.typing.FloatMeta.recast_width(cls, width: int) -> Type['Float']` — method, line 681
- `cutlass.base_dsl.typing.TensorMeta.__new__(name: str, bases: tuple, attrs: dict, element_type: Any=Any, shape: Any=Any)` — constructor, line 2218
- `cutlass.base_dsl.typing.PointerMeta.__new__(name: str, bases: tuple, attrs: dict, value_type: Any=Int32, align_: Any=align(1))` — constructor, line 2256
- `cutlass.base_dsl.typing.PointerMeta.__eq__(cls, other: Any) -> bool; operator ==; operand types: other: Any` — dunder method, line 2277
- `cutlass.base_dsl.typing.PointerMeta.__hash__(cls) -> int; operator hash()` — dunder method, line 2285
- `cutlass.base_dsl.typing.PointerMeta.__getitem__(cls, params: Any) -> Type['Pointer']; operator []; operand types: params: Any` — dunder method, line 2288
- `cutlass.base_dsl.typing.PointerMeta.__str__(cls) -> str; operator str()` — dunder method, line 2304

## `cutlass/base_dsl/_mlir_helpers/`

### `arith.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl._mlir_helpers.arith.recast_type(src_type: ir.Type, res_elem_type: ir.Type) -> ir.Type` — function, line 37
- `cutlass.base_dsl._mlir_helpers.arith.is_scalar(ty: ir.Type) -> bool` — function, line 63
- `cutlass.base_dsl._mlir_helpers.arith.element_type(ty: ir.Type) -> ir.Type` — function, line 69
- `cutlass.base_dsl._mlir_helpers.arith.is_narrow_precision(ty: ir.Type) -> bool` — function, line 76
- `cutlass.base_dsl._mlir_helpers.arith.is_float_type(ty: ir.Type) -> bool` — function, line 90
- `cutlass.base_dsl._mlir_helpers.arith.is_integer_like_type(ty: ir.Type) -> bool` — function, line 99
- `cutlass.base_dsl._mlir_helpers.arith.bitcast(src: ir.Value, res_elem_type: ir.Type, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 103
- `cutlass.base_dsl._mlir_helpers.arith.cvtf(src: ir.Value, res_elem_type: ir.Type, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 114
- `cutlass.base_dsl._mlir_helpers.arith.fptoi(src: ir.Value, signed: Union[bool, None], res_elem_type: ir.Type, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 166
- `cutlass.base_dsl._mlir_helpers.arith.itofp(src: ir.Value, signed: Union[bool, None], res_elem_type: ir.Type, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 185
- `cutlass.base_dsl._mlir_helpers.arith.int_to_int(a: ir.Value, dst_elem_type: Any, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 211
- `cutlass.base_dsl._mlir_helpers.arith.const(value: Union[int, float, bool, np.ndarray], ty: Optional[Union[ir.Type, 'NumericMeta']]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — function, line 315
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__init__(v: Union[int, ir.Value], signed: Union[bool, None]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 428
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.ir_value(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method, line 446
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.with_signedness(self, signed: Union[bool, None]) -> 'ArithValue'` — method, line 454
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__neg__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator -; operand types: loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 458
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__pow__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator **; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 477
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rpow__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator **; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 499
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__add__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator +; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 512
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__sub__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator -; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 527
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__mul__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator *; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 542
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__truediv__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator /; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 557
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__floordiv__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator //; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]; semantic configuration: self.signed != False` — dunder method, line 574
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__mod__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator %; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]; semantic configuration: self.signed != False` — dunder method, line 592
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__radd__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator +; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 608
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rsub__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator -; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 619
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rmul__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator *; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 630
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rtruediv__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator /; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 641
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rfloordiv__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator //; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 652
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rmod__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator %; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 663
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__lt__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator <; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]; semantic configuration: self.signed != False` — dunder method, line 676
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__le__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator <=; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]; semantic configuration: self.signed != False` — dunder method, line 693
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__eq__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator ==; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 710
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__ne__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator !=; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 725
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__gt__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator >; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]; semantic configuration: self.signed != False` — dunder method, line 741
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__ge__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator >=; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]; semantic configuration: self.signed != False` — dunder method, line 758
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__abs__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator abs(); operand types: loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 774
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__invert__(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator ~; operand types: loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 786
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__and__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator &; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 802
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__or__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator |; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 814
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__xor__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator ^; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 826
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rshift__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator >>; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]; semantic configuration: self.signed != False` — dunder method, line 838
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__lshift__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator <<; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 853
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rand__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator &; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 864
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__ror__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator |; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 875
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rxor__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator ^; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 886
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rrshift__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator >>; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 897
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__rlshift__(self, other: 'ArithValue', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'ArithValue'; operator <<; operand types: other: 'ArithValue', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 908
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__hash__(self) -> int; operator hash()` — dunder method, line 917
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__str__(self) -> str; operator str()` — dunder method, line 920
- `cutlass.base_dsl._mlir_helpers.arith.ArithValue.__repr__(self) -> str; operator repr()` — dunder method, line 923
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__class_getitem__(cls, params: 'tuple[type, int | tuple[int, ...]]') -> type` — dunder method, line 1052
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__init__(v: 'ir.Value', *, dtype: 'type | None'=None, loc: 'ir.Location | None'=None, ip: 'ir.InsertionPoint | None'=None)` — constructor, line 1115
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__extract_mlir_values__(self) -> list` — dunder method, line 1142
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__extract_mlir_attributes__(self) -> list` — dunder method, line 1145
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__new_from_mlir_values__(self, values: list) -> 'Vector'` — dunder method, line 1148
- `cutlass.base_dsl._mlir_helpers.arith.Vector.with_signedness(self, signed: Union[bool, None]) -> 'Vector'` — method, line 1151
- `cutlass.base_dsl._mlir_helpers.arith.Vector.dtype(self) -> 'type'` — method, line 1167
- `cutlass.base_dsl._mlir_helpers.arith.Vector.shape(self) -> 'tuple[int, ...]'` — method, line 1172
- `cutlass.base_dsl._mlir_helpers.arith.Vector.numel(self) -> int` — method, line 1184
- `cutlass.base_dsl._mlir_helpers.arith.Vector.ir_value(self, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method, line 1191
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__getitem__(self, idx: 'Union[int, Int32, tuple, slice]', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> object; operator []; operand types: idx: 'Union[int, Int32, tuple, slice]', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1238
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__setitem__(self, idx: 'Union[int, Int32, tuple]', value: object, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None; operator []=; operand types: idx: 'Union[int, Int32, tuple]', value: object, loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1374
- `cutlass.base_dsl._mlir_helpers.arith.Vector.to(self, dtype: 'type', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Vector'` — method, line 1409
- `cutlass.base_dsl._mlir_helpers.arith.Vector.bitcast(self, dtype: 'type', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Vector'` — method, line 1459
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__add__(self, other: 'Vector', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Vector'; operator +; operand types: other: 'Vector', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1491
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__radd__(self, other: 'Vector', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Vector'; operator +; operand types: other: 'Vector', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1502
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__sub__(self, other: 'Vector', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Vector'; operator -; operand types: other: 'Vector', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1513
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__rsub__(self, other: 'Vector', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Vector'; operator -; operand types: other: 'Vector', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1524
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__mul__(self, other: 'Vector', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Vector'; operator *; operand types: other: 'Vector', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1535
- `cutlass.base_dsl._mlir_helpers.arith.Vector.__rmul__(self, other: 'Vector', *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> 'Vector'; operator *; operand types: other: 'Vector', loc: Optional[ir.Location], ip: Optional[ir.InsertionPoint]` — dunder method, line 1546

### `dialect_proxy.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl._mlir_helpers.dialect_proxy.DialectAutoConvertProxy.__init__(dialect_module: types.ModuleType)` — constructor, line 43
  - Public imports: `cutlass.base_dsl._mlir_helpers.DialectAutoConvertProxy.__init__`
- `cutlass.base_dsl._mlir_helpers.dialect_proxy.DialectAutoConvertProxy.__getattr__(self, name: str) -> Any` — dunder method, line 67
  - Public imports: `cutlass.base_dsl._mlir_helpers.DialectAutoConvertProxy.__getattr__`
- `cutlass.base_dsl._mlir_helpers.dialect_proxy.DialectAutoConvertProxy.__dir__(self) -> list[str]` — dunder method, line 110
  - Public imports: `cutlass.base_dsl._mlir_helpers.DialectAutoConvertProxy.__dir__`

### `gpu.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl._mlir_helpers.gpu.create_async_token() -> ir.Value` — function, line 27
  - Public imports: `cutlass.cutlass_dsl.create_async_token`
- `cutlass.base_dsl._mlir_helpers.gpu.printf(fmt: str, *args: ir.Value, threadNumber: int=-1) -> None` — function, line 33
  - Public imports: `cutlass.cutlass_dsl.printf`

### `lru_cache_ir.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl._mlir_helpers.lru_cache_ir.get_ir_context(func: Any) -> Any` — function, line 32
- `cutlass.base_dsl._mlir_helpers.lru_cache_ir.lru_cache_ir(maxsize: int=128, typed: bool=True) -> Callable[..., Any]` — function, line 46
  - Public imports: `cutlass.base_dsl._mlir_helpers.lru_cache_ir`, `cutlass.base_dsl.lru_cache_ir`, `cutlass.cutlass_dsl.lru_cache_ir`

### `op.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl._mlir_helpers.op.dsl_user_op(opFunc: Callable[..., Any]) -> Callable[..., Any]` — function, line 73
  - Public imports: `cutlass.base_dsl._mlir_helpers.dsl_user_op`, `cutlass.base_dsl.dsl_user_op`, `cutlass.cutlass_dsl.dsl_user_op`, `cutlass.dsl_user_op`

## `cutlass/base_dsl/utils/`

### `logger.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.utils.logger.log() -> logging.Logger` — function, line 21
- `cutlass.base_dsl.utils.logger.setup_log(name: str, log_to_console: bool=False, log_to_file: bool=False, log_file_path: str | None=None, log_level: int=1) -> logging.Logger` — function, line 25

### `stacktrace.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.utils.stacktrace.walk_to_top_module(start_path: str) -> str | None` — function, line 21
- `cutlass.base_dsl.utils.stacktrace.filter_stackframe(traceback: types.TracebackType | None, prefix_path: str) -> types.TracebackType | None` — function, line 135
- `cutlass.base_dsl.utils.stacktrace.filter_exception(value: BaseException, module_dir: str) -> None` — function, line 156

### `timer.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.utils.timer.timer(*dargs: Any, **kwargs: Any) -> Any` — function, line 23

### `tree_utils.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.base_dsl.utils.tree_utils.DSLTreeFlattenError.__init__(msg: str, type_str: str)` — constructor, line 78
  - Public imports: `cutlass.base_dsl.DSLTreeFlattenError.__init__`, `cutlass.cutlass_dsl.DSLTreeFlattenError.__init__`
- `cutlass.base_dsl.utils.tree_utils.unzip2(pairs: Iterable[tuple[Any, Any]]) -> tuple[list[Any], list[Any]]` — function, line 83
- `cutlass.base_dsl.utils.tree_utils.unzip3(triples: Iterable[tuple[Any, Any, Any]]) -> tuple[list[Any], list[Any], list[Any]]` — function, line 92
- `cutlass.base_dsl.utils.tree_utils.get_fully_qualified_class_name(x: Any) -> str` — function, line 104
- `cutlass.base_dsl.utils.tree_utils.is_frozen_dataclass(obj_or_cls: Any) -> bool` — function, line 121
  - Public imports: `cutlass.base_dsl.is_frozen_dataclass`, `cutlass.cutlass_dsl.is_frozen_dataclass`
- `cutlass.base_dsl.utils.tree_utils.is_namedtuple_instance(x: Any) -> bool` — function, line 152
- `cutlass.base_dsl.utils.tree_utils.is_constexpr_field(field: dataclasses.Field) -> bool` — function, line 170
  - Public imports: `cutlass.base_dsl.is_constexpr_field`, `cutlass.cutlass_dsl.is_constexpr_field`
- `cutlass.base_dsl.utils.tree_utils.extract_dataclass_members(x: Any) -> tuple[list[str], list[Any], list[str]]` — function, line 239
- `cutlass.base_dsl.utils.tree_utils.default_dataclass_to_iterable(x: Any) -> tuple[SimpleNamespace, list[Any]]` — function, line 281
- `cutlass.base_dsl.utils.tree_utils.set_dataclass_attributes(instance: Any, fields: list[str], values: Iterable[Any], is_frozen: bool, constexpr_fields: list[str]) -> Any` — function, line 306
- `cutlass.base_dsl.utils.tree_utils.default_dataclass_from_iterable(metadata: SimpleNamespace, children: Iterable[Any]) -> Any` — function, line 340
- `cutlass.base_dsl.utils.tree_utils.namedtuple_to_iterable(x: Any) -> tuple[SimpleNamespace, list[Any]]` — function, line 363
- `cutlass.base_dsl.utils.tree_utils.namedtuple_from_iterable(metadata: SimpleNamespace, children: Iterable[Any]) -> Any` — function, line 385
- `cutlass.base_dsl.utils.tree_utils.dynamic_expression_to_iterable(x: Any) -> tuple[SimpleNamespace, list[Any] | None]` — function, line 399
- `cutlass.base_dsl.utils.tree_utils.dynamic_expression_from_iterable(metadata: SimpleNamespace, children: Iterable[Any]) -> Any` — function, line 440
- `cutlass.base_dsl.utils.tree_utils.default_dict_to_iterable(x: Any) -> tuple[SimpleNamespace, list[Any]]` — function, line 464
- `cutlass.base_dsl.utils.tree_utils.default_dict_from_iterable(metadata: SimpleNamespace, children: Iterable[Any]) -> Any` — function, line 483
- `cutlass.base_dsl.utils.tree_utils.register_pytree_node(ty: type, to_iter: Callable, from_iter: Callable) -> NodeType` — function, line 509
- `cutlass.base_dsl.utils.tree_utils.register_default_node_types() -> None` — function, line 526
- `cutlass.base_dsl.utils.tree_utils.tree_flatten(x: Any, return_ir_values: bool=True) -> tuple[list[Any], list[ir.Attribute], PyTreeDef | Leaf]` — function, line 619
  - Public imports: `cutlass.base_dsl.tree_flatten`, `cutlass.cutlass_dsl.tree_flatten`
- `cutlass.base_dsl.utils.tree_utils.get_registered_node_types_or_insert(x: Any) -> NodeType | None` — function, line 648
- `cutlass.base_dsl.utils.tree_utils.create_leaf_for_value(x: Any=None, is_numeric: bool=False, is_none: bool=False, node_metadata: SimpleNamespace | None=None, ir_type_str: str | None=None) -> Leaf` — function, line 686
- `cutlass.base_dsl.utils.tree_utils.tree_unflatten(treedef: PyTreeDef, xs: list[Any]) -> Any` — function, line 850
  - Public imports: `cutlass.base_dsl.tree_unflatten`, `cutlass.cutlass_dsl.tree_unflatten`
- `cutlass.base_dsl.utils.tree_utils.check_tree_equal(lhs: PyTreeDef, rhs: PyTreeDef) -> int` — function, line 939

## `cutlass/cute/`

### `_tvm_ffi_args_spec_converter.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: medium.

- `cutlass.cute._tvm_ffi_args_spec_converter.SymIntId.__init__(sym_int: SymInt)` — constructor, line 115
- `cutlass.cute._tvm_ffi_args_spec_converter.SymIntId.__hash__(self) -> int; operator hash()` — dunder method, line 118
- `cutlass.cute._tvm_ffi_args_spec_converter.SymIntId.__eq__(self, other: object) -> bool; operator ==; operand types: other: object` — dunder method, line 121
- `cutlass.cute._tvm_ffi_args_spec_converter.ConverterContext.__init__()` — constructor, line 130
- `cutlass.cute._tvm_ffi_args_spec_converter.ConverterContext.alloc_shape_name(self) -> str` — method, line 137
- `cutlass.cute._tvm_ffi_args_spec_converter.ConverterContext.alloc_stride_name(self) -> str` — method, line 143
- `cutlass.cute._tvm_ffi_args_spec_converter.ConverterContext.alloc_or_reuse_symint_var(self, value: SymInt, name_alloc_func: Any) -> spec.Var` — method, line 149
- `cutlass.cute._tvm_ffi_args_spec_converter.ConverterContext.alloc_or_reuse_device_id(self, device_type: str, vdevice_id: int) -> Optional[spec.Var]` — method, line 165
- `cutlass.cute._tvm_ffi_args_spec_converter.attach_args_spec_converter(dsl: Any) -> None` — function, line 455

## `cutlass/cutlass_dsl/`

### `cuda_jit_executor.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.cutlass_dsl.cuda_jit_executor.CudaDialectJitModule.__init__(engine: execution_engine.ExecutionEngine, capi_func: Any, execution_args: ExecutionArgs, cuda_library: list['cuda_runtime.cudaLibrary_t'])` — constructor, line 44
- `cutlass.cutlass_dsl.cuda_jit_executor.CudaDialectJitModule.is_unloaded(self) -> bool` — method, line 57
- `cutlass.cutlass_dsl.cuda_jit_executor.CudaDialectJitModule.unload(self) -> None` — method, line 60
- `cutlass.cutlass_dsl.cuda_jit_executor.CudaDialectJitModule.__del__(self) -> None` — dunder method, line 70
- `cutlass.cutlass_dsl.cuda_jit_executor.CudaDialectJitCompiledFunction.__init__(ir_module: ir.Module, engine: Optional[execution_engine.ExecutionEngine], capi_func: Any, signature: Optional[inspect.Signature], function_name: str, kernel_info: Optional[dict], jit_time_profiling: bool, jit_function_artifacts: Optional[JitFunctionArtifacts], prefix: Optional[str]=None, load_from_binary: bool=False, dynamic_args: tuple[Any]=tuple[Any](), dynamic_kwargs: dict[str, Any]=dict[str, Any](), has_gpu_module: bool=True)` — constructor, line 77
- `cutlass.cutlass_dsl.cuda_jit_executor.CudaDialectJitCompiledFunction.num_devices(self) -> int` — method, line 124
- `cutlass.cutlass_dsl.cuda_jit_executor.CudaDialectJitCompiledFunction.to(self, device: Optional[int]=None) -> JitExecutor` — method, line 252

### `cuda_stream_adapter.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.cutlass_dsl.cuda_stream_adapter.CudaDialectStreamAdapter.__init__(arg: 'cuda_driver.CUstream')` — constructor, line 35
- `cutlass.cutlass_dsl.cuda_stream_adapter.CudaDialectStreamAdapter.__new_from_mlir_values__(self, values: List[ir.Value]) -> ir.Value` — dunder method, line 39
- `cutlass.cutlass_dsl.cuda_stream_adapter.CudaDialectStreamAdapter.__c_pointers__(self) -> List[ctypes.c_void_p]` — dunder method, line 43
- `cutlass.cutlass_dsl.cuda_stream_adapter.CudaDialectStreamAdapter.__get_mlir_types__(self) -> List[ir.Type]` — dunder method, line 46
- `cutlass.cutlass_dsl.cuda_stream_adapter.CudaDialectStreamAdapter.__cuda_stream__(self) -> Tuple[int, int]` — dunder method, line 49

### `cutlass.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.cutlass_dsl.cutlass.get_sparse_tuple_ctype(dyn: Union[int, Sequence[object]]) -> type` — function, line 175
  - Public imports: `cutlass.cutlass_dsl.get_sparse_tuple_ctype`
- `cutlass.cutlass_dsl.cutlass.is_cute_algebra_type(arg_spec: object) -> bool` — function, line 196
  - Public imports: `cutlass.cutlass_dsl.is_cute_algebra_type`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.preprocess_pipeline(self, pipeline: str, arch: str) -> str` — method, line 378
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.preprocess_pipeline`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.generate_func_ret_op(loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 393
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.generate_func_ret_op`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.generate_func_op(arg_types: List[ir.Type], arg_attrs: Optional[List[ir.Attribute]], kernel_name: str, loc: Optional[ir.Location]=None) -> ir.Operation` — method, line 401
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.generate_func_op`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.get_version(self) -> Any` — method, line 449
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.get_version`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.get_return_types(self) -> List[ir.Type]` — method, line 562
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.get_return_types`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.generate_default_return_values(self, ip: Optional[ir.InsertionPoint]=None) -> List[ir.Value]` — method, line 570
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.generate_default_return_values`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.compile_and_cache(self, module: ir.Module, module_hash: str, function_name: str, pipeline: Optional[str], signature: inspect.Signature, no_cache: bool, no_jit_engine: bool, func_type: type=CudaDialectJitCompiledFunction, *, full_args: Optional[tuple]=None, full_kwargs: Optional[dict]=None, dynamic_args: Optional[list]=None, dynamic_kwargs: Optional[dict]=None, original_function_name: Optional[str]=None, funcBody: Optional[Callable[..., None]]=None) -> CudaDialectJitCompiledFunction` — method, line 589
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.compile_and_cache`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.track_smem_allocator(allocator: object, callback: Callable[[object], int]) -> None` — method, line 704
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.track_smem_allocator`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.cuda_launch_func(stream: Union[list, tuple], kernel: ir.Value, grid_size_x: Union[Int32, int], grid_size_y: Union[Int32, int], grid_size_z: Union[Int32, int], block_size_x: Union[Int32, int], block_size_y: Union[Int32, int], block_size_z: Union[Int32, int], kernel_operands: List[ir.Value], *, cluster_size_x: Optional[Union[Int32, int]]=None, cluster_size_y: Optional[Union[Int32, int]]=None, cluster_size_z: Optional[Union[Int32, int]]=None, preferred_cluster_size_x: Optional[Union[Int32, int]]=None, preferred_cluster_size_y: Optional[Union[Int32, int]]=None, preferred_cluster_size_z: Optional[Union[Int32, int]]=None, dynamic_shared_memory_size: Optional[Union[Int64, int]]=None, use_pdl: bool=False, cooperative: bool=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> None` — method, line 738
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.cuda_launch_func`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.gpu_launch_func(async_token: ir.Value, async_dependencies: List[ir.Value], kernel: ir.Value, grid_size_x: Union[Int32, int], grid_size_y: Union[Int32, int], grid_size_z: Union[Int32, int], block_size_x: Union[Int32, int], block_size_y: Union[Int32, int], block_size_z: Union[Int32, int], kernel_operands: List[ir.Value], *, cluster_size_x: Optional[Union[Int32, int]]=None, cluster_size_y: Optional[Union[Int32, int]]=None, cluster_size_z: Optional[Union[Int32, int]]=None, dynamic_shared_memory_size: Optional[Union[Int64, int]]=None, async_object: Optional[ir.Value]=None, use_pdl: Any=False, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> ir.Value` — method, line 850
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.gpu_launch_func`
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL.mangle_name(self, function_name: str, args: tuple[Any, ...], signature: inspect.Signature) -> str` — method, line 1060
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL.mangle_name`
- `cutlass.cutlass_dsl.cutlass.CuTeDSL.generate_func_op(arg_types: List[ir.Type], arg_attrs: Optional[List[ir.Attribute]], kernel_name: str, loc: Optional[ir.Location]=None) -> ir.Operation` — method, line 1253
  - Public imports: `cutlass.cutlass_dsl.CuTeDSL.generate_func_op`
- `cutlass.cutlass_dsl.cutlass.CuTeDSL.generate_func_ret_op(loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 1278
  - Public imports: `cutlass.cutlass_dsl.CuTeDSL.generate_func_ret_op`
- `cutlass.cutlass_dsl.cutlass.CuteExperimentalDSL.generate_func_op(arg_types: List[ir.Type], arg_attrs: Optional[List[ir.Attribute]], kernel_name: str, loc: Optional[ir.Location]=None) -> ir.Operation` — method, line 1381
  - Public imports: `cutlass.cutlass_dsl.CuteExperimentalDSL.generate_func_op`
- `cutlass.cutlass_dsl.cutlass.CuteExperimentalDSL.generate_func_ret_op(loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None) -> Any` — method, line 1415
  - Public imports: `cutlass.cutlass_dsl.CuteExperimentalDSL.generate_func_ret_op`
- `cutlass.cutlass_dsl.cutlass.CuteExperimentalDSL.compile_and_cache(self, module: ir.Module, module_hash: str, function_name: str, pipeline: Optional[str], signature: inspect.Signature, no_cache: bool, no_jit_engine: bool, func_type: type=CudaDialectJitCompiledFunction, *, full_args: Optional[tuple]=None, full_kwargs: Optional[dict]=None, dynamic_args: Optional[list]=None, dynamic_kwargs: Optional[dict]=None, original_function_name: Optional[str]=None, funcBody: Optional[Callable[..., None]]=None) -> CudaDialectJitCompiledFunction` — method, line 1420
  - Public imports: `cutlass.cutlass_dsl.CuteExperimentalDSL.compile_and_cache`
- `cutlass.cutlass_dsl.cutlass.remove_read_only_frozen_dataclass(iter_args: List[Any], full_write_args_count: int) -> List[Any]` — function, line 1603
  - Public imports: `cutlass.cutlass_dsl.remove_read_only_frozen_dataclass`
- `cutlass.cutlass_dsl.cutlass.filter_readonly_frozen_dataclass_names(iter_args: List[Any], iter_args_names: List[str], full_write_args_count: int) -> List[str]` — function, line 1612
  - Public imports: `cutlass.cutlass_dsl.filter_readonly_frozen_dataclass_names`
- `cutlass.cutlass_dsl.cutlass.insert_read_only_frozen_dataclass(iter_args: List[Any], original_iter_args: List[Any], full_write_args_count: int) -> List[Any]` — function, line 1621
  - Public imports: `cutlass.cutlass_dsl.insert_read_only_frozen_dataclass`
- `cutlass.cutlass_dsl.cutlass.unpack_to_irvalue(mixed_values: List[Any], body_name: str, full_write_args_count: int) -> Tuple[List[ir.Value], Union[PyTreeDef, Leaf]]` — function, line 1661
  - Public imports: `cutlass.cutlass_dsl.unpack_to_irvalue`
- `cutlass.cutlass_dsl.cutlass.pack_from_irvalue(ir_values: List['ir.Value'], pytree_def: PyTreeDef, mixed_values: List[Any], full_write_args_count: int) -> List[Any]` — function, line 1744
  - Public imports: `cutlass.cutlass_dsl.pack_from_irvalue`
- `cutlass.cutlass_dsl.cutlass.to_index(value: Union[Numeric, ir.Value, int]) -> ir.Value` — function, line 1765
  - Public imports: `cutlass.cutlass_dsl.to_index`
- `cutlass.cutlass_dsl.cutlass.WhileLoopContext.__enter__(self) -> List[Numeric]; operator with` — dunder method, line 2472
  - Public imports: `cutlass.cutlass_dsl.WhileLoopContext.__enter__`
- `cutlass.cutlass_dsl.cutlass.WhileLoopContext.__exit__(self, exc_type: Optional[type], exc_value: Optional[BaseException], traceback: object) -> None; operator with; operand types: exc_type: Optional[type], exc_value: Optional[BaseException], traceback: object` — dunder method, line 2482
  - Public imports: `cutlass.cutlass_dsl.WhileLoopContext.__exit__`
- `cutlass.cutlass_dsl.cutlass.WhileLoopContext.results(self) -> List[Numeric]` — method, line 2491
  - Public imports: `cutlass.cutlass_dsl.WhileLoopContext.results`
- `cutlass.cutlass_dsl.cutlass.DSLCudaVerNotImplemented.__init__(feature: str, required_version: str)` — constructor, line 2767
  - Public imports: `cutlass.cutlass_dsl.DSLCudaVerNotImplemented.__init__`

### `cutlass_ast_decorators.py`

#### Framework, compiler, and lowering internals

**Traits:** Surface: framework and compiler internals; Example usage: not observed as a direct example import; Abstraction distance: 2–3 (abstracted); Stability: internal; Blast radius: broad.

- `cutlass.cutlass_dsl.cutlass_ast_decorators.LoopUnroll.__init__(**kwargs: Union[int, bool])` — constructor, line 37
- `cutlass.cutlass_dsl.cutlass_ast_decorators.ScfGenerator.__init__()` — constructor, line 63
- `cutlass.cutlass_dsl.cutlass_ast_decorators.ScfGenerator.scf_execute_dynamic(self, op_type_name: str, mix_iter_args: List[object], full_write_args_count: int, mix_iter_arg_names: List[str], create_op_func: Callable[[List[ir.Value]], ir.Operation], region_builders: List[Callable[..., Any]], block_term_op_builder: Dict[Callable[..., Any], Callable[..., Any]]={}) -> Any` — method, line 172

# Public classes

- `cutlass.base_dsl._mlir_helpers.arith.ArithValue` — construction uses `__init__`; `cutlass/base_dsl/_mlir_helpers/arith.py`, line 424
  - `__init__(v: Union[int, ir.Value], signed: Union[bool, None]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 428
- `cutlass.base_dsl._mlir_helpers.arith.Vector` — construction uses `__init__`; `cutlass/base_dsl/_mlir_helpers/arith.py`, line 1024
  - `__init__(v: 'ir.Value', *, dtype: 'type | None'=None, loc: 'ir.Location | None'=None, ip: 'ir.InsertionPoint | None'=None)` — constructor, line 1115
- `cutlass.base_dsl._mlir_helpers.dialect_proxy.DialectAutoConvertProxy` — construction uses `__init__`; `cutlass/base_dsl/_mlir_helpers/dialect_proxy.py`, line 18
  - Public imports: `cutlass.base_dsl._mlir_helpers.DialectAutoConvertProxy`
  - `__init__(dialect_module: types.ModuleType)` — constructor, line 43
- `cutlass.base_dsl.arch.Arch` — construction uses `__init__`; `cutlass/base_dsl/arch.py`, line 65
  - Public imports: `cutlass.cutlass_dsl.Arch`
  - `__init__(major: int, minor: int, suffix: str)` — constructor, line 95
- `cutlass.base_dsl.arch.ArchMeta` — construction uses `__new__`; `cutlass/base_dsl/arch.py`, line 18
  - `__new__(mcs, name: str, bases: tuple[type, ...], namespace: dict[str, Any])` — constructor, line 28
- `cutlass.base_dsl.ast_helpers.DSLOptimizationWarning` — construction uses `__init__`; `cutlass/base_dsl/ast_helpers.py`, line 498
  - `__init__(message: str)` — constructor, line 503
- `cutlass.base_dsl.ast_helpers.Executor` — construction uses `__init__`; `cutlass/base_dsl/ast_helpers.py`, line 35
  - `__init__()` — constructor, line 49
- `cutlass.base_dsl.ast_helpers.range` — construction uses `__new__`; `cutlass/base_dsl/ast_helpers.py`, line 334
  - Public imports: `cutlass.cutlass_dsl.range`, `cutlass.range`
  - `__new__(stop: Any, unroll: int=0, unroll_full: bool=False, prefetch_stages: int | None=None, vectorize: int | None=None, at_least_once: bool=False)` — constructor overload, line 355
  - `__new__(start: Any, stop: Any, step: Any, unroll: int=0, unroll_full: bool=False, prefetch_stages: int | None=None, vectorize: int | None=None, at_least_once: bool=False)` — constructor overload, line 366
  - `__new__(*args: Any, **kwargs: Any)` — constructor, line 378
- `cutlass.base_dsl.ast_preprocessor.DSLPreprocessor` — construction uses `__init__`; `cutlass/base_dsl/ast_preprocessor.py`, line 389
  - `__init__(client_module_name: list[str])` — constructor, line 446
- `cutlass.base_dsl.ast_preprocessor.OrderedSet` — construction uses `__init__`; `cutlass/base_dsl/ast_preprocessor.py`, line 55
  - `__init__(iterable: Iterable[str] | None=None)` — constructor, line 60
- `cutlass.base_dsl.ast_preprocessor.Region` — construction uses `__init__`; `cutlass/base_dsl/ast_preprocessor.py`, line 223
  - `__init__(session_data: 'SessionData', *, owning_node: ast.stmt | None=None, new_value: list[ast.stmt] | None=None)` — constructor, line 255
- `cutlass.base_dsl.cache_helpers.JitCacheDict` — construction uses `__init__`; `cutlass/base_dsl/cache_helpers.py`, line 329
  - `__init__(max_elems: int | None=None)` — constructor, line 330
- `cutlass.base_dsl.common.DSLBaseError` — construction uses `__init__`; `cutlass/base_dsl/common.py`, line 92
  - `__init__(message: str, line: Optional[int]=None, snippet: Optional[str]=None, filename: Optional[str]=None, error_code: Optional[Union[str, int]]=None, context: Optional[Union[Dict[str, Any], str]]=None, suggestion: Union[str, list[str], tuple[str, ...], None]=None, cause: Optional[BaseException]=None)` — constructor, line 98
- `cutlass.base_dsl.common.DSLCudaRuntimeError` — construction uses `__init__`; `cutlass/base_dsl/common.py`, line 335
  - `__init__(error_code: int, error_name: Union[str, bytes])` — constructor, line 342
- `cutlass.base_dsl.common.DSLCudaVersion` — construction uses `__init__`; `cutlass/base_dsl/common.py`, line 682
  - Public imports: `cutlass.DSLCudaVersion`, `cutlass.base_dsl.DSLCudaVersion`, `cutlass.cutlass_dsl.DSLCudaVersion`
  - `__init__(version: str)` — constructor, line 690
- `cutlass.base_dsl.common.DSLOperationBuildError` — construction uses `__init__`; `cutlass/base_dsl/common.py`, line 532
  - `__init__(message: str, cause: Optional[BaseException]=None, frameInfo: Optional[inspect.Traceback]=None, auto_translate: bool=True)` — constructor, line 539
- `cutlass.base_dsl.common.DSLUserCodeError` — construction uses `__init__`; `cutlass/base_dsl/common.py`, line 428
  - `__init__(message: str, filename: Optional[str]=None, lineno: Optional[int]=None, col_offset: Optional[int]=None, cause: Optional[BaseException]=None, suggestion: Optional[Union[str, list]]=None, context: Optional[Union[Dict[str, Any], str]]=None)` — constructor, line 445
- `cutlass.base_dsl.compiler.BooleanBasedFileDumpOption` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 259
  - `__init__(val: bool=True)` — constructor, line 260
- `cutlass.base_dsl.compiler.BooleanCompileOption` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 243
  - `__init__(val: bool=True)` — constructor, line 244
- `cutlass.base_dsl.compiler.CompilationError` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 39
  - `__init__(message: str, nvvm_error: str | None=None, ir_context: str | None=None, arch: str | None=None)` — constructor, line 50
- `cutlass.base_dsl.compiler.CompileCallable` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 560
  - Public imports: `cutlass.cutlass_dsl.CompileCallable`
  - `__init__(options: Any=None)` — constructor, line 561
- `cutlass.base_dsl.compiler.CompileOption` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 221
  - `__init__(val: Any)` — constructor, line 228
- `cutlass.base_dsl.compiler.CompileOptions` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 357
  - `__init__(options: 'CompileOption | tuple[CompileOption, ...] | None'=None)` — constructor, line 365
- `cutlass.base_dsl.compiler.Compiler` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 93
  - `__init__(passmanager: Any, execution_engine: Any)` — constructor, line 96
- `cutlass.base_dsl.compiler.GPUArch` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 321
  - Public imports: `cutlass.cute.GPUArch`, `cutlass.cutlass_dsl.GPUArch`
  - `__init__(val: str)` — constructor, line 324
- `cutlass.base_dsl.compiler.OptLevel` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 286
  - Public imports: `cutlass.cute.OptLevel`, `cutlass.cutlass_dsl.OptLevel`
  - `__init__(val: int)` — constructor, line 289
- `cutlass.base_dsl.compiler.PostCompileHookContext` — construction uses `__init__`; `cutlass/base_dsl/compiler.py`, line 195
  - `__init__(compiler: Compiler, hook: collections.abc.Callable[[Any], None])` — constructor, line 198
- `cutlass.base_dsl.dsl.BaseDSL` — construction uses `__init__`; `cutlass/base_dsl/dsl.py`, line 600
  - Public imports: `cutlass.base_dsl.BaseDSL`
  - `__init__(*, name: str, dsl_package_name: list[str], compiler_provider: Any, pass_sm_arch_name: str, device_compilation_only: bool=False, preprocess: bool=False)` — constructor, line 604
- `cutlass.base_dsl.env_manager.EnvironmentVarManager` — construction uses `__init__`; `cutlass/base_dsl/env_manager.py`, line 370
  - `__init__(prefix: str='DSL')` — constructor, line 412
- `cutlass.base_dsl.env_manager.LogEnvironmentManager` — construction uses `__init__`; `cutlass/base_dsl/env_manager.py`, line 346
  - `__init__(prefix: str='DSL')` — constructor, line 347
- `cutlass.base_dsl.export.external_binary_module.ExternalBinaryModule` — construction uses `__init__`; `cutlass/base_dsl/export/external_binary_module.py`, line 65
  - Public imports: `cutlass.base_dsl.export.ExternalBinaryModule`
  - `__init__(file_path: str, enable_tvm_ffi: bool=False)` — constructor, line 71
- `cutlass.base_dsl.export.external_binary_module.LoadProvider` — construction uses `__init__`; `cutlass/base_dsl/export/external_binary_module.py`, line 46
  - Public imports: `cutlass.base_dsl.export.LoadProvider`
  - `__init__(dsl: type[BaseDSL], signature_processor: SignatureProcessor, version_checker: Callable[..., Any], execution_engine_constructor: Callable[..., Any], jit_function_constructor: Callable[..., Any])` — constructor, line 50
- `cutlass.base_dsl.ffi.ExternCallHandler` — construction uses `__init__`; `cutlass/base_dsl/ffi.py`, line 180
  - `__init__(func: Any, name: str, inline: bool, source: BitCode | None, name_mangler: Any, overloaded: bool | None, implicit_convert: Any)` — constructor, line 196
- `cutlass.base_dsl.ffi.FFI` — construction uses `__init__`; `cutlass/base_dsl/ffi.py`, line 470
  - `__init__(*, name: str | None, params_types: list[Any] | None=None, return_type: Any=None, inline: bool=True, source: Any=None, overloaded: bool=False, name_mangler: Any=None, implicit_convert: Any=None)` — constructor, line 496
- `cutlass.base_dsl.jit_executor.AuxRuntimeFunc` — construction uses `__init__`; `cutlass/base_dsl/jit_executor.py`, line 745
  - `__init__(func_ptr: int, execution_args: ExecutionArgs)` — constructor, line 757
- `cutlass.base_dsl.jit_executor.ExecutionArgs` — construction uses `__init__`; `cutlass/base_dsl/jit_executor.py`, line 174
  - `__init__(signature: inspect.Signature, function_name: str)` — constructor, line 177
- `cutlass.base_dsl.jit_executor.JitCompiledFunction` — construction uses `__init__`; `cutlass/base_dsl/jit_executor.py`, line 765
  - `__init__(ir_module: ir.Module, engine: Any, capi_func: Any, signature: inspect.Signature | None, function_name: str, kernel_info: dict[str, Any] | None, jit_time_profiling: bool, jit_function_artifacts: JitFunctionArtifacts | None, prefix: str | None=None, load_from_binary: bool=False, dynamic_args: tuple[Any]=tuple[Any](), dynamic_kwargs: dict[str, Any]=dict[str, Any](), has_gpu_module: bool=True)` — constructor, line 770
- `cutlass.base_dsl.jit_executor.JitExecuteContext` — construction uses `__init__`; `cutlass/base_dsl/jit_executor.py`, line 501
  - `__init__(module: 'JitModule', kernel_fns: list[Any] | None=None, context: cuda_helpers.DevicePrimaryContext | None=None)` — constructor, line 504
- `cutlass.base_dsl.jit_executor.JitExecutor` — construction uses `__init__`; `cutlass/base_dsl/jit_executor.py`, line 585
  - `__init__(jit_module: JitModule | Any, exec_context: JitExecuteContext | None, jit_time_profiling: bool)` — constructor, line 592
- `cutlass.base_dsl.jit_executor.JitModule` — construction uses `__init__`; `cutlass/base_dsl/jit_executor.py`, line 518
  - `__init__(engine: Any, capi_func: Any, execution_args: ExecutionArgs, modules: list[CudaModuleAndKernel])` — constructor, line 521
- `cutlass.base_dsl.leaf_utils.LeafInfo` — construction uses `__init__`; `cutlass/base_dsl/leaf_utils.py`, line 147
  - `__init__(obj: Any, parent: Any, key: Any, key_type: str, path: str)` — constructor, line 166
- `cutlass.base_dsl.runtime.cuda.DevicePrimaryContext` — construction uses `__init__`; `cutlass/base_dsl/runtime/cuda.py`, line 447
  - `__init__(device: Any)` — constructor, line 453
- `cutlass.base_dsl.runtime.jit_arg_adapters.DefaultDataclassAdapter` — construction uses `__init__`; `cutlass/base_dsl/runtime/jit_arg_adapters.py`, line 197
  - Public imports: `cutlass.cutlass_dsl.DefaultDataclassAdapter`
  - `__init__(arg: object)` — constructor, line 201
- `cutlass.base_dsl.runtime.stream_adapter.StreamAdapter` — construction uses `__init__`; `cutlass/base_dsl/runtime/stream_adapter.py`, line 26
  - `__init__(arg: Any)` — constructor, line 31
- `cutlass.base_dsl.runtime.tensor_descriptor.TensorDescriptor` — construction uses `__init__`; `cutlass/base_dsl/runtime/tensor_descriptor.py`, line 53
  - `__init__(tensor: Any)` — constructor, line 54
- `cutlass.base_dsl.tvm_ffi_builder.call_provider.DynamicParamPackCallProvider` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/call_provider.py`, line 43
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.DynamicParamPackCallProvider`
  - `__init__(target_func: str, include_num_args: bool=False, struct_call: bool=False, flatten_tuple_params: bool=True)` — constructor, line 67
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRBuilder` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/mlir_builder.py`, line 127
  - `__init__()` — constructor, line 136
- `cutlass.base_dsl.tvm_ffi_builder.mlir_builder.MLIRTypeBuilder` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/mlir_builder.py`, line 21
  - `__init__()` — constructor, line 27
- `cutlass.base_dsl.tvm_ffi_builder.spec.ConstNone` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/spec.py`, line 319
  - `__init__(name: str)` — constructor, line 330
- `cutlass.base_dsl.tvm_ffi_builder.spec.DataPointer` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/spec.py`, line 288
  - `__init__(name: str, address_space: Optional[int]=None)` — constructor, line 306
- `cutlass.base_dsl.tvm_ffi_builder.spec.DefaultConfig` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/spec.py`, line 25
  - `__init__(*, device_type: Optional[str]=None)` — constructor, line 32
- `cutlass.base_dsl.tvm_ffi_builder.spec.EnvStream` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/spec.py`, line 263
  - `__init__(name: str)` — constructor, line 276
- `cutlass.base_dsl.tvm_ffi_builder.spec.Shape` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/spec.py`, line 126
  - `__init__(name: str, shape: list[Union[int, Var]])` — constructor, line 141
- `cutlass.base_dsl.tvm_ffi_builder.spec.Stream` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/spec.py`, line 245
  - `__init__(name: str)` — constructor, line 251
- `cutlass.base_dsl.tvm_ffi_builder.spec.Tensor` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/spec.py`, line 163
  - `__init__(name: str, shape: Sequence[Union[int, Var]], dtype: Union[str, 'tvm_ffi.dtype'], *, device_type: Optional[str]=None, device_id: Optional[Var]=None, strides: Optional[Sequence[Var]]=None, map_tensor_dtype_f4x2_to_f4: bool=False, data_alignment: Optional[int]=None)` — constructor, line 191
- `cutlass.base_dsl.tvm_ffi_builder.spec.TupleParam` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/spec.py`, line 341
  - `__init__(name: str, params: list[Param])` — constructor, line 353
- `cutlass.base_dsl.tvm_ffi_builder.spec.Var` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/spec.py`, line 86
  - Public imports: `cutlass.base_dsl.tvm_ffi_builder.Var`
  - `__init__(name: str, dtype: Union[str, 'tvm_ffi.dtype'], *, divisibility: Optional[int]=None)` — constructor, line 104
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIBuilder` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/tvm_ffi_builder.py`, line 177
  - `__init__()` — constructor, line 180
- `cutlass.base_dsl.tvm_ffi_builder.tvm_ffi_builder.TVMFFIFunctionBuilder` — construction uses `__init__`; `cutlass/base_dsl/tvm_ffi_builder/tvm_ffi_builder.py`, line 816
  - `__init__(module: ir.Module)` — constructor, line 826
- `cutlass.base_dsl.typing.Boolean` — construction uses `__init__`; `cutlass/base_dsl/typing.py`, line 1917
  - `__init__(a: Union[bool, int, float, ir.Value, Numeric], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 1949
- `cutlass.base_dsl.typing.DslType` — construction uses `__new__`; `cutlass/base_dsl/typing.py`, line 284
  - `__new__(name: str, bases: tuple, attrs: dict, is_abstract: bool=False, **kwargs: Any)` — constructor, line 321
- `cutlass.base_dsl.typing.Float` — construction uses `__init__`; `cutlass/base_dsl/typing.py`, line 1828
  - `__init__(x: Union[bool, int, float, ir.Value, 'Integer', 'Float'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 1878
- `cutlass.base_dsl.typing.FloatMeta` — construction uses `__new__`; `cutlass/base_dsl/typing.py`, line 601
  - `__new__(name: str, bases: tuple, attrs: dict, width: int=32, mlir_type: Optional[Callable[[], ir.Type]]=None, is_abstract: bool=False)` — constructor, line 621
- `cutlass.base_dsl.typing.FuncArgWithAttr` — construction uses `__init__`; `cutlass/base_dsl/typing.py`, line 2373
  - `__init__(ty: Any, attr_name: str, attr_ty: Any, attr_value: Any=None)` — constructor, line 2378
- `cutlass.base_dsl.typing.IRConst` — construction uses `__init__`; `cutlass/base_dsl/typing.py`, line 2326
  - `__init__(ty: TY)` — constructor, line 2329
- `cutlass.base_dsl.typing.IRValue` — construction uses `__init__`; `cutlass/base_dsl/typing.py`, line 2333
  - `__init__(ty: TY)` — constructor, line 2336
- `cutlass.base_dsl.typing.IRVariadic` — construction uses `__init__`; `cutlass/base_dsl/typing.py`, line 2340
  - `__init__(operands: list[ir.Value])` — constructor, line 2345
- `cutlass.base_dsl.typing.Integer` — construction uses `__init__`; `cutlass/base_dsl/typing.py`, line 1618
  - `__init__(x: Union[bool, int, float, ir.Value, 'Integer', 'Float'], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 1672
- `cutlass.base_dsl.typing.IntegerMeta` — construction uses `__new__`; `cutlass/base_dsl/typing.py`, line 501
  - `__new__(name: str, bases: tuple, attrs: dict, width: int=32, signed: bool=True, mlir_type: Optional[Callable[[], ir.Type]]=None, is_abstract: bool=False)` — constructor, line 519
- `cutlass.base_dsl.typing.Numeric` — construction uses `__init__`; `cutlass/base_dsl/typing.py`, line 931
  - `__init__(value: Union[bool, int, float, Value], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 944
- `cutlass.base_dsl.typing.NumericMeta` — construction uses `__new__`; `cutlass/base_dsl/typing.py`, line 340
  - `__new__(name: str, bases: tuple, attrs: dict, width: int=8, np_dtype: Optional[type]=None, mlir_type: Optional[Callable[[], ir.Type]]=None, is_abstract: bool=False, **kwargs: Any)` — constructor, line 368
- `cutlass.base_dsl.typing.Pointer` — construction uses `__init__`; `cutlass/base_dsl/typing.py`, line 2308
  - `__init__(value: Any)` — constructor, line 2319
- `cutlass.base_dsl.typing.PointerMeta` — construction uses `__new__`; `cutlass/base_dsl/typing.py`, line 2252
  - `__new__(name: str, bases: tuple, attrs: dict, value_type: Any=Int32, align_: Any=align(1))` — constructor, line 2256
- `cutlass.base_dsl.typing.TensorMeta` — construction uses `__new__`; `cutlass/base_dsl/typing.py`, line 2206
  - `__new__(name: str, bases: tuple, attrs: dict, element_type: Any=Any, shape: Any=Any)` — constructor, line 2218
- `cutlass.base_dsl.typing.align` — construction uses `__new__`; `cutlass/base_dsl/typing.py`, line 2242
  - `__new__(value: int)` — constructor, line 2243
- `cutlass.base_dsl.utils.tree_utils.DSLTreeFlattenError` — construction uses `__init__`; `cutlass/base_dsl/utils/tree_utils.py`, line 75
  - Public imports: `cutlass.base_dsl.DSLTreeFlattenError`, `cutlass.cutlass_dsl.DSLTreeFlattenError`
  - `__init__(msg: str, type_str: str)` — constructor, line 78
- `cutlass.cute._tvm_ffi_args_spec_converter.ConverterContext` — construction uses `__init__`; `cutlass/cute/_tvm_ffi_args_spec_converter.py`, line 127
  - `__init__()` — constructor, line 130
- `cutlass.cute._tvm_ffi_args_spec_converter.SymIntId` — construction uses `__init__`; `cutlass/cute/_tvm_ffi_args_spec_converter.py`, line 114
  - `__init__(sym_int: SymInt)` — constructor, line 115
- `cutlass.cute.arch.elect.IfOpRegion` — construction uses `__init__`; `cutlass/cute/arch/elect.py`, line 46
  - Public imports: `cutlass.cute.arch.IfOpRegion`
  - `__init__(block: ir.Block, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 52
- `cutlass.cute.atom.Atom` — construction uses `__init__`; `cutlass/cute/atom.py`, line 157
  - Public imports: `cutlass.cute.Atom`
  - `__init__(op: Op, trait: Trait)` — constructor, line 176
- `cutlass.cute.atom.ThrCopy` — construction uses `__init__`; `cutlass/cute/atom.py`, line 894
  - Public imports: `cutlass.cute.ThrCopy`
  - `__init__(op: Op, trait: Trait, thr_idx: Union[int, Int32])` — constructor, line 899
- `cutlass.cute.atom.ThrMma` — construction uses `__init__`; `cutlass/cute/atom.py`, line 643
  - Public imports: `cutlass.cute.ThrMma`
  - `__init__(op: Op, trait: Trait, thr_idx: Union[int, Int32])` — constructor, line 648
- `cutlass.cute.atom.Trait` — construction uses `__init__`; `cutlass/cute/atom.py`, line 83
  - `__init__(value: ir.Value)` — constructor, line 91
- `cutlass.cute.core.FastDivmodDivisor` — construction uses `__init__`; `cutlass/cute/core.py`, line 6178
  - Public imports: `cutlass.cute.FastDivmodDivisor`
  - `__init__(divisor: Integer, is_power_of_2: Optional[bool]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 6197
- `cutlass.cute.core.IntValue` — construction uses `__init__`; `cutlass/cute/core.py`, line 375
  - `__init__(v: Any, signed: bool=True, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 399
- `cutlass.cute.core.Ratio` — construction uses `__init__`; `cutlass/cute/core.py`, line 613
  - Public imports: `cutlass.cute.Ratio`
  - `__init__(numerator: int, denominator: int)` — constructor, line 627
- `cutlass.cute.core.ScaledBasis` — construction uses `__init__`; `cutlass/cute/core.py`, line 708
  - Public imports: `cutlass.cute.ScaledBasis`
  - `__init__(value: Any, mode: Union[int, List[int]])` — constructor, line 745
- `cutlass.cute.core.struct` — construction uses `__init__`; `cutlass/cute/core.py`, line 5427
  - Public imports: `cutlass.cute.struct`
  - `__init__(cls: type)` — constructor, line 5809
- `cutlass.cute.core.union` — construction uses `__init__`; `cutlass/cute/core.py`, line 5968
  - Public imports: `cutlass.cute.union`
  - `__init__(cls: type)` — constructor, line 6019
- `cutlass.cute.experimental.core.CircularBufferPipelineState` — construction uses `__init__`; `cutlass/cute/experimental/core.py`, line 378
  - Public imports: `cutlass.cute.experimental.CircularBufferPipelineState`
  - `__init__(value: ir.Value)` — constructor, line 379
- `cutlass.cute.experimental.core.PipelineState` — construction uses `__init__`; `cutlass/cute/experimental/core.py`, line 55
  - Public imports: `cutlass.cute.experimental.PipelineState`
  - `__init__(value: ir.Value)` — constructor, line 56
- `cutlass.cute.experimental.host_runtime.QueryDeviceWorkspaceFunc` — construction uses `__init__`; `cutlass/cute/experimental/host_runtime.py`, line 45
  - Public imports: `cutlass.cute.experimental.QueryDeviceWorkspaceFunc`
  - `__init__(func_ptr: int, args_spec: ExecutionArgs)` — constructor, line 63
- `cutlass.cute.experimental.pipeline.GenericPipelineBase` — construction uses `__init__`; `cutlass/cute/experimental/pipeline.py`, line 54
  - Public imports: `cutlass.cute.experimental.GenericPipelineBase`
  - `__init__(raw_pipeline: ir.Value, num_stages: cute.Int32, producer_state: ir.Value, consumer_state: ir.Value)` — constructor, line 57
- `cutlass.cute.experimental.pipeline.TMAToUMMACircularPipeline` — construction uses `__init__`; `cutlass/cute/experimental/pipeline.py`, line 494
  - Public imports: `cutlass.cute.experimental.TMAToUMMACircularPipeline`
  - `__init__(raw_pipeline: ir.Value, num_stages: cute.Int32, producer_state: ir.Value, consumer_state: ir.Value, circular_buffer_state: ir.Value, count_per_stage: int, count_per_iteration: int)` — constructor, line 502
- `cutlass.cute.nvgpu.common.OpError` — construction uses `__init__`; `cutlass/cute/nvgpu/common.py`, line 137
  - Public imports: `cutlass.cute.nvgpu.OpError`
  - `__init__(op: Union[atom.Op, atom.Trait], message: str, suggestion: Optional[str]=None)` — constructor, line 142
- `cutlass.cute.nvgpu.cpasync.copy.CopyG2SOp` — construction uses `__init__`; `cutlass/cute/nvgpu/cpasync/copy.py`, line 70
  - Public imports: `cutlass.cute.nvgpu.cpasync.CopyG2SOp`
  - `__init__(cache_mode: LoadCacheMode_ | LoadCacheMode=LoadCacheMode_.ALWAYS)` — constructor, line 79
- `cutlass.cute.nvgpu.cpasync.helpers.TmaInfo` — construction uses `__init__`; `cutlass/cute/nvgpu/cpasync/helpers.py`, line 57
  - Public imports: `cutlass.cute.nvgpu.cpasync.TmaInfo`
  - `__init__(copy_atom: atom.CopyAtom, tma_tensor: Any, smem_layout: Any=None)` — constructor, line 79
- `cutlass.cute.nvgpu.tcgen05.mma.MmaF16BF16Op` — construction uses `__init__`; `cutlass/cute/nvgpu/tcgen05/mma.py`, line 709
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaF16BF16Op`
  - `__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 732
- `cutlass.cute.nvgpu.tcgen05.mma.MmaF8F6F4Op` — construction uses `__init__`; `cutlass/cute/nvgpu/tcgen05/mma.py`, line 1048
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaF8F6F4Op`
  - `__init__(a_dtype: Type[Numeric], b_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 1070
- `cutlass.cute.nvgpu.tcgen05.mma.MmaI8Op` — construction uses `__init__`; `cutlass/cute/nvgpu/tcgen05/mma.py`, line 824
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaI8Op`
  - `__init__(ab_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 847
- `cutlass.cute.nvgpu.tcgen05.mma.MmaMXF4NVF4Op` — construction uses `__init__`; `cutlass/cute/nvgpu/tcgen05/mma.py`, line 1518
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaMXF4NVF4Op`
  - `__init__(sf_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource)` — constructor, line 1541
- `cutlass.cute.nvgpu.tcgen05.mma.MmaMXF4Op` — construction uses `__init__`; `cutlass/cute/nvgpu/tcgen05/mma.py`, line 1411
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaMXF4Op`
  - `__init__(instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource)` — constructor, line 1434
- `cutlass.cute.nvgpu.tcgen05.mma.MmaMXF8F6F4Op` — construction uses `__init__`; `cutlass/cute/nvgpu/tcgen05/mma.py`, line 1286
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaMXF8F6F4Op`
  - `__init__(a_dtype: Type[Numeric], b_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 1309
- `cutlass.cute.nvgpu.tcgen05.mma.MmaTF32Op` — construction uses `__init__`; `cutlass/cute/nvgpu/tcgen05/mma.py`, line 609
  - Public imports: `cutlass.cute.nvgpu.tcgen05.MmaTF32Op`
  - `__init__(instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 632
- `cutlass.cute.nvgpu.tcgen05.mma.SM103MmaMXF4NVF4Op` — construction uses `__init__`; `cutlass/cute/nvgpu/tcgen05/mma.py`, line 1737
  - Public imports: `cutlass.cute.nvgpu.tcgen05.SM103MmaMXF4NVF4Op`
  - `__init__(sf_dtype: Type[Numeric], instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource)` — constructor, line 1761
- `cutlass.cute.nvgpu.tcgen05.mma.SM103MmaMXF4Op` — construction uses `__init__`; `cutlass/cute/nvgpu/tcgen05/mma.py`, line 1632
  - Public imports: `cutlass.cute.nvgpu.tcgen05.SM103MmaMXF4Op`
  - `__init__(instruction_shape: Shape, cta_group: CtaGroup, a_src: OperandSource)` — constructor, line 1656
- `cutlass.cute.nvgpu.warp.mma.MmaMXF4NVF4Op` — construction uses `__init__`; `cutlass/cute/nvgpu/warp/mma.py`, line 445
  - Public imports: `cutlass.cute.nvgpu.warp.MmaMXF4NVF4Op`
  - `__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], sf_type: Type[Numeric])` — constructor, line 458
- `cutlass.cute.nvgpu.warp.mma.MmaMXF4Op` — construction uses `__init__`; `cutlass/cute/nvgpu/warp/mma.py`, line 388
  - Public imports: `cutlass.cute.nvgpu.warp.MmaMXF4Op`
  - `__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], sf_type: Type[Numeric])` — constructor, line 401
- `cutlass.cute.nvgpu.warp.mma.MmaMXF8Op` — construction uses `__init__`; `cutlass/cute/nvgpu/warp/mma.py`, line 502
  - Public imports: `cutlass.cute.nvgpu.warp.MmaMXF8Op`
  - `__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], sf_type: Type[Numeric])` — constructor, line 515
- `cutlass.cute.nvgpu.warpgroup.mma.MmaF16BF16Op` — construction uses `__init__`; `cutlass/cute/nvgpu/warpgroup/mma.py`, line 319
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaF16BF16Op`
  - `__init__(ab_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 329
- `cutlass.cute.nvgpu.warpgroup.mma.MmaF8Op` — construction uses `__init__`; `cutlass/cute/nvgpu/warpgroup/mma.py`, line 408
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaF8Op`
  - `__init__(a_dtype: Type[Numeric], b_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 418
- `cutlass.cute.nvgpu.warpgroup.mma.MmaI8Op` — construction uses `__init__`; `cutlass/cute/nvgpu/warpgroup/mma.py`, line 497
  - Public imports: `cutlass.cute.nvgpu.warpgroup.MmaI8Op`
  - `__init__(a_dtype: Type[Numeric], b_dtype: Type[Numeric], acc_dtype: Type[Numeric], instruction_shape: Shape, a_src: OperandSource, a_major_mode: Union[_OperandMajorMode, OperandMajorMode], b_major_mode: Union[_OperandMajorMode, OperandMajorMode])` — constructor, line 507
- `cutlass.cute.runtime.TensorAdapter` — construction uses `__init__`; `cutlass/cute/runtime.py`, line 881
  - `__init__(arg: object)` — constructor, line 886
- `cutlass.cute.tensor.TensorSSA` — construction uses `__init__`; `cutlass/cute/tensor.py`, line 1358
  - Public imports: `cutlass.cute.TensorSSA`
  - `__init__(value: ir.Value, shape: Shape, dtype: Optional[Type[Numeric]]=None, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 1375
- `cutlass.cute.testing.CantImplementError` — construction uses `__init__`; `cutlass/cute/testing.py`, line 1628
  - `__init__(message: Optional[str]=None)` — constructor, line 1631
- `cutlass.cute.testing.CuptiProfiler` — construction uses `__init__`; `cutlass/cute/testing.py`, line 50
  - `__init__(buffer_size: int=8 * 1024 * 1024)` — constructor, line 65
- `cutlass.cute.testing.JitArguments` — construction uses `__init__`; `cutlass/cute/testing.py`, line 693
  - `__init__(*args: Any, **kwargs: Any)` — constructor, line 698
- `cutlass.cute.testing.RuntimeAssertion` — construction uses `__init__`; `cutlass/cute/testing.py`, line 309
  - `__init__(num_assertions: int=1, device: Optional[str]=None, disable: bool=False, init_value: bool=False)` — constructor, line 331
- `cutlass.cute.testing.autotune_jit` — construction uses `__init__`; `cutlass/cute/testing.py`, line 1264
  - `__init__(params_dict: Optional[Dict[str, List[Any]]]=None, update_on_change: Optional[List[str]]=None, warmup_iterations: int=10, iterations: int=100)` — constructor, line 1461
- `cutlass.cute.typing.Layout` — construction uses `__init__`; `cutlass/cute/typing.py`, line 204
  - Public imports: `cutlass.Layout`, `cutlass.cute.Layout`
  - `__init__(op_result: ir.Value)` — constructor, line 205
- `cutlass.cute.typing.SymInt` — construction uses `__init__`; `cutlass/cute/typing.py`, line 68
  - Public imports: `cutlass.SymInt`, `cutlass.cute.SymInt`
  - `__init__(width: Literal[32, 64]=32, *, divisibility: int=1, symbol: str | None=None)` — constructor, line 69
- `cutlass.cute.typing.TypedTensor` — construction uses `__init__`; `cutlass/cute/typing.py`, line 429
  - Public imports: `cutlass.TypedTensor`, `cutlass.cute.TypedTensor`
  - `__init__(dtype: Type[Numeric], shape: Shape, stride: Stride, memspace: AddressSpace=AddressSpace.generic, assumed_align: int | None=None)` — constructor, line 469
- `cutlass.cutlass_dsl.cuda_jit_executor.CudaDialectJitCompiledFunction` — construction uses `__init__`; `cutlass/cutlass_dsl/cuda_jit_executor.py`, line 74
  - `__init__(ir_module: ir.Module, engine: Optional[execution_engine.ExecutionEngine], capi_func: Any, signature: Optional[inspect.Signature], function_name: str, kernel_info: Optional[dict], jit_time_profiling: bool, jit_function_artifacts: Optional[JitFunctionArtifacts], prefix: Optional[str]=None, load_from_binary: bool=False, dynamic_args: tuple[Any]=tuple[Any](), dynamic_kwargs: dict[str, Any]=dict[str, Any](), has_gpu_module: bool=True)` — constructor, line 77
- `cutlass.cutlass_dsl.cuda_jit_executor.CudaDialectJitModule` — construction uses `__init__`; `cutlass/cutlass_dsl/cuda_jit_executor.py`, line 41
  - `__init__(engine: execution_engine.ExecutionEngine, capi_func: Any, execution_args: ExecutionArgs, cuda_library: list['cuda_runtime.cudaLibrary_t'])` — constructor, line 44
- `cutlass.cutlass_dsl.cuda_stream_adapter.CudaDialectStreamAdapter` — construction uses `__init__`; `cutlass/cutlass_dsl/cuda_stream_adapter.py`, line 30
  - `__init__(arg: 'cuda_driver.CUstream')` — constructor, line 35
- `cutlass.cutlass_dsl.cutlass.CuTeDSL` — construction uses `__init__`; `cutlass/cutlass_dsl/cutlass.py`, line 1240
  - Public imports: `cutlass.cutlass_dsl.CuTeDSL`
  - `__init__()` — constructor, line 1245
- `cutlass.cutlass_dsl.cutlass.CuteExperimentalDSL` — construction uses `__init__`; `cutlass/cutlass_dsl/cutlass.py`, line 1316
  - Public imports: `cutlass.cutlass_dsl.CuteExperimentalDSL`
  - `__init__()` — constructor, line 1323
- `cutlass.cutlass_dsl.cutlass.CutlassBaseDSL` — construction uses `__init__`; `cutlass/cutlass_dsl/cutlass.py`, line 238
  - Public imports: `cutlass.cutlass_dsl.CutlassBaseDSL`
  - `__init__(name: str, compiler_provider: compiler.Compiler, pass_sm_arch_name: str, device_compilation_only: bool=False, preprocess: bool=False)` — constructor, line 244
- `cutlass.cutlass_dsl.cutlass.DSLCudaVerNotImplemented` — construction uses `__init__`; `cutlass/cutlass_dsl/cutlass.py`, line 2762
  - Public imports: `cutlass.cutlass_dsl.DSLCudaVerNotImplemented`
  - `__init__(feature: str, required_version: str)` — constructor, line 2767
- `cutlass.cutlass_dsl.cutlass.KernelLauncher` — construction uses `__init__`; `cutlass/cutlass_dsl/cutlass.py`, line 1477
  - Public imports: `cutlass.cutlass_dsl.KernelLauncher`
  - `__init__(dsl: 'CutlassBaseDSL', kernelGenHelper: BaseDSL._KernelGenHelper, funcBody: Callable[..., None], *func_args: Any, **func_kwargs: Any)` — constructor, line 1494
- `cutlass.cutlass_dsl.cutlass.WhileLoopContext` — construction uses `__init__`; `cutlass/cutlass_dsl/cutlass.py`, line 2436
  - Public imports: `cutlass.cutlass_dsl.WhileLoopContext`
  - `__init__(inputs: Sequence[Union[ir.Value, Numeric]], condition: Callable[[Sequence[ir.Value]], ir.Value], *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 2441
- `cutlass.cutlass_dsl.cutlass_ast_decorators.LoopUnroll` — construction uses `__init__`; `cutlass/cutlass_dsl/cutlass_ast_decorators.py`, line 36
  - `__init__(**kwargs: Union[int, bool])` — constructor, line 37
- `cutlass.cutlass_dsl.cutlass_ast_decorators.ScfGenerator` — construction uses `__init__`; `cutlass/cutlass_dsl/cutlass_ast_decorators.py`, line 58
  - `__init__()` — constructor, line 63
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFICuteCallProvider` — construction uses `__init__`; `cutlass/cutlass_dsl/tvm_ffi_provider.py`, line 32
  - `__init__(target_func: str, has_gpu_module: bool=True)` — constructor, line 38
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunction` — construction uses `__init__`; `cutlass/cutlass_dsl/tvm_ffi_provider.py`, line 578
  - `__init__(*args: Any, **kwargs: Any)` — constructor, line 581
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunctionBase` — construction uses `__init__`; `cutlass/cutlass_dsl/tvm_ffi_provider.py`, line 491
  - `__init__(*args: Any, **kwargs: Any)` — constructor, line 494
- `cutlass.cutlass_dsl.tvm_ffi_provider.TVMFFIJitCompiledFunctionWithKwargs` — construction uses `__init__`; `cutlass/cutlass_dsl/tvm_ffi_provider.py`, line 596
  - `__init__(*args: Any, **kwargs: Any)` — constructor, line 599
- `cutlass.jax.types.JaxArray` — construction uses `__init__`; `cutlass/jax/types.py`, line 341
  - Public imports: `cutlass.jax.JaxArray`
  - `__init__(dtype, shape, mem_space, assumed_align, order=None, mode=None, static=False, divisibility=None)` — constructor, line 362
- `cutlass.jax.types.JaxArrayList` — construction uses `__init__`; `cutlass/jax/types.py`, line 634
  - `__init__(arrays: Sequence[JaxArray])` — constructor, line 640
- `cutlass.jax.types.JaxArrayValue` — construction uses `__init__`; `cutlass/jax/types.py`, line 411
  - `__init__(ir_value, dtype, shape, mem_space, assumed_align, order, mode, static, divisibility=None)` — constructor, line 414
- `cutlass.pipeline.helpers.CooperativeGroup` — construction uses `__init__`; `cutlass/pipeline/helpers.py`, line 50
  - Public imports: `cutlass.pipeline.CooperativeGroup`
  - `__init__(agent: Agent, size: int=1)` — constructor, line 55
- `cutlass.pipeline.helpers.MbarrierArray` — construction uses `__init__`; `cutlass/pipeline/helpers.py`, line 156
  - Public imports: `cutlass.pipeline.MbarrierArray`
  - `__init__(barrier_storage: cute.Pointer, num_stages: int, agent: tuple[PipelineOp, CooperativeGroup], tx_count: int=0, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 162
- `cutlass.pipeline.helpers.PipelineState` — construction uses `__init__`; `cutlass/pipeline/helpers.py`, line 682
  - Public imports: `cutlass.pipeline.PipelineState`
  - `__init__(stages: int, count: Int32, index: Int32, phase: Int32)` — constructor, line 687
- `cutlass.pipeline.helpers.TmaStoreFence` — construction uses `__init__`; `cutlass/pipeline/helpers.py`, line 591
  - Public imports: `cutlass.pipeline.TmaStoreFence`
  - `__init__(num_stages: int=0)` — constructor, line 596
- `cutlass.pipeline.sm90.ImmutableResourceHandle` — construction uses `__init__`; `cutlass/pipeline/sm90.py`, line 841
  - `__init__(origin: PipelineAsync, immutable_state: PipelineState)` — constructor, line 845
- `cutlass.pipeline.sm90.PipelineConsumer` — construction uses `__init__`; `cutlass/pipeline/sm90.py`, line 1130
  - Public imports: `cutlass.pipeline.PipelineConsumer`
  - `__init__(pipeline: PipelineAsync, state: PipelineState, group: CooperativeGroup)` — constructor, line 1202
- `cutlass.pipeline.sm90.PipelineProducer` — construction uses `__init__`; `cutlass/pipeline/sm90.py`, line 887
  - Public imports: `cutlass.pipeline.PipelineProducer`
  - `__init__(pipeline: PipelineAsync, state: PipelineState, group: CooperativeGroup)` — constructor, line 957
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileScheduler` — construction uses `__init__`; `cutlass/utils/dynamic_persistent_tile_scheduler.py`, line 263
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileScheduler`
  - `__init__(params: ClcDynamicPersistentTileSchedulerParams, cta_id_in_cluster: cute.Coord, num_tiles_executed: Int32, clc_response_ptr: cute.Pointer, block_idx: Tuple[Integer, Integer, Integer])` — constructor, line 274
- `cutlass.utils.dynamic_persistent_tile_scheduler.ClcDynamicPersistentTileSchedulerParams` — construction uses `__init__`; `cutlass/utils/dynamic_persistent_tile_scheduler.py`, line 32
  - Public imports: `cutlass.utils.ClcDynamicPersistentTileSchedulerParams`
  - `__init__(problem_shape_ntile_mnl: cute.Shape, cluster_shape_mnk: cute.Shape, swizzle_size: int=1, raster_along_m: bool=True, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 43
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupSearchResult` — construction uses `__init__`; `cutlass/utils/grouped_gemm_persistent_tile_scheduler.py`, line 34
  - Public imports: `cutlass.utils.GroupSearchResult`
  - `__init__(group_idx: Int32, cta_tile_idx_m: Int32, cta_tile_idx_n: Int32, problem_shape_m: Int32, problem_shape_n: Int32, problem_shape_k: Int32, cta_tile_count_k: Int32)` — constructor, line 54
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupedGemmGroupSearchState` — construction uses `__init__`; `cutlass/utils/grouped_gemm_persistent_tile_scheduler.py`, line 87
  - Public imports: `cutlass.utils.GroupedGemmGroupSearchState`
  - `__init__(start_group_idx: Int32, tile_count_prev_group: Int32, tile_count_searched: Int32, found: Boolean)` — constructor, line 102
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.GroupedWorkTileInfo` — construction uses `__init__`; `cutlass/utils/grouped_gemm_persistent_tile_scheduler.py`, line 154
  - Public imports: `cutlass.utils.GroupedWorkTileInfo`
  - `__init__(tile_idx: cute.Coord, is_valid_tile: Boolean, group_search_result: GroupSearchResult)` — constructor, line 165
- `cutlass.utils.grouped_gemm_persistent_tile_scheduler.StaticPersistentGroupTileScheduler` — construction uses `__init__`; `cutlass/utils/grouped_gemm_persistent_tile_scheduler.py`, line 194
  - Public imports: `cutlass.utils.StaticPersistentGroupTileScheduler`
  - `__init__(params: PersistentTileSchedulerParams, num_persistent_clusters: Int32, current_work_linear_idx: Int32, cta_id_in_cluster: cute.Coord, num_tiles_executed: Int32, cluster_tile_shape_mnk: tuple[int, int, int], search_state: GroupedGemmGroupSearchState, group_count: int, problem_shape_mnkl: cute.Tensor, cached_problem_shape_0: cute.Tensor, cached_problem_shape_1: cute.Tensor)` — constructor, line 217
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupSearchResult` — construction uses `__init__`; `cutlass/utils/grouped_gemm_tile_scheduler_helper.py`, line 26
  - `__init__(group_idx: Int32, cta_tile_idx_m: Int32, cta_tile_idx_n: Int32, problem_shape_m: Int32, problem_shape_n: Int32, problem_shape_k: Int32, cta_tile_count_k: Int32)` — constructor, line 46
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmGroupSearchState` — construction uses `__init__`; `cutlass/utils/grouped_gemm_tile_scheduler_helper.py`, line 79
  - `__init__(start_group_idx: Int32, tile_count_prev_group: Int32, tile_count_searched: Int32)` — constructor, line 94
- `cutlass.utils.grouped_gemm_tile_scheduler_helper.GroupedGemmTileSchedulerHelper` — construction uses `__init__`; `cutlass/utils/grouped_gemm_tile_scheduler_helper.py`, line 139
  - `__init__(group_count: int, tile_sched_params: PersistentTileSchedulerParams, cluster_tile_shape_mnk: tuple[int, int, int], search_state: GroupedGemmGroupSearchState)` — constructor, line 153
- `cutlass.utils.hardware_info.HardwareInfo` — construction uses `__init__`; `cutlass/utils/hardware_info.py`, line 28
  - Public imports: `cutlass.utils.HardwareInfo`
  - `__init__(device_id: int=0)` — constructor, line 33
- `cutlass.utils.mixed_input_helpers.ContiguousGGSearchState` — construction uses `__init__`; `cutlass/utils/mixed_input_helpers.py`, line 778
  - `__init__(last_tile_count: cutlass.Int32, cur_boundary: cutlass.Int32, cur_tile_count: cutlass.Int32, cur_group_idx: cutlass.Int32, cur_offset: cutlass.Int32, cur_start: cutlass.Int32)` — constructor, line 801
- `cutlass.utils.mixed_input_helpers.ContiguousGroupWorkTileInfo` — construction uses `__init__`; `cutlass/utils/mixed_input_helpers.py`, line 859
  - `__init__(group_count: int, cta_coord_m: cutlass.Int32, coord_n: cutlass.Int32, group_idx: cutlass.Int32, distance_to_boundary: cutlass.Int32)` — constructor, line 876
- `cutlass.utils.smem_allocator.SmemAllocator` — construction uses `__init__`; `cutlass/utils/smem_allocator.py`, line 31
  - Public imports: `cutlass.utils.SmemAllocator`
  - `__init__(*, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 99
- `cutlass.utils.static_persistent_tile_scheduler.PersistentTileSchedulerParams` — construction uses `__init__`; `cutlass/utils/static_persistent_tile_scheduler.py`, line 78
  - Public imports: `cutlass.utils.PersistentTileSchedulerParams`
  - `__init__(problem_shape_ntile_mnl: cute.Shape, cluster_shape_mnk: cute.Shape, swizzle_size: int=1, raster_along_m: bool=True, *, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 92
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentRuntimeTileScheduler` — construction uses `__init__`; `cutlass/utils/static_persistent_tile_scheduler.py`, line 621
  - Public imports: `cutlass.utils.StaticPersistentRuntimeTileScheduler`
  - `__init__(params: PersistentTileSchedulerParams, num_persistent_clusters: Int32, current_work_linear_idx: Int32, cta_id_in_cluster: cute.Coord, num_tiles_executed: Int32, inner_mode: int=1)` — constructor, line 637
- `cutlass.utils.static_persistent_tile_scheduler.StaticPersistentTileScheduler` — construction uses `__init__`; `cutlass/utils/static_persistent_tile_scheduler.py`, line 339
  - Public imports: `cutlass.utils.StaticPersistentTileScheduler`
  - `__init__(params: PersistentTileSchedulerParams, num_persistent_clusters: Int32, current_work_linear_idx: Int32, cta_id_in_cluster: cute.Coord, num_tiles_executed: Int32)` — constructor, line 354
- `cutlass.utils.static_persistent_tile_scheduler.WorkTileInfo` — construction uses `__init__`; `cutlass/utils/static_persistent_tile_scheduler.py`, line 33
  - Public imports: `cutlass.utils.WorkTileInfo`
  - `__init__(tile_idx: cute.Coord, is_valid_tile: Boolean)` — constructor, line 42
- `cutlass.utils.tmem_allocator.TmemAllocator` — construction uses `__init__`; `cutlass/utils/tmem_allocator.py`, line 251
  - Public imports: `cutlass.utils.TmemAllocator`
  - `__init__(alloc_result_dst_smem_ptr: cute.Pointer, barrier_for_retrieve: pipeline.NamedBarrier, allocator_warp_id: int=0, is_two_cta: bool=False, num_allocated_columns: int=0, two_cta_tmem_dealloc_mbar_ptr: Optional[cute.Pointer]=None, *, arch: str='sm_100', initialize_mbarrier: bool=True, loc: Optional[ir.Location]=None, ip: Optional[ir.InsertionPoint]=None)` — constructor, line 299
- `cutlass.utils.tmem_allocator.TmemBufferPool` — construction uses `__init__`; `cutlass/utils/tmem_allocator.py`, line 86
  - Public imports: `cutlass.utils.TmemBufferPool`
  - `__init__(base_ptr: cute.Pointer, total_cols: int)` — constructor, line 113

# Environment variables

- `CUDA_HOME` — accessor/specification: `cutlass.base_dsl.env_manager._find_cuda_home`; default: `None`; accepted values: string; consumer: `cutlass.base_dsl.env_manager._find_cuda_home`; `cutlass/base_dsl/env_manager.py`, line 265
- `CUDA_PATH` — accessor/specification: `cutlass.base_dsl.env_manager._find_cuda_home`; default: `None`; accepted values: string; consumer: `cutlass.base_dsl.env_manager._find_cuda_home`; `cutlass/base_dsl/env_manager.py`, line 265
- `CUDA_TOOLKIT_PATH` — accessor/specification: `cutlass.base_dsl.common._get_friendly_cuda_error_message`; default: `'not set'`; accepted values: string; consumer: `cutlass.base_dsl.common._get_friendly_cuda_error_message`; `cutlass/base_dsl/common.py`, line 298
- `CUTE_DSL_ARCH` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `detect_gpu_arch(prefix)`; accepted values: string; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 476
  - Additional consumers/source evidence: `cutlass.base_dsl.common._get_friendly_cuda_error_message` at `cutlass/base_dsl/common.py`, line 221; `cutlass.base_dsl.common._get_friendly_cuda_error_message` at `cutlass/base_dsl/common.py`, line 300
- `CUTE_DSL_CACHE_DIR` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `None`; accepted values: string; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 433
- `CUTE_DSL_DISABLE_FILE_CACHING` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 484
- `CUTE_DSL_DRYRUN` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 475
- `CUTE_DSL_DUMP_DIR` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `get_default_file_dump_root()`; accepted values: string; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 429
- `CUTE_DSL_ENABLE_ASSERTIONS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 491
- `CUTE_DSL_ENABLE_OPTIMIZATION_WARNINGS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 481
- `CUTE_DSL_ENABLE_TVM_FFI` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 493
- `CUTE_DSL_FILTER_STACKTRACE` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `True`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 420
- `CUTE_DSL_JIT_CACHE_MAX_ELEMS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `None`; accepted values: integer or `"none"`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 424
- `CUTE_DSL_JIT_TIME_PROFILING` — accessor/specification: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 351
- `CUTE_DSL_KEEP` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `''`; accepted values: `ir`, `ir-debug`, `ptx`, `cubin`, `all`, or comma-separated combinations; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 438
- `CUTE_DSL_LIBS` — accessor/specification: `cutlass.base_dsl.env_manager.get_prefix_dsl_libs`; default: `None`; accepted values: string; consumer: `cutlass.base_dsl.env_manager.get_prefix_dsl_libs`; `cutlass/base_dsl/env_manager.py`, line 295
  - Additional consumers/source evidence: `cutlass.base_dsl.env_manager.get_prefix_dsl_libs` at `cutlass/base_dsl/env_manager.py`, line 335; `cutlass._pth_hook.setup` at `cutlass/_pth_hook.py`, line 44
- `CUTE_DSL_LINEINFO` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 422
- `CUTE_DSL_LOC_TRACEBACKS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `0`; accepted values: decimal integer; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 495
- `CUTE_DSL_LOG_AUTOTUNE` — accessor/specification: `cutlass.cute.testing.autotune_jit._initialize_logger`; default: `None`; accepted values: enabled when set to a value other than `"0"`; consumer: `cutlass.cute.testing.autotune_jit._initialize_logger`; `cutlass/cute/testing.py`, line 1308
  - Additional consumers/source evidence: `cutlass.cute.testing.autotune_jit._initialize_logger` at `cutlass/cute/testing.py`, line 1309; `cutlass.cute.testing.tune` at `cutlass/cute/testing.py`, line 1559; `cutlass.cute.testing.tune` at `cutlass/cute/testing.py`, line 1560
- `CUTE_DSL_LOG_LEVEL` — accessor/specification: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; default: `None`; accepted values: presence; consumer: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 357
  - Additional consumers/source evidence: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__` at `cutlass/base_dsl/env_manager.py`, line 367
- `CUTE_DSL_LOG_TO_CONSOLE` — accessor/specification: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 354
- `CUTE_DSL_LOG_TO_FILE` — accessor/specification: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 355
- `CUTE_DSL_NO_CACHE` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 423
- `CUTE_DSL_PRINT_AFTER_PREPROCESSOR` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 416
- `CUTE_DSL_PRINT_IR` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 419
- `CUTE_DSL_SHOW_STACKTRACE` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 421
- `CUTE_DSL_WARNINGS_AS_ERRORS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 477
- `CUTE_DSL_WARNINGS_IGNORE` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 480
- `CUTE_EXPERIMENTAL_DSL_ARCH` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `detect_gpu_arch(prefix)`; accepted values: string; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 476
- `CUTE_EXPERIMENTAL_DSL_CACHE_DIR` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `None`; accepted values: string; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 433
- `CUTE_EXPERIMENTAL_DSL_DISABLE_FILE_CACHING` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 484
- `CUTE_EXPERIMENTAL_DSL_DRYRUN` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 475
- `CUTE_EXPERIMENTAL_DSL_DUMP_DIR` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `get_default_file_dump_root()`; accepted values: string; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 429
- `CUTE_EXPERIMENTAL_DSL_ENABLE_ASSERTIONS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 491
- `CUTE_EXPERIMENTAL_DSL_ENABLE_OPTIMIZATION_WARNINGS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 481
- `CUTE_EXPERIMENTAL_DSL_ENABLE_TVM_FFI` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 493
- `CUTE_EXPERIMENTAL_DSL_FILTER_STACKTRACE` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `True`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 420
- `CUTE_EXPERIMENTAL_DSL_JIT_CACHE_MAX_ELEMS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `None`; accepted values: integer or `"none"`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 424
- `CUTE_EXPERIMENTAL_DSL_JIT_TIME_PROFILING` — accessor/specification: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 351
- `CUTE_EXPERIMENTAL_DSL_KEEP` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `''`; accepted values: `ir`, `ir-debug`, `ptx`, `cubin`, `all`, or comma-separated combinations; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 438
- `CUTE_EXPERIMENTAL_DSL_LIBS` — accessor/specification: `cutlass.base_dsl.env_manager.get_prefix_dsl_libs`; default: `None`; accepted values: string; consumer: `cutlass.base_dsl.env_manager.get_prefix_dsl_libs`; `cutlass/base_dsl/env_manager.py`, line 295
- `CUTE_EXPERIMENTAL_DSL_LINEINFO` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 422
- `CUTE_EXPERIMENTAL_DSL_LOC_TRACEBACKS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `0`; accepted values: decimal integer; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 495
- `CUTE_EXPERIMENTAL_DSL_LOG_LEVEL` — accessor/specification: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; default: `None`; accepted values: presence; consumer: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 357
  - Additional consumers/source evidence: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__` at `cutlass/base_dsl/env_manager.py`, line 367
- `CUTE_EXPERIMENTAL_DSL_LOG_TO_CONSOLE` — accessor/specification: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 354
- `CUTE_EXPERIMENTAL_DSL_LOG_TO_FILE` — accessor/specification: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.LogEnvironmentManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 355
- `CUTE_EXPERIMENTAL_DSL_NO_CACHE` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 423
- `CUTE_EXPERIMENTAL_DSL_PRINT_AFTER_PREPROCESSOR` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 416
- `CUTE_EXPERIMENTAL_DSL_PRINT_IR` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 419
- `CUTE_EXPERIMENTAL_DSL_SHOW_STACKTRACE` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 421
- `CUTE_EXPERIMENTAL_DSL_WARNINGS_AS_ERRORS` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 477
- `CUTE_EXPERIMENTAL_DSL_WARNINGS_IGNORE` — accessor/specification: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; default: `False`; accepted values: boolean; false values are `"False"`, `"0"`, and `""`; consumer: `cutlass.base_dsl.env_manager.EnvironmentVarManager.__init__`; `cutlass/base_dsl/env_manager.py`, line 480
- `PYTEST_CURRENT_TEST` — accessor/specification: `cutlass.cute.testing.os.environ`; default: `not present`; accepted values: presence; consumer: `cutlass.cute.testing`; `cutlass/cute/testing.py`, line 673
- `TMPDIR` — accessor/specification: `cutlass.base_dsl.cache_helpers.get_default_generated_ir_path`; default: `tempfile.gettempdir()`; accepted values: string; consumer: `cutlass.base_dsl.cache_helpers.get_default_generated_ir_path`; `cutlass/base_dsl/cache_helpers.py`, line 73
- `USER` — accessor/specification: `cutlass.base_dsl.cache_helpers.get_current_user`; default: `None`; accepted values: string; consumer: `cutlass.base_dsl.cache_helpers.get_current_user`; `cutlass/base_dsl/cache_helpers.py`, line 48
- `USERNAME` — accessor/specification: `cutlass.base_dsl.cache_helpers.get_current_user`; default: `None`; accepted values: string; consumer: `cutlass.base_dsl.cache_helpers.get_current_user`; `cutlass/base_dsl/cache_helpers.py`, line 48
- `*_CACHE_DIR` — accessor/specification: `cutlass.base_dsl.cache_helpers.get_default_generated_ir_path`; default: `None`; accepted values: string; consumer: `cutlass.base_dsl.cache_helpers.get_default_generated_ir_path`; `cutlass/base_dsl/cache_helpers.py`, line 71
- `*_DEBUG_LEAVES` — accessor/specification: `cutlass.base_dsl.leaf_utils.print_leaves_debug`; default: `'0'`; accepted values: string; consumer: `cutlass.base_dsl.leaf_utils.print_leaves_debug`; `cutlass/base_dsl/leaf_utils.py`, line 495

# Public constants

- `cutlass.base_dsl.dsl.MLIR_DYNAMIC` — canonical constant; defining expression: `-9223372036854775808`; `cutlass/base_dsl/dsl.py`, line 86
  - Public imports: `cutlass.base_dsl.MLIR_DYNAMIC`
- `cutlass.base_dsl.env_manager.CLIB_EXT` — canonical constant; defining expression: `'.dll' if IS_WINDOWS else '.so'`; `cutlass/base_dsl/env_manager.py`, line 36
- `cutlass.base_dsl.env_manager.CUTLASS_FAMILY_DSL_PREFIXES` — canonical constant; defining expression: `frozenset[str] = frozenset({'CUTE_DSL', 'CUTE_EXPERIMENTAL_DSL'})`; `cutlass/base_dsl/env_manager.py`, line 54
- `cutlass.base_dsl.env_manager.IS_WINDOWS` — canonical constant; defining expression: `sys.platform == 'win32'`; `cutlass/base_dsl/env_manager.py`, line 35
- `cutlass.base_dsl.ffi.ALLOWED` — canonical constant; defining expression: `set(string.ascii_letters + string.digits + '_')`; `cutlass/base_dsl/ffi.py`, line 73
- `cutlass.base_dsl.typing.ALL_DTYPES` — canonical constant; defining expression: `{Int4, Int8, Int16, Int32, Int64, Int128, Uint8, Uint16, Uint32, Uint64, Uint128, BFloat16, Float16, Float32, TFloat32, Float64, Float8E5M2, Float8E4M3, Float8E4M3FN, Float8E8M0FNU, Float8E4M3B11FNUZ, Float4E2M1FN, Float6E2M3FN, Float6E3M2FN}`; `cutlass/base_dsl/typing.py`, line 2162
- `cutlass.base_dsl.typing.TY` — canonical constant; defining expression: `TypeVar('TY')`; `cutlass/base_dsl/typing.py`, line 2233
- `cutlass.base_dsl.version_info.CUDA_VERSION` — canonical constant; defining expression: `DSLCudaVersion(_get_cuda_version())`; `cutlass/base_dsl/version_info.py`, line 17
  - Public imports: `cutlass.CUDA_VERSION`
- `cutlass.cute.arch.nvvm_wrappers.FULL_MASK` — canonical constant; defining expression: `4294967295`; `cutlass/cute/arch/nvvm_wrappers.py`, line 46
  - Public imports: `cutlass.cute.arch.FULL_MASK`
- `cutlass.cute.arch.nvvm_wrappers.WARP_SIZE` — canonical constant; defining expression: `32`; `cutlass/cute/arch/nvvm_wrappers.py`, line 45
  - Public imports: `cutlass.cute.arch.WARP_SIZE`
- `cutlass.cute.arch.tmem.TMEM_MAX_ALLOC_COLUMNS_MAP` — canonical constant; defining expression: `{'sm_120': 512, 'sm_103': 512, 'sm_100': 512}`; `cutlass/cute/arch/tmem.py`, line 30
  - Public imports: `cutlass.cute.arch.TMEM_MAX_ALLOC_COLUMNS_MAP`
- `cutlass.cute.arch.tmem.TMEM_MIN_ALLOC_COLUMNS_MAP` — canonical constant; defining expression: `{'sm_120': 32, 'sm_103': 32, 'sm_100': 32}`; `cutlass/cute/arch/tmem.py`, line 36
  - Public imports: `cutlass.cute.arch.TMEM_MIN_ALLOC_COLUMNS_MAP`
- `cutlass.cute.nvgpu.common.COPY_CACHE_POLICY_FIELD_NAME` — canonical constant; defining expression: `'cache_policy'`; `cutlass/cute/nvgpu/common.py`, line 357
- `cutlass.cute.nvgpu.cpasync.copy.MBAR_PTR_FIELD_NAME` — canonical constant; defining expression: `'mbar_ptr'`; `cutlass/cute/nvgpu/cpasync/copy.py`, line 1494
  - Public imports: `cutlass.cute.nvgpu.cpasync.MBAR_PTR_FIELD_NAME`
- `cutlass.cute.nvgpu.cpasync.copy.TMA_BYTE_MASK_FIELD_NAME` — canonical constant; defining expression: `'byte_mask'`; `cutlass/cute/nvgpu/cpasync/copy.py`, line 136
  - Public imports: `cutlass.cute.nvgpu.cpasync.TMA_BYTE_MASK_FIELD_NAME`
- `cutlass.cute.nvgpu.cpasync.copy.TMA_CACHE_POLICY_FIELD_NAME` — canonical constant; defining expression: `'cache_policy'`; `cutlass/cute/nvgpu/cpasync/copy.py`, line 138
  - Public imports: `cutlass.cute.nvgpu.cpasync.TMA_CACHE_POLICY_FIELD_NAME`
- `cutlass.cute.nvgpu.cpasync.copy.TMA_CTA_RANK_FIELD_NAME` — canonical constant; defining expression: `'cta_rank'`; `cutlass/cute/nvgpu/cpasync/copy.py`, line 137
  - Public imports: `cutlass.cute.nvgpu.cpasync.TMA_CTA_RANK_FIELD_NAME`
- `cutlass.cute.nvgpu.cpasync.copy.TMA_DESC_PTR_FIELD_NAME` — canonical constant; defining expression: `'tma_descriptor_ptr'`; `cutlass/cute/nvgpu/cpasync/copy.py`, line 135
  - Public imports: `cutlass.cute.nvgpu.cpasync.TMA_DESC_PTR_FIELD_NAME`
- `cutlass.cute.nvgpu.cpasync.copy.TMA_MBAR_PTR_FIELD_NAME` — canonical constant; defining expression: `'tma_bar'`; `cutlass/cute/nvgpu/cpasync/copy.py`, line 133
  - Public imports: `cutlass.cute.nvgpu.cpasync.TMA_MBAR_PTR_FIELD_NAME`
- `cutlass.cute.nvgpu.cpasync.copy.TMA_MCAST_MASK_FIELD_NAME` — canonical constant; defining expression: `'mcast_mask'`; `cutlass/cute/nvgpu/cpasync/copy.py`, line 134
  - Public imports: `cutlass.cute.nvgpu.cpasync.TMA_MCAST_MASK_FIELD_NAME`
- `cutlass.cute.nvgpu.warp.mma.MXF8F6F4_SUPPORTED_PAIRS` — canonical constant; defining expression: `frozenset({(Float4E2M1FN, Float8E4M3FN), (Float4E2M1FN, Float8E5M2), (Float8E4M3FN, Float4E2M1FN), (Float8E5M2, Float4E2M1FN)})`; `cutlass/cute/nvgpu/warp/mma.py`, line 558
  - Public imports: `cutlass.cute.nvgpu.warp.MXF8F6F4_SUPPORTED_PAIRS`
- `cutlass.cutlass_dsl.cutlass.SMEM_CAPACITY_MAP` — canonical constant; defining expression: `{'sm_121': (100 - 1) * 1024, 'sm_120': (100 - 1) * 1024, 'sm_110': (228 - 1) * 1024, 'sm_103': (228 - 1) * 1024, 'sm_101': (228 - 1) * 1024, 'sm_100': (228 - 1) * 1024, 'sm_90': (228 - 1) * 1024, 'sm_89': (100 - 1) * 1024, 'sm_86': (100 - 1) * 1024, 'sm_87': (164 - 1) * 1024, 'sm_80': (164 - 1) * 1024}`; `cutlass/cutlass_dsl/cutlass.py`, line 149
  - Public imports: `cutlass.cutlass_dsl.SMEM_CAPACITY_MAP`
- `cutlass.jax.types.CUTLASS_DTYPE_TO_JAX_DTYPE` — canonical constant; defining expression: `{value: key for key, value in JAX_DTYPE_TO_CUTLASS_DTYPE.items()}`; `cutlass/jax/types.py`, line 49
- `cutlass.jax.types.DEFAULT_CUTLASS_DEVICE_BUFFER_ALIGNMENT` — canonical constant; defining expression: `256`; `cutlass/jax/types.py`, line 54
- `cutlass.jax.types.DEFAULT_CUTLASS_DEVICE_MEMSPACE` — canonical constant; defining expression: `AddressSpace.gmem`; `cutlass/jax/types.py`, line 53
- `cutlass.jax.types.JAX_DTYPE_TO_CUTLASS_DTYPE` — canonical constant; defining expression: `{jnp.bool.dtype: cutlass.Boolean, jnp.int4.dtype: cutlass.Int4, jnp.int8.dtype: cutlass.Int8, jnp.int16.dtype: cutlass.Int16, jnp.int32.dtype: cutlass.Int32, jnp.int64.dtype: cutlass.Int64, jnp.uint8.dtype: cutlass.Uint8, jnp.uint16.dtype: cutlass.Uint16, jnp.uint32.dtype: cutlass.Uint32, jnp.uint64.dtype: cutlass.Uint64, jnp.bfloat16.dtype: cutlass.BFloat16, jnp.float16.dtype: cutlass.Float16, jnp.float32.dtype: cutlass.Float32, jnp.float64.dtype: cutlass.Float64, jnp.float8_e8m0fnu.dtype: cutlass.Float8E8M0FNU, jnp.float8_e5m2.dtype: cutlass.Float8E5M2, jnp.float8_e4m3.dtype: cutlass.Float8E4M3, jnp.float8_e4m3fn.dtype: cutlass.Float8E4M3FN, jnp.float8_e4m3b11fnuz.dtype: cutlass.Float8E4M3B11FNUZ, jnp.float4_e2m1fn.dtype: cutlass.Float4E2M1FN}`; `cutlass/jax/types.py`, line 27
- `cutlass.utils.blackwell_helpers.TMA_ALIGNMENT_BYTES` — canonical constant; defining expression: `16`; `cutlass/utils/blackwell_helpers.py`, line 71

# Example kernel classes

- `examples.python.CuTeDSL.cute.ampere.kernel.attention.flash_attention_v2.FlashAttentionForwardAmpere` — class, `examples/python/CuTeDSL/cute/ampere/kernel/attention/flash_attention_v2.py`, line 96
- `examples.python.CuTeDSL.cute.ampere.kernel.attention.hstu_attention.HSTUAttentionForwardAmpere` — class, `examples/python/CuTeDSL/cute/ampere/kernel/attention/hstu_attention.py`, line 65
- `examples.python.CuTeDSL.cute.ampere.kernel.dense_gemm.sgemm.SGemm` — class, `examples/python/CuTeDSL/cute/ampere/kernel/dense_gemm/sgemm.py`, line 88
- `examples.python.CuTeDSL.cute.ampere.kernel.dense_gemm.tensorop_gemm.TensorOpGemm` — class, `examples/python/CuTeDSL/cute/ampere/kernel/dense_gemm/tensorop_gemm.py`, line 98
- `examples.python.CuTeDSL.cute.blackwell.efc.common_dense_gemm_efc.DenseGemmEFC` — class, `examples/python/CuTeDSL/cute/blackwell/efc/common_dense_gemm_efc.py`, line 107
- `examples.python.CuTeDSL.cute.blackwell.kernel.attention.fmha.fmha.BlackwellFusedMultiHeadAttentionForward` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/attention/fmha/fmha.py`, line 108
- `examples.python.CuTeDSL.cute.blackwell.kernel.attention.fmha.fmha_bwd.BlackwellFusedMultiHeadAttentionBackward` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/attention/fmha/fmha_bwd.py`, line 97
- `examples.python.CuTeDSL.cute.blackwell.kernel.attention.mamba2_ssd.mamba2_ssd.SSDKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/attention/mamba2_ssd/mamba2_ssd.py`, line 61
- `examples.python.CuTeDSL.cute.blackwell.kernel.attention.mixed_input_fmha.mixed_input_fmha_decode.MixedInputFusedMultiHeadAttentionDecode` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/attention/mixed_input_fmha/mixed_input_fmha_decode.py`, line 71
- `examples.python.CuTeDSL.cute.blackwell.kernel.attention.mixed_input_fmha.mixed_input_fmha_prefill_d256.MixedInputFusedMultiHeadAttentionPrefillD256` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/attention/mixed_input_fmha/mixed_input_fmha_prefill_d256.py`, line 56
- `examples.python.CuTeDSL.cute.blackwell.kernel.attention.mixed_input_fmha.mixed_input_fmha_prefill_d512.MixedInputFusedMultiHeadAttentionPrefillD512` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/attention/mixed_input_fmha/mixed_input_fmha_prefill_d512.py`, line 58
- `examples.python.CuTeDSL.cute.blackwell.kernel.attention.mla.mla_decode_fp16.BlackwellMultiHeadLatentAttentionForwardFP16` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/attention/mla/mla_decode_fp16.py`, line 134
- `examples.python.CuTeDSL.cute.blackwell.kernel.attention.mla.mla_decode_fp8.BlackwellMultiHeadLatentAttentionForwardFP8` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/attention/mla/mla_decode_fp8.py`, line 134
- `examples.python.CuTeDSL.cute.blackwell.kernel.blockscaled_gemm.dense_blockscaled_gemm_persistent.Sm100BlockScaledPersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/blockscaled_gemm/dense_blockscaled_gemm_persistent.py`, line 120
- `examples.python.CuTeDSL.cute.blackwell.kernel.blockscaled_gemm.dense_blockscaled_gemm_persistent_amax.Sm100BlockScaledPersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/blockscaled_gemm/dense_blockscaled_gemm_persistent_amax.py`, line 119
- `examples.python.CuTeDSL.cute.blackwell.kernel.blockscaled_gemm.dense_blockscaled_gemm_persistent_prefetch.Sm100BlockScaledPersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/blockscaled_gemm/dense_blockscaled_gemm_persistent_prefetch.py`, line 158
- `examples.python.CuTeDSL.cute.blackwell.kernel.blockscaled_gemm.sm103_dense_blockscaled_gemm_persistent.Sm103BlockScaledPersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/blockscaled_gemm/sm103_dense_blockscaled_gemm_persistent.py`, line 120
- `examples.python.CuTeDSL.cute.blackwell.kernel.blockscaled_grouped_gemm.grouped_blockscaled_gemm.Sm100GroupedBlockScaledGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/blockscaled_grouped_gemm/grouped_blockscaled_gemm.py`, line 104
- `examples.python.CuTeDSL.cute.blackwell.kernel.blockwise_gemm.blockwise_gemm.BlockwiseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/blockwise_gemm/blockwise_gemm.py`, line 110
- `examples.python.CuTeDSL.cute.blackwell.kernel.blockwise_gemm.contiguous_grouped_gemm.BlockwiseContiguousGroupedGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/blockwise_gemm/contiguous_grouped_gemm.py`, line 126
- `examples.python.CuTeDSL.cute.blackwell.kernel.blockwise_gemm.masked_grouped_gemm.BlockwiseMaskedGroupedGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/blockwise_gemm/masked_grouped_gemm.py`, line 125
- `examples.python.CuTeDSL.cute.blackwell.kernel.dense_gemm.dense_gemm.DenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/dense_gemm/dense_gemm.py`, line 113
- `examples.python.CuTeDSL.cute.blackwell.kernel.dense_gemm.dense_gemm_alpha_beta_persistent.SM100PersistentDenseGemmAlphaBetaKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/dense_gemm/dense_gemm_alpha_beta_persistent.py`, line 116
- `examples.python.CuTeDSL.cute.blackwell.kernel.dense_gemm.dense_gemm_persistent.PersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/dense_gemm/dense_gemm_persistent.py`, line 189
- `examples.python.CuTeDSL.cute.blackwell.kernel.dense_gemm.dense_gemm_persistent_dynamic.PersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/dense_gemm/dense_gemm_persistent_dynamic.py`, line 197
- `examples.python.CuTeDSL.cute.blackwell.kernel.dense_gemm.dense_gemm_persistent_prefetch.PersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/dense_gemm/dense_gemm_persistent_prefetch.py`, line 223
- `examples.python.CuTeDSL.cute.blackwell.kernel.dense_gemm.dense_gemm_software_pipeline.DenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/dense_gemm/dense_gemm_software_pipeline.py`, line 111
- `examples.python.CuTeDSL.cute.blackwell.kernel.distributed.all_reduce_one_shot_lamport.AllReduceOneShotLamportKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/distributed/all_reduce_one_shot_lamport.py`, line 99
- `examples.python.CuTeDSL.cute.blackwell.kernel.distributed.all_reduce_tma.AllReduceTmaKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/distributed/all_reduce_tma.py`, line 76
- `examples.python.CuTeDSL.cute.blackwell.kernel.distributed.distributed_all_gather_gemm_blackwell.PersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/distributed/distributed_all_gather_gemm_blackwell.py`, line 328
- `examples.python.CuTeDSL.cute.blackwell.kernel.distributed.distributed_all_gather_gemm_blackwell.SyncNvlDevices` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/distributed/distributed_all_gather_gemm_blackwell.py`, line 142
- `examples.python.CuTeDSL.cute.blackwell.kernel.distributed.distributed_gemm_all_reduce_blackwell.PersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/distributed/distributed_gemm_all_reduce_blackwell.py`, line 229
- `examples.python.CuTeDSL.cute.blackwell.kernel.distributed.distributed_gemm_reduce_scatter_blackwell.PersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/distributed/distributed_gemm_reduce_scatter_blackwell.py`, line 152
- `examples.python.CuTeDSL.cute.blackwell.kernel.grouped_gemm.grouped_gemm.GroupedGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/grouped_gemm/grouped_gemm.py`, line 93
- `examples.python.CuTeDSL.cute.blackwell.kernel.mixed_input_gemm.grouped_mixed_input_gemm.GroupedMixedInputGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/mixed_input_gemm/grouped_mixed_input_gemm.py`, line 154
- `examples.python.CuTeDSL.cute.blackwell.kernel.mixed_input_gemm.grouped_mixed_input_gemm_acc_scale.GroupedMixedInputGemmAccScaleKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/mixed_input_gemm/grouped_mixed_input_gemm_acc_scale.py`, line 102
- `examples.python.CuTeDSL.cute.blackwell.kernel.mixed_input_gemm.mixed_input_gemm.MixedInputGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/mixed_input_gemm/mixed_input_gemm.py`, line 143
- `examples.python.CuTeDSL.cute.blackwell.kernel.moe.torch_grouped_mm.GroupedGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/moe/torch_grouped_mm.py`, line 63
- `examples.python.CuTeDSL.cute.blackwell.kernel.moe.torch_scaled_grouped_mm.ScaledGroupedGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/moe/torch_scaled_grouped_mm.py`, line 85
- `examples.python.CuTeDSL.cute.blackwell.kernel.rmsnorm.rmsnorm.RMSNormKernel` — class, `examples/python/CuTeDSL/cute/blackwell/kernel/rmsnorm/rmsnorm.py`, line 269
- `examples.python.CuTeDSL.cute.blackwell.tutorial.tutorial_gemm.nvfp4_gemm_0.Sm100BlockScaledDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/tutorial/tutorial_gemm/nvfp4_gemm_0.py`, line 87
- `examples.python.CuTeDSL.cute.blackwell.tutorial.tutorial_gemm.nvfp4_gemm_1.Sm100BlockScaledDenseGemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell/tutorial/tutorial_gemm/nvfp4_gemm_1.py`, line 117
- `examples.python.CuTeDSL.cute.blackwell.tutorial.tutorial_tma.tma_v0.Sm100SimpleCopyKernel` — class, `examples/python/CuTeDSL/cute/blackwell/tutorial/tutorial_tma/tma_v0.py`, line 73
- `examples.python.CuTeDSL.cute.blackwell.tutorial.tutorial_tma.tma_v1.Sm100MatrixTransposeKernelV1` — class, `examples/python/CuTeDSL/cute/blackwell/tutorial/tutorial_tma/tma_v1.py`, line 57
- `examples.python.CuTeDSL.cute.blackwell.tutorial.tutorial_tma.tma_v2.Sm100MatrixTransposeKernelV2` — class, `examples/python/CuTeDSL/cute/blackwell/tutorial/tutorial_tma/tma_v2.py`, line 66
- `examples.python.CuTeDSL.cute.blackwell_geforce.kernel.dense_gemm.dense_gemm.Sm120GemmKernel` — class, `examples/python/CuTeDSL/cute/blackwell_geforce/kernel/dense_gemm/dense_gemm.py`, line 198
- `examples.python.CuTeDSL.cute.hopper.kernel.attention.fmha.HopperFusedMultiHeadAttentionForward` — class, `examples/python/CuTeDSL/cute/hopper/kernel/attention/fmha.py`, line 169
- `examples.python.CuTeDSL.cute.hopper.kernel.cta_norm.cta_norm.CtaNorm` — class, `examples/python/CuTeDSL/cute/hopper/kernel/cta_norm/cta_norm.py`, line 76
- `examples.python.CuTeDSL.cute.hopper.kernel.dense_gemm.dense_gemm.HopperWgmmaGemmKernel` — class, `examples/python/CuTeDSL/cute/hopper/kernel/dense_gemm/dense_gemm.py`, line 202
- `examples.python.CuTeDSL.cute.hopper.kernel.dense_gemm.dense_gemm_fp8_2xacc.HopperFP8WarpSpecialized2xAccGemmKernel` — class, `examples/python/CuTeDSL/cute/hopper/kernel/dense_gemm/dense_gemm_fp8_2xacc.py`, line 203
- `examples.python.CuTeDSL.cute.hopper.kernel.dense_gemm.dense_gemm_persistent.HopperWgmmaGemmPersistentKernel` — class, `examples/python/CuTeDSL/cute/hopper/kernel/dense_gemm/dense_gemm_persistent.py`, line 210
- `examples.python.CuTeDSL.cute.hopper.kernel.grouped_gemm.grouped_gemm.HopperGroupedGemmPersistentKernel` — class, `examples/python/CuTeDSL/cute/hopper/kernel/grouped_gemm/grouped_gemm.py`, line 361
- `examples.python.CuTeDSL.cute_ext.blackwell.dense_block_scaled_gemm.BlockScaledDenseGemmKernel` — class, `examples/python/CuTeDSL/cute_ext/blackwell/dense_block_scaled_gemm.py`, line 50
- `examples.python.CuTeDSL.cute_ext.blackwell.dense_gemm.DenseGemmKernel` — class, `examples/python/CuTeDSL/cute_ext/blackwell/dense_gemm.py`, line 84
- `examples.python.CuTeDSL.cute_ext.blackwell.dense_gemm_cute_pipeline.PersistentDenseGemmKernel` — class, `examples/python/CuTeDSL/cute_ext/blackwell/dense_gemm_cute_pipeline.py`, line 193
- `examples.python.CuTeDSL.cute_ext.blackwell.dense_gemm_ptr_array.DenseGemmPtrArrayKernel` — class, `examples/python/CuTeDSL/cute_ext/blackwell/dense_gemm_ptr_array.py`, line 47
- `examples.python.CuTeDSL.utils.sparse_utils.Compressor` — class, `examples/python/CuTeDSL/utils/sparse_utils.py`, line 62
- `examples.python.CuTeDSL.utils.sparse_utils.SparseEmulation` — class, `examples/python/CuTeDSL/utils/sparse_utils.py`, line 15
- `examples.python.CuTeDSL.utils.sparse_utils.SparseUtils` — class, `examples/python/CuTeDSL/utils/sparse_utils.py`, line 278
