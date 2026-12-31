{{ config(
    materialized='incremental',
    unique_key=['order_id', 'order_item_id'],
    incremental_strategy='delete+insert',
    on_schema_change='fail'
) }}

-- One row per (order_id, order_item_id).
SELECT i.order_id, i.order_item_id, c.customer_key, d.date_key AS purchase_date_key,
       p.product_key, s.seller_key, o.order_status, i.price, i.freight_value
FROM {{ ref('stg_order_items') }} AS i
LEFT JOIN {{ ref('int_orders_enriched') }} AS o USING (order_id)
LEFT JOIN {{ ref('dim_customers') }} AS c USING (customer_unique_id)
LEFT JOIN {{ ref('dim_date') }} AS d ON d.calendar_date = o.purchased_at::date
LEFT JOIN {{ ref('dim_products') }} AS p USING (product_id)
LEFT JOIN {{ ref('dim_sellers') }} AS s USING (seller_id)

{% if is_incremental() and var('replay_date', '') %}
WHERE i.order_id IN (SELECT order_id FROM daily_ops.changed_orders)
{% elif is_incremental() %}
-- Compare all business columns so corrections to older orders are included.
EXCEPT ALL
SELECT order_id, order_item_id, customer_key, purchase_date_key,
       product_key, seller_key, order_status, price, freight_value
FROM {{ this }}
{% endif %}
