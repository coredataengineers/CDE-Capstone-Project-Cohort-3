SELECT
    session_date,

    COUNT(*) AS total_sessions,

    COALESCE(COUNT_IF(opened_app), 0)
        AS app_open_sessions,

    COALESCE(COUNT_IF(reached_restaurant), 0)
        AS restaurant_view_sessions,

    COALESCE(COUNT_IF(reached_cart), 0)
        AS cart_sessions,

    COALESCE(COUNT_IF(reached_checkout), 0)
        AS checkout_sessions,

    COALESCE(COUNT_IF(completed_funnel), 0)
        AS converted_sessions,

    ROUND(
        COALESCE(COUNT_IF(completed_funnel), 0)
        * 100.0
        / NULLIF(COUNT_IF(opened_app), 0),
        2
    ) AS conversion_rate_pct

FROM {{ ref('fct_app_sessions') }}

GROUP BY session_date
