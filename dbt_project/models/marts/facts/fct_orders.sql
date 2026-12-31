{% if var('replay_date', '') %}
{{ config(materialized='incremental', unique_key='order_id', incremental_strategy='delete+insert') }}
{% endif %}
-- One row per order, including canceled orders and missing child records.
SELECT o.order_id, c.customer_key, d.date_key AS purchase_date_key,
       o.order_status, o.customer_state, o.customer_city, o.purchased_at,
       o.approved_at, o.handed_to_carrier_at, o.delivered_at, o.estimated_delivery_at,
       o.item_count::integer AS item_count, o.payment_count::integer AS payment_count,
       o.review_count::integer AS review_count,
       o.item_total::numeric(18,2) AS item_total,
       o.freight_total::numeric(18,2) AS freight_total,
       o.payment_total::numeric(18,2) AS payment_total,
       o.avg_review_score, o.delivery_days, o.is_on_time
FROM {{ ref('int_orders_enriched') }} AS o
LEFT JOIN {{ ref('dim_customers') }} AS c USING (customer_unique_id)
LEFT JOIN {{ ref('dim_date') }} AS d ON d.calendar_date = o.purchased_at::date
{% if is_incremental() and var('replay_date', '') %}
WHERE o.order_id IN (SELECT order_id FROM daily_ops.changed_orders)
{% endif %}
