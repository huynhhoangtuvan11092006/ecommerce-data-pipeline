WITH points AS (
    SELECT DISTINCT geolocation_zip_code_prefix AS zip_prefix,
           geolocation_lat, geolocation_lng
    FROM {{ ref('stg_geolocation') }}
    WHERE geolocation_zip_code_prefix IS NOT NULL
      AND geolocation_lat BETWEEN -90 AND 90
      AND geolocation_lng BETWEEN -180 AND 180
)
SELECT zip_prefix, AVG(geolocation_lat) AS latitude, AVG(geolocation_lng) AS longitude
FROM points
GROUP BY zip_prefix
