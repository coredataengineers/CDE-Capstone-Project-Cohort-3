WITH source_data AS (

    SELECT *
    FROM {{ source('s3', 'driver_gps_pings') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(ping_id), '') AS ping_id,
        NULLIF(TRIM(courier_id), '') AS courier_id,
        NULLIF(TRIM(order_id), '') AS order_id,
        ping_timestamp,
        received_at,
        latitude,
        longitude,
        speed_kmh,
        heading_deg,
        accuracy_m,
        LOWER(NULLIF(TRIM(courier_status), '')) AS courier_status,
        battery_pct,
        year,
        month,
        day,
        _source_key,
        _source_last_modified,
        _loaded_at,
        sf_source_file,
        sf_source_row_number,
        sf_file_content_key,
        sf_loaded_at

    FROM source_data

)

SELECT *
FROM standardized
