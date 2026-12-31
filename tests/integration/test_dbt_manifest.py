"""Verify local dbt artifacts and the isolated SQL fixture."""
import csv
import json
import re
from unittest import TestCase

from scripts.run_dbt import ROOT, PROJECT
from src.warehouse import warehouse_engine


class DbtManifest(TestCase):
    def test_manifest(self):
        manifest = json.loads((PROJECT / "target/manifest.json").read_text(encoding="utf-8"))
        models = {node["name"]: node for node in manifest["nodes"].values()
                  if node["resource_type"] == "model"}
        with (ROOT / "docs/dbt_models.csv").open(encoding="utf-8-sig", newline="") as stream:
            plan = {row["name"]: row for row in csv.DictReader(stream)}
        self.assertEqual(set(models), set(plan))
        for name, node in models.items():
            with self.subTest(model=name):
                row = plan[name]
                self.assertEqual(node["schema"], row["layer"])
                self.assertEqual(node["config"]["materialized"], row["materialization"])
                parents = {item.split(".", 2)[2] for item in node["depends_on"]["nodes"]}
                self.assertEqual(parents, set(row["upstream"].split()))

    def test_order_fixture(self):
        # Use only private temporary relations. The outer transaction rolls back.
        paths = ["database/init/001_raw.sql", "database/design/staging_views.sql",
                 "database/design/intermediate_views.sql", "tests/integration/intermediate_fixture.sql"]
        with warehouse_engine("transformer").connect() as conn:
            for path in paths:
                sql = (ROOT / path).read_text(encoding="utf-8")
                sql = re.sub(r"^(BEGIN;|COMMIT;|ROLLBACK;|CREATE SCHEMA .*;)$", "", sql, flags=re.M)
                sql = re.sub(r"\b(raw|staging|intermediate)\.", "pg_temp.", sql)
                sql = sql.replace("CREATE TABLE ", "CREATE TEMP TABLE ")
                sql = sql.replace("CREATE VIEW ", "CREATE TEMP VIEW ")
                conn.exec_driver_sql(sql)
            self.assertEqual(conn.exec_driver_sql(
                "SELECT count(*) FROM pg_temp.int_orders_enriched"
            ).scalar_one(), 2)
