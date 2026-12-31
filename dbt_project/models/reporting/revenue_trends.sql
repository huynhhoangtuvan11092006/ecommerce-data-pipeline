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
    FROM {{ ref('dim_date') }} AS d
    LEFT JOIN {{ ref('fct_orders') }} AS o ON o.purchase_date_key = d.date_key
    GROUP BY d.calendar_date
)
SELECT daily.*,
       revenue / NULLIF(delivered_orders, 0) AS average_order_value,
       canceled_orders::numeric / NULLIF(total_orders, 0) AS cancellation_rate
FROM daily
