WITH orders AS (

    SELECT *
    FROM {{ ref('int_orders_current') }}

),

enriched AS (

    SELECT
        o.order_id,
        o.user_id,
        o.restaurant_id,
        o.courier_id,
        o.promo_code,
        o.order_status,

        CAST(o.placed_at AS DATE) AS order_date,

        o.placed_at,
        o.preparing_at,
        o.picked_up_at,
        o.delivered_at,
        o.cancelled_at,

        o.subtotal_amount,
        o.delivery_fee,
        o.discount_amount,
        o.total_amount,

        COALESCE(i.order_line_count, 0)
            AS order_line_count,

        COALESCE(i.total_items, 0)
            AS total_items,

        i.items_subtotal,

        COALESCE(p.payment_attempts, 0)
            AS payment_attempts,

        COALESCE(p.successful_attempts, 0)
            AS successful_payment_attempts,

        COALESCE(p.failed_attempts, 0)
            AS failed_payment_attempts,

        COALESCE(p.successful_payment_amount, 0)
            AS successful_payment_amount,

        p.currency,
        p.currency_count,

        COALESCE(r.support_ticket_count, 0)
            AS support_ticket_count,

        COALESCE(r.approved_refund_amount, 0)
            AS approved_refund_amount,

        COALESCE(r.pending_refund_amount, 0)
            AS pending_refund_amount,

        COALESCE(r.missing_approved_refund_amounts, 0)
            AS missing_approved_refund_amounts,

        c.contract_id,
        c.commission_pct,
        c.matching_contract_count,
        c.estimated_commission_amount,

        s.shift_id,
        s.matching_shift_count,
        s.estimated_base_courier_cost,
        s.potential_peak_bonus,

        o.order_status = 'delivered' AS is_delivered,

        o.order_status = 'cancelled' AS is_cancelled,

        CASE
            WHEN o.picked_up_at >= o.preparing_at
            THEN DATEDIFF(
                'second',
                o.preparing_at,
                o.picked_up_at
            ) / 60.0
        END AS preparation_minutes,

        CASE
            WHEN o.delivered_at >= o.picked_up_at
            THEN DATEDIFF(
                'second',
                o.picked_up_at,
                o.delivered_at
            ) / 60.0
        END AS transit_minutes,

        CASE
            WHEN o.delivered_at >= o.placed_at
            THEN DATEDIFF(
                'second',
                o.placed_at,
                o.delivered_at
            ) / 60.0
        END AS total_delivery_minutes

    FROM orders o

    LEFT JOIN {{ ref('int_order_items_summary') }} i
        ON o.order_id = i.order_id

    LEFT JOIN {{ ref('int_order_payments') }} p
        ON o.order_id = p.order_id

    LEFT JOIN {{ ref('int_order_refunds') }} r
        ON o.order_id = r.order_id

    LEFT JOIN {{ ref('int_order_commissions') }} c
        ON o.order_id = c.order_id

    LEFT JOIN {{ ref('int_order_courier_costs') }} s
        ON o.order_id = s.order_id

)

SELECT
    *,

    CASE
        WHEN successful_payment_attempts > 0
            AND currency_count = 1
        THEN successful_payment_amount - total_amount
    END AS payment_reconciliation_difference,

    CASE
        WHEN is_delivered
            AND successful_payment_attempts = 1
            AND currency = 'EUR'
            AND currency_count = 1
            AND matching_contract_count = 1
            AND matching_shift_count = 1
            AND missing_approved_refund_amounts = 0
        THEN ROUND(
            estimated_commission_amount
            + delivery_fee
            - discount_amount
            - approved_refund_amount
            - estimated_base_courier_cost,
            2
        )
    END AS estimated_contribution_before_peak_bonus

FROM enriched