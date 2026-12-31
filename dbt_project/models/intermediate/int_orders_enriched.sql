WITH orders AS (
    SELECT o.*,
           CASE WHEN order_status = 'delivered' AND delivered_at >= purchased_at
                THEN EXTRACT(EPOCH FROM (delivered_at - purchased_at)) / 86400.0
           END AS delivery_days
    FROM {{ ref('stg_orders') }} AS o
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
LEFT JOIN {{ ref('int_customer_identity') }} AS c ON c.customer_id = o.customer_id
LEFT JOIN {{ ref('int_order_items_aggregated') }} AS i ON i.order_id = o.order_id
LEFT JOIN {{ ref('int_payments_aggregated') }} AS p ON p.order_id = o.order_id
LEFT JOIN {{ ref('int_reviews_aggregated') }} AS r ON r.order_id = o.order_id
