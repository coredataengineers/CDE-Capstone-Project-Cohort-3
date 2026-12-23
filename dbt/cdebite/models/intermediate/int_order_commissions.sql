WITH orders AS (

    SELECT
        order_id,
        restaurant_id,
        placed_at,
        subtotal_amount

    FROM {{ ref('int_orders_current') }}

),

contracts AS (

    SELECT *
    FROM {{ ref('int_restaurant_commission_contracts_current') }}

),

matched_contracts AS (

    SELECT
        o.order_id,
        o.subtotal_amount,
        c.contract_id,
        c.commission_pct,

        COUNT(c.contract_id) OVER (
            PARTITION BY o.order_id
        ) AS matching_contract_count

    FROM orders o

    LEFT JOIN contracts c
        ON o.restaurant_id = c.restaurant_id

        AND CAST(o.placed_at AS DATE) >= c.effective_from

        AND CAST(o.placed_at AS DATE) <=
            COALESCE(
                c.effective_to,
                DATE '9999-12-31'
            )

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY o.order_id
        ORDER BY
            c.effective_from DESC NULLS LAST,
            c.contract_id DESC
    ) = 1

)

SELECT
    order_id,
    matching_contract_count,

    CASE WHEN matching_contract_count = 1
        THEN contract_id
    END AS contract_id,

    CASE WHEN matching_contract_count = 1
        THEN commission_pct
    END AS commission_pct,

    CASE WHEN matching_contract_count = 1
        THEN ROUND(
            subtotal_amount * commission_pct / 100,
            2
        )
    END AS estimated_commission_amount

FROM matched_contracts