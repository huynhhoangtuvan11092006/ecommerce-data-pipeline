WITH children AS (
    SELECT order_id, customer_key, purchase_date_key, order_status, 'item' AS branch
    FROM {{ ref('fct_order_items') }}
    UNION ALL
    SELECT order_id, customer_key, purchase_date_key, order_status, 'payment'
    FROM {{ ref('fct_payments') }}
)
SELECT c.order_id, c.branch
FROM children c
LEFT JOIN {{ ref('fct_orders') }} o USING (order_id)
WHERE (c.customer_key, c.purchase_date_key, c.order_status)
   IS DISTINCT FROM (o.customer_key, o.purchase_date_key, o.order_status)
