/*
    Fact: Daily Sales Aggregation
    Demonstrates: Date-grain aggregation, Window Functions, KPI Calculation

    Grain: One row per day
    Purpose: Powers executive dashboard and trend analysis
*/

WITH daily_orders AS (
    SELECT
        order_date,
        COUNT(DISTINCT order_id)                    AS order_count,
        COUNT(DISTINCT customer_id)                 AS unique_customers,
        SUM(total_amount)                           AS gross_revenue,
        SUM(net_revenue)                            AS net_revenue,
        SUM(discount_amount)                        AS total_discounts,
        SUM(shipping_cost)                          AS total_shipping,
        SUM(total_units)                            AS total_units_sold,
        SUM(gross_profit)                           AS gross_profit,
        AVG(total_amount)                           AS avg_order_value,

        -- Status breakdowns
        SUM(CASE WHEN order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
        SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
        SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders,

        -- Payment mix
        SUM(CASE WHEN payment_method = 'Credit Card' THEN 1 ELSE 0 END) AS credit_card_orders,
        SUM(CASE WHEN payment_method = 'PayPal' THEN 1 ELSE 0 END) AS paypal_orders

    FROM {{ ref('fct_orders') }}
    GROUP BY order_date
)

SELECT
    order_date,
    DATE_PART('year', order_date)::INT              AS year,
    DATE_PART('month', order_date)::INT             AS month,
    DATE_PART('dow', order_date)::INT               AS day_of_week,
    TO_CHAR(order_date, 'Day')                      AS day_name,
    DATE_PART('week', order_date)::INT              AS week_number,

    -- Core KPIs
    order_count,
    unique_customers,
    gross_revenue,
    net_revenue,
    total_discounts,
    total_shipping,
    total_units_sold,
    gross_profit,
    avg_order_value,

    -- Conversion rates
    completed_orders,
    cancelled_orders,
    returned_orders,
    ROUND(cancelled_orders::NUMERIC / NULLIF(order_count, 0) * 100, 1) AS cancellation_rate,
    ROUND(returned_orders::NUMERIC / NULLIF(order_count, 0) * 100, 1) AS return_rate,

    -- Profit metrics
    ROUND(gross_profit / NULLIF(net_revenue, 0) * 100, 1) AS profit_margin_pct,

    -- Moving averages (7-day and 30-day)
    ROUND(AVG(gross_revenue) OVER (
        ORDER BY order_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2)                                           AS revenue_7d_avg,
    ROUND(AVG(gross_revenue) OVER (
        ORDER BY order_date ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ), 2)                                           AS revenue_30d_avg,

    -- Cumulative totals
    SUM(gross_revenue) OVER (
        PARTITION BY DATE_PART('year', order_date), DATE_PART('month', order_date)
        ORDER BY order_date
    )                                               AS mtd_revenue,
    SUM(gross_revenue) OVER (
        PARTITION BY DATE_PART('year', order_date)
        ORDER BY order_date
    )                                               AS ytd_revenue,

    -- Day-over-day change
    gross_revenue - LAG(gross_revenue) OVER (ORDER BY order_date) AS revenue_dod_change,
    ROUND(
        (gross_revenue - LAG(gross_revenue) OVER (ORDER BY order_date))
        / NULLIF(LAG(gross_revenue) OVER (ORDER BY order_date), 0) * 100, 1
    )                                               AS revenue_dod_pct_change,

    -- Payment mix
    credit_card_orders,
    paypal_orders,

    CURRENT_TIMESTAMP                               AS _updated_at

FROM daily_orders
ORDER BY order_date
