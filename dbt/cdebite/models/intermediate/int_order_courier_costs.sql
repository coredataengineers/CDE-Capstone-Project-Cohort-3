WITH orders AS (

    SELECT
        order_id,
        courier_id,
        picked_up_at

    FROM {{ ref('int_orders_current') }}

    WHERE order_status = 'delivered'

),

shifts AS (

    SELECT *
    FROM {{ ref('int_courier_shifts_incentives_current') }}

),

matched_shifts AS (

    SELECT
        o.order_id,
        s.shift_id,
        s.base_hourly_rate,
        s.peak_bonus_per_order,
        s.shift_start_ts,
        s.shift_end_ts,

        COUNT(s.shift_id) OVER (
            PARTITION BY o.order_id
        ) AS matching_shift_count

    FROM orders o

    LEFT JOIN shifts s
        ON o.courier_id = s.courier_id

        AND o.picked_up_at >= s.shift_start_ts
        AND o.picked_up_at < s.shift_end_ts

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY o.order_id
        ORDER BY
            s.shift_start_ts DESC NULLS LAST,
            s.shift_id DESC
    ) = 1

),

allocated_costs AS (

    SELECT
        *,

        SUM(
            CASE WHEN matching_shift_count = 1
                THEN 1 ELSE 0
            END
        ) OVER (
            PARTITION BY shift_id
        ) AS delivered_orders_in_shift

    FROM matched_shifts

)

SELECT
    order_id,
    matching_shift_count,

    CASE WHEN matching_shift_count = 1
        THEN shift_id
    END AS shift_id,

    CASE WHEN matching_shift_count = 1
        THEN delivered_orders_in_shift
    END AS delivered_orders_in_shift,

    CASE
        WHEN matching_shift_count = 1
            AND shift_end_ts > shift_start_ts
            AND base_hourly_rate >= 0
        THEN ROUND(
            (
                DATEDIFF(
                    'second',
                    shift_start_ts,
                    shift_end_ts
                ) / 3600.0
            ) * base_hourly_rate
            / NULLIF(delivered_orders_in_shift, 0),
            4
        )
    END AS estimated_base_courier_cost,

    CASE WHEN matching_shift_count = 1
        THEN peak_bonus_per_order
    END AS potential_peak_bonus

FROM allocated_costs