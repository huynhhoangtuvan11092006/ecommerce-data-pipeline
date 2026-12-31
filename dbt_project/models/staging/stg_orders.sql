SELECT
    NULLIF(TRIM(order_id), '') AS order_id,
    NULLIF(TRIM(customer_id), '') AS customer_id,
    LOWER(NULLIF(TRIM(order_status), '')) AS order_status,
    NULLIF(TRIM(order_purchase_timestamp), '')::timestamp AS purchased_at,
    NULLIF(TRIM(order_approved_at), '')::timestamp AS approved_at,
    NULLIF(TRIM(order_delivered_carrier_date), '')::timestamp AS handed_to_carrier_at,
    NULLIF(TRIM(order_delivered_customer_date), '')::timestamp AS delivered_at,
    NULLIF(TRIM(order_estimated_delivery_date), '')::timestamp AS estimated_delivery_at,
    _source_file,
    _load_id,
    _loaded_at
FROM {{ source('raw', 'orders') }}
