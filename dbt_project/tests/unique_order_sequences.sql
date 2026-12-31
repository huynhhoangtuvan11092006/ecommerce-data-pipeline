-- A line number or payment sequence is unique only within its order.
SELECT order_id, order_item_id AS sequence_id, 'item' AS branch
FROM {{ ref('fct_order_items') }}
GROUP BY order_id, order_item_id HAVING count(*) > 1
UNION ALL
SELECT order_id, payment_sequential, 'payment'
FROM {{ ref('fct_payments') }}
GROUP BY order_id, payment_sequential HAVING count(*) > 1
