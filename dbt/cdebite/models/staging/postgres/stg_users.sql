WITH source_data AS (

    SELECT *
    FROM {{ source('postgres', 'users') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(user_id), '') AS user_id,
        NULLIF(TRIM(full_name), '') AS full_name,
        LOWER(NULLIF(TRIM(email), '')) AS email,
        NULLIF(TRIM(phone_number), '') AS phone_number,
        LOWER(NULLIF(TRIM(city), '')) AS city,
        signup_at,
        LOWER(NULLIF(TRIM(account_status), '')) AS account_status,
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
