"""Read-only checks against the original Olist snapshot using the BI login."""
from decimal import Decimal
from unittest import TestCase

from src.warehouse import warehouse_engine


class ReportingViews(TestCase):
    def test_customer_segments(self):
        with warehouse_engine("reader").connect() as conn:
            rows = conn.exec_driver_sql("""
                SELECT segment, count(*), sum(frequency), sum(monetary),
                       count(*) FILTER (WHERE is_high_value)
                FROM reporting.customer_segments GROUP BY ROLLUP(segment)
            """).all()
            groups = {row[0]: row[1] for row in rows if row[0]}
            self.assertEqual(groups, {"At risk": 55381, "VIP": 649, "Loyal": 581,
                                      "New": 6414, "One-time": 30333})
            totals = next(row for row in rows if row[0] is None)
            self.assertEqual(totals[1:], (93358, 96478, Decimal("13221498.11"), 18672))

    def test_snapshot(self):
        with warehouse_engine("reader").connect() as conn:
            totals = conn.exec_driver_sql("""
                SELECT count(*), count(DISTINCT purchase_date), sum(total_orders),
                       sum(delivered_orders), sum(canceled_orders), sum(missing_payment_orders),
                       sum(revenue), sum(freight), sum(payments),
                       round(sum(revenue) / sum(delivered_orders), 2),
                       count(*) FILTER (WHERE total_orders = 0)
                FROM reporting.revenue_trends
            """).one()
            self.assertEqual(totals[:-1], (
                774, 774, 99441, 96478, 625, 1, Decimal("13221498.11"),
                Decimal("2198275.64"), Decimal("15422461.77"), Decimal("137.04")
            ))
            self.assertGreater(totals[-1], 0)
            buyers = conn.exec_driver_sql("""
                SELECT count(*), count(*) FILTER (WHERE n >= 2), sum(n)
                FROM (SELECT customer_unique_id, count(*) AS n
                      FROM reporting.customer_analytics GROUP BY customer_unique_id) b
            """).one()
            self.assertEqual(tuple(buyers), (93358, 2801, 96478))
            logistics = conn.exec_driver_sql("""
                SELECT sum(order_count), sum(on_time_orders), sum(estimated_orders)
                FROM reporting.logistics_performance
            """).one()
            self.assertEqual(tuple(logistics), (99441, 89936, 96470))

    def test_daily_revenue(self):
        with warehouse_engine("reader").connect() as conn:
            for view in ("customer_analytics", "top_products", "seller_performance"):
                with self.subTest(view=view):
                    mismatch = conn.exec_driver_sql(f"""
                        WITH breakdown AS (
                            SELECT purchase_date, sum(revenue) AS revenue
                            FROM reporting.{view} GROUP BY purchase_date
                        )
                        SELECT purchase_date FROM reporting.revenue_trends r
                        FULL JOIN breakdown b USING (purchase_date)
                        WHERE r.revenue IS DISTINCT FROM coalesce(b.revenue, 0)
                        LIMIT 1
                    """).first()
                    self.assertIsNone(mismatch)
            # Multiple sellers can serve a single order.
            seller_orders = conn.exec_driver_sql(
                "SELECT sum(delivered_orders) FROM reporting.seller_performance"
            ).scalar_one()
            self.assertGreater(seller_orders, 96478)
