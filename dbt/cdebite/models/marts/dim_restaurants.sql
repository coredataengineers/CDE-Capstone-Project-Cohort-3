SELECT
    restaurant_id,
    restaurant_name,
    cuisine_type,
    city,
    latitude,
    longitude,
    avg_prep_time_mins,
    is_active,
    created_at
FROM {{ ref('int_restaurants_current') }}
