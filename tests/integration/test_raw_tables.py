"""Validate the live raw schema against local Olist headers and role grants."""
import csv
from pathlib import Path
from unittest import TestCase

from sqlalchemy import inspect, text

from src.warehouse import warehouse_engine


class RawTables(TestCase):
    def test_csv_headers_and_permissions(self):
        directory = Path(__file__).resolve().parents[2] / "data/raw"
        with warehouse_engine("setup").connect() as conn:
            inspector = inspect(conn)
            tables = inspector.get_table_names(schema="raw")
            self.assertEqual(len(tables), 9)
            for table in tables:
                with self.subTest(table=table):
                    filename = ("product_category_name_translation.csv"
                                if table == "category_translation"
                                else f"olist_{table}_dataset.csv")
                    with (directory / filename).open(encoding="utf-8-sig", newline="") as f:
                        header = next(csv.reader(f))
                    columns = inspector.get_columns(table, schema="raw")
                    self.assertEqual([c["name"] for c in columns],
                                     header + ["_source_file", "_load_id", "_loaded_at"])
                    for role, expected in [
                        ("loader", (True, True, True)),
                        ("transformer", (True, False, False)),
                        ("reader", (False, False, False)),
                    ]:
                        actual = conn.execute(text("""
                            SELECT has_table_privilege(:role, :relation, 'SELECT'),
                                   has_table_privilege(:role, :relation, 'INSERT'),
                                   has_table_privilege(:role, :relation, 'TRUNCATE')
                        """), {"role": f"ecommerce_{role}", "relation": f"raw.{table}"})
                        self.assertEqual(tuple(actual.one()), expected, role)
