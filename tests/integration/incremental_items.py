"""Exercise the real dbt model in a disposable mart alongside existing B0 tables."""
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from scripts.run_dbt import PROJECT, run_dbt
from src.warehouse import warehouse_engine


def build(project: Path, model: str, expected: int) -> None:
    if run_dbt(["run", "--project-dir", str(project), "--select", model]):
        raise RuntimeError("dbt failed")
    results = json.loads((project / "target/run_results.json").read_text(encoding="utf-8"))
    result, = results["results"]
    written = result["adapter_response"]["rows_affected"]
    if written != expected:
        raise AssertionError(f"Expected {expected} writes, got {written}")


def main() -> None:
    model = "check_items_" + uuid4().hex
    table = "marts." + model
    with TemporaryDirectory() as directory, warehouse_engine("transformer").connect() as conn:
        project = Path(directory)
        shutil.copy(PROJECT / "dbt_project.yml", project)
        for name in ("models", "macros"):
            shutil.copytree(PROJECT / name, project / name)
        facts = project / "models/marts/facts"
        shutil.copy(facts / "fct_order_items.sql", facts / f"{model}.sql")
        sql = conn.exec_driver_sql
        count = sql("SELECT count(*) FROM marts.fct_order_items").scalar_one()
        if count < 2:
            raise RuntimeError("Build the original warehouse first")
        conn.commit()
        try:
            build(project, model, count)
            # Simulate one missing item and one older price correction.
            sql(f"DELETE FROM {table} WHERE ctid = (SELECT ctid FROM {table} LIMIT 1)")
            sql(f"UPDATE {table} SET price = price + 1 WHERE ctid = (SELECT ctid FROM {table} LIMIT 1)")
            conn.commit()
            build(project, model, 2)
            build(project, model, 0)
            diff = sql(f"""
                (SELECT * FROM {table} EXCEPT ALL SELECT * FROM marts.fct_order_items)
                UNION ALL
                (SELECT * FROM marts.fct_order_items EXCEPT ALL SELECT * FROM {table})
                LIMIT 1
            """).first()
            if diff is not None:
                raise AssertionError("Incremental results differ from the warehouse")
            print(f"Verified {count} rows, two repairs and zero replay writes")
        finally:
            conn.rollback()
            sql(f"DROP TABLE IF EXISTS {table}")
            conn.commit()


if __name__ == "__main__":
    main()
