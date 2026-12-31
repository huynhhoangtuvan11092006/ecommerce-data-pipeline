SELECT p.*,
       COALESCE(t.product_category_name_english, p.product_category_name, 'Unknown')
           AS category_label
FROM {{ ref('stg_products') }} AS p
LEFT JOIN {{ ref('stg_category_translation') }} AS t USING (product_category_name)
