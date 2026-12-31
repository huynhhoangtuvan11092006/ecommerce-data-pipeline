"""Reconcile live dbt views against the original Olist snapshot."""
from decimal import Decimal
from unittest import TestCase

from src.warehouse import warehouse_engine


class IntermediateViews(TestCase):
    def test_keys(self):
        keys = {
            "staging.stg_orders": "order_id",
            "staging.stg_customers": "customer_id",
            "staging.stg_category_translation": "product_category_name",
            "staging.stg_order_items": "order_id, order_item_id",
            "staging.stg_order_payments": "order_id, payment_sequential",
            "intermediate.int_geolocation_aggregated": "zip_prefix",
            "intermediate.int_customer_identity": "customer_id",
            "intermediate.int_products_enriched": "product_id",
        }
        with warehouse_engine("transformer").connect() as conn:
            for relation, key in keys.items():
                with self.subTest(relation=relation):
                    duplicate = conn.exec_driver_sql(
                        f"SELECT {key} FROM {relation} GROUP BY {key} HAVING count(*) > 1 LIMIT 1"
                    ).first()
                    self.assertIsNone(duplicate)

    def test_enrichment(self):
        with warehouse_engine("transformer").connect() as conn:
            products = conn.exec_driver_sql("""
                SELECT count(*), count(category_label)
                FROM intermediate.int_products_enriched
            """).one()
            self.assertEqual(tuple(products), (32951, 32951))
            orders = conn.exec_driver_sql("""
                WITH snapshot AS (
                    SELECT *, order_status = 'delivered' AS delivered
                    FROM intermediate.int_orders_enriched
                )
                SELECT count(*), count(DISTINCT order_id), count(customer_unique_id),
                       sum(item_count), sum(payment_count), sum(review_count),
                       count(*) FILTER (WHERE delivered),
                       sum(item_total) FILTER (WHERE delivered),
                       sum(freight_total) FILTER (WHERE delivered),
                       sum(payment_total) FILTER (WHERE delivered),
                       count(*) FILTER (WHERE delivered AND payment_count = 0
                                        AND payment_total IS NULL),
                       count(is_on_time), count(*) FILTER (WHERE is_on_time)
                FROM snapshot
            """).one()
            self.assertEqual(tuple(orders), (
                99441, 99441, 99441, 112650, 103886, 99224, 96478,
                Decimal("13221498.11"), Decimal("2198275.64"), Decimal("15422461.77"),
                1, 96470, 89936,
            ))
