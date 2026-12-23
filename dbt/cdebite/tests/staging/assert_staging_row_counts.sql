{% set datasets = {
    'postgres': [
        'users',
        'restaurants',
        'orders',
        'order_items',
        'payments',
        'couriers'
    ],
    'google_sheets': [
        'restaurant_commission_contracts',
        'courier_shifts_incentives',
        'support_refunds_disputes',
        'marketing_campaigns_promos'
    ],
    's3': [
        'app_events',
        'driver_gps_pings'
    ]
} %}

WITH reconciliation AS (

    {% for source_system, tables in datasets.items() %}

        {% for dataset in tables %}

            SELECT
                '{{ dataset }}' AS dataset,

                (
                    SELECT COUNT(*)
                    FROM {{ source(source_system, dataset) }}
                ) AS raw_count,

                (
                    SELECT COUNT(*)
                    FROM {{ ref('stg_' ~ dataset) }}
                ) AS staging_count

            {% if not (loop.last and source_system == 's3') %}

                UNION ALL

            {% endif %}

        {% endfor %}

    {% endfor %}

)

SELECT *
FROM reconciliation
WHERE raw_count <> staging_count