"""Static checks on the proposed star schema."""

from pathlib import Path
import re
from unittest import TestCase
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[2]
SQL = (ROOT / "database/design/marts.sql").read_text(encoding="utf-8")
TABLES = dict(re.findall(r"CREATE TABLE marts\.(\w+) \((.*?)\n\);", SQL, re.S))


class MartsDesignTests(TestCase):
    def test_grain(self):
        self.assertIn("order_id TEXT PRIMARY KEY", TABLES["fct_orders"])
        for fact, sequence in [("fct_order_items", "order_item_id"),
                               ("fct_payments", "payment_sequential")]:
            self.assertIn(f"PRIMARY KEY (order_id, {sequence})", TABLES[fact])
        self.assertIn("customer_unique_id TEXT NOT NULL UNIQUE", TABLES["dim_customers"])
        self.assertIn("customer_state", TABLES["fct_orders"])

    def test_shared_dimensions(self):
        for fact in ["fct_orders", "fct_payments", "fct_order_items"]:
            refs = re.findall(r"REFERENCES marts\.(\w+)", TABLES[fact])
            expected = ["dim_customers", "dim_date"]
            if fact == "fct_order_items":
                expected.extend(["dim_products", "dim_sellers"])
            self.assertCountEqual(refs, expected)

    def test_diagram_matches_table_names(self):
        root = ElementTree.parse(ROOT / "docs/diagrams/star_schema.svg")
        labels = [node.text for node in root.findall(".//{*}text")]
        self.assertEqual(len(TABLES), 7)
        for table in TABLES:
            self.assertIn(table, labels)
