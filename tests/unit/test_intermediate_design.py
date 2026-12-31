"""Static checks on the proposed SQL, independent of PostgreSQL availability."""

from pathlib import Path
import re
from unittest import TestCase


SQL = (Path(__file__).resolve().parents[2] / "database/design/intermediate_views.sql").read_text()
VIEWS = dict(re.findall(r"CREATE VIEW intermediate\.(\w+) AS(.*?);", SQL, re.S))


class IntermediateDesignTests(TestCase):
    def test_order_branches(self):
        for branch in ("order_items", "payments", "reviews"):
            name = f"int_{branch}_aggregated"
            self.assertIn("GROUP BY order_id", VIEWS[name])
            self.assertIn(f"LEFT JOIN intermediate.{name}", VIEWS["int_orders_enriched"])
        self.assertNotIn("JOIN staging.", VIEWS["int_orders_enriched"])
        self.assertIn("SUM(price)", VIEWS["int_order_items_aggregated"])

    def test_calendar_and_missing_measures(self):
        view = VIEWS["int_orders_enriched"]
        self.assertIn("delivered_at >= purchased_at", view)
        self.assertIn("delivered_at::date <= o.estimated_delivery_at::date", view)
        self.assertNotIn("COALESCE(p.payment_total", view)

    def test_lookups(self):
        self.assertIn("GROUP BY zip_prefix", VIEWS["int_geolocation_aggregated"])
        self.assertIn("LEFT JOIN", VIEWS["int_customer_identity"])
        self.assertIn("LEFT JOIN", VIEWS["int_products_enriched"])
