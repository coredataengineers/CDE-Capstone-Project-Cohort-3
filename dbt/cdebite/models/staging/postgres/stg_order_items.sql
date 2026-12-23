WITH source_data AS (

    SELECT *
    FROM {{ source('postgres', 'order_items') }}

),

standardized AS (

    SELECT
        NULLIF(TRIM(order_item_id), '') AS order_item_id,
        NULLIF(TRIM(order_id), '') AS order_id,
        NULLIF(TRIM(item_name), '') AS item_name,
        LOWER(NULLIF(TRIM(item_category), '')) AS item_category,
        quantity,
        unit_price,
        line_total,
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
