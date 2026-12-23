{{
    config(
        materialized='incremental',
        unique_key='session_id',
        incremental_strategy='merge'
    )
}}

-- Identify sessions that have received new information.
WITH changed_sessions AS (

    SELECT
        session_id,
        MAX(sf_loaded_at) AS last_source_loaded_at

    FROM {{ ref('stg_app_events') }}

    WHERE session_id IS NOT NULL

    {% if is_incremental() %}

        AND sf_loaded_at >= (

            SELECT DATEADD(
                'hour',
                -1,
                COALESCE(
                    MAX(last_source_loaded_at),
                    '1900-01-01'
                )
            )
            FROM {{ this }}

        )

    {% endif %}

    GROUP BY session_id

),

-- Retrieve all current events for the affected sessions.
sessions AS (

    SELECT
        e.session_id,

        CAST(MIN(e.event_timestamp) AS DATE)
            AS session_date,

        COUNT(*) AS event_count,

        MAX(c.last_source_loaded_at)
            AS last_source_loaded_at,

        MIN(
            CASE WHEN e.event_name = 'app_opened'
                THEN e.event_timestamp
            END
        ) AS app_opened_at,

        MIN(
            CASE WHEN e.event_name = 'restaurant_viewed'
                THEN e.event_timestamp
            END
        ) AS restaurant_viewed_at,

        MIN(
            CASE WHEN e.event_name = 'item_added'
                THEN e.event_timestamp
            END
        ) AS item_added_at,

        MIN(
            CASE WHEN e.event_name = 'checkout_started'
                THEN e.event_timestamp
            END
        ) AS checkout_started_at,

        MIN(
            CASE WHEN e.event_name = 'order_placed'
                THEN e.event_timestamp
            END
        ) AS order_placed_at

    FROM {{ ref('int_app_events_current') }} e

    INNER JOIN changed_sessions c
        ON e.session_id = c.session_id

    GROUP BY e.session_id

)

SELECT
    *,

    app_opened_at IS NOT NULL AS opened_app,

    COALESCE(
        restaurant_viewed_at >= app_opened_at,
        FALSE
    ) AS reached_restaurant,

    COALESCE(
        restaurant_viewed_at >= app_opened_at
        AND item_added_at >= restaurant_viewed_at,
        FALSE
    ) AS reached_cart,

    COALESCE(
        restaurant_viewed_at >= app_opened_at
        AND item_added_at >= restaurant_viewed_at
        AND checkout_started_at >= item_added_at,
        FALSE
    ) AS reached_checkout,

    COALESCE(
        restaurant_viewed_at >= app_opened_at
        AND item_added_at >= restaurant_viewed_at
        AND checkout_started_at >= item_added_at
        AND order_placed_at >= checkout_started_at,
        FALSE
    ) AS completed_funnel

FROM sessions