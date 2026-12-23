WITH source_data AS (

    SELECT *
    FROM {{ source('postgres', 'couriers') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(courier_id), '') AS courier_id,
        NULLIF(TRIM(full_name), '') AS full_name,
        NULLIF(TRIM(phone_number), '') AS phone_number,
        LOWER(NULLIF(TRIM(city), '')) AS city,
        LOWER(NULLIF(TRIM(vehicle_type), '')) AS vehicle_type,
        created_at,
        _loaded_at,
        sf_source_file,
        sf_source_row_number,
        sf_file_content_key,
        sf_loaded_at

    FROM source_data

)

SELECT *
FROM standardized
