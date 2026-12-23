WITH source_data AS (

    SELECT *
    FROM {{ source('s3', 'app_events') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(event_id), '') AS event_id,
        NULLIF(TRIM(session_id), '') AS session_id,
        NULLIF(TRIM(user_id), '') AS user_id,
        NULLIF(TRIM(order_id), '') AS order_id,
        NULLIF(TRIM(restaurant_id), '') AS restaurant_id,
        LOWER(NULLIF(TRIM(event_name), '')) AS event_name,
        event_timestamp,
        ingested_at,
        NULLIF(TRIM(promo_code), '') AS promo_code,
        LOWER(NULLIF(TRIM(device_platform), '')) AS device_platform,
        NULLIF(TRIM(app_version), '') AS app_version,
        LOWER(NULLIF(TRIM(city), '')) AS city,
        event_properties,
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
