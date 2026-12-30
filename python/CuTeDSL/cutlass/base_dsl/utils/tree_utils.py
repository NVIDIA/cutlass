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

from collections.abc import Callable, Iterable, Iterator
from typing import Any, NamedTuple, get_origin, get_type_hints

import dataclasses
import functools
import itertools as it
from types import SimpleNamespace

from ..typing import (
    as_numeric,
    Numeric,
    Constexpr,
    implements_dynamic_expression,
    implements_jit_argument,
)
from ..._mlir_helpers.arith import ArithValue
from ..common import DSLBaseError
from ..._mlir import ir


def _flatten_mlir_values(values: Any) -> list[ir.Value]:
    """
    Flatten a nested dict/list structure of MLIR values into a flat list.
    Local copy to avoid circular imports with dsl.py.
    """
    if values is None:
        return []
    elif isinstance(values, ir.Value):
        return [values]
    elif isinstance(values, dict):
        result = []
        for v in values.values():
            result.extend(_flatten_mlir_values(v))
        return result
    elif isinstance(values, list):
        result = []
        for v in values:
            result.extend(_flatten_mlir_values(v))
        return result
    else:
        return []


def _unflatten_mlir_values(flat_values: Any, template: Any) -> Any:
    """
    Reconstruct a nested dict/list structure from a flat list of MLIR values.
    Local copy to avoid circular imports with dsl.py.
    """
    if not hasattr(flat_values, "__next__"):
        flat_values = iter(flat_values)

    if template is None:
        return None
    elif isinstance(template, ir.Value):
        return next(flat_values)
    elif isinstance(template, dict):
        return {k: _unflatten_mlir_values(flat_values, v) for k, v in template.items()}
    elif isinstance(template, list):
        return [_unflatten_mlir_values(flat_values, v) for v in template]
    else:
        return None


NoneType = type(None)

# =============================================================================
# Tree Utilsß
# =============================================================================


class DSLTreeFlattenError(DSLBaseError):
    """Exception raised when tree flattening fails due to unsupported types."""

    def __init__(self, msg: str, type_str: str):
        super().__init__(msg)
        self.type_str = type_str


def unzip3(
    triples: Iterable[tuple[Any, Any, Any]],
) -> tuple[list[Any], list[Any], list[Any]]:
    """Unzip a sequence of triples into three lists."""
    lst1, lst2, lst3 = [], [], []
    for x1, x2, x3 in triples:
        lst1.append(x1)
        lst2.append(x2)
        lst3.append(x3)
    return lst1, lst2, lst3


def get_fully_qualified_class_name(x: Any) -> str:
    """
    Get the fully qualified class name of an object.

    Args:
        x: Any object

    Returns:
        str: Fully qualified class name in format 'module.class_name'

    Example:
        >>> get_fully_qualified_class_name([1, 2, 3])
        'builtins.list'
    """
    return f"{x.__class__.__module__}.{x.__class__.__qualname__}"


def is_frozen_dataclass(obj_or_cls: Any) -> bool:
    """
    Check if an object or class is a frozen dataclass.

    Args:
        obj_or_cls: Either a dataclass instance or class

    Returns:
        bool: True if the object/class is a dataclass declared with frozen=True,
              False otherwise

    Example:
        >>> from dataclasses import dataclass
        >>> @dataclass(frozen=True)
        ... class Point:
        ...     x: int
        ...     y: int
        >>> is_frozen_dataclass(Point)
        True
        >>> is_frozen_dataclass(Point(1, 2))
        True
    """
    cls = obj_or_cls if isinstance(obj_or_cls, type) else obj_or_cls.__class__

    return (
        dataclasses.is_dataclass(cls)
        and getattr(cls, "__dataclass_params__", None) is not None
        and cls.__dataclass_params__.frozen  # type: ignore[attr-defined]
    )


def is_namedtuple_instance(x: Any) -> bool:
    """
    Check if an object is an instance of a :class:`typing.NamedTuple` subclass.

    Args:
        x: Any object to check

    Returns:
        bool: True if *x* is a NamedTuple instance, False otherwise
    """
    t = type(x)
    return (
        issubclass(t, tuple) and hasattr(t, "_fields") and isinstance(t._fields, tuple)
    )


@functools.lru_cache(maxsize=None)
def _resolved_type_hints(cls: type) -> dict:
    """Resolve a dataclass's annotations, including PEP 563 string forms.

    Cached per class -- ``get_type_hints`` walks the MRO and the defining
    module's globals, too costly to repeat on every flatten / adapt call.
    Returns ``{}`` if resolution fails (e.g. an unresolvable forward
    reference), so callers fall back to the raw annotation.
    """
    try:
        return get_type_hints(cls)
    except Exception:
        return {}


