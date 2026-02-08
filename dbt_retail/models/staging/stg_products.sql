/*
    Staging: Products
    - Cast numeric types from VARCHAR
    - Calculate profit margin
    - Standardize boolean fields
*/

WITH source AS (
    SELECT * FROM {{ source('raw', 'raw_products') }}
),

cleaned AS (
    SELECT
        product_id,
        TRIM(product_name)                          AS product_name,
        TRIM(category)                              AS category,
        TRIM(sub_category)                          AS sub_category,
        TRIM(brand)                                 AS brand,
        CAST(unit_price AS NUMERIC(10,2))           AS unit_price,
        CAST(cost_price AS NUMERIC(10,2))           AS cost_price,
        CAST(weight_kg AS NUMERIC(8,2))             AS weight_kg,
        supplier_id,
        CASE
            WHEN LOWER(is_active) IN ('true', '1', 'yes') THEN TRUE
            ELSE FALSE
        END                                         AS is_active,
        CAST(created_date AS DATE)                  AS created_date,
        _loaded_at,
        _source_file
    FROM source
    WHERE product_id IS NOT NULL
      AND unit_price IS NOT NULL
)

SELECT
    {{ dbt_utils.generate_surrogate_key(['product_id']) }} AS product_key,
    *,
    -- Derived fields
    ROUND(unit_price - cost_price, 2)                AS profit_per_unit,
    ROUND((unit_price - cost_price) / NULLIF(unit_price, 0) * 100, 1) AS profit_margin_pct
FROM cleaned
