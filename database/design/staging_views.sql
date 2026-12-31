-- Reference SQL for design checks. dbt owns the live views.
-- Preserve one row per raw row. Validate formats before consuming typed values.
BEGIN;

CREATE SCHEMA IF NOT EXISTS staging;

CREATE VIEW staging.stg_customers AS
SELECT
    NULLIF(TRIM(customer_id), '') AS customer_id,
    NULLIF(TRIM(customer_unique_id), '') AS customer_unique_id,
    NULLIF(TRIM(customer_zip_code_prefix), '') AS customer_zip_code_prefix,
    NULLIF(TRIM(customer_city), '') AS customer_city,
    UPPER(NULLIF(TRIM(customer_state), '')) AS customer_state,
    _source_file,
    _load_id,
    _loaded_at
FROM raw.customers;

CREATE VIEW staging.stg_geolocation AS
SELECT
    NULLIF(TRIM(geolocation_zip_code_prefix), '') AS geolocation_zip_code_prefix,
    NULLIF(TRIM(geolocation_lat), '')::double precision AS geolocation_lat,
    NULLIF(TRIM(geolocation_lng), '')::double precision AS geolocation_lng,
    NULLIF(TRIM(geolocation_city), '') AS geolocation_city,
    UPPER(NULLIF(TRIM(geolocation_state), '')) AS geolocation_state,
    _source_file,
    _load_id,
    _loaded_at
FROM raw.geolocation;

CREATE VIEW staging.stg_orders AS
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
FROM raw.orders;

CREATE VIEW staging.stg_order_items AS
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
FROM raw.order_items;

CREATE VIEW staging.stg_order_payments AS
SELECT
    NULLIF(TRIM(order_id), '') AS order_id,
    NULLIF(TRIM(payment_sequential), '')::integer AS payment_sequential,
    LOWER(NULLIF(TRIM(payment_type), '')) AS payment_type,
    NULLIF(TRIM(payment_installments), '')::integer AS payment_installments,
    NULLIF(TRIM(payment_value), '')::numeric(12,2) AS payment_value,
    _source_file,
    _load_id,
    _loaded_at
FROM raw.order_payments;

CREATE VIEW staging.stg_order_reviews AS
SELECT
    NULLIF(TRIM(review_id), '') AS review_id,
    NULLIF(TRIM(order_id), '') AS order_id,
    NULLIF(TRIM(review_score), '')::integer AS review_score,
    NULLIF(TRIM(review_comment_title), '') AS review_comment_title,
    NULLIF(TRIM(review_comment_message), '') AS review_comment_message,
    NULLIF(TRIM(review_creation_date), '')::timestamp AS review_created_at,
    NULLIF(TRIM(review_answer_timestamp), '')::timestamp AS review_answered_at,
    _source_file,
    _load_id,
    _loaded_at
FROM raw.order_reviews;

CREATE VIEW staging.stg_products AS
SELECT
    NULLIF(TRIM(product_id), '') AS product_id,
    LOWER(NULLIF(TRIM(product_category_name), '')) AS product_category_name,
    NULLIF(TRIM(product_name_lenght), '')::integer AS product_name_length,
    NULLIF(TRIM(product_description_lenght), '')::integer AS product_description_length,
    NULLIF(TRIM(product_photos_qty), '')::integer AS product_photos_qty,
    NULLIF(TRIM(product_weight_g), '')::integer AS product_weight_g,
    NULLIF(TRIM(product_length_cm), '')::integer AS product_length_cm,
    NULLIF(TRIM(product_height_cm), '')::integer AS product_height_cm,
    NULLIF(TRIM(product_width_cm), '')::integer AS product_width_cm,
    _source_file,
    _load_id,
    _loaded_at
FROM raw.products;

CREATE VIEW staging.stg_sellers AS
SELECT
    NULLIF(TRIM(seller_id), '') AS seller_id,
    NULLIF(TRIM(seller_zip_code_prefix), '') AS seller_zip_code_prefix,
    NULLIF(TRIM(seller_city), '') AS seller_city,
    UPPER(NULLIF(TRIM(seller_state), '')) AS seller_state,
    _source_file,
    _load_id,
    _loaded_at
FROM raw.sellers;

CREATE VIEW staging.stg_category_translation AS
SELECT
    LOWER(NULLIF(TRIM(product_category_name), '')) AS product_category_name,
    LOWER(NULLIF(TRIM(product_category_name_english), '')) AS product_category_name_english,
    _source_file,
    _load_id,
    _loaded_at
FROM raw.category_translation;

COMMIT;