def is_constexpr_field(field: dataclasses.Field, owner: Any = None) -> bool:
    """Check if a dataclass field is annotated ``Constexpr`` / ``Constexpr[T]``.

    Under ``from __future__ import annotations`` (PEP 563) ``field.type`` is a
    string (e.g. ``"Constexpr[int]"``); pass ``owner`` -- the dataclass type or
    an instance of it -- so the annotation is resolved via ``get_type_hints``
    before the check. Without ``owner`` only already-resolved annotations are
    recognized (a stringized one is otherwise misread as non-constexpr, which
    silently keeps a constexpr field as a runtime argument).
    """
    annotation = field.type
    if isinstance(annotation, str) and owner is not None:
        cls = owner if isinstance(owner, type) else type(owner)
        annotation = _resolved_type_hints(cls).get(field.name, annotation)
    return annotation is Constexpr or get_origin(annotation) is Constexpr


# =============================================================================
# PyTreeDef
# =============================================================================


class NodeType(NamedTuple):
    """
    Represents a node in a pytree structure.

    Attributes:
        name: String representation of the node type
        to_iterable: Function to convert node to iterable form
        from_iterable: Function to reconstruct node from iterable form
    """

    name: str
    to_iterable: Callable
    from_iterable: Callable


class PyTreeDef(NamedTuple):
    """
    Represents the structure definition of a pytree.

    Attributes:
        node_type: The type of this node
        node_metadata: SimpleNamespace metadata associated with this node
        child_treedefs: Tuple of child tree definitions
    """

    node_type: NodeType
    node_metadata: SimpleNamespace
    child_treedefs: tuple["PyTreeDef", ...]


@dataclasses.dataclass(frozen=True)
class Leaf:
    """
    Represents a leaf node in a pytree structure.

    Attributes:
        is_numeric: Whether this leaf contains a `Numeric` value
        is_none: Whether this leaf represents None
        node_metadata: SimpleNamespace metadata associated with this leaf
        ir_type_str: String representation of the IR type
    """

    is_numeric: bool = False
    is_none: bool = False
    node_metadata: SimpleNamespace | None = None
    ir_type_str: str | None = None


# =============================================================================
# Default to_iterable and from_iterable
# =============================================================================


def extract_dataclass_members(x: Any) -> tuple[list[str], list[Any], list[str]]:
    """
    Extract non-method, non-function attributes from a dataclass instance.

    Args:
        x: A dataclass instance

    Returns:
        tuple: (field_names, field_values, constexpr_fields) lists
    """
    fields = [field.name for field in dataclasses.fields(x)]

    # If the dataclass has extra fields, raise an error
    for k in getattr(x, "__dict__", {}):
        if k not in fields:
            raise DSLTreeFlattenError(
                f"`{x}` has extra field `{k}`",
                type_str=get_fully_qualified_class_name(x),
            )

    if not fields:
        return [], [], []

    # record constexpr fields
    members = []
    constexpr_fields = []
    for field in dataclasses.fields(x):
        if is_constexpr_field(field, x):
            constexpr_fields.append(field.name)
            fields.remove(field.name)
            v = getattr(x, field.name)
            if implements_dynamic_expression(v):
                raise DSLTreeFlattenError(
                    f"`{x}` has dynamic expression field `{field.name}` with a Constexpr type annotation `{field.type}`",
                    type_str=get_fully_qualified_class_name(x),
                )
        else:
            members.append(getattr(x, field.name))

    return fields, members, constexpr_fields


def default_dataclass_to_iterable(x: Any) -> tuple[SimpleNamespace, list[Any]]:
    """
    Convert a dataclass instance to iterable form for tree flattening.

    Extracts all non-method, non-function attributes that don't start with '__'
    and returns them along with metadata about the dataclass.

    Args:
        x: A dataclass instance

    Returns:
        tuple: (metadata, members) where metadata contains type info and field names,
               and members is the list of attribute values
    """
    fields, members, constexpr_fields = extract_dataclass_members(x)

    metadata = SimpleNamespace(
        type_str=get_fully_qualified_class_name(x),
        fields=fields,
        constexpr_fields=constexpr_fields,
        original_obj=x,
    )
    return metadata, members


