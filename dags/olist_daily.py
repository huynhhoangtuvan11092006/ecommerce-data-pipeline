"""Historical daily replay. Use one task so one database lock covers the entire run."""
import os
from datetime import timedelta

import pendulum
from airflow.sdk import DAG, Param
from airflow.providers.standard.operators.bash import BashOperator

with DAG(
    dag_id="olist_daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Asia/Ho_Chi_Minh"),
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=True,
    params={"batch_day": Param(None, type=["null", "string"], format="date")},
    tags=["olist", "simulation"],
) as dag:
    replay = BashOperator(
        task_id="load_validate_publish",
        cwd=os.environ["B0_HOME"],
        append_env=True,
        env={
            "BATCH_DAY": "{{ params.batch_day or '' }}",
            "SLOT": "{{ (data_interval_end or dag_run.run_after).in_timezone('Asia/Ho_Chi_Minh').to_date_string() }}",
        },
        bash_command="""
        if [ -n "$BATCH_DAY" ]; then
            exec .venv/bin/python -m src.daily "$BATCH_DAY"
        fi
        exec .venv/bin/python -m src.daily --scheduled "$SLOT"
        """,
        retries=2,
        retry_delay=timedelta(minutes=5),
        skip_on_exit_code=None,
        do_xcom_push=False,
    )
