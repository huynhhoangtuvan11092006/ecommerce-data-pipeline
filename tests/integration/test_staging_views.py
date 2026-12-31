"""Read-only checks for the nine live staging views after dbt run."""
from unittest import TestCase

from sqlalchemy import inspect

from src.load_raw import FILES
from scripts.run_dbt import ROOT
from src.warehouse import warehouse_engine


class StagingViews(TestCase):
    def test_snapshot(self):
        with warehouse_engine("transformer").connect() as conn:
            inspector = inspect(conn)
            for name in FILES:
                with self.subTest(source=name):
                    view = f"stg_{name}"
                    columns = inspector.get_columns(view, schema="staging")
                    # COUNT(expression) forces evaluation of every projected cast.
                    counts = ", ".join(f"count({c['name']})" for c in columns)
                    raw = conn.exec_driver_sql(
                        f"SELECT _load_id, count(*) FROM raw.{name} GROUP BY _load_id"
                    ).one()
                    staged = conn.exec_driver_sql(
                        f"SELECT _load_id, count(*), {counts} FROM staging.{view} GROUP BY _load_id"
                    ).one()
                    self.assertEqual(staged[:2], tuple(raw))
                    for column, count in zip(columns, staged[2:]):
                        key = column["name"]
                        if key.endswith("_id") or key.endswith("_prefix") or key in (
                            "payment_sequential", "purchased_at", "_loaded_at", "_source_file"
                        ):
                            self.assertEqual(count, raw[1], key)
                        if key.endswith("_prefix"):
                            self.assertFalse(conn.exec_driver_sql(
                                f"SELECT EXISTS (SELECT 1 FROM staging.{view} "
                                f"WHERE {key} !~ '^[0-9]{{5}}$')"
                            ).scalar())
                    print(view, staged[1])

    def test_amounts(self):
        with warehouse_engine("transformer").connect() as conn:
            for name, field in (("order_items", "price"), ("order_items", "freight_value"),
                                ("order_payments", "payment_value")):
                with self.subTest(field=field):
                    raw = conn.exec_driver_sql(f"""
                        SELECT sum(nullif(trim({field}), '')::numeric),
                               count(*) FILTER (WHERE trim({field}) !~ '^[0-9]{{1,10}}([.][0-9]{{1,2}})?$')
                        FROM raw.{name}
                    """).one()
                    self.assertEqual(raw[1], 0)
                    amount = conn.exec_driver_sql(
                        f"SELECT sum({field}) FROM staging.stg_{name}"
                    ).scalar_one()
                    self.assertEqual(amount, raw[0])
                    print(field, amount)

    def test_synthetic_inputs(self):
        from sqlalchemy.exc import DataError

        def fixture_model(name: str, query: str) -> str:
            path = ROOT / "dbt_project/models/staging" / f"stg_{name}.sql"
            source = "{{ source('raw', '" + name + "') }}"
            return path.read_text().replace(source, f"({query}) AS fixture")

        customers = fixture_model("customers", """
            SELECT 'id' customer_id, 'buyer' customer_unique_id,
                   '00123' customer_zip_code_prefix, ' ' customer_city,
                   ' sp ' customer_state, 'fixture' _source_file,
                   1 _load_id, current_timestamp _loaded_at
            FROM generate_series(1, 2)
        """)
        orders = fixture_model("orders", """
            SELECT 'id' order_id, 'buyer' customer_id, ' Delivered ' order_status,
                   '2018-01-02 12:34:56' order_purchase_timestamp,
                   '' order_approved_at, '' order_delivered_carrier_date,
                   '' order_delivered_customer_date, '' order_estimated_delivery_date,
                   'fixture' _source_file, 1 _load_id, current_timestamp _loaded_at
        """)
        with warehouse_engine("transformer").connect() as conn:
            rows = conn.exec_driver_sql(customers).all()
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0], rows[1])
            self.assertEqual(rows[0][2:5], ("00123", None, "SP"))
            order = conn.exec_driver_sql(orders).one()
            self.assertEqual(order.order_status, "delivered")
            self.assertEqual(str(order.purchased_at), "2018-01-02 12:34:56")
            self.assertIsNone(order.delivered_at)
            with self.assertRaises(DataError):
                conn.exec_driver_sql(orders.replace("2018-01-02", "invalid"))

