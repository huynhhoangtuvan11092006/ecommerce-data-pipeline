"""Run explicitly against the local warehouse. Probe objects are rolled back."""
from unittest import TestCase

from sqlalchemy import text

from scripts.setup_roles import check_roles
from src.warehouse import warehouse_engine


class WarehouseAccess(TestCase):
    def test_logins(self):
        check_roles()

    def test_default_grants(self):
        with warehouse_engine("setup").connect() as conn:
            conn.exec_driver_sql("CREATE TABLE raw.access_probe (id int)")
            conn.exec_driver_sql("SET LOCAL ROLE ecommerce_transformer")
            conn.exec_driver_sql("CREATE VIEW reporting.access_probe AS SELECT 1 AS id")
            conn.exec_driver_sql("RESET ROLE")
            for role, raw, report in [
                ("loader", (True, True, True), False),
                ("transformer", (True, False, False), True),
                ("reader", (False, False, False), True),
            ]:
                user = {"u": f"ecommerce_{role}"}
                self.assertEqual(conn.scalar(text(
                    "SELECT has_schema_privilege(:u, 'raw', 'USAGE')"), user), raw[0])
                self.assertEqual(conn.scalar(text(
                    "SELECT has_schema_privilege(:u, 'reporting', 'USAGE')"), user), report)
                for privilege, allowed in zip(("SELECT", "INSERT", "TRUNCATE"), raw):
                    self.assertEqual(conn.scalar(text(
                        "SELECT has_table_privilege(:u, 'raw.access_probe', :p)"),
                        dict(user, p=privilege)), allowed)
                self.assertEqual(conn.scalar(text(
                    "SELECT has_table_privilege(:u, 'reporting.access_probe', 'SELECT')"),
                    user), report)
            self.assertFalse(conn.scalar(text("""
                SELECT has_table_privilege('ecommerce_reader', 'reporting.access_probe',
                                           'INSERT, UPDATE, DELETE, TRUNCATE')
            """)))
