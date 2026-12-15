{{ config(materialized='table') }}

SELECT
    id,
    event_time_utc,
    STRFTIME(event_time_utc, '%Y-%m-%d %H:%M UTC') AS event_time_formatted,
    place,
    region,
    magnitude,
    magnitude_category,
    depth_km,
    alert,
    tsunami,
    url
FROM {{ ref('stg_earthquakes') }}
ORDER BY magnitude DESC, event_time_utc DESC
LIMIT 15
