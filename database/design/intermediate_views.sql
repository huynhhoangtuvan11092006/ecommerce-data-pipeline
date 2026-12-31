-- Reference SQL for design checks. dbt owns the live views.
BEGIN;
CREATE SCHEMA IF NOT EXISTS intermediate;

-- One row per order with items. Keep freight separate from merchandise.
CREATE VIEW intermediate.int_order_items_aggregated AS
SELECT order_id,
       COUNT(*) AS item_count,
       SUM(price) AS item_total,
       SUM(freight_value) AS freight_total
FROM staging.stg_order_items
GROUP BY order_id;

CREATE VIEW intermediate.int_payments_aggregated AS
SELECT order_id,
       COUNT(*) AS payment_count,
       SUM(payment_value) AS payment_total
FROM staging.stg_order_payments
GROUP BY order_id;

CREATE VIEW intermediate.int_reviews_aggregated AS
SELECT order_id,
       COUNT(*) AS review_count,
       AVG(review_score) AS avg_review_score
FROM staging.stg_order_reviews
GROUP BY order_id;

-- One approximate location per prefix. Repeated points get one vote.
CREATE VIEW intermediate.int_geolocation_aggregated AS
WITH points AS (
    SELECT DISTINCT geolocation_zip_code_prefix AS zip_prefix,
           geolocation_lat, geolocation_lng
    FROM staging.stg_geolocation
    WHERE geolocation_zip_code_prefix IS NOT NULL
      AND geolocation_lat BETWEEN -90 AND 90
      AND geolocation_lng BETWEEN -180 AND 180
)
SELECT zip_prefix, AVG(geolocation_lat) AS latitude, AVG(geolocation_lng) AS longitude
FROM points
GROUP BY zip_prefix;

-- One customer record per customer_id. A buyer may have multiple records.
CREATE VIEW intermediate.int_customer_identity AS
SELECT c.customer_id, c.customer_unique_id, c.customer_city, c.customer_state,
       c.customer_zip_code_prefix, g.latitude, g.longitude
FROM staging.stg_customers AS c
LEFT JOIN intermediate.int_geolocation_aggregated AS g
    ON c.customer_zip_code_prefix = g.zip_prefix;

-- One row per product, including products with an untranslated category.
CREATE VIEW intermediate.int_products_enriched AS
SELECT p.*,
       COALESCE(t.product_category_name_english, p.product_category_name, 'Unknown')
           AS category_label
FROM staging.stg_products AS p
LEFT JOIN staging.stg_category_translation AS t USING (product_category_name);

-- One row per order across all statuses, even without payments or reviews.
CREATE VIEW intermediate.int_orders_enriched AS
WITH orders AS (
    SELECT o.*,
           CASE WHEN order_status = 'delivered' AND delivered_at >= purchased_at
                THEN EXTRACT(EPOCH FROM (delivered_at - purchased_at)) / 86400.0
           END AS delivery_days
    FROM staging.stg_orders AS o
)
SELECT o.*, c.customer_unique_id, c.customer_city, c.customer_state,
       COALESCE(i.item_count, 0) AS item_count,
       COALESCE(p.payment_count, 0) AS payment_count,
       COALESCE(r.review_count, 0) AS review_count,
       i.item_total, i.freight_total, p.payment_total, r.avg_review_score,
       CASE WHEN o.delivery_days IS NOT NULL AND o.estimated_delivery_at IS NOT NULL
            THEN o.delivered_at::date <= o.estimated_delivery_at::date
       END AS is_on_time
FROM orders AS o
LEFT JOIN intermediate.int_customer_identity AS c ON c.customer_id = o.customer_id
LEFT JOIN intermediate.int_order_items_aggregated AS i ON i.order_id = o.order_id
LEFT JOIN intermediate.int_payments_aggregated AS p ON p.order_id = o.order_id
LEFT JOIN intermediate.int_reviews_aggregated AS r ON r.order_id = o.order_id;
COMMIT;
