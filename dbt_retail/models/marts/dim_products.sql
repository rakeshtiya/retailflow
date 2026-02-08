/*
    Dimension: Products (Kimball Star Schema)
    Demonstrates: Product Analytics, Category Hierarchy, Performance Metrics
*/

WITH products AS (
    SELECT * FROM {{ ref('stg_products') }}
),

product_sales AS (
    SELECT
        product_id,
        COUNT(DISTINCT order_id)                    AS total_orders,
        SUM(quantity)                               AS total_units_sold,
        SUM(line_total)                             AS total_revenue,
        SUM(item_profit)                            AS total_profit,
        AVG(discount_pct)                           AS avg_discount_given,
        COUNT(DISTINCT customer_id)                 AS unique_customers
    FROM {{ ref('int_order_items_enriched') }}
    WHERE order_status != 'Cancelled'
    GROUP BY product_id
)

SELECT
    p.product_key,
    p.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    p.brand,
    p.unit_price,
    p.cost_price,
    p.profit_per_unit,
    p.profit_margin_pct,
    p.weight_kg,
    p.is_active,
    p.created_date,

    -- Sales metrics
    COALESCE(ps.total_orders, 0)                    AS total_orders,
    COALESCE(ps.total_units_sold, 0)                AS total_units_sold,
    COALESCE(ps.total_revenue, 0)                   AS total_revenue,
    COALESCE(ps.total_profit, 0)                    AS total_profit,
    COALESCE(ps.avg_discount_given, 0)              AS avg_discount_given,
    COALESCE(ps.unique_customers, 0)                AS unique_customers,

    -- Product performance tier
    CASE
        WHEN COALESCE(ps.total_revenue, 0) = 0 THEN 'No Sales'
        WHEN ps.total_revenue >= PERCENTILE_CONT(0.8) WITHIN GROUP (ORDER BY ps.total_revenue) OVER () THEN 'Star'
        WHEN ps.total_revenue >= PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ps.total_revenue) OVER () THEN 'Performer'
        WHEN ps.total_revenue >= PERCENTILE_CONT(0.2) WITHIN GROUP (ORDER BY ps.total_revenue) OVER () THEN 'Average'
        ELSE 'Underperformer'
    END                                             AS performance_tier,

    CURRENT_TIMESTAMP                               AS _updated_at

FROM products p
LEFT JOIN product_sales ps ON p.product_id = ps.product_id
