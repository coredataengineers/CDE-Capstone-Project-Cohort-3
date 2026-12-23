WITH source_data AS (

    SELECT *
    FROM {{ source('postgres', 'restaurants') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(restaurant_id), '') AS restaurant_id,
        NULLIF(TRIM(restaurant_name), '') AS restaurant_name,
        LOWER(NULLIF(TRIM(cuisine_type), '')) AS cuisine_type,
        LOWER(NULLIF(TRIM(city), '')) AS city,
        NULLIF(TRIM(street_address), '') AS street_address,
        latitude,
        longitude,
        avg_prep_time_mins,
        is_active,
        created_at,
        updated_at,
        _loaded_at,
        sf_source_file,
        sf_source_row_number,
        sf_file_content_key,
        sf_loaded_at

    FROM source_data

)

SELECT *
FROM standardized