def set_dataclass_attributes(
    instance: Any,
    fields: list[str],
    values: Iterable[Any],
    is_frozen: bool,
    constexpr_fields: list[str],
) -> Any:
    """
    Set attributes on a dataclass instance.

    Args:
        instance: The dataclass instance
        fields: List of field names
        values: Iterable of field values
        is_frozen: Whether the dataclass is frozen

    Returns:
        The instance with attributes set
    """
    if not fields:
        return instance

    if is_frozen:
        # Rebuild already computed fields without replaying __init__ or
        # __post_init__. replace() also rejects init=False fields and may
        # require InitVar arguments that are not stored on the instance.
        rebuilt = object.__new__(type(instance))
        for field, value in zip(fields, values):
            object.__setattr__(rebuilt, field, value)
        for field in constexpr_fields:
            object.__setattr__(rebuilt, field, getattr(instance, field))
        return rebuilt
    else:
        for field, value in zip(fields, values):
            setattr(instance, field, value)

    return instance


def default_dataclass_from_iterable(
    metadata: SimpleNamespace, children: Iterable[Any]
) -> Any:
    """
    Reconstruct a dataclass instance from iterable form.

    Handles both regular and frozen dataclasses appropriately.

    Args:
        metadata: Metadata containing type information and field names
        children: Iterable of attribute values to reconstruct the instance

    Returns:
        The reconstructed dataclass instance
    """
    instance = metadata.original_obj
    is_frozen = is_frozen_dataclass(instance)

    return set_dataclass_attributes(
        instance, metadata.fields, children, is_frozen, metadata.constexpr_fields
    )


def namedtuple_to_iterable(x: Any) -> tuple[SimpleNamespace, list[Any]]:
    """
    Convert a :class:`typing.NamedTuple` instance to iterable form.

    Args:
        x: A NamedTuple instance

    Returns:
        tuple: (metadata, field_values) where metadata stores the field names
               and original object for later reconstruction
    """
    fields = list(type(x)._fields)
    return (
        SimpleNamespace(
            type_str=get_fully_qualified_class_name(x),
            fields=fields,
            original_obj=x,
        ),
        list(x),
    )


def namedtuple_from_iterable(metadata: SimpleNamespace, children: Iterable[Any]) -> Any:
    """
    Reconstruct a :class:`typing.NamedTuple` instance from iterable form.

    Args:
        metadata: Metadata produced by :func:`namedtuple_to_iterable`
        children: Iterable of reconstructed field values

    Returns:
        A new NamedTuple instance of the original type
    """
    return type(metadata.original_obj)(*children)


def dynamic_expression_to_iterable(x: Any) -> tuple[SimpleNamespace, list[Any] | None]:
    """
    Convert a dynamic expression to iterable form.

    Uses the object's `__extract_mlir_values__` method to extract MLIR values.

    Args:
        x: A dynamic expression object

    Returns:
        tuple: (metadata, mlir_values) where metadata marks this as a dynamic expression
               and mlir_values are the extracted MLIR values
    """
    extracted = x.__extract_mlir_values__()
    if extracted is None:
        # Preserve None so the caller's "children is None" check still triggers
        # DSLTreeFlattenError for types whose __extract_mlir_values__ returns None
        # (e.g. runtime._Pointer inheriting an unimplemented ABC stub).
        return (
            SimpleNamespace(is_dynamic_expression=1, original_obj=x, template=None),
            None,
        )

    flattened = _flatten_mlir_values(extracted)
    if not flattened and extracted:
        # extracted is non-empty but flatten produced nothing -- this means
        # __extract_mlir_values__ returned non-ir.Value items (e.g. Python ints
        # before they are promoted to MLIR values).  Fall back to passing the raw
        # values as children, which preserves the old (pre-flatten) behavior and
        # lets _tree_flatten raise DSLTreeFlattenError for unsupported types.
        return (
            SimpleNamespace(is_dynamic_expression=1, original_obj=x, template=None),
            extracted,
        )

    return (
        SimpleNamespace(is_dynamic_expression=1, original_obj=x, template=extracted),
        flattened,
    )


