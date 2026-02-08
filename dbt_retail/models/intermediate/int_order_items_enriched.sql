/*
    Intermediate: Enriched Order Items
    Joins order items with product details for downstream analytics.
    Materialized as ephemeral (CTE in downstream models).
*/

WITH order_items AS (
    SELECT * FROM {{ ref('stg_order_items') }}
),

products AS (
    SELECT * FROM {{ ref('stg_products') }}
),

orders AS (
    SELECT * FROM {{ ref('stg_orders') }}
)

SELECT
    oi.order_item_key,
    oi.order_item_id,
    oi.order_id,
    oi.product_id,

    -- Order context
    o.customer_id,
    o.order_date,
    o.order_year,
    o.order_month,
    o.order_year_month,
    o.order_status,
    o.payment_method,
    o.shipping_method,

    -- Product context
    p.product_name,
    p.category,
    p.sub_category,
    p.brand,
    p.cost_price,
    p.profit_margin_pct,

    -- Item metrics
    oi.quantity,
    oi.unit_price,
    oi.discount_pct,
    oi.line_total,
    oi.gross_amount,
    oi.discount_amount,

    -- Calculated COGS and profit
    ROUND(p.cost_price * oi.quantity, 2) AS item_cost,
    ROUND(oi.line_total - (p.cost_price * oi.quantity), 2) AS item_profit

FROM order_items oi
INNER JOIN products p ON oi.product_id = p.product_id
INNER JOIN orders o ON oi.order_id = o.order_id
