"""Static checks for the PostgreSQL view specifications."""

from pathlib import Path
import re
from unittest import TestCase


DATABASE = Path(__file__).resolve().parents[2] / "database"
RAW = (DATABASE / "init/001_raw.sql").read_text(encoding="utf-8")
SQL = (DATABASE / "design/staging_views.sql").read_text(encoding="utf-8")
VIEWS = re.findall(r"CREATE VIEW staging.stg_(\w+) AS\s+SELECT (.*?)FROM raw\.(\w+);",
                   SQL.replace("SELECT\n", "SELECT "), re.S)


class StagingDesignTests(TestCase):
    def test_one_projection_per_source(self):
        tables = dict(re.findall(r"CREATE TABLE raw\.(\w+) \((.*?)\);", RAW, re.S))
        self.assertEqual(len(VIEWS), 9)
        self.assertEqual({name for name, _, _ in VIEWS}, set(tables))
        for name, select, source in VIEWS:
            with self.subTest(view=name):
                self.assertEqual(name, source)
                fields = re.findall(r"^    (\w+) TEXT,$", tables[source], re.M)
                self.assertEqual(re.findall(r"TRIM\((\w+)\)", select), fields)
                self.assertNotRegex(select, r"(?i)\b(JOIN|WHERE|DISTINCT|GROUP|LIMIT)\b")
                self.assertTrue(select.strip().endswith("_source_file,\n    _load_id,\n    _loaded_at"))

    def test_typed_fields_and_postal_prefixes(self):
        for column in ["price", "freight_value", "payment_value"]:
            self.assertIn(f"NULLIF(TRIM({column}), '')::numeric(12,2) AS {column}", SQL)
        for prefix in ["customer", "seller", "geolocation"]:
            column = prefix + "_zip_code_prefix"
            self.assertIn(f"NULLIF(TRIM({column}), '') AS {column}", SQL)
        self.assertEqual(SQL.count("::timestamp AS "), 8)
        self.assertEqual(SQL.count("::double precision AS "), 2)

    def test_product_aliases(self):
        for field in ["name", "description"]:
            self.assertIn(
                f"TRIM(product_{field}_lenght), '')::integer AS product_{field}_length",
                SQL,
            )
