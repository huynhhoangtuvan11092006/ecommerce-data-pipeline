"""Small synthetic cases for the original standalone profiling scripts."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import pandas as pd


with patch.object(sys, "path", [str(Path(__file__).resolve().parents[2] / "src/profiling"), *sys.path]):
    import customer_identity_analysis as identity
    import order_missing_analysis as delivery
    from cardinality_analysis import analyze_cardinality
    from data_types_analysis import analyze_data_types
    from dataset_overview import get_csv_files, profile_csv
    from duplicate_analysis import analyze_duplicates
    from foreign_key_analysis import check_foreign_key
    from missing_values_analysis import analyze_missing_values
    from primary_key_analysis import check_primary_key


class SourceProfilingTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.file = self.folder / "orders.csv"

    def test_discovery_and_dimensions(self):
        with self.assertRaises(FileNotFoundError):
            get_csv_files(self.folder)
        self.file.write_text("id,value\n1,20\n", encoding="utf-8")
        self.assertEqual(get_csv_files(self.folder), [self.file])
        stats = profile_csv(self.file)
        self.assertEqual((stats["total_rows"], stats["total_columns"]), (1, 2))
        self.assertEqual(stats["file_size_bytes"], self.file.stat().st_size)

    def test_samples_skip_missing(self):
        self.file.write_text("id,empty,label\n1,,\n2,,ok\n", encoding="utf-8")
        columns = analyze_data_types(self.file)
        self.assertEqual([c["sample_value"] for c in columns], ["1", "", "ok"])

    def test_missing_rate_and_no_rows(self):
        self.file.write_text("id,value\n1,\n2,10\n", encoding="utf-8")
        self.assertEqual(analyze_missing_values(self.file)[1]["missing_percentage"], 50)
        self.file.write_text("id,value\n", encoding="utf-8")
        self.assertIsNone(analyze_missing_values(self.file)[1]["missing_percentage"])

    def test_missing_delivery_by_status(self):
        data = pd.DataFrame({
            "order_id": [1, 2, 3], "order_status": ["delivered", "delivered", "canceled"],
            "order_delivered_customer_date": ["2020-01-02", None, None],
        })
        data.to_csv(self.folder / "olist_orders_dataset.csv", index=False)
        with patch.multiple(delivery, RAW_DATA_DIR=self.folder, REPORT_DIR=self.folder), redirect_stdout(StringIO()):
            delivery.main()
        report = pd.read_csv(self.folder / "order_missing_analysis.csv", index_col=0)
        self.assertEqual(report.loc["delivered", "missing_percentage"], 50)
        self.assertEqual(report.loc["canceled", "missing_percentage"], 100)

    def test_duplicate_group_vs_surplus(self):
        self.file.write_text("id,item\n1,a\n1,a\n1,a\n1,b\n", encoding="utf-8")
        result = analyze_duplicates(self.file)
        self.assertEqual(result["duplicate_group_rows"], 3)
        self.assertEqual(result["duplicate_count"], 2)

    def test_composite_key(self):
        data = pd.DataFrame({"id": [1, 1], "item": [1, 2]})
        self.assertFalse(check_primary_key(data, "items", ["id"])["is_valid_key"])
        self.assertTrue(check_primary_key(data, "items", ["id", "item"])["is_valid_key"])
        data.loc[1, "item"] = None
        self.assertFalse(check_primary_key(data, "items", ["id", "item"])["is_valid_key"])

    def test_orphans_exclude_nulls(self):
        child = pd.DataFrame({"id": [1, 2, 2, None]})
        parent = pd.DataFrame({"id": [1]})
        result = check_foreign_key(child, parent, "items", "orders", "id")
        self.assertEqual(result["null_count"], 1)
        self.assertEqual(result["orphan_count"], 2)
        self.assertEqual(result["distinct_orphan_keys"], 1)

    def test_parent_without_children(self):
        parent = pd.DataFrame({"id": [1, 2, 3]})
        child = pd.DataFrame({"id": [1, 1, 2]})
        result = analyze_cardinality(parent, child, "orders", "items", "id")
        for field in ["zero_children", "one_child", "multiple_children"]:
            self.assertEqual(result[field], 1)
        with self.assertRaises(ValueError):
            analyze_cardinality(child, parent, "orders", "items", "id")

    def test_buyer_identity_and_delivered_filter(self):
        tables = {
            "customers": pd.DataFrame({"customer_id": list("abcd"), "customer_unique_id": list("xxyy")}),
            "orders": pd.DataFrame({
                "order_id": list("1234"), "customer_id": list("abcd"),
                "order_status": ["delivered"] * 3 + ["canceled"],
            }),
        }
        with patch.multiple(identity, REPORT_DIR=self.folder, load_dataset=tables.get), redirect_stdout(StringIO()):
            identity.main()
        report = pd.read_csv(self.folder / "customer_identity_analysis.csv")
        self.assertEqual(report.to_dict("list"), {"total_orders": [1, 2], "customer_count": [1, 1]})
