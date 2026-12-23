SELECT
    order_id,

    COUNT(*) AS payment_attempts,

    SUM(
        CASE WHEN payment_status = 'succeeded'
            THEN 1 ELSE 0
        END
    ) AS successful_attempts,

    SUM(
        CASE WHEN payment_status = 'failed'
            THEN 1 ELSE 0
        END
    ) AS failed_attempts,

    SUM(
        CASE WHEN payment_status = 'succeeded'
            THEN amount ELSE 0
        END
    ) AS successful_payment_amount,

    SUM(
        CASE WHEN payment_status = 'failed'
            THEN amount ELSE 0
        END
    ) AS failed_attempt_amount,

    COUNT(DISTINCT currency) AS currency_count,
    MIN(currency) AS currency

FROM {{ ref('int_payments_current') }}

GROUP BY order_id