SELECT
    NULLIF(TRIM(order_id), '') AS order_id,
    NULLIF(TRIM(order_item_id), '')::integer AS order_item_id,
    NULLIF(TRIM(product_id), '') AS product_id,
    NULLIF(TRIM(seller_id), '') AS seller_id,
    NULLIF(TRIM(shipping_limit_date), '')::timestamp AS shipping_deadline_at,
    NULLIF(TRIM(price), '')::numeric(12,2) AS price,
    NULLIF(TRIM(freight_value), '')::numeric(12,2) AS freight_value,
    _source_file,
    _load_id,
    _loaded_at
FROM {{ source('raw', 'order_items') }}
