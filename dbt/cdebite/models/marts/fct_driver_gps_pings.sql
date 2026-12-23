{{
    config(
        materialized='incremental',
        unique_key='ping_id',
        incremental_strategy='merge'
    )
}}

-- Identify GPS records loaded since our previous run.
WITH changed_pings AS (

    SELECT
        ping_id,
        MAX(sf_loaded_at) AS last_source_loaded_at

    FROM {{ ref('stg_driver_gps_pings') }}

    {% if is_incremental() %}

        WHERE sf_loaded_at >= (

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

    GROUP BY ping_id

)

-- Retrieve the latest version of those GPS observations.
SELECT
    p.ping_id,
    p.courier_id,
    p.order_id,
    p.ping_timestamp,
    p.received_at,
    p.latitude,
    p.longitude,
    p.speed_kmh,
    p.heading_deg,
    p.accuracy_m,
    p.courier_status,
    p.battery_pct,
    p.source_record_count,
    c.last_source_loaded_at

FROM {{ ref('int_driver_gps_pings_current') }} p

INNER JOIN changed_pings c
    ON p.ping_id = c.ping_id