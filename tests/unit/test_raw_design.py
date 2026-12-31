"""Check the B0 DDL contract without a running PostgreSQL service."""

import json
from pathlib import Path
import re
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[2]
DDL = (ROOT / "database/init/001_raw.sql").read_text(encoding="utf-8")
TABLES = re.findall(r"CREATE TABLE raw\.(\w+) \(\n(.*?)\n\);", DDL, re.S)


class RawDesignTests(TestCase):
    def test_source_columns_match_csv_headers(self):
        expected = json.loads((ROOT / "tests/fixtures/raw_headers.json").read_bytes())
        self.assertEqual(len(TABLES), 9)
        self.assertEqual(sum(map(len, expected.values())), 52)
        actual = {
            name: re.findall(r"^    ([a-z]\w*) TEXT,$", body, re.M)
            for name, body in TABLES
        }
        self.assertEqual(actual, expected)

    def test_required_load_metadata(self):
        for name, body in TABLES:
            with self.subTest(table=name):
                self.assertEqual(body.strip().split(",\n    ")[-3:], [
                    "_source_file TEXT NOT NULL",
                    "_load_id UUID NOT NULL",
                    "_loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP",
                ])

    def test_bootstrap_does_not_replace_data(self):
        self.assertNotRegex(DDL, r"(?i)\b(DROP|TRUNCATE|DELETE|UPDATE)\b")
        self.assertIn("BEGIN;", DDL)
        self.assertTrue(DDL.rstrip().endswith("COMMIT;"))
