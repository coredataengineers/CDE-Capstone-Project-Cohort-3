SELECT DISTINCT
    order_date AS date_day,
    YEAR(order_date) AS calendar_year,
    QUARTER(order_date) AS calendar_quarter,
    MONTH(order_date) AS calendar_month,
    MONTHNAME(order_date) AS month_name,
    DAY(order_date) AS day_of_month,
    DAYNAME(order_date) AS day_name,
    DAYOFWEEKISO(order_date) IN (6, 7) AS is_weekend
FROM {{ ref('fct_orders') }}
WHERE order_date IS NOT NULL
