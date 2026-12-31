-- Compare the daily breakdowns without adding seller-level order counts.
WITH products AS (
    SELECT purchase_date, sum(revenue) AS product_sales
    FROM {{ ref('top_products') }} GROUP BY purchase_date
), sellers AS (
    SELECT purchase_date, sum(revenue) AS seller_sales
    FROM {{ ref('seller_performance') }} GROUP BY purchase_date
), customers AS (
    SELECT purchase_date, sum(revenue) AS customer_sales, count(*) AS purchases
    FROM {{ ref('customer_analytics') }} GROUP BY purchase_date
), logistics AS (
    SELECT purchase_date, sum(order_count) AS orders,
           sum(on_time_orders) AS on_time, sum(estimated_orders) AS eligible,
           sum(timed_orders) AS timed
    FROM {{ ref('logistics_performance') }} GROUP BY purchase_date
)
SELECT purchase_date
FROM {{ ref('revenue_trends') }}
FULL JOIN products USING (purchase_date)
FULL JOIN sellers USING (purchase_date)
FULL JOIN customers USING (purchase_date)
FULL JOIN logistics USING (purchase_date)
WHERE revenue IS DISTINCT FROM coalesce(product_sales, 0)
   OR revenue IS DISTINCT FROM coalesce(seller_sales, 0)
   OR revenue IS DISTINCT FROM coalesce(customer_sales, 0)
   OR delivered_orders IS DISTINCT FROM coalesce(purchases, 0)
   OR total_orders IS DISTINCT FROM coalesce(orders, 0)
   OR on_time > eligible OR eligible > timed OR timed > delivered_orders
