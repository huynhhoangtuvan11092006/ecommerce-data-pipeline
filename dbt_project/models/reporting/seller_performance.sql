SELECT d.calendar_date AS purchase_date, s.seller_id,
       COUNT(*) AS item_count, COUNT(DISTINCT i.order_id) AS delivered_orders,
       SUM(i.price) AS revenue
FROM {{ ref('fct_order_items') }} AS i
JOIN {{ ref('dim_date') }} AS d ON d.date_key = i.purchase_date_key
JOIN {{ ref('dim_sellers') }} AS s USING (seller_key)
WHERE i.order_status = 'delivered'
GROUP BY d.calendar_date, s.seller_id
