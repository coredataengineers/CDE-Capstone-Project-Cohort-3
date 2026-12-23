SELECT
    user_id,
    city,
    signup_at,
    account_status
FROM {{ ref('int_users_current') }}
