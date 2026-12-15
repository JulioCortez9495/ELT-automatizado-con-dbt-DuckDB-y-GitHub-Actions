{{ config(materialized='table') }}

SELECT
    event_date_utc,
    COUNT(*) AS total_events,
    ROUND(MAX(magnitude), 2) AS max_magnitude,
    ROUND(AVG(magnitude), 2) AS avg_magnitude
FROM {{ ref('stg_earthquakes') }}
GROUP BY event_date_utc
ORDER BY event_date_utc ASC