def dynamic_expression_from_iterable(
    metadata: SimpleNamespace, children: Iterable[Any]
) -> Any:
    """
    Reconstruct a dynamic expression from iterable form.

    Uses the object's `__new_from_mlir_values__` method to reconstruct from MLIR values.

    Args:
        metadata: Metadata containing the original object
        children: Iterable of MLIR values to reconstruct from

    Returns:
        The reconstructed dynamic expression object
    """
    children_list = list(children)
    # If we have a template, unflatten the values back to the original structure
    if hasattr(metadata, "template") and metadata.template is not None:
        values = _unflatten_mlir_values(children_list, metadata.template)
    else:
        values = children_list
    rebuilt = metadata.original_obj.__new_from_mlir_values__(values)
    # The pytree unflatten bypasses ``new_from_mlir_values``: re-root the rebuilt
    # node's place at the template's owner token here too (tables only; the
    # token table pins non-weakrefable keys itself, so adoption cannot raise
    # for any admitted object).
    from ..pyir_runtime import _pyir_adopt_rebuilt_owner_token

    _pyir_adopt_rebuilt_owner_token(metadata.original_obj, rebuilt)
    return rebuilt


def default_dict_to_iterable(x: Any) -> tuple[SimpleNamespace, list[Any]]:
    """
    Convert a dict to iterable form.
    """
    if isinstance(x, SimpleNamespace):
        keys = list(x.__dict__.keys())
        values = list(x.__dict__.values())
    else:
        keys = list(x.keys())
        values = list(x.values())

    return (
        SimpleNamespace(
            type_str=get_fully_qualified_class_name(x), original_obj=x, fields=keys
        ),
        values,
    )


def default_dict_from_iterable(
    metadata: SimpleNamespace, children: Iterable[Any]
) -> Any:
    """
    Reconstruct a dict from iterable form.
    """
    instance = metadata.original_obj
    fields = metadata.fields
    is_simple_namespace = isinstance(instance, SimpleNamespace)

    for k, v in zip(fields, children):
        if is_simple_namespace:
            setattr(instance, k, v)
        else:
            instance[k] = v

    return instance


# =============================================================================
# Register pytree nodes
# =============================================================================

_node_types: dict[type, NodeType] = {}


def register_pytree_node(ty: type, to_iter: Callable, from_iter: Callable) -> NodeType:
    """
    Register a new node type for pytree operations.

    Args:
        ty: The type to register
        to_iter: Function to convert instances of this type to iterable form
        from_iter: Function to reconstruct instances of this type from iterable form

    Returns:
        NodeType: The created NodeType instance
    """
    nt = NodeType(str(ty), to_iter, from_iter)
    _node_types[ty] = nt
    return nt


def register_default_node_types() -> None:
    """Register default node types for pytree operations."""
    default_registrations = [
        (
            tuple,
            lambda t: (SimpleNamespace(length=len(t)), list(t)),
            lambda _, xs: tuple(xs),
        ),
        (
            list,
            lambda l: (SimpleNamespace(length=len(l)), list(l)),
            lambda _, xs: list(xs),
        ),
        (
            dict,
            default_dict_to_iterable,
            default_dict_from_iterable,
        ),
        (
            SimpleNamespace,
            default_dict_to_iterable,
            default_dict_from_iterable,
        ),
    ]

    for ty, to_iter, from_iter in default_registrations:
        register_pytree_node(ty, to_iter, from_iter)


# Initialize default registrations
register_default_node_types()


# =============================================================================
# tree_flatten and tree_unflatten
# =============================================================================

"""
Behavior of tree_flatten and tree_unflatten, for example:

```python
    a = (1, 2, 3)
    b = MyClass(a=1, b =[1,2,3])
```

yields the following tree:

```python
    tree_a = PyTreeDef(type = 'tuple',
                       metadata = {length = 3},
                       children = [
                           Leaf(type = int),
                           Leaf(type = int),
                           Leaf(type = int),
                       ],
                       )
    flattened_a = [1, 2, 3]
    tree_b = PyTreeDef(type = 'MyClass',
                       metadata = {fields = ['a','b']},
                       children = [
                           PyTreeDef(type = `list`,
                                     metadata = {length = 3},
                                     children = [
                                          Leaf(type=`int`),
                                          Leaf(type=`int`),
                                          Leaf(type=`int`),
                                     ],
                           ),
                           Leaf(type=int),
                       ],
                       )
    flattened_b = [1, 1, 2, 3]
```

Passing the flattened values and PyTreeDef to tree_unflatten to reconstruct the original structure.

``` python
    unflattened_a = tree_unflatten(tree_a, flattened_a)
    unflattened_b = tree_unflatten(tree_b, flattened_b)
```

yields the following structure:

``` python
    unflattened_a = (1, 2, 3)
    unflattened_b = MyClass(a=1, b =[1,2,3])
```

unflattened_a should be structurally identical to a, and unflattened_b should be structurally identical to b.

"""


