"""Inspect the resolved local Compose plan without starting services or printing secrets."""
import json
import subprocess
from unittest import TestCase
from urllib.parse import urlsplit


def services(*options: str) -> dict:
    result = subprocess.run(
        ["docker", "compose", *options, "config", "--format", "json"],
        check=True, stdout=subprocess.PIPE,
    )
    return json.loads(result.stdout)["services"]


class ComposePlan(TestCase):
    def test_default_and_airflow_profiles(self):
        self.assertEqual(set(services()), {"postgres"})
        plan = services("--profile", "airflow")
        self.assertEqual(set(plan), {"postgres", "airflow-init", "airflow-api-server",
                                     "airflow-scheduler", "airflow-dag-processor"})
        self.assertEqual(plan["postgres"]["volumes"][0]["source"], "pgdata")
        self.assertEqual(plan["airflow-api-server"]["ports"][0]["host_ip"], "127.0.0.1")
        for name, service in plan.items():
            if name == "postgres":
                continue
            env = service["environment"]
            self.assertFalse(any(k in env for k in ("PG_SETUP_PASSWORD", "POSTGRES_PASSWORD")))
            url = urlsplit(env["AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"])
            self.assertTrue(bool(url.password))
            self.assertEqual((url.username, url.hostname, url.port, url.path),
                             ("ecommerce_airflow", "postgres", 5432, "/airflow_meta"))
            for role in ("LOADER", "TRANSFORMER", "READER"):
                self.assertEqual(bool(env.get(f"DW_{role}_PASSWORD")), name == "airflow-scheduler")
            deps = service["depends_on"]
            self.assertEqual(deps["postgres"]["condition"], "service_healthy")
            if name != "airflow-init":
                self.assertEqual(deps["airflow-init"]["condition"], "service_completed_successfully")
            if name == "airflow-scheduler":
                self.assertEqual(deps["airflow-api-server"]["condition"], "service_healthy")
                self.assertEqual((env["DW_HOST"], env["DW_PORT"]), ("postgres", "5432"))
                mounts = {v["target"]: v for v in service["volumes"]}
                for path in ("/opt/airflow/dags", "/opt/airflow/ecommerce/data/raw"):
                    self.assertTrue(mounts[path]["read_only"])
