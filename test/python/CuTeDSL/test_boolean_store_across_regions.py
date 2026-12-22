"""
Unit tests for storing one Boolean value into Boolean tensors from several
regions.

Storing a Boolean widens its i1 value to i8. The widened value must be
emitted at each store: a value cached on the Python object by a store inside
one `scf.if` / loop body does not dominate a later store outside that body
("operand #2 does not dominate this use").
"""

import unittest

import cutlass
import cutlass.cute as cute
from cutlass import Boolean, Int32


class TestBooleanStoreAcrossRegions(unittest.TestCase):
    def test_store_in_if_then_after(self):
        @cute.jit
        def f(n: Int32):
            ok = n < 3
            t = cute.make_rmem_tensor(1, Boolean)
            if n < 2:
                t[0] = ok
            t[0] = ok

        cute.compile(f, Int32(0))

    def test_store_in_sibling_ifs(self):
        @cute.jit
        def f(n: Int32):
            ok = n < 3
            t = cute.make_rmem_tensor(1, Boolean)
            if n < 2:
                t[0] = ok
            if n < 1:
                t[0] = ok

        cute.compile(f, Int32(0))

    def test_store_in_loop_then_after(self):
        @cute.jit
        def f(n: Int32):
            ok = n < 3
            t = cute.make_rmem_tensor(1, Boolean)
            for i in cutlass.range(n):
                t[0] = ok
            t[0] = ok

        cute.compile(f, Int32(0))

    def test_store_twice_in_one_region(self):
        @cute.jit
        def f(n: Int32):
            ok = n < 3
            t = cute.make_rmem_tensor(1, Boolean)
            t[0] = ok
            t[0] = ok

        cute.compile(f, Int32(0))

    def test_tensor_ssa_store_in_if_then_after(self):
        @cute.jit
        def f(n: Int32):
            x = cute.make_rmem_tensor(4, Int32)
            x.fill(n)
            ok = x.load() < 3
            t = cute.make_rmem_tensor(4, Boolean)
            if n < 2:
                t.store(ok)
            t.store(ok)

        cute.compile(f, Int32(0))


if __name__ == "__main__":
    unittest.main()
