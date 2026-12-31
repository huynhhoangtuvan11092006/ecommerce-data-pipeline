-- Include days without orders between the first and last purchase.
WITH bounds AS (
    SELECT MIN(purchased_at)::date AS first_day, MAX(purchased_at)::date AS last_day
    FROM {{ ref('stg_orders') }}
), days AS (
    SELECT first_day + generate_series(0, last_day - first_day) AS calendar_date
    FROM bounds
)
SELECT to_char(calendar_date, 'YYYYMMDD')::integer AS date_key,
       calendar_date,
       EXTRACT(YEAR FROM calendar_date)::integer AS calendar_year,
       EXTRACT(QUARTER FROM calendar_date)::smallint AS calendar_quarter,
       EXTRACT(MONTH FROM calendar_date)::smallint AS calendar_month
FROM days
