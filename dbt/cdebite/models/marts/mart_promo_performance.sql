WITH delivered_orders AS (

    SELECT
        *,

        ROW_NUMBER() OVER (
            PARTITION BY user_id
            ORDER BY placed_at, order_id
        ) AS customer_order_number

    FROM {{ ref('fct_orders') }}

    WHERE is_delivered = TRUE

),

promo_orders AS (

    SELECT *
    FROM delivered_orders
    WHERE promo_code IS NOT NULL

)

SELECT
    promo_code,

    COUNT(*) AS delivered_promo_orders,

    COUNT(DISTINCT user_id) AS unique_customers,

    COUNT_IF(customer_order_number = 1)
        AS first_order_usages,

    COALESCE(
        COUNT_IF(customer_order_number > 1), 0
    ) AS repeat_order_usages,

    SUM(discount_amount) AS total_discount,

    SUM(total_amount) AS total_order_value,

    COUNT(estimated_contribution_before_peak_bonus)
        AS orders_with_contribution_estimate,

    SUM(estimated_contribution_before_peak_bonus)
        AS estimated_contribution_matched_orders

FROM promo_orders

GROUP BY promo_code
