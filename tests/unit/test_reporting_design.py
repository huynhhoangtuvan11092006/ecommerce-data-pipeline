"""Static checks for reporting grains and KPI definitions."""

from pathlib import Path
import re
from unittest import TestCase


DESIGN = Path(__file__).resolve().parents[2] / "database/design"
SQL = (DESIGN / "reporting_views.sql").read_text(encoding="utf-8")
QUERIES = (DESIGN / "kpi_queries.sql").read_text(encoding="utf-8")
VIEWS = dict(re.findall(r"CREATE VIEW reporting\.(\w+) AS(.*?);", SQL, re.S))


class ReportingTests(TestCase):
    def test_each_report_reads_one_fact(self):
        self.assertEqual(len(VIEWS), 5)
        for name, body in VIEWS.items():
            expected = "order_items" if name in {"top_products", "seller_performance"} else "orders"
            self.assertEqual(re.findall(r"marts\.fct_(\w+)", body), [expected])
            self.assertIn(f"FROM reporting.{name}", QUERIES)

    def test_calendar_and_weighted_average(self):
        daily = VIEWS["revenue_trends"]
        self.assertIn("LEFT JOIN marts.fct_orders", daily)
        self.assertIn("COUNT(o.order_id)", daily)
        self.assertIn("SUM(revenue) / NULLIF(SUM(delivered_orders), 0)", QUERIES)

    def test_buyer_and_seller_grains(self):
        self.assertIn("GROUP BY customer_unique_id", QUERIES)
        self.assertIn("purchases >= 2", QUERIES)
        self.assertIn("COUNT(DISTINCT i.order_id)", VIEWS["seller_performance"])

    def test_unknown_delivery_excluded_from_rate(self):
        self.assertIn("COUNT(is_on_time) AS estimated_orders", VIEWS["logistics_performance"])
        self.assertIn("NULLIF(SUM(estimated_orders), 0)", QUERIES)
