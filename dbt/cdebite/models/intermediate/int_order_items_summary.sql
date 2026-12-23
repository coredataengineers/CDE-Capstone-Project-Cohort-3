SELECT
    order_id,
    COUNT(*) AS order_line_count,
    SUM(quantity) AS total_items,
    SUM(line_total) AS items_subtotal

FROM {{ ref('int_order_items_current') }}

GROUP BY order_id