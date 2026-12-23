SELECT
    ticket_id,
    order_id,
    reason,
    refund_amount,
    status,
    created_at,
    is_order_matched
FROM {{ ref('int_support_refunds_enriched') }}
