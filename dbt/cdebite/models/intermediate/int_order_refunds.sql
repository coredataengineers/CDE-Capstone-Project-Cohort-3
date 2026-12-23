SELECT
    order_id,

    COUNT(*) AS support_ticket_count,

    SUM(
        CASE WHEN status = 'approved'
            THEN refund_amount ELSE 0
        END
    ) AS approved_refund_amount,

    SUM(
        CASE WHEN status = 'pending'
            THEN refund_amount ELSE 0
        END
    ) AS pending_refund_amount,

    SUM(
        CASE WHEN status = 'approved'
            AND refund_amount IS NULL
            THEN 1 ELSE 0
        END
    ) AS missing_approved_refund_amounts

FROM {{ ref('int_support_refunds_enriched') }}

WHERE is_order_matched = TRUE

GROUP BY order_id