-- Derive daily expectations from raw records, independently of the marts.
WITH items AS (
    SELECT order_id, sum(price::numeric) AS sales, sum(freight_value::numeric) AS freight
    FROM {{ source('raw', 'order_items') }} GROUP BY order_id
), payments AS (
    SELECT order_id, sum(payment_value::numeric) AS paid
    FROM {{ source('raw', 'order_payments') }} GROUP BY order_id
), orders AS (
    SELECT order_purchase_timestamp::date AS day, order_status = 'delivered' AS delivered,
           order_status = 'canceled' AS canceled, sales, freight, paid,
           p.order_id IS NULL AS missing
    FROM {{ source('raw', 'orders') }} o
    LEFT JOIN items i USING (order_id)
    LEFT JOIN payments p USING (order_id)
), calendar AS (
    SELECT generate_series(min(day)::timestamp, max(day)::timestamp, interval '1 day')::date AS day
    FROM orders
), expected AS (
    SELECT c.day, count(o.day) AS total, count(*) FILTER (WHERE delivered) AS delivered_count,
           count(*) FILTER (WHERE canceled) AS cancellations,
           count(*) FILTER (WHERE delivered AND missing) AS absent,
           coalesce(sum(sales) FILTER (WHERE delivered), 0) AS revenue,
           coalesce(sum(freight) FILTER (WHERE delivered), 0) AS freight,
           coalesce(sum(paid) FILTER (WHERE delivered), 0) AS payments
    FROM calendar c LEFT JOIN orders o USING (day)
    GROUP BY c.day
)
SELECT e.day, r.purchase_date
FROM expected e FULL JOIN {{ ref('revenue_trends') }} r ON e.day = r.purchase_date
WHERE (e.total, e.delivered_count, e.cancellations, e.absent, e.revenue, e.freight, e.payments,
       e.revenue / nullif(e.delivered_count, 0), e.cancellations::numeric / nullif(e.total, 0))
   IS DISTINCT FROM
      (r.total_orders, r.delivered_orders, r.canceled_orders, r.missing_payment_orders,
       r.revenue, r.freight, r.payments, r.average_order_value, r.cancellation_rate)
