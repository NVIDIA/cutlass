# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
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
Tests for the ``and`` / ``or`` rewrite of the default preprocessor.

The rewrite used to repeat the left operand four times per operator, so a
chain of N operands grew as 4^(N-1) and traced its first operand up to
3^(N-1) times. Each operand now evaluates once, with Python's short-circuit
for plain bools. Everything here runs at trace time, so no GPU is needed.
"""

import ast
import sys
import unittest

import cutlass.cute as cute
from cutlass import Int32
from cutlass.base_dsl.ast_preprocessor import DSLPreprocessor

_calls: list[str] = []
_results: list[object] = []


def _probe(tag: str, value):
    _calls.append(tag)
    return value


def _record(*values):
    _results.append(values)


_EMPTY: list[int] = []
_ITEMS = [1, 2]


@cute.jit
def _chain_2(a, b, c, d, e, f, g, h, i, j):
    return a and b


@cute.jit
def _chain_3(a, b, c, d, e, f, g, h, i, j):
    return a and b and c


@cute.jit
def _chain_6(a, b, c, d, e, f, g, h, i, j):
    return a and b and c and d and e and f


@cute.jit
def _chain_10(a, b, c, d, e, f, g, h, i, j):
    return a and b and c and d and e and f and g and h and i and j


@cute.jit
def _python_bools():
    _record(_probe("a", False) and _probe("b", True))
    _record(_probe("c", True) or _probe("d", False))
    _record(_probe("e", True) and _probe("f", 7))
    _record(_probe("g", False) or _probe("h", True) or _probe("i", False))


@cute.jit
def _long_chain():
    _record(
        _probe("a", True)
        and _probe("b", 1)
        and _probe("c", True)
        and _probe("d", [0])
        and _probe("e", True)
        and _probe("f", "x")
        and _probe("g", False)
        and _probe("h", True)
    )


@cute.jit
def _dynamic(x: Int32, y: Int32):
    if (
        _probe("a", x > 0)
        and _probe("b", y > 0)
        and (_probe("c", x < y) or _probe("d", x == 3))
    ):
        cute.printf("hit\n")
    i = Int32(0)
    while i < x and i < y and i != 7:
        i += 1


@cute.jit
def _scopes():
    limit = 2

    class Config:
        default = _EMPTY or _ITEMS
        picked = [v for v in (_EMPTY or _ITEMS) if v > 0 and v < limit]

    _record(Config.default, Config.picked, [k for k in vars(Config) if "bool_op" in k])
    _record([v for v in (_EMPTY or _ITEMS) for w in (_ITEMS and [v]) if v and w])
    _record((lambda a, b=(0 or 5): a and b)(3), (found := _probe("a", 4)) and found + 1)


class TestBoolOpEvaluateOnce(unittest.TestCase):
    def setUp(self):
        _calls.clear()
        _results.clear()

    def node_count(self, function) -> int:
        preprocessor = DSLPreprocessor(["cutlass"])
        with preprocessor.get_session() as session:
            tree = session.transform(function, dict(vars(sys.modules[__name__])))
        return sum(1 for _ in ast.walk(tree))

    def test_chain_grows_linearly(self):
        per_operand = self.node_count(_chain_3) - self.node_count(_chain_2)
        self.assertEqual(
            self.node_count(_chain_6) - self.node_count(_chain_2), 4 * per_operand
        )
        self.assertEqual(
            self.node_count(_chain_10) - self.node_count(_chain_2), 8 * per_operand
        )

    def test_python_bool_short_circuits(self):
        cute.compile(_python_bools)
        self.assertEqual(_results, [(False,), (True,), (7,), (True,)])
        # "b", "d" and "i" sit behind a short-circuit; nothing runs twice.
        self.assertEqual("".join(_calls), "acefgh")

    def test_long_chain_evaluates_each_operand_once(self):
        cute.compile(_long_chain)
        self.assertEqual(_results, [(False,)])
        self.assertEqual("".join(_calls), "abcdefg")

    def test_dynamic_operands_evaluate_once(self):
        cute.compile(_dynamic, Int32(1), Int32(2))
        self.assertEqual("".join(_calls), "abcd")

    def test_class_body_comprehension_and_lambda(self):
        # and/or in a class body, a comprehension and a lambda: no stray
        # class attribute, and a user ``:=`` on the left still binds.
        cute.compile(_scopes)
        self.assertEqual(
            _results,
            [([1, 2], [1], []), ([1, 2],), (5, 5)],
        )


if __name__ == "__main__":
    unittest.main()
