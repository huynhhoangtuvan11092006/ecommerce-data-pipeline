-- Reference queries for the entire snapshot. For a period, filter purchase_date
-- >= start_date AND purchase_date < end_date before grouping in each query.
-- Replace 'month' with 'day', 'quarter' or 'year' for other calendar buckets.
SELECT date_trunc('month', purchase_date::timestamp)::date AS month_start,
       SUM(total_orders) AS total_orders, SUM(delivered_orders) AS delivered_orders,
       SUM(revenue) AS revenue, SUM(freight) AS freight, SUM(payments) AS payments,
       SUM(revenue) / NULLIF(SUM(delivered_orders), 0) AS average_order_value,
       SUM(canceled_orders)::numeric / NULLIF(SUM(total_orders), 0) AS cancellation_rate
FROM reporting.revenue_trends
GROUP BY 1 ORDER BY 1;

WITH buyers AS (
    SELECT customer_unique_id, COUNT(*) AS purchases
    FROM reporting.customer_analytics
    GROUP BY customer_unique_id
)
SELECT COUNT(*) AS buyers,
       COUNT(*) FILTER (WHERE purchases >= 2) AS returning_buyers,
       (COUNT(*) FILTER (WHERE purchases >= 2))::numeric / NULLIF(COUNT(*), 0)
           AS returning_rate
FROM buyers;

-- Monetary quintiles use all delivered history through the simulated cutoff.
WITH totals AS (
    SELECT customer_unique_id, SUM(revenue) AS monetary
    FROM reporting.customer_analytics
    GROUP BY customer_unique_id
)
SELECT customer_unique_id, monetary,
       NTILE(5) OVER (ORDER BY monetary DESC, customer_unique_id) AS monetary_quintile
FROM totals;

SELECT customer_state, SUM(revenue) AS revenue
FROM reporting.customer_analytics
GROUP BY customer_state ORDER BY revenue DESC, customer_state;

SELECT product_id, SUM(item_count) AS units, SUM(revenue) AS revenue
FROM reporting.top_products
GROUP BY product_id ORDER BY units DESC, revenue DESC, product_id LIMIT 10;

SELECT category_label, SUM(item_count) AS units, SUM(revenue) AS revenue
FROM reporting.top_products
GROUP BY category_label ORDER BY units DESC, revenue DESC, category_label LIMIT 10;

SELECT seller_id, SUM(revenue) AS revenue, SUM(item_count) AS units,
       SUM(delivered_orders) AS delivered_orders
FROM reporting.seller_performance
GROUP BY seller_id ORDER BY revenue DESC, seller_id LIMIT 10;

SELECT SUM(total_delivery_days) / NULLIF(SUM(timed_orders), 0) AS average_delivery_days,
       SUM(on_time_orders)::numeric / NULLIF(SUM(estimated_orders), 0) AS on_time_rate,
       SUM(excluded_durations) AS excluded_durations
FROM reporting.logistics_performance
WHERE order_status = 'delivered';
