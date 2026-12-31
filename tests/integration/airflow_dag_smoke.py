"""Check the mounted DAG and execute only its read-only checks."""
import runpy
import subprocess
from datetime import timedelta

dag = runpy.run_path("/opt/airflow/dags/olist_b0.py")["dag"]
expected = ["validate_files", "load_raw", "dbt_staging", "dbt_intermediate",
            "dbt_marts", "dbt_reporting", "dbt_test", "verify_kpi"]
assert dag.dag_id == "olist_b0" and dag.max_active_runs == 1
assert set(dag.task_ids) == set(expected)
assert "--full-refresh" not in dag.get_task("dbt_marts").bash_command
assert not dag.catchup and dag.is_paused_upon_creation
assert dag.timezone.name == "Asia/Ho_Chi_Minh"
assert dag.timetable.expression == "0 2 * * *"
assert str(dag.timetable.timezone) == "Asia/Ho_Chi_Minh"
dag.timetable.validate()
for index, task_id in enumerate(expected):
    task = dag.get_task(task_id)
    assert task.upstream_task_ids == set(expected[max(0, index - 1):index])
    assert task.trigger_rule == "all_success"
    if task_id in ("validate_files", "dbt_test", "verify_kpi"):
        assert task.retries == 0
    else:
        assert task.retries == 2 and task.retry_delay == timedelta(minutes=5)
    task.render_template_fields(context={})
    subprocess.run(["bash", "-n", "-c", task.bash_command], check=True)
    if task_id in ("validate_files", "verify_kpi"):
        subprocess.run(["bash", "-c", task.bash_command], cwd=task.cwd, check=True)
print("DAG graph and read-only checks passed")
