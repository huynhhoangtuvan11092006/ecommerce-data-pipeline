SELECT s.order_id
FROM {{ ref('stg_orders') }} s
LEFT JOIN {{ ref('int_orders_enriched') }} e USING (order_id)
LEFT JOIN {{ ref('fct_orders') }} f USING (order_id)
WHERE e.order_id IS NULL OR f.order_id IS NULL
