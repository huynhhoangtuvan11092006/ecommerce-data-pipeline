"""Check the report bindings and reconcile the imported views as the BI reader."""
import json
from decimal import Decimal
from pathlib import Path
from unittest import TestCase

from src.warehouse import warehouse_engine

ROOT = Path(__file__).resolve().parents[2] / "powerbi"


class PowerBI(TestCase):
    def test_bindings(self):
        model = json.loads((ROOT / "Olist.SemanticModel/model.bim").read_text())["model"]
        tables = {table["name"]: table for table in model["tables"]}
        fields = {(name, kind, field["name"]) for name, table in tables.items()
                  for kind in ("columns", "measures") for field in table.get(kind, [])}
        for rel in model["relationships"]:
            for side in ("from", "to"):
                self.assertIn((rel[side + "Table"], "columns", rel[side + "Column"]), fields)
        visuals = list((ROOT / "Olist.Report").rglob("visual.json"))
        self.assertEqual(len(visuals), 8)
        for path in visuals:
            query = json.loads(path.read_text())["visual"]["query"]
            for role in query["queryState"].values():
                for item in role["projections"]:
                    kind, field = next(iter(item["field"].items()))
                    table = field["Expression"]["SourceRef"]["Entity"]
                    self.assertIn((table, kind.lower() + "s", field["Property"]), fields)

    def test_dashboard(self):
        with warehouse_engine("reader").connect() as conn:
            result = conn.exec_driver_sql("""
                SELECT sum(o.revenue), count(DISTINCT order_id),
                       count(DISTINCT o.customer_unique_id), round(avg(o.revenue), 2),
                       (SELECT sum(revenue) FROM reporting.top_products)
                FROM reporting.customer_analytics o
                JOIN reporting.customer_segments USING (customer_unique_id)
                JOIN reporting.revenue_trends USING (purchase_date)
            """).one()
            revenue = Decimal("13221498.11")
            self.assertEqual(tuple(result), (revenue, 96478, 93358, Decimal("137.04"), revenue))
