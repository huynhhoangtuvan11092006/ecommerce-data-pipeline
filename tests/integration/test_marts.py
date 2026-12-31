"""Live B0 checks for table grain, dimension references and order totals."""
from unittest import TestCase

from src.warehouse import warehouse_engine


class Marts(TestCase):
    def test_grain(self):
        keys = {
            "dim_customers": "customer_key",
            "dim_products": "product_key",
            "dim_sellers": "seller_key",
            "dim_date": "date_key",
            "fct_orders": "order_id",
            "fct_order_items": "order_id, order_item_id",
            "fct_payments": "order_id, payment_sequential",
        }
        with warehouse_engine("transformer").connect() as conn:
            for table, key in keys.items():
                with self.subTest(table=table):
                    rows, unique, present = conn.exec_driver_sql(f"""
                        SELECT count(*), count(DISTINCT ({key})),
                               count(*) FILTER (WHERE ({key}) IS NOT NULL)
                        FROM marts.{table}
                    """).one()
                    print(table, rows)
                    self.assertGreater(rows, 0)
                    self.assertEqual((unique, present), (rows, rows))
            self.assertTrue(conn.exec_driver_sql("""
                SELECT count(*) = max(calendar_date) - min(calendar_date) + 1
                   AND bool_and(date_key = to_char(calendar_date, 'YYYYMMDD')::int)
                FROM marts.dim_date
            """).scalar_one())

    def test_order_context(self):
        with warehouse_engine("transformer").connect() as conn:
            for fact, source in (("orders", "orders"), ("order_items", "order_items"),
                                 ("payments", "order_payments")):
                with self.subTest(fact=fact):
                    counts = conn.exec_driver_sql(f"""
                        SELECT (SELECT count(*) FROM staging.stg_{source}),
                               (SELECT count(*) FROM marts.fct_{fact}), count(*)
                        FROM marts.fct_{fact} f
                        JOIN marts.fct_orders o USING (order_id, customer_key,
                                                       purchase_date_key, order_status)
                        JOIN marts.dim_customers c USING (customer_key)
                        JOIN marts.dim_date d ON d.date_key = f.purchase_date_key
                        WHERE d.calendar_date = o.purchased_at::date
                    """).one()
                    self.assertEqual(len(set(counts)), 1)
            self.assertEqual(conn.exec_driver_sql("""
                SELECT count(*) FROM marts.fct_order_items i
                LEFT JOIN marts.dim_products p USING (product_key)
                LEFT JOIN marts.dim_sellers s USING (seller_key)
                WHERE p.product_id IS NULL OR s.seller_id IS NULL
            """).scalar_one(), 0)

    def test_totals_per_order(self):
        with warehouse_engine("transformer").connect() as conn:
            mismatches = conn.exec_driver_sql("""
                WITH items AS (
                    SELECT order_id, count(*) AS n, sum(price) AS merchandise,
                           sum(freight_value) AS freight
                    FROM marts.fct_order_items GROUP BY order_id
                ), payments AS (
                    SELECT order_id, count(*) AS n, sum(payment_value) AS paid
                    FROM marts.fct_payments GROUP BY order_id
                )
                SELECT count(*) FROM marts.fct_orders o
                LEFT JOIN items i USING (order_id)
                LEFT JOIN payments p USING (order_id)
                WHERE (o.item_count, o.payment_count, o.item_total, o.freight_total, o.payment_total)
                   IS DISTINCT FROM (coalesce(i.n, 0), coalesce(p.n, 0), i.merchandise, i.freight, p.paid)
            """).scalar_one()
            self.assertEqual(mismatches, 0)
