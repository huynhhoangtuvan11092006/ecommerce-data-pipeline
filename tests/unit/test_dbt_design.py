"""Validate the proposed graph before the dbt project exists."""

import csv
from graphlib import TopologicalSorter
from pathlib import Path
import re
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[2]
with (ROOT / "docs/dbt_models.csv").open(encoding="utf-8") as stream:
    MODELS = list(csv.DictReader(stream))
GRAPH = {row["name"]: set(row["upstream"].split()) for row in MODELS}
RAW = set(re.findall(r"CREATE TABLE (raw\.\w+)", (ROOT / "database/init/001_raw.sql").read_text()))


class DbtDesignTests(TestCase):
    def test_inventory_matches_design(self):
        actual = {(r["layer"], r["name"], r["materialization"]) for r in MODELS}
        expected = set()
        for path in (ROOT / "database/design").glob("*.sql"):
            for kind, layer, name in re.findall(
                r"CREATE (VIEW|TABLE) (\w+)\.(\w+)", path.read_text(encoding="utf-8")
            ):
                if layer != "reporting":
                    expected.add((layer, name, "incremental" if name == "fct_order_items" else kind.lower()))
        for path in (ROOT / "dbt_project/models/reporting").glob("*.sql"):
            expected.add(("reporting", path.stem, "view"))
            refs = set(re.findall(r"ref\('([a-z_]+)'\)", path.read_text(encoding="utf-8")))
            self.assertEqual(GRAPH[path.stem], refs)
        self.assertEqual(actual, expected)
        self.assertEqual(len(GRAPH), len(MODELS))

    def test_graph_is_resolvable(self):
        self.assertEqual(len(RAW), 9)
        order = list(TopologicalSorter(GRAPH).static_order())
        self.assertEqual(set(order), set(GRAPH) | RAW)
        for row in MODELS:
            inputs = GRAPH[row["name"]]
            self.assertTrue(inputs)
            self.assertEqual(bool(inputs & RAW), row["layer"] == "staging")

    def test_view_dependencies(self):
        for path in (ROOT / "database/design").glob("*_views.sql"):
            for name, body in re.findall(
                r"CREATE VIEW \w+\.(\w+) AS(.*?);", path.read_text(encoding="utf-8"), re.S
            ):
                inputs = re.findall(r"(?:FROM|JOIN) (\w+)\.(\w+)", body)
                expected = {f"raw.{n}" if layer == "raw" else n for layer, n in inputs}
                self.assertEqual(GRAPH[name], expected, name)
