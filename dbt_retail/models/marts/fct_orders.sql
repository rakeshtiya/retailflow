/*
    Fact: Orders (Kimball Star Schema)
    Demonstrates: Fact Table Design, Grain Definition, Conformed Dimensions

    Grain: One row per order
    Measures: Revenue, discounts, shipping, item counts
    Dimensions: Customer, Date, Shipping Method, Payment Method
*/

WITH orders AS (
    SELECT * FROM {{ ref('stg_orders') }}
),

order_item_aggs AS (
    SELECT
        order_id,
        COUNT(*)                                    AS total_line_items,
        SUM(quantity)                               AS total_units,
        SUM(item_cost)                              AS total_cogs,
        SUM(item_profit)                            AS total_profit,
        COUNT(DISTINCT category)                    AS categories_in_order,
        STRING_AGG(DISTINCT category, ', ' ORDER BY category) AS category_list
    FROM {{ ref('int_order_items_enriched') }}
    GROUP BY order_id
),

customers AS (
    SELECT customer_id, customer_tier, state
    FROM {{ ref('dim_customers') }}
)

SELECT
    o.order_key,
    o.order_id,
    o.customer_id,

    -- Date dimensions
    o.order_date,
    o.ship_date,
    o.delivery_date,
    o.order_year,
    o.order_month,
    o.order_day_of_week,
    o.order_year_month,

    -- Order attributes
    o.order_status,
    o.shipping_method,
    o.payment_method,

    -- Revenue measures
    o.total_amount,
    o.discount_amount,
    o.shipping_cost,
    o.net_revenue,
    COALESCE(oia.total_cogs, 0)                     AS total_cogs,
    COALESCE(oia.total_profit, 0)                   AS gross_profit,

    -- Order composition
    COALESCE(oia.total_line_items, 0)               AS total_line_items,
    COALESCE(oia.total_units, 0)                    AS total_units,
    COALESCE(oia.categories_in_order, 0)            AS categories_in_order,
    oia.category_list,

    -- Shipping metrics
    o.days_to_ship,
    o.days_to_deliver,

    -- Customer context (denormalized for query performance)
    c.customer_tier,
    c.state                                         AS customer_state,

    -- Profit margin
    CASE
        WHEN o.net_revenue > 0
        THEN ROUND(COALESCE(oia.total_profit, 0) / o.net_revenue * 100, 1)
        ELSE 0
    END                                             AS profit_margin_pct,

    -- Flags
    CASE WHEN o.order_status = 'Cancelled' THEN TRUE ELSE FALSE END AS is_cancelled,
    CASE WHEN o.order_status = 'Returned' THEN TRUE ELSE FALSE END AS is_returned,
    CASE WHEN o.discount_amount > 0 THEN TRUE ELSE FALSE END AS has_discount,

    CURRENT_TIMESTAMP                               AS _updated_at

FROM orders o
LEFT JOIN order_item_aggs oia ON o.order_id = oia.order_id
LEFT JOIN customers c ON o.customer_id = c.customer_id
