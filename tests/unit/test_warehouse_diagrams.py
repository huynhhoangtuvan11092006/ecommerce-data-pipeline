"""Compare SVG labels and relationship metadata with the contracts."""

import csv
from pathlib import Path
import re
from unittest import TestCase
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[2]
DIAGRAMS = ROOT / "docs/diagrams"


class WarehouseDiagramTests(TestCase):
    def test_lineage(self):
        svg = ElementTree.parse(DIAGRAMS / "data_lineage.svg")
        with (ROOT / "docs/dbt_models.csv").open(encoding="utf-8") as stream:
            pairs = [(source, row["name"]) for row in csv.DictReader(stream)
                     for source in row["upstream"].split()]
        labels = [g.find("{*}text").text for g in svg.findall(".//{*}g[@id]")]
        self.assertCountEqual(labels, {name for pair in pairs for name in pair})
        self.assertCountEqual(
            [g.get("data-edge") for g in svg.findall(".//{*}g[@data-edge]")],
            [" ".join(pair) for pair in pairs],
        )

    def test_warehouse_keys_and_fields(self):
        svg = ElementTree.parse(DIAGRAMS / "warehouse_erd.svg")
        sql = (ROOT / "database/design/marts.sql").read_text(encoding="utf-8")
        keys = []
        for table, body in re.findall(r"CREATE TABLE marts\.(\w+) \((.*?)\n\);", sql, re.S):
            node = svg.find(f".//{{*}}g[@id='{table}']")
            self.assertIsNotNone(node)
            fields = re.findall(r"^    ([a-z_]\w*) ([A-Z0-9]+(?:\(\d+,\d+\))?)", body, re.M)
            labels = [tuple(t.text for t in row.findall("{*}text")[1:])
                      for row in node.findall("{*}g[@data-column]")]
            self.assertEqual(fields, labels, table)
            for column, parent, key in re.findall(
                r"^    (\w+) .*?REFERENCES marts\.(\w+)\((\w+)\)", body, re.M
            ):
                keys.append(f"{parent}.{key} {table}.{column}")
        self.assertCountEqual(keys, [g.get("data-key") for g in svg.findall(".//{*}g[@data-key]")])