def tree_flatten(
    x: Any, return_ir_values: bool = True
) -> tuple[list[Any], list[ir.Attribute], PyTreeDef | Leaf]:
    """
    Flatten a nested structure into a flat list of values and a tree definition.

    This function recursively traverses nested data structures (trees) and
    flattens them into a linear list of leaf values, while preserving the
    structure information in a PyTreeDef.

    Args:
        x: The nested structure to flatten
        return_ir_values: Whether to return ir.Values instead of original values
    Returns:
        tuple: (flat_values, flat_attributes, treedef) where flat_values is a list of leaf values
               and flat_attributes is a list of attributes for the leaf values
               and treedef is the tree structure definition

    Raises:
        DSLTreeFlattenError: If the structure contains unsupported types

    Example:
        >>> tree_flatten([1, [2, 3], 4])
        ([1, 2, 3, 4], PyTreeDef(...))
    """
    children_iter, child_attrs_iter, treedef = _tree_flatten(x, return_ir_values)
    return list(children_iter), list[ir.Attribute](child_attrs_iter), treedef


def get_registered_node_types_or_insert(x: Any) -> NodeType | None:
    """
    Get the registered node type for an object, registering it if necessary.

    This function checks if a type is already registered for pytree operations.
    If not, it automatically registers the type based on its characteristics:
    - Dynamic expressions get registered with dynamic expression handlers
    - Dataclasses get registered with default dataclass handlers

    Args:
        x: The object to get or register a node type for

    Returns:
        NodeType or None: The registered node type, or None if the type
                         cannot be registered
    """
    node_type = _node_types.get(type(x))
    if node_type:
        return node_type
    elif implements_dynamic_expression(x):
        # If a class implements DynamicExpression protocol, register it before default dataclass one
        return register_pytree_node(
            type(x), dynamic_expression_to_iterable, dynamic_expression_from_iterable
        )
    elif is_namedtuple_instance(x):
        # NamedTuples are pytree containers: flatten to field values, rebuild via constructor.
        # Checked before dataclass because NamedTuples are tuples, not dataclasses.
        return register_pytree_node(
            type(x), namedtuple_to_iterable, namedtuple_from_iterable
        )
    elif dataclasses.is_dataclass(x):
        return register_pytree_node(
            type(x), default_dataclass_to_iterable, default_dataclass_from_iterable
        )
    else:
        return None


def create_leaf_for_value(
    x: Any = None,
    is_numeric: bool = False,
    is_none: bool = False,
    node_metadata: SimpleNamespace | None = None,
    ir_type_str: str | None = None,
) -> Leaf:
    """
    Create a Leaf node for a given value.

    Args:
        x: The value to create a leaf for
        is_numeric: Whether this is a numeric value
        is_none: Whether this represents None
        node_metadata: Optional metadata
        ir_type_str: Optional IR type string

    Returns:
        Leaf: The created leaf node
    """
    return Leaf(
        is_numeric=is_numeric,
        is_none=is_none,
        node_metadata=node_metadata,
        ir_type_str=ir_type_str or (str(x.type) if hasattr(x, "type") else None),
    )


