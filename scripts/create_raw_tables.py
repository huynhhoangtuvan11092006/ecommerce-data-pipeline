"""Apply the transactional B0 raw DDL once, after setup_roles."""
from pathlib import Path

from sqlalchemy import inspect, text

from src.warehouse import warehouse_engine


def create_raw_tables() -> None:
    ddl = Path(__file__).resolve().parents[1] / "database/init/001_raw.sql"
    # The SQL file owns BEGIN and COMMIT.
    engine = warehouse_engine("setup").execution_options(isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        if conn.scalar(text("SELECT current_database()")) != "ecommerce_dw":
            raise RuntimeError("Expected ecommerce_dw")
        if inspect(conn).get_table_names(schema="raw"):
            raise RuntimeError("Raw tables already exist. No changes made.")
        conn.exec_driver_sql(ddl.read_text(encoding="utf-8"))
        print("Created raw tables:", inspect(conn).get_table_names(schema="raw"))


if __name__ == "__main__":
    create_raw_tables()
