WITH calendar AS (

    SELECT
        DATEADD(
            'day',
            ROW_NUMBER() OVER (ORDER BY SEQ4()) - 1,
            DATE '2020-01-01'
        )::DATE AS date_day

    FROM TABLE(GENERATOR(ROWCOUNT => 15000))

)

SELECT date_day
FROM calendar