{{ config(materialized='view') }}

WITH source_data AS (
    SELECT
        id,
        CAST(magnitude AS DOUBLE) AS magnitude,
        place,
        CAST(event_time_ms AS BIGINT) AS event_time_ms,
        CAST(longitude AS DOUBLE) AS longitude,
        CAST(latitude AS DOUBLE) AS latitude,
        CAST(depth_km AS DOUBLE) AS depth_km,
        alert,
        CAST(tsunami AS INTEGER) AS tsunami,
        url
    FROM {{ source('raw', 'raw_earthquakes') }}
    WHERE id IS NOT NULL
      AND magnitude IS NOT NULL
      AND event_time_ms IS NOT NULL
)

SELECT
    id,
    ROUND(magnitude, 2) AS magnitude,
    CASE
        WHEN magnitude < 4.0 THEN 'Menor'
        WHEN magnitude < 5.0 THEN 'Moderado'
        WHEN magnitude < 6.0 THEN 'Fuerte'
        ELSE 'Mayor'
    END AS magnitude_category,
    COALESCE(NULLIF(TRIM(place), ''), 'Ubicación desconocida') AS place,
    CASE
        WHEN place IS NULL OR TRIM(place) = '' THEN 'Desconocido'
        WHEN CONTAINS(place, ',') THEN TRIM(SPLIT_PART(place, ',', -1))
        ELSE TRIM(place)
    END AS region,
    CAST(EPOCH_MS(event_time_ms) AS TIMESTAMP) AS event_time_utc,
    CAST(EPOCH_MS(event_time_ms) AS DATE) AS event_date_utc,
    longitude,
    latitude,
    ROUND(COALESCE(depth_km, 0.0), 2) AS depth_km,
    COALESCE(NULLIF(TRIM(alert), ''), 'none') AS alert,
    COALESCE(tsunami, 0) AS tsunami,
    url
FROM source_data
