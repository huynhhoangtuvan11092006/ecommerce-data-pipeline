SELECT
    NULLIF(TRIM(geolocation_zip_code_prefix), '') AS geolocation_zip_code_prefix,
    NULLIF(TRIM(geolocation_lat), '')::double precision AS geolocation_lat,
    NULLIF(TRIM(geolocation_lng), '')::double precision AS geolocation_lng,
    NULLIF(TRIM(geolocation_city), '') AS geolocation_city,
    UPPER(NULLIF(TRIM(geolocation_state), '')) AS geolocation_state,
    _source_file,
    _load_id,
    _loaded_at
FROM {{ source('raw', 'geolocation') }}
