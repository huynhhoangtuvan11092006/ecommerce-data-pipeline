SELECT order_id FROM {{ ref('fct_order_items') }}
WHERE price < 0 OR freight_value < 0
UNION ALL
SELECT order_id FROM {{ ref('fct_payments') }}
WHERE payment_value < 0 OR payment_installments < 0
UNION ALL
SELECT order_id FROM {{ ref('fct_orders') }}
WHERE delivered_at < purchased_at OR delivery_days < 0
   OR (payment_count = 0 AND payment_total IS NOT NULL)
