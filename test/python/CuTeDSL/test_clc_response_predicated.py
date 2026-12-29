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

"""Unit test for predicating clc_response's CTA-ID queries on cancel success."""

from contextlib import contextmanager
import unittest
from unittest import mock

from cutlass.cute.arch import clc


class TestClcResponsePredicated(unittest.TestCase):
    def test_coordinate_queries_only_in_then_block(self):
        # No GPU needed: the test checks which insertion point each
        # clusterlaunchcontrol.query.cancel op is emitted at.
        cond = object()
        then_block = object()
        else_block = object()
        query_results = {
            "is_canceled": cond,
            "get_first_cta_id_x": object(),
            "get_first_cta_id_y": object(),
            "get_first_cta_id_z": object(),
        }
        emitted = []
        current_ip = None

        @contextmanager
        def insertion_point(ip):
            nonlocal current_ip
            previous = current_ip
            current_ip = ip
            try:
                yield
            finally:
                current_ip = previous

        class FakeIfOp:
            def __init__(self, pred, *, results_, has_else, loc=None, ip=None):
                self.pred = pred
                self.results_ = results_
                self.has_else = has_else
                self.then_block = then_block
                self.else_block = else_block
                self.results = tuple(object() for _ in results_)

        def fake_query(query_type, try_cancel_response, loc=None, ip=None):
            emitted.append((query_type, current_ip))
            return query_results[query_type]

        fake_scf = mock.MagicMock()
        fake_scf.IfOp.side_effect = FakeIfOp

        fake_result_addr = mock.MagicMock()
        fake_tensor = mock.MagicMock()
        fake_tensor.load.return_value.ir_value.return_value = object()
        fake_cute = mock.MagicMock()
        fake_cute.recast_ptr.return_value = fake_result_addr
        fake_cute.make_tensor.return_value = fake_tensor
        fake_cute.make_layout.return_value = object()

        with mock.patch.object(clc, "ir") as fake_ir:
            with mock.patch.object(clc, "scf", fake_scf):
                with mock.patch.object(clc, "arith") as fake_arith:
                    with mock.patch.object(clc, "vector") as fake_vector:
                        with mock.patch.object(clc, "_nvvm") as fake_nvvm:
                            with mock.patch.object(clc, "Int32") as fake_int32:
                                fake_ir.InsertionPoint.side_effect = insertion_point
                                fake_ir.IntegerType.get_signless.return_value = "i32"
                                fake_nvvm.clusterlaunchcontrol_query_cancel.side_effect = fake_query
                                fake_vector.extract.return_value = object()
                                fake_arith.ConstantOp.return_value.result = object()
                                fake_int32.side_effect = lambda value: ("Int32", value)
                                with mock.patch.dict(
                                    "sys.modules", {"cutlass.cute": fake_cute}
                                ):
                                    clc.clc_response.python_func(fake_result_addr)

        fake_scf.IfOp.assert_called_once()
        kwargs = fake_scf.IfOp.call_args.kwargs
        self.assertIs(fake_scf.IfOp.call_args.args[0], cond)
        self.assertEqual(kwargs["results_"], ["i32", "i32", "i32"])
        self.assertTrue(kwargs["has_else"])

        self.assertEqual(
            emitted,
            [
                ("is_canceled", None),
                ("get_first_cta_id_x", then_block),
                ("get_first_cta_id_y", then_block),
                ("get_first_cta_id_z", then_block),
            ],
        )
        self.assertEqual(fake_scf.yield_.call_count, 2)
        fake_scf.yield_.assert_any_call(
            [
                query_results["get_first_cta_id_x"],
                query_results["get_first_cta_id_y"],
                query_results["get_first_cta_id_z"],
            ],
            loc=None,
        )
        fake_scf.yield_.assert_any_call(
            [fake_arith.ConstantOp.return_value.result] * 3, loc=None
        )


if __name__ == "__main__":
    unittest.main()
