from decimal import Decimal
from unittest import TestCase

import pandas as pd

from src.profiling.order_coverage import summarize_coverage


class CoverageTests(TestCase):
    def test_repeated_children_and_missing_payment(self):
        orders = pd.DataFrame({"order_id": ["a", "b"], "order_status": ["delivered"] * 2})
        items = pd.DataFrame({
            "order_id": ["a", "a", "b"],
            "price": [Decimal("0.10"), Decimal("0.20"), Decimal("5")],
        })
        payments = pd.DataFrame({"order_id": ["b", "b"]})
        reviews = pd.DataFrame({"order_id": ["a"]})
        row = summarize_coverage(orders, items, payments, reviews).iloc[0]
        self.assertEqual(row.orders, 2)
        self.assertEqual(row.without_payments, 1)
        self.assertEqual(row.without_reviews, 1)
        self.assertEqual(row.item_value_without_payment_brl, Decimal("0.30"))

    def test_duplicate_orders_rejected(self):
        orders = pd.DataFrame({"order_id": ["a", "a"], "order_status": ["shipped"] * 2})
        with self.assertRaises(ValueError):
            summarize_coverage(orders, orders, orders, orders)