def _tree_flatten(
    x: Any,
    return_ir_values: bool = True,
) -> tuple[Iterable[Any], Iterable[ir.Attribute], PyTreeDef | Leaf]:
    """
    Internal function to flatten a tree structure.

    This is the core implementation of tree flattening that handles different
    types of objects including None, ArithValue, ir.Value, Numeric types,
    and registered pytree node types.

    Args:
        x: The object to flatten
        return_ir_values: Whether to return ir.Value instead of original values

    Returns:
        tuple: (flattened_values, flattened_attributes, treedef) where flattened_values is an iterable
               of leaf values, flattened_attributes is an iterable of leaf attributes
               and treedef is the tree structure

    Raises:
        DSLTreeFlattenError: If the object type is not supported
    """
    if x is None:
        return [], [], create_leaf_for_value(x, is_none=True)

    elif isinstance(x, ArithValue) and implements_dynamic_expression(x):
        v = (
            _flatten_mlir_values(x.__extract_mlir_values__())
            if return_ir_values
            else [x]
        )
        a = (
            [ir.DictAttr.get({})]
            if not hasattr(x, "__extract_mlir_attributes__")
            else x.__extract_mlir_attributes__()
        )
        return (
            v,
            a,
            create_leaf_for_value(
                x,
                node_metadata=SimpleNamespace(is_dynamic_expression=1, original_obj=x),
                ir_type_str=str(x.type),
            ),
        )

    elif isinstance(x, ArithValue):
        return [x], [ir.DictAttr.get({})], create_leaf_for_value(x, is_numeric=True)

    elif isinstance(x, type) and implements_dynamic_expression(x, partial=True):
        # A class (e.g. a dtype such as cutlass.Float32) has the protocol
        # methods as unbound functions: it is not a dynamic value.
        raise DSLTreeFlattenError(
            f"`{x.__name__}` is a type, not a value",
            get_fully_qualified_class_name(x),
        )

    elif (
        implements_dynamic_expression(x)
        and implements_jit_argument(x)
        and x.__extract_mlir_values__() is None
    ):
        if return_ir_values:
            raise DSLTreeFlattenError(
                "Flatten Error: children is None",
                get_fully_qualified_class_name(x),
            )
        return (
            [x],
            [ir.DictAttr.get({})],
            create_leaf_for_value(
                x,
                node_metadata=SimpleNamespace(is_dynamic_expression=1, original_obj=x),
                ir_type_str="unknown",
            ),
        )

    elif implements_dynamic_expression(x) and isinstance(x, ir.Value):
        # Only for ir.Value subclasses. Check before plain ir.Value
        # so they are unflattened via __new_from_mlir_values__. Other dynamic
        # expressions (e.g. TmemAllocator with 2 values) use the registered/node path.
        extracted = x.__extract_mlir_values__()
        if extracted is None:
            if return_ir_values:
                raise DSLTreeFlattenError(
                    "Flatten Error: children is None",
                    get_fully_qualified_class_name(x),
                )
            return (
                [x],
                [ir.DictAttr.get({})],
                create_leaf_for_value(
                    x,
                    node_metadata=SimpleNamespace(
                        is_dynamic_expression=1, original_obj=x
                    ),
                    ir_type_str="unknown",
                ),
            )
        v = _flatten_mlir_values(extracted)
        a = (
            [ir.DictAttr.get({})]
            if not hasattr(x, "__extract_mlir_attributes__")
            else x.__extract_mlir_attributes__()
        )
        return (
            v,
            a,
            create_leaf_for_value(
                x,
                node_metadata=SimpleNamespace(is_dynamic_expression=1, original_obj=x),
                ir_type_str=str(v[0].type) if v else "unknown",
            ),
        )

    elif isinstance(x, ir.Value):
        return [x], [ir.DictAttr.get({})], create_leaf_for_value(x)

    elif isinstance(x, Numeric):
        v = (
            _flatten_mlir_values(x.__extract_mlir_values__())  # type: ignore[attr-defined]
            if return_ir_values
            else [x]
        )
        a = (
            [ir.DictAttr.get({})]
            if not hasattr(x, "__extract_mlir_attributes__")
            else x.__extract_mlir_attributes__()
        )
        return (
            v,
            a,
            create_leaf_for_value(
                x,
                node_metadata=SimpleNamespace(is_dynamic_expression=1, original_obj=x),
                ir_type_str=str(type(x).mlir_type),
            ),
        )

    else:
        # Transparency protocol (F-TRANSPARENT): an observation wrapper that
        # declares its plain counterpart flattens AS its plain value -- the
        # wrapper type is a host-trace artifact and never crosses a boundary.
        # Protocol dispatch by getattr: no wrapper-class imports here.
        if getattr(type(x), "__pyir_plain_type__", None) is not None:
            return _tree_flatten(x.__pyir_plain_view__(), return_ir_values)
        node_type = get_registered_node_types_or_insert(x)
        if node_type:
            node_metadata, children = node_type.to_iterable(x)
            if children is None:
                # Flatten should not return None, it should return an empty list for real empty cases
                raise DSLTreeFlattenError(
                    "Flatten Error: children is None", get_fully_qualified_class_name(x)
                )
            children_flat, child_attrs_flat, child_trees = unzip3(
                map(lambda child: _tree_flatten(child, return_ir_values), children)
            )
            flattened = it.chain.from_iterable(children_flat)

            if hasattr(x, "__extract_mlir_attributes__"):
                # If x has extract mlir attributes it overrides the child's default attributes
                child_attrs_flat = [x.__extract_mlir_attributes__()]
            child_attrs_flattened = it.chain.from_iterable(child_attrs_flat)
            return (
                flattened,
                child_attrs_flattened,
                PyTreeDef(node_type, node_metadata, tuple(child_trees)),
            )

        # Try to convert to numeric
        try:
            numeric = as_numeric(x)
            return (
                [numeric.ir_value() if return_ir_values else x],
                [ir.DictAttr.get({})],
                create_leaf_for_value(
                    is_numeric=True, ir_type_str=str(type(numeric).mlir_type)
                ),
            )
        except Exception:
            raise DSLTreeFlattenError(
                "Flatten Error", get_fully_qualified_class_name(x)
            )


