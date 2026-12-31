FROM apache/airflow:3.4.1-python3.12@sha256:b988b8debfe3aa993395fb5d276547e50c0e4dd38f53ecac457cb38586b8e3e7

USER airflow
ENV B0_HOME=/opt/airflow/ecommerce
RUN mkdir -p "$B0_HOME"
WORKDIR /opt/airflow/ecommerce

# Keep both task environments independent of Airflow's installed packages.
COPY --chown=airflow:root requirements.txt requirements-dbt.txt ./
RUN python -m venv .venv && .venv/bin/python -m pip install --no-cache-dir -q -r requirements.txt && .venv/bin/python -m pip check
RUN python -m venv .venv-dbt && .venv-dbt/bin/python -m pip install --no-cache-dir -q -r requirements-dbt.txt && .venv-dbt/bin/python -m pip check

COPY --chown=airflow:root src/ src/
COPY --chown=airflow:root scripts/ scripts/
COPY --chown=airflow:root tests/ tests/
COPY --chown=airflow:root dbt_project/dbt_project.yml dbt_project/profiles.example.yml dbt_project/
COPY --chown=airflow:root dbt_project/models/ dbt_project/models/
COPY --chown=airflow:root dbt_project/macros/ dbt_project/macros/
COPY --chown=airflow:root dbt_project/tests/ dbt_project/tests/
RUN .venv/bin/python -c "import src.load_raw, scripts.run_b0" && .venv-dbt/bin/python -c "import dbt.cli.main, dbt.adapters.postgres"
WORKDIR /opt/airflow


