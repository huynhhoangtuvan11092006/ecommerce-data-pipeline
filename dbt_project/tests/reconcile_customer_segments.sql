-- Aggregate item prices separately so order counts cannot fan out.
WITH amounts AS (
    SELECT order_id, sum(price) AS total
    FROM {{ ref('stg_order_items') }}
    GROUP BY order_id
), expected AS (
    SELECT c.customer_unique_id, max(o.purchased_at::date) AS last_purchase_date,
           count(DISTINCT o.order_id) AS frequency, sum(a.total) AS monetary
    FROM {{ ref('stg_orders') }} o
    JOIN {{ ref('stg_customers') }} c USING (customer_id)
    LEFT JOIN amounts a USING (order_id)
    WHERE o.order_status = 'delivered' AND o.purchased_at < DATE '{{ var("rfm_cutoff", "2018-08-30") }}'
    GROUP BY c.customer_unique_id
)
SELECT customer_unique_id
FROM expected e FULL JOIN {{ ref('customer_segments') }} s USING (customer_unique_id)
WHERE (e.last_purchase_date, e.frequency, e.monetary, DATE '{{ var("rfm_cutoff", "2018-08-30") }}' - e.last_purchase_date)
      IS DISTINCT FROM (s.last_purchase_date, s.frequency, s.monetary, s.recency_days)
