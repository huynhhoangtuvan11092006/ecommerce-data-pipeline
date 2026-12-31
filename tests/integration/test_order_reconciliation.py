"""Validate planned order-grain arithmetic against the original local snapshot."""

from decimal import Decimal
from pathlib import Path
from unittest import TestCase

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw"


class OrderReconciliation(TestCase):
    def test_daily_totals_from_lines_and_order_aggregates(self):
        orders = pd.read_csv(RAW / "olist_orders_dataset.csv")
        self.assertTrue(orders.order_id.is_unique)
        orders["day"] = orders.order_purchase_timestamp.str[:10]
        calendar = pd.read_csv(ROOT / "docs/profiling/daily_orders.csv").set_index("period")
        self.assertEqual(len(calendar), 774)
        counts = orders.day.value_counts().reindex(calendar.index, fill_value=0)
        self.assertEqual(counts.sum(), len(orders))
        self.assertEqual(counts.tolist(), calendar.orders.tolist())

        delivered = orders.loc[orders.order_status == "delivered", ["order_id", "day"]]
        self.assertEqual(len(delivered), 96478)
        summary = delivered.copy()
        expected = {}
        for table, fields in [("order_items", ["price", "freight_value"]),
                              ("order_payments", ["payment_value"])]:
            lines = pd.read_csv(
                RAW / f"olist_{table}_dataset.csv",
                usecols=["order_id", *fields], converters=dict.fromkeys(fields, Decimal),
            )
            # Independent reference assigns the purchase date directly to each line.
            days = lines.order_id.map(delivered.set_index("order_id").day)
            for field in fields:
                expected[field] = lines[field].groupby(days).sum()
            by_order = lines.groupby("order_id", as_index=False)[fields].sum()
            summary = summary.merge(by_order, on="order_id", how="left", validate="1:1")

        self.assertEqual(len(summary), len(delivered))
        self.assertEqual(summary.payment_value.isna().sum(), 1)
        totals = {"price": "13221498.11", "freight_value": "2198275.64",
                  "payment_value": "15422461.77"}
        for field, total in totals.items():
            with self.subTest(field=field):
                actual = summary.groupby("day")[field].sum()
                self.assertEqual(actual.sum(), Decimal(total))
                self.assertEqual(
                    actual.reindex(calendar.index, fill_value=0).tolist(),
                    expected[field].reindex(calendar.index, fill_value=0).tolist(),
                )
