WITH source_data AS (

    SELECT *
    FROM {{ source('google_sheets', 'marketing_campaigns_promos') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(campaign_promo_id), '') AS campaign_promo_id,
        NULLIF(TRIM(campaign_name), '') AS campaign_name,
        NULLIF(TRIM(promo_code), '') AS promo_code,
        LOWER(NULLIF(TRIM(discount_type), '')) AS discount_type,
        TRY_TO_DECIMAL(NULLIF(TRIM(discount_value), ''), 18, 4) AS discount_value,
        TRY_TO_DECIMAL(NULLIF(TRIM(min_order_subtotal), ''), 18, 4) AS min_order_subtotal,
        TRY_TO_DATE(NULLIF(TRIM(start_date), '')) AS start_date,
        TRY_TO_DATE(NULLIF(TRIM(end_date), '')) AS end_date,
        LOWER(NULLIF(TRIM(target_city), '')) AS target_city,
        discount_value AS discount_value_raw,
        min_order_subtotal AS min_order_subtotal_raw,
        start_date AS start_date_raw,
        end_date AS end_date_raw,
        _loaded_at,
        sf_source_file,
        sf_source_row_number,
        sf_file_content_key,
        sf_loaded_at

    FROM source_data

)

SELECT *
FROM standardized
