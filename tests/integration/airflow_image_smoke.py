"""Offline image smoke test. Run via stdin inside the disposable container."""
import json
import os
from pathlib import Path
import subprocess

root = Path(os.environ["B0_HOME"])
os.chdir(root)
assert os.getuid() != 0
for path in (".env", "data/raw", "dbt_project/profiles.yml", "dbt_project/target"):
    assert not Path(path).exists(), path
assert Path("tests/integration/test_reporting_views.py").is_file()
subprocess.run(["airflow", "version"], check=True)
subprocess.run(["airflow", "config", "get-value", "core", "executor"], check=True)
subprocess.run([".venv/bin/python", "-m", "scripts.run_b0", "--help"], check=True)
# Parse only. The placeholder profile never connects to a real database.
env = dict(os.environ, DW_HOST="localhost", DW_PORT="5432", DW_DATABASE="ecommerce_dw",
           DW_TRANSFORMER_PASSWORD="offline-fixture")
subprocess.run([".venv/bin/python", "-m", "scripts.run_dbt", "parse"], env=env, check=True)
manifest = json.loads(Path("dbt_project/target/manifest.json").read_text())
models = [n for n in manifest["nodes"].values() if n["resource_type"] == "model"]
assert len(models) == 29 and len(manifest["sources"]) == 9
print("Offline image checks passed.")
