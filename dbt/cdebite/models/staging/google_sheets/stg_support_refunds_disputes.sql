WITH source_data AS (

    SELECT *
    FROM {{ source('google_sheets', 'support_refunds_disputes') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(ticket_id), '') AS ticket_id,
        NULLIF(TRIM(order_id), '') AS order_id,
        NULLIF(TRIM(reason), '') AS reason,
        TRY_TO_DECIMAL(NULLIF(TRIM(refund_amount), ''), 18, 4) AS refund_amount,
        LOWER(NULLIF(TRIM(status), '')) AS status,
        TRY_TO_TIMESTAMP_NTZ(NULLIF(TRIM(created_at), '')) AS created_at,
        refund_amount AS refund_amount_raw,
        created_at AS created_at_raw,
        _loaded_at,
        sf_source_file,
        sf_source_row_number,
        sf_file_content_key,
        sf_loaded_at

    FROM source_data

)

SELECT *
FROM standardized
