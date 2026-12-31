SELECT d.calendar_date AS purchase_date, p.product_id, p.category_label,
       COUNT(*) AS item_count, SUM(i.price) AS revenue
FROM {{ ref('fct_order_items') }} AS i
JOIN {{ ref('dim_date') }} AS d ON d.date_key = i.purchase_date_key
JOIN {{ ref('dim_products') }} AS p USING (product_key)
WHERE i.order_status = 'delivered'
GROUP BY d.calendar_date, p.product_id, p.category_label
