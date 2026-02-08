/*
    Dimension: Customers (Kimball Star Schema)
    Demonstrates: Dimensional Modeling, Customer Analytics, RFM Segmentation

    Enriches customer data with:
    - Lifetime value metrics
    - RFM (Recency, Frequency, Monetary) scoring
    - Order history aggregations
*/

WITH customers AS (
    SELECT * FROM {{ ref('stg_customers') }}
),

order_metrics AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id)                    AS total_orders,
        SUM(total_amount)                           AS lifetime_revenue,
        AVG(total_amount)                           AS avg_order_value,
        MIN(order_date)                             AS first_order_date,
        MAX(order_date)                             AS last_order_date,
        SUM(CASE WHEN order_status = 'Completed' THEN total_amount ELSE 0 END) AS completed_revenue,
        SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
        SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders
    FROM {{ ref('stg_orders') }}
    GROUP BY customer_id
),

rfm_scores AS (
    SELECT
        customer_id,
        total_orders,
        lifetime_revenue,
        -- Recency: days since last order
        DATE_PART('day', CURRENT_DATE - last_order_date)::INT AS recency_days,
        -- Frequency: total orders
        -- Monetary: lifetime revenue
        -- RFM Scoring (1-5 quintiles)
        NTILE(5) OVER (ORDER BY DATE_PART('day', CURRENT_DATE - last_order_date) DESC) AS recency_score,
        NTILE(5) OVER (ORDER BY total_orders)       AS frequency_score,
        NTILE(5) OVER (ORDER BY lifetime_revenue)   AS monetary_score
    FROM order_metrics
)

SELECT
    c.customer_key,
    c.customer_id,
    c.full_name,
    c.first_name,
    c.last_name,
    c.email,
    c.city,
    c.state,
    c.country,
    c.registration_date,
    c.customer_segment                              AS source_segment,
    c.days_since_registration,

    -- Order metrics
    COALESCE(om.total_orders, 0)                    AS total_orders,
    COALESCE(om.lifetime_revenue, 0)                AS lifetime_revenue,
    COALESCE(om.avg_order_value, 0)                 AS avg_order_value,
    om.first_order_date,
    om.last_order_date,
    COALESCE(om.cancelled_orders, 0)                AS cancelled_orders,
    COALESCE(om.returned_orders, 0)                 AS returned_orders,

    -- RFM Scores
    COALESCE(r.recency_days, 9999)                  AS recency_days,
    COALESCE(r.recency_score, 1)                    AS recency_score,
    COALESCE(r.frequency_score, 1)                  AS frequency_score,
    COALESCE(r.monetary_score, 1)                   AS monetary_score,
    COALESCE(r.recency_score, 1) + COALESCE(r.frequency_score, 1) + COALESCE(r.monetary_score, 1) AS rfm_total,

    -- Derived customer tier
    CASE
        WHEN COALESCE(r.recency_score, 1) + COALESCE(r.frequency_score, 1) + COALESCE(r.monetary_score, 1) >= 13 THEN 'Champions'
        WHEN COALESCE(r.recency_score, 1) + COALESCE(r.frequency_score, 1) + COALESCE(r.monetary_score, 1) >= 10 THEN 'Loyal'
        WHEN COALESCE(r.recency_score, 1) >= 4 AND COALESCE(r.frequency_score, 1) <= 2 THEN 'New Customers'
        WHEN COALESCE(r.recency_score, 1) <= 2 AND COALESCE(r.frequency_score, 1) >= 3 THEN 'At Risk'
        WHEN COALESCE(r.recency_score, 1) <= 2 AND COALESCE(r.monetary_score, 1) >= 3 THEN 'Cant Lose'
        ELSE 'Need Attention'
    END                                             AS customer_tier,

    -- Metadata
    CURRENT_TIMESTAMP                               AS _updated_at

FROM customers c
LEFT JOIN order_metrics om ON c.customer_id = om.customer_id
LEFT JOIN rfm_scores r ON c.customer_id = r.customer_id
