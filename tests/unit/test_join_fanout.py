from decimal import Decimal
from unittest import TestCase

import pandas as pd

from src.profiling.join_fanout_analysis import compare_joins


class TestFanout(TestCase):
    def test_two_items_and_three_payments(self):
        orders = pd.DataFrame({"order_id": ["A", "B"], "order_status": ["delivered", "canceled"]})
        items = pd.DataFrame({"order_id": ["A", "A", "B"], "price": [Decimal("0.10"), Decimal("0.20"), 9]})
        payments = pd.DataFrame({"order_id": ["A"] * 3, "payment_value": [Decimal("0.15")] * 3})
        report = compare_joins(orders, items, payments)
        self.assertEqual(report.rows.tolist(), [1, 6, 1])
        self.assertEqual(report.revenue.tolist(), list(map(Decimal, ["0.30", "0.90", "0.30"])))
        self.assertEqual(report.payment.tolist(), list(map(Decimal, ["0.45", "0.90", "0.45"])))

    def test_missing_payment_preserves_order(self):
        orders = pd.DataFrame({"order_id": ["A"], "order_status": ["delivered"]})
        items = pd.DataFrame({"order_id": ["A"], "price": [Decimal("5.50")]})
        payments = pd.DataFrame({"order_id": ["B"], "payment_value": [Decimal("2")]})
        report = compare_joins(orders, items, payments)
        self.assertEqual(report.rows.tolist(), [1, 1, 1])
        self.assertTrue(report.payment_error_pct.isna().all())
