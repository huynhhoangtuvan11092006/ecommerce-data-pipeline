"""SQLAlchemy connections for the local warehouse."""
import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.pool import NullPool

ENV = Path(__file__).resolve().parents[1] / ".env"
ROLES = ("loader", "transformer", "reader")


def warehouse_engine(role: str = "loader") -> Engine:
    if role not in (*ROLES, "setup"):
        raise ValueError("Unknown warehouse role")
    config = {**dotenv_values(ENV), **os.environ}
    if role == "setup":
        user = config["PG_SETUP_USER"]
        password = config["PG_SETUP_PASSWORD"]
    else:
        user = f"ecommerce_{role}"
        password = config.get(f"DW_{role.upper()}_PASSWORD")
        if config.get("DW_USER") == user:
            password = config["DW_PASSWORD"]
    if not password:
        raise ValueError(f"Missing password for {role}")
    url = URL.create("postgresql+psycopg", username=user, password=password,
                     host=config["DW_HOST"], port=int(config["DW_PORT"]),
                     database=config["DW_DATABASE"])
    # Short-lived CLI engines do not reuse idle connections across commands.
    return create_engine(url, poolclass=NullPool, hide_parameters=True,
                         connect_args={"connect_timeout": 5})
