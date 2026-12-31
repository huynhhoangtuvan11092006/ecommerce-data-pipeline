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
FROM {{ source('raw', 'order_reviews') }}
