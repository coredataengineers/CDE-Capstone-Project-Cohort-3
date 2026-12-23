WITH source_data AS (

    SELECT *
    FROM {{ source('google_sheets', 'restaurant_commission_contracts') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(contract_id), '') AS contract_id,
        NULLIF(TRIM(restaurant_id), '') AS restaurant_id,
        NULLIF(TRIM(restaurant_name), '') AS restaurant_name,
        TRY_TO_DECIMAL(NULLIF(TRIM(commission_pct), ''), 18, 4) AS commission_pct,
        TRY_TO_DECIMAL(NULLIF(TRIM(onboarding_fee), ''), 18, 4) AS onboarding_fee,
        TRY_TO_DATE(NULLIF(TRIM(effective_from), '')) AS effective_from,
        TRY_TO_DATE(NULLIF(TRIM(effective_to), '')) AS effective_to,
        commission_pct AS commission_pct_raw,
        onboarding_fee AS onboarding_fee_raw,
        effective_from AS effective_from_raw,
        effective_to AS effective_to_raw,
        _loaded_at,
        sf_source_file,
        sf_source_row_number,
        sf_file_content_key,
        sf_loaded_at

    FROM source_data

)

SELECT *
FROM standardized
