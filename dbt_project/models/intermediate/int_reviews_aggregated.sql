SELECT order_id,
       COUNT(*) AS review_count,
       AVG(review_score) AS avg_review_score
FROM {{ ref('stg_order_reviews') }}
GROUP BY order_id
