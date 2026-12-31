-- One row per customer_unique_id. The cutoff is exclusive.
{% set cutoff = var('rfm_cutoff', '2018-08-30') %}
WITH purchases AS (
    SELECT customer_unique_id, max(purchase_date) AS last_purchase_date,
           count(*) AS frequency, sum(revenue) AS monetary
    FROM {{ ref('customer_analytics') }}
    WHERE purchase_date < DATE '{{ cutoff }}'
    GROUP BY customer_unique_id
), ranked AS (
    SELECT *, DATE '{{ cutoff }}' AS snapshot_date,
           DATE '{{ cutoff }}' - last_purchase_date AS recency_days,
           ntile(5) OVER (ORDER BY monetary DESC, customer_unique_id) AS monetary_quintile
    FROM purchases
)
SELECT *, monetary_quintile = 1 AS is_high_value,
       CASE
           WHEN recency_days > 180 THEN 'At risk'
           WHEN frequency >= 2 AND monetary_quintile = 1 THEN 'VIP'
           WHEN frequency >= 2 THEN 'Loyal'
           WHEN recency_days <= 30 THEN 'New'
           ELSE 'One-time'
       END AS segment
FROM ranked
