{% if var('replay_date', '') %}
{{ config(materialized='incremental', unique_key=['order_id','payment_sequential'], incremental_strategy='delete+insert') }}
{% endif %}
-- One row per (order_id, payment_sequential). Date refers to purchase.
SELECT p.order_id, p.payment_sequential, c.customer_key,
       d.date_key AS purchase_date_key, o.order_status,
       p.payment_type, p.payment_installments, p.payment_value
FROM {{ ref('stg_order_payments') }} AS p
LEFT JOIN {{ ref('int_orders_enriched') }} AS o USING (order_id)
LEFT JOIN {{ ref('dim_customers') }} AS c USING (customer_unique_id)
LEFT JOIN {{ ref('dim_date') }} AS d ON d.calendar_date = o.purchased_at::date
{% if is_incremental() and var('replay_date', '') %}
WHERE p.order_id IN (SELECT order_id FROM daily_ops.changed_orders)
{% endif %}
