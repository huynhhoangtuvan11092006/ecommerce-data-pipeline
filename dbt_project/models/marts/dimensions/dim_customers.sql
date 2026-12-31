-- One buyer across all orders, independent of shipping address.
SELECT DISTINCT customer_unique_id AS customer_key, customer_unique_id
FROM {{ ref('int_customer_identity') }}
