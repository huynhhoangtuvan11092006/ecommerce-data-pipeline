"""Verify metadata ownership and separation from warehouse logins."""
from unittest import TestCase

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from scripts.setup_airflow_db import metadata_url
from src.warehouse import ROLES, warehouse_engine


class AirflowDatabase(TestCase):
    def test_metadata_ddl(self):
        url = metadata_url()
        with create_engine(url, poolclass=NullPool).connect() as conn:
            self.assertEqual(tuple(conn.exec_driver_sql(
                "SELECT current_database(), current_user"
            ).one()), ("airflow_meta", "ecommerce_airflow"))
            conn.exec_driver_sql("CREATE TABLE public.airflow_permission_probe (id integer)")
            conn.exec_driver_sql("ALTER TABLE public.airflow_permission_probe ADD COLUMN label text")
            conn.rollback()
            self.assertIsNone(conn.scalar(text("SELECT to_regclass('public.airflow_permission_probe')")))

    def test_database_boundaries(self):
        url = metadata_url()
        denied = [url.set(database="ecommerce_dw")]
        for role in ROLES:
            engine = warehouse_engine(role)
            with engine.connect() as conn:
                self.assertEqual(conn.scalar(text("SELECT current_database()")), "ecommerce_dw")
            denied.append(engine.url.set(database=url.database))
        for target in denied:
            with self.subTest(user=target.username):
                with warehouse_engine("setup").connect() as admin:
                    self.assertFalse(admin.scalar(text(
                        "SELECT has_database_privilege(:role, :db, 'CONNECT')"
                    ), {"role": target.username, "db": target.database}))
                with self.assertRaises(OperationalError):
                    with create_engine(target, poolclass=NullPool).connect():
                        self.fail("Cross-database login succeeded")
