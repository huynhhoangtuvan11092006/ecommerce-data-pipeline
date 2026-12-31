SELECT
    LOWER(NULLIF(TRIM(product_category_name), '')) AS product_category_name,
    LOWER(NULLIF(TRIM(product_category_name_english), '')) AS product_category_name_english,
    _source_file,
    _load_id,
    _loaded_at
FROM {{ source('raw', 'category_translation') }}
