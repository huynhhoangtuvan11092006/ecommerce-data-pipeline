"""Launch isolated dbt Core with the local transformer credentials."""
import os
from pathlib import Path
import subprocess
import sys

from src.warehouse import warehouse_engine

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "dbt_project"


def run_dbt(args: list[str]) -> int:
    executable = ROOT / ".venv-dbt" / ("Scripts/dbt.exe" if os.name == "nt" else "bin/dbt")
    profile = PROJECT / "profiles.yml"
    if not profile.exists():
        profile.write_bytes((PROJECT / "profiles.example.yml").read_bytes())

    url = warehouse_engine("transformer").url
    env = os.environ.copy()
    for key in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "PG_SETUP_PASSWORD", "DW_LOADER_PASSWORD", "DW_READER_PASSWORD",
                "DW_TRANSFORMER_PASSWORD", "DW_PASSWORD"):
        env.pop(key, None)
    env.update(
        DW_HOST=url.host, DW_PORT=str(url.port), DW_DATABASE=url.database,
        DW_USER=url.username, DBT_ENV_SECRET_DW_PASSWORD=url.password,
        DBT_PROFILES_DIR=str(PROJECT), DBT_SEND_ANONYMOUS_USAGE_STATS="false",
    )
    return subprocess.run([str(executable), *args], cwd=PROJECT, env=env).returncode


if __name__ == "__main__":
    sys.exit(run_dbt(sys.argv[1:]))
