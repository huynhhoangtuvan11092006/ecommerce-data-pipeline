-- Reference SQL for design checks. dbt owns the live views.
BEGIN;
CREATE SCHEMA IF NOT EXISTS reporting;

-- One row per purchase day, including days with no orders.
CREATE VIEW reporting.revenue_trends AS
WITH daily AS (
    SELECT d.calendar_date AS purchase_date,
           COUNT(o.order_id) AS total_orders,
           COUNT(*) FILTER (WHERE o.order_status = 'delivered') AS delivered_orders,
           COUNT(*) FILTER (WHERE o.order_status = 'canceled') AS canceled_orders,
           COALESCE(SUM(o.item_total) FILTER (WHERE o.order_status = 'delivered'), 0) AS revenue,
           COALESCE(SUM(o.freight_total) FILTER (WHERE o.order_status = 'delivered'), 0) AS freight,
           COALESCE(SUM(o.payment_total) FILTER (WHERE o.order_status = 'delivered'), 0) AS payments,
           COUNT(*) FILTER (WHERE o.order_status = 'delivered' AND o.payment_count = 0)
               AS missing_payment_orders
    FROM marts.dim_date AS d
    LEFT JOIN marts.fct_orders AS o ON o.purchase_date_key = d.date_key
    GROUP BY d.calendar_date
)
SELECT daily.*,
       revenue / NULLIF(delivered_orders, 0) AS average_order_value,
       canceled_orders::numeric / NULLIF(total_orders, 0) AS cancellation_rate
FROM daily;

-- One delivered order. Group by buyer only AFTER filtering the purchase period.
CREATE VIEW reporting.customer_analytics AS
SELECT o.order_id, o.purchased_at::date AS purchase_date,
       c.customer_unique_id, o.customer_state, o.customer_city, o.item_total AS revenue
FROM marts.fct_orders AS o
JOIN marts.dim_customers AS c USING (customer_key)
WHERE o.order_status = 'delivered';

-- Daily product totals. Rank across selected dates in the consuming query.
CREATE VIEW reporting.top_products AS
SELECT d.calendar_date AS purchase_date, p.product_id, p.category_label,
       COUNT(*) AS item_count, SUM(i.price) AS revenue
FROM marts.fct_order_items AS i
JOIN marts.dim_date AS d ON d.date_key = i.purchase_date_key
JOIN marts.dim_products AS p USING (product_key)
WHERE i.order_status = 'delivered'
GROUP BY d.calendar_date, p.product_id, p.category_label;

-- One order can involve multiple sellers. Order counts are per seller.
CREATE VIEW reporting.seller_performance AS
SELECT d.calendar_date AS purchase_date, s.seller_id,
       COUNT(*) AS item_count, COUNT(DISTINCT i.order_id) AS delivered_orders,
       SUM(i.price) AS revenue
FROM marts.fct_order_items AS i
JOIN marts.dim_date AS d ON d.date_key = i.purchase_date_key
JOIN marts.dim_sellers AS s USING (seller_key)
WHERE i.order_status = 'delivered'
GROUP BY d.calendar_date, s.seller_id;

-- One row per purchase day and status. Missing eligibility stays visible.
CREATE VIEW reporting.logistics_performance AS
SELECT purchased_at::date AS purchase_date, order_status,
       COUNT(*) AS order_count,
       SUM(delivery_days) AS total_delivery_days,
       COUNT(delivery_days) AS timed_orders,
       COUNT(is_on_time) AS estimated_orders,
       COUNT(*) FILTER (WHERE is_on_time) AS on_time_orders,
       COUNT(*) FILTER (WHERE order_status = 'delivered' AND delivery_days IS NULL)
           AS excluded_durations
FROM marts.fct_orders
GROUP BY purchased_at::date, order_status;
COMMIT;
