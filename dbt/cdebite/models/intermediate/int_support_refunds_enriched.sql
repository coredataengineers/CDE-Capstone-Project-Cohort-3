WITH support_tickets AS (

    SELECT *
    FROM {{ ref('int_support_refunds_disputes_current') }}

),

orders AS (

    SELECT order_id
    FROM {{ ref('int_orders_current') }}

)

SELECT
    s.*,

    CASE
        WHEN o.order_id IS NOT NULL THEN TRUE
        ELSE FALSE
    END AS is_order_matched

FROM support_tickets s

LEFT JOIN orders o
    ON s.order_id = o.order_id