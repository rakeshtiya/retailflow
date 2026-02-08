/*
    Staging: Order Items
    - Cast numeric types
    - Calculate item-level metrics
*/

WITH source AS (
    SELECT * FROM {{ source('raw', 'raw_order_items') }}
),

cleaned AS (
    SELECT
        order_item_id,
        order_id,
        product_id,
        CAST(quantity AS INT)                        AS quantity,
        CAST(unit_price AS NUMERIC(10,2))            AS unit_price,
        CAST(discount_pct AS NUMERIC(5,2))           AS discount_pct,
        CAST(line_total AS NUMERIC(12,2))            AS line_total,
        _loaded_at,
        _source_file
    FROM source
    WHERE order_item_id IS NOT NULL
)

SELECT
    {{ dbt_utils.generate_surrogate_key(['order_item_id']) }} AS order_item_key,
    *,
    -- Derived fields
    ROUND(unit_price * quantity, 2)                   AS gross_amount,
    ROUND(unit_price * quantity * discount_pct / 100, 2) AS discount_amount
FROM cleaned
