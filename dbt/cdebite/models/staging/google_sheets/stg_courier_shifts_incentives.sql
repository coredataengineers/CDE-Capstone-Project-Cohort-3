WITH source_data AS (

    SELECT *
    FROM {{ source('google_sheets', 'courier_shifts_incentives') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(shift_id), '') AS shift_id,
        NULLIF(TRIM(courier_id), '') AS courier_id,
        LOWER(NULLIF(TRIM(city), '')) AS city,
        LOWER(NULLIF(TRIM(vehicle_type), '')) AS vehicle_type,
        TRY_TO_TIMESTAMP_NTZ(NULLIF(TRIM(shift_start_ts), '')) AS shift_start_ts,
        TRY_TO_TIMESTAMP_NTZ(NULLIF(TRIM(shift_end_ts), '')) AS shift_end_ts,
        TRY_TO_DECIMAL(NULLIF(TRIM(base_hourly_rate), ''), 18, 4) AS base_hourly_rate,
        TRY_TO_DECIMAL(NULLIF(TRIM(peak_bonus_per_order), ''), 18, 4) AS peak_bonus_per_order,
        shift_start_ts AS shift_start_ts_raw,
        shift_end_ts AS shift_end_ts_raw,
        base_hourly_rate AS base_hourly_rate_raw,
        peak_bonus_per_order AS peak_bonus_per_order_raw,
        _loaded_at,
        sf_source_file,
        sf_source_row_number,
        sf_file_content_key,
        sf_loaded_at

    FROM source_data

)

SELECT *
FROM standardized