def tree_unflatten(treedef: PyTreeDef, xs: list[Any]) -> Any:
    """
    Reconstruct a nested structure from a flat list of values and tree definition.

    This is the inverse operation of tree_flatten. It takes the flattened
    values and the tree structure definition to reconstruct the original
    nested structure.

    Args:
        treedef: The tree structure definition from tree_flatten
        xs: List of flat values to reconstruct from

    Returns:
        The reconstructed nested structure

    Example:
        >>> flat_values, _, treedef = tree_flatten([1, [2, 3], 4])
        >>> tree_unflatten(treedef, flat_values)
        [1, [2, 3], 4]
    """
    return _tree_unflatten(treedef, iter(xs))


def _tree_unflatten(treedef: PyTreeDef | Leaf, xs: Iterator[Any]) -> Any:
    """
    Internal function to reconstruct a tree structure.

    This is the core implementation of tree unflattening that handles
    different types of tree definitions including Leaf nodes and PyTreeDef nodes.

    Args:
        treedef: The tree structure definition
        xs: Iterator of flat values to reconstruct from

    Returns:
        The reconstructed object
    """
    if isinstance(treedef, Leaf):
        if getattr(treedef, "is_none", False):
            return None
        metadata = getattr(treedef, "node_metadata", None)
        if metadata and getattr(metadata, "is_dynamic_expression", False):
            rebuilt = metadata.original_obj.__new_from_mlir_values__([next(xs)])
            # Pytree-leaf reconstruction of a dynamic-expression node: re-root
            # its place at the template token (guarded, token tables only).
            try:
                from ..pyir_runtime import _pyir_adopt_rebuilt_owner_token

                _pyir_adopt_rebuilt_owner_token(metadata.original_obj, rebuilt)
            except Exception:
                pass
            return rebuilt
        if getattr(treedef, "is_numeric", False):
            return as_numeric(next(xs))
        return next(xs)
    elif isinstance(treedef, PyTreeDef):
        children = (_tree_unflatten(t, xs) for t in treedef.child_treedefs)
        return treedef.node_type.from_iterable(treedef.node_metadata, children)


def _check_tree_equal(lhs: PyTreeDef | Leaf, rhs: PyTreeDef | Leaf) -> bool:
    """
    Check if two tree definitions are structurally equal.

    This is a helper function for check_tree_equal that recursively compares
    tree structures.

    Args:
        lhs: Left tree definition (PyTreeDef or Leaf)
        rhs: Right tree definition (PyTreeDef or Leaf)

    Returns:
        bool: True if the trees are structurally equal, False otherwise
    """
    if isinstance(lhs, Leaf) and isinstance(rhs, Leaf):
        return lhs.is_none == rhs.is_none and lhs.ir_type_str == rhs.ir_type_str

    elif isinstance(lhs, PyTreeDef) and isinstance(rhs, PyTreeDef):
        lhs_metadata = lhs.node_metadata
        rhs_metadata = rhs.node_metadata

        lhs_fields = getattr(lhs_metadata, "fields", [])
        rhs_fields = getattr(rhs_metadata, "fields", [])
        lhs_constexpr_fields = getattr(lhs_metadata, "constexpr_fields", [])
        rhs_constexpr_fields = getattr(rhs_metadata, "constexpr_fields", [])

        return (
            lhs.node_type == rhs.node_type
            and lhs_fields == rhs_fields
            and lhs_constexpr_fields == rhs_constexpr_fields
            and len(lhs.child_treedefs) == len(rhs.child_treedefs)
            and all(map(_check_tree_equal, lhs.child_treedefs, rhs.child_treedefs))
        )

    else:
        return False


