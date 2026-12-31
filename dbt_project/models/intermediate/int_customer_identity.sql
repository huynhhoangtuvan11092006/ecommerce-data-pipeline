SELECT c.customer_id, c.customer_unique_id, c.customer_city, c.customer_state,
       c.customer_zip_code_prefix, g.latitude, g.longitude
FROM {{ ref('stg_customers') }} AS c
LEFT JOIN {{ ref('int_geolocation_aggregated') }} AS g
    ON c.customer_zip_code_prefix = g.zip_prefix
