"""Fill missing local Airflow settings without rotating existing credentials."""
import base64
from pathlib import Path
import secrets

from dotenv import dotenv_values, set_key

FERNET = "AIRFLOW__CORE__FERNET_KEY"


def init_airflow_env(root: Path) -> int:
    path = root / ".env"
    if not path.is_file():
        raise FileNotFoundError("Run python scripts/init_local_env.py first")
    current = dotenv_values(path, interpolate=False)
    template = dotenv_values(root / ".env.example", interpolate=False)
    updates = {}
    for key, default in template.items():
        if not key.startswith("AIRFLOW_") or current.get(key):
            continue
        if key == FERNET:
            value = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii")
        else:
            value = default or secrets.token_hex(32)
        updates[key] = value

    for key, value in updates.items():
        set_key(str(path), key, value, quote_mode="never")
    return len(updates)


if __name__ == "__main__":
    count = init_airflow_env(Path(__file__).resolve().parents[1])
    print(f"Airflow settings initialized: {count}")
