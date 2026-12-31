"""Provision the dedicated local Airflow metadata database before migrations."""
import os

from dotenv import dotenv_values
from psycopg import sql
from sqlalchemy import URL, create_engine
from sqlalchemy.pool import NullPool

from src.warehouse import ENV, warehouse_engine


def metadata_url() -> URL:
    config = {**dotenv_values(ENV), **os.environ}
    name = config["AIRFLOW_META_DATABASE"]
    user = config["AIRFLOW_META_USER"]
    password = config["AIRFLOW_META_PASSWORD"]
    if (name, user) != ("airflow_meta", "ecommerce_airflow") or not password:
        raise ValueError("Expected the local Airflow database, role and a nonempty password")
    return URL.create("postgresql+psycopg", host=config["DW_HOST"],
                      port=int(config["DW_PORT"]), database=name,
                      username=user, password=password)


def provision() -> None:
    url = metadata_url()
    role = sql.Identifier(url.username)
    database = sql.Identifier(url.database)
    engine = warehouse_engine("setup").execution_options(isolation_level="AUTOCOMMIT")
    with engine.connect() as setup, setup.connection.driver_connection.cursor() as cur:
        cur.execute("SELECT current_database(), current_user")
        if cur.fetchone() != ("ecommerce_dw", "ecommerce_setup"):
            raise RuntimeError("Unexpected setup connection")
        cur.execute("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = %s",
                    (url.database,))
        owner = cur.fetchone()
        if owner and owner[0] != url.username:
            raise RuntimeError("Unexpected metadata database owner")
        cur.execute("""
            SELECT rolcanlogin AND NOT (rolsuper OR rolcreatedb OR rolcreaterole
                   OR rolreplication OR rolbypassrls)
                   AND NOT EXISTS (SELECT 1 FROM pg_auth_members WHERE member = r.oid)
            FROM pg_roles r WHERE rolname = %s
        """, (url.username,))
        existing = cur.fetchone()
        if existing is None:
            cur.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                role, sql.Literal(url.password)))
        elif not existing[0]:
            raise RuntimeError("Unexpected metadata role privileges")
        # CREATE DATABASE cannot run inside a transaction.
        if not owner:
            cur.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(database, role))
        with setup.connection.driver_connection.transaction():
            cur.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(database))
            cur.execute("""
                GRANT CONNECT, TEMPORARY ON DATABASE ecommerce_dw
                TO ecommerce_loader, ecommerce_transformer, ecommerce_reader
            """)
            cur.execute("REVOKE CONNECT, TEMPORARY ON DATABASE ecommerce_dw FROM PUBLIC")

    with create_engine(url, poolclass=NullPool).connect() as conn:
        identity = conn.exec_driver_sql("SELECT current_database(), current_user").one()
        print("Connected:", *identity)


if __name__ == "__main__":
    provision()
