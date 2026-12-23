SELECT
    o.order_date,
    r.city,
    r.restaurant_id,
    r.restaurant_name,
    r.cuisine_type,

    COUNT(*) AS total_orders,

    COALESCE(COUNT_IF(o.is_delivered), 0)
        AS delivered_orders,

    COALESCE(COUNT_IF(o.is_cancelled), 0)
        AS cancelled_orders,

    ROUND(
        COALESCE(COUNT_IF(o.is_cancelled), 0)
        * 100.0 / COUNT(*),
        2
    ) AS cancellation_rate_pct,

    SUM(CASE WHEN o.is_delivered
        THEN o.total_amount ELSE 0 END)
        AS delivered_order_value,

    SUM(CASE WHEN o.currency = 'EUR'
        AND o.currency_count = 1
        THEN o.successful_payment_amount END)
        AS successful_payments_eur,

    SUM(o.approved_refund_amount)
        AS approved_refunds,

    AVG(CASE WHEN o.is_delivered
        THEN o.preparation_minutes END)
        AS avg_preparation_minutes,

    AVG(CASE WHEN o.is_delivered
        THEN o.transit_minutes END)
        AS avg_transit_minutes,

    AVG(CASE WHEN o.is_delivered
        THEN o.total_delivery_minutes END)
        AS avg_delivery_minutes,

    COUNT(o.estimated_contribution_before_peak_bonus)
        AS orders_with_contribution_estimate,

    SUM(o.estimated_contribution_before_peak_bonus)
        AS estimated_contribution_matched_orders

FROM {{ ref('fct_orders') }} o

LEFT JOIN {{ ref('dim_restaurants') }} r
    ON o.restaurant_id = r.restaurant_id

GROUP BY 1, 2, 3, 4, 5
