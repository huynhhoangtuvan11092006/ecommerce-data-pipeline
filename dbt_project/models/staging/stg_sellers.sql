SELECT
    NULLIF(TRIM(seller_id), '') AS seller_id,
    NULLIF(TRIM(seller_zip_code_prefix), '') AS seller_zip_code_prefix,
    NULLIF(TRIM(seller_city), '') AS seller_city,
    UPPER(NULLIF(TRIM(seller_state), '')) AS seller_state,
    _source_file,
    _load_id,
    _loaded_at
FROM {{ source('raw', 'sellers') }}
