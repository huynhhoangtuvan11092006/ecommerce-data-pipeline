"""Daily Olist snapshot with incremental order items at 02:00 Vietnam time."""
from datetime import timedelta
import os

import pendulum
from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

HOME = os.environ["B0_HOME"]
PYTHON = ".venv/bin/python"


def command(task_id: str, args: str, *, retries: int = 2) -> BashOperator:
    return BashOperator(
        task_id=task_id,
        cwd=HOME,
        bash_command=f"exec {PYTHON} -m {args}",
        retries=retries,
        retry_delay=timedelta(minutes=5),
        skip_on_exit_code=None,
        do_xcom_push=False,
    )


with DAG(
    dag_id="olist_b0",
    description="Full Olist CSV reload, dbt transformations and reporting checks",
    start_date=pendulum.datetime(2026, 1, 1, tz="Asia/Ho_Chi_Minh"),
    schedule="0 2 * * *",
    is_paused_upon_creation=True,
    catchup=False,
    max_active_runs=1,
    tags=["olist", "b0"],
) as dag:
    # The loader performs full CSV validation before truncating raw tables.
    validate_files = BashOperator(
        task_id="validate_files",
        retries=0,
        cwd=HOME,
        bash_command="""exec .venv/bin/python - <<'PY'
from src.load_raw import FILES, RAW_DIR

for name in FILES.values():
    path = RAW_DIR / name
    with path.open("rb") as stream:
        if not stream.read(1):
            raise ValueError(f"Empty file: {name}")
    print(f"Readable: {name}")
PY""",
        skip_on_exit_code=None,
        do_xcom_push=False,
    )
    load_raw = command("load_raw", "src.load_raw")
    staging = command("dbt_staging", "scripts.run_dbt run --select staging")
    intermediate = command("dbt_intermediate", "scripts.run_dbt run --select intermediate")
    marts = command("dbt_marts", "scripts.run_dbt run --select marts")
    reporting = command("dbt_reporting", "scripts.run_dbt run --select reporting")
    quality = command("dbt_test", "scripts.run_dbt test", retries=0)
    verify = command("verify_kpi", "unittest discover -s tests/integration -p test_reporting_views.py",
                     retries=0)

    validate_files >> load_raw >> staging >> intermediate >> marts >> reporting >> quality >> verify