def _tree_value_description(tree: PyTreeDef | Leaf) -> str:
    """Format a tree node or leaf for structure-change diagnostics.

    Leaves report ``None``, an IR type, or a scalar value. Lists and tuples
    report their arity, while metadata-backed containers report their type and
    fields when available.
    """
    if isinstance(tree, Leaf):
        if tree.is_none:
            return "`None`"
        if tree.ir_type_str:
            return f"type `{tree.ir_type_str}`"
        return "a scalar value"

    node_name = tree.node_type.name
    child_count = len(tree.child_treedefs)
    if node_name == str(list):
        noun = "item" if child_count == 1 else "items"
        return f"`list` with {child_count} {noun}"
    if node_name == str(tuple):
        noun = "item" if child_count == 1 else "items"
        return f"`tuple` with {child_count} {noun}"

    metadata = tree.node_metadata
    type_str = getattr(metadata, "type_str", None)
    if type_str:
        type_name = type_str.rsplit(".", 1)[-1]
        fields = getattr(metadata, "fields", [])
        if fields:
            return f"`{type_name}` with fields {fields!r}"
        return f"`{type_name}`"

    noun = "part" if child_count == 1 else "parts"
    return f"`{node_name}` with {child_count} {noun}"


def _tree_child_path(tree: PyTreeDef, path: str, index: int) -> str:
    """Build a child path from a named field or positional index.

    Structured fields use attribute notation, dictionary fields use key
    notation, and nodes without named fields use positional notation.
    """
    metadata = tree.node_metadata
    fields = getattr(metadata, "fields", [])
    if index < len(fields):
        field = fields[index]
        original_obj = getattr(metadata, "original_obj", None)
        if isinstance(original_obj, dict):
            return f"{path}[{field!r}]"
        return f"{path}.{field}"
    return f"{path}[{index}]"


def describe_tree_difference(
    lhs: PyTreeDef | Leaf,
    rhs: PyTreeDef | Leaf,
    path: str,
) -> str:
    """Describe the first deterministic structural difference between two trees.

    The returned fragment is suitable for a diagnostic detail, for example
    ``"`state.pending` changed from `None` to type `i32`"``. An empty string
    means the trees have the same structure.
    """
    if _check_tree_equal(lhs, rhs):
        return ""

    if isinstance(lhs, Leaf) or isinstance(rhs, Leaf):
        return (
            f"`{path}` changed from {_tree_value_description(lhs)} "
            f"to {_tree_value_description(rhs)}"
        )

    if lhs.node_type != rhs.node_type:
        return (
            f"`{path}` changed from {_tree_value_description(lhs)} "
            f"to {_tree_value_description(rhs)}"
        )

    lhs_metadata = lhs.node_metadata
    rhs_metadata = rhs.node_metadata
    lhs_fields = getattr(lhs_metadata, "fields", [])
    rhs_fields = getattr(rhs_metadata, "fields", [])
    lhs_constexpr_fields = getattr(lhs_metadata, "constexpr_fields", [])
    rhs_constexpr_fields = getattr(rhs_metadata, "constexpr_fields", [])
    if (
        lhs_fields != rhs_fields
        or lhs_constexpr_fields != rhs_constexpr_fields
        or len(lhs.child_treedefs) != len(rhs.child_treedefs)
    ):
        return (
            f"`{path}` changed from {_tree_value_description(lhs)} "
            f"to {_tree_value_description(rhs)}"
        )

    for index, (lhs_child, rhs_child) in enumerate(
        zip(lhs.child_treedefs, rhs.child_treedefs)
    ):
        if _check_tree_equal(lhs_child, rhs_child):
            continue
        child_path = _tree_child_path(lhs, path, index)
        return describe_tree_difference(lhs_child, rhs_child, child_path)

    return (
        f"`{path}` changed from {_tree_value_description(lhs)} "
        f"to {_tree_value_description(rhs)}"
    )


def check_tree_equal(lhs: PyTreeDef, rhs: PyTreeDef) -> int:
    """
    Check if two tree definitions are equal and return the index of first difference.

    This function compares two tree definitions and returns the index of the
    first child that differs, or -1 if they are completely equal.

    Args:
        lhs: Left tree definition
        rhs: Right tree definition

    Returns:
        int: Index of the first differing child, or -1 if trees are equal

    Example:
        >>> treedef1 = tree_flatten([1, [2, 3]])[2]
        >>> treedef2 = tree_flatten([1, [2, 4]])[2]
        >>> check_tree_equal(treedef1, treedef2)
        1  # The second child differs
    """
    assert len(lhs.child_treedefs) == len(rhs.child_treedefs)

    def find_first_difference(
        index_and_pair: tuple[int, tuple[PyTreeDef, PyTreeDef]],
    ) -> int:
        index, (l, r) = index_and_pair
        return index if not _check_tree_equal(l, r) else -1

    differences = map(
        find_first_difference, enumerate(zip(lhs.child_treedefs, rhs.child_treedefs))
    )
    return next((diff for diff in differences if diff != -1), -1)
