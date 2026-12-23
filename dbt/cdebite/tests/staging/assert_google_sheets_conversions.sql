{% set conversions = {

    'stg_restaurant_commission_contracts': [
        'commission_pct',
        'onboarding_fee',
        'effective_from',
        'effective_to'
    ],

    'stg_courier_shifts_incentives': [
        'shift_start_ts',
        'shift_end_ts',
        'base_hourly_rate',
        'peak_bonus_per_order'
    ],

    'stg_support_refunds_disputes': [
        'refund_amount',
        'created_at'
    ],

    'stg_marketing_campaigns_promos': [
        'discount_value',
        'min_order_subtotal',
        'start_date',
        'end_date'
    ]

} %}

WITH conversion_checks AS (

    {% for model_name, columns in conversions.items() %}

        {% for column in columns %}

            SELECT
                '{{ model_name }}' AS model_name,
                '{{ column }}' AS column_name,
                COUNT(*) AS failed_conversions

            FROM {{ ref(model_name) }}

            WHERE NULLIF(
                TRIM({{ column }}_raw),
                ''
            ) IS NOT NULL

            AND {{ column }} IS NULL

            {% if not (
                loop.last
                and model_name == 'stg_marketing_campaigns_promos'
            ) %}

                UNION ALL

            {% endif %}

        {% endfor %}

    {% endfor %}

)

SELECT *
FROM conversion_checks
WHERE failed_conversions > 0