"""Run via stdin inside airflow-scheduler with the loader interpreter."""
import json
import subprocess
from urllib.request import urlopen

from sqlalchemy import inspect

from scripts.run_dbt import run_dbt
from src.load_raw import FILES, RAW_DIR, validate_csv
from src.warehouse import warehouse_engine


def main() -> None:
    subprocess.run(["airflow", "db", "check"], check=True)
    with urlopen("http://airflow-api-server:8080/api/v2/monitor/health", timeout=10) as response:
        health = json.load(response)
    for name in ("metadatabase", "scheduler", "dag_processor"):
        if health[name]["status"] != "healthy":
            raise RuntimeError(f"Unhealthy Airflow component: {name}")

    with warehouse_engine("loader").connect() as conn:
        if conn.exec_driver_sql("SELECT current_user").scalar_one() != "ecommerce_loader":
            raise RuntimeError("Unexpected loader identity")
        inspector = inspect(conn)
        total = 0
        for name, filename in FILES.items():
            columns = inspector.get_columns(name, schema="raw")
            header = [col["name"] for col in columns if not col["name"].startswith("_")]
            count = validate_csv(RAW_DIR / filename, header)
            actual = conn.exec_driver_sql(f"SELECT count(*) FROM raw.{name}").scalar_one()
            if count != actual:
                raise RuntimeError(f"Count mismatch: {name}")
            total += count
        print(f"Loader: {len(FILES)} CSVs matched {total:,} raw rows", flush=True)

    if run_dbt(["debug"]):
        raise RuntimeError("dbt connection check failed")
    query = "select current_user as login, count(*) as orders from {{ source('raw', 'orders') }}"
    result = subprocess.run(
        [".venv/bin/python", "-m", "scripts.run_dbt", "--quiet", "show",
         "--inline", query, "--output", "json"], check=True, stdout=subprocess.PIPE,
    )
    rows = json.loads(result.stdout)["show"]
    if rows != [{"login": "ecommerce_transformer", "orders": 99441}]:
        raise RuntimeError("Unexpected dbt identity or Olist order count")
    print("dbt: ecommerce_transformer, 99,441 orders", flush=True)
    with warehouse_engine("reader").connect() as conn:
        if conn.exec_driver_sql("SELECT current_user").scalar_one() != "ecommerce_reader":
            raise RuntimeError("Unexpected reader identity")
    subprocess.run([".venv/bin/python", "-m", "unittest", "discover", "-s",
                    "tests/integration", "-p", "test_reporting_views.py"], check=True)


if __name__ == "__main__":
    main()

