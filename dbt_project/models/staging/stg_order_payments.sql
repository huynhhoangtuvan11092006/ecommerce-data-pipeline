SELECT
    NULLIF(TRIM(order_id), '') AS order_id,
    NULLIF(TRIM(payment_sequential), '')::integer AS payment_sequential,
    LOWER(NULLIF(TRIM(payment_type), '')) AS payment_type,
    NULLIF(TRIM(payment_installments), '')::integer AS payment_installments,
    NULLIF(TRIM(payment_value), '')::numeric(12,2) AS payment_value,
    _source_file,
    _load_id,
    _loaded_at
FROM {{ source('raw', 'order_payments') }}
