WITH source_data AS (

    SELECT *
    FROM {{ source('postgres', 'payments') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(payment_id), '') AS payment_id,
        NULLIF(TRIM(order_id), '') AS order_id,
        LOWER(NULLIF(TRIM(payment_method), '')) AS payment_method,
        LOWER(NULLIF(TRIM(payment_status), '')) AS payment_status,
        amount,
        UPPER(NULLIF(TRIM(currency), '')) AS currency,
        NULLIF(TRIM(provider_txn_ref), '') AS provider_txn_ref,
        attempt_number,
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
