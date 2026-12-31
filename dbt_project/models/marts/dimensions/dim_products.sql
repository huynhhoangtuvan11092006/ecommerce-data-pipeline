SELECT product_id AS product_key, product_id, product_category_name,
       category_label, product_weight_g
FROM {{ ref('int_products_enriched') }}
