WITH source_data AS (

    SELECT *
    FROM {{ source('postgres', 'orders') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(order_id), '') AS order_id,
        NULLIF(TRIM(user_id), '') AS user_id,
        NULLIF(TRIM(restaurant_id), '') AS restaurant_id,
        delivery_latitude,
        delivery_longitude,
        NULLIF(TRIM(courier_id), '') AS courier_id,
        NULLIF(TRIM(promo_code), '') AS promo_code,
        LOWER(NULLIF(TRIM(order_status), '')) AS order_status,
        subtotal_amount,
        delivery_fee,
        discount_amount,
        total_amount,
        placed_at,
        preparing_at,
        picked_up_at,
        delivered_at,
        cancelled_at,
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
