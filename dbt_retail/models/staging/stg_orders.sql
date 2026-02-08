/*
    Staging: Orders
    - Cast dates and numeric types
    - Derive order metrics
    - Standardize status values
*/

WITH source AS (
    SELECT * FROM {{ source('raw', 'raw_orders') }}
),

cleaned AS (
    SELECT
        order_id,
        customer_id,
        CAST(order_date AS DATE)                    AS order_date,
        CAST(ship_date AS DATE)                     AS ship_date,
        CAST(delivery_date AS DATE)                 AS delivery_date,
        INITCAP(TRIM(status))                       AS order_status,
        TRIM(shipping_method)                       AS shipping_method,
        TRIM(payment_method)                        AS payment_method,
        CAST(total_amount AS NUMERIC(12,2))         AS total_amount,
        CAST(discount_amount AS NUMERIC(12,2))      AS discount_amount,
        CAST(shipping_cost AS NUMERIC(10,2))        AS shipping_cost,
        _loaded_at,
        _source_file
    FROM source
    WHERE order_id IS NOT NULL
)

SELECT
    {{ dbt_utils.generate_surrogate_key(['order_id']) }} AS order_key,
    *,
    -- Derived date dimensions
    DATE_PART('year', order_date)::INT               AS order_year,
    DATE_PART('month', order_date)::INT              AS order_month,
    DATE_PART('dow', order_date)::INT                AS order_day_of_week,
    TO_CHAR(order_date, 'YYYY-MM')                   AS order_year_month,
    -- Shipping metrics
    CASE
        WHEN ship_date IS NOT NULL
        THEN (ship_date - order_date)
        ELSE NULL
    END                                              AS days_to_ship,
    CASE
        WHEN delivery_date IS NOT NULL
        THEN (delivery_date - order_date)
        ELSE NULL
    END                                              AS days_to_deliver,
    -- Revenue metrics
    total_amount - COALESCE(discount_amount, 0)
        - COALESCE(shipping_cost, 0)                 AS net_revenue
FROM cleaned
