SELECT o.order_id, o.purchased_at::date AS purchase_date,
       c.customer_unique_id, o.customer_state, o.customer_city, o.item_total AS revenue
FROM {{ ref('fct_orders') }} AS o
JOIN {{ ref('dim_customers') }} AS c USING (customer_key)
WHERE o.order_status = 'delivered'
