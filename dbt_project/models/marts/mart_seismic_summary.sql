{{ config(materialized='table') }}

SELECT
    magnitude_category,
    COUNT(*) AS total_events,
    ROUND(AVG(magnitude), 2) AS avg_magnitude,
    ROUND(MAX(magnitude), 2) AS max_magnitude,
    ROUND(AVG(depth_km), 2) AS avg_depth_km,
    SUM(CASE WHEN tsunami = 1 THEN 1 ELSE 0 END) AS tsunami_alert_count
FROM {{ ref('stg_earthquakes') }}
GROUP BY magnitude_category
ORDER BY
    CASE magnitude_category
        WHEN 'Mayor' THEN 1
        WHEN 'Fuerte' THEN 2
        WHEN 'Moderado' THEN 3
        WHEN 'Menor' THEN 4
        ELSE 5
    END
