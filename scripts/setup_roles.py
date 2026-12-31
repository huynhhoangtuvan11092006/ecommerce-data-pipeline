"""Bootstrap local application logins without resetting existing passwords."""
import os
import secrets

from dotenv import dotenv_values, set_key
from psycopg import sql
from sqlalchemy import text

from src.warehouse import ENV, ROLES, warehouse_engine


def setup_roles() -> None:
    settings = dotenv_values(ENV)
    grants = ENV.parent / "database/init/000_permissions.sql"
    with warehouse_engine("setup").begin() as conn:
        if conn.scalar(text("SELECT current_database()")) != "ecommerce_dw":
            raise ValueError("Expected ecommerce_dw")
        for role in ROLES:
            name = f"ecommerce_{role}"
            key = f"DW_{role.upper()}_PASSWORD"
            password = os.getenv(key) or settings.get(key)
            exists = conn.scalar(text("SELECT 1 FROM pg_roles WHERE rolname = :name"),
                                 {"name": name})
            if exists:
                if not password:
                    raise ValueError(f"Restore {key} for existing role")
                continue
            if not password:
                password = secrets.token_hex(32)
                set_key(str(ENV), key, password, quote_mode="never")
            with conn.connection.driver_connection.cursor() as cursor:
                cursor.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                    sql.Identifier(name), sql.Literal(password)))
        conn.exec_driver_sql(grants.read_text(encoding="utf-8"))


def check_roles() -> None:
    for role in ROLES:
        with warehouse_engine(role).connect() as conn:
            database, user, elevated = conn.execute(text("""
                SELECT current_database(), current_user,
                       rolsuper OR rolcreatedb OR rolcreaterole
                FROM pg_roles WHERE rolname = current_user
            """)).one()
            if database != "ecommerce_dw" or user != f"ecommerce_{role}" or elevated:
                raise RuntimeError(f"Unexpected identity or privileges for {role}")
            print(database, user)


if __name__ == "__main__":
    setup_roles()
    check_roles()
