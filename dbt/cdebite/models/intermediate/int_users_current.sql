-- Retain the latest available record per business identifier.

WITH source_data AS (

    SELECT *
    FROM {{ ref('stg_users') }}

)

SELECT
    *,
    COUNT(*) OVER (
        PARTITION BY user_id
    ) AS source_record_count

FROM source_data

QUALIFY ROW_NUMBER() OVER (
    PARTITION BY user_id
    ORDER BY
        updated_at DESC NULLS LAST,
            _loaded_at DESC NULLS LAST,
            sf_loaded_at DESC NULLS LAST,
            sf_source_file DESC,
            sf_source_row_number DESC
) = 1
