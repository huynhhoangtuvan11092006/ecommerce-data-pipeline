SELECT purchased_at::date AS purchase_date, order_status,
       COUNT(*) AS order_count,
       SUM(delivery_days) AS total_delivery_days,
       COUNT(delivery_days) AS timed_orders,
       COUNT(is_on_time) AS estimated_orders,
       COUNT(*) FILTER (WHERE is_on_time) AS on_time_orders,
       COUNT(*) FILTER (WHERE order_status = 'delivered' AND delivery_days IS NULL)
           AS excluded_durations
FROM {{ ref('fct_orders') }}
GROUP BY purchased_at::date, order_status
