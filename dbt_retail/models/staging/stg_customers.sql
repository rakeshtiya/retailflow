/*
    Staging: Customers
    - Cast data types from raw VARCHAR
    - Standardize naming conventions
    - Add surrogate key
    - Filter invalid records
*/

WITH source AS (
    SELECT * FROM {{ source('raw', 'raw_customers') }}
),

cleaned AS (
    SELECT
        customer_id,
        INITCAP(TRIM(first_name))                  AS first_name,
        INITCAP(TRIM(last_name))                    AS last_name,
        LOWER(TRIM(email))                          AS email,
        TRIM(phone)                                 AS phone,
        TRIM(address)                               AS address,
        INITCAP(TRIM(city))                         AS city,
        UPPER(TRIM(state))                          AS state,
        TRIM(zip_code)                              AS zip_code,
        UPPER(TRIM(country))                        AS country,
        CAST(registration_date AS DATE)             AS registration_date,
        TRIM(customer_segment)                      AS customer_segment,
        _loaded_at,
        _source_file
    FROM source
    WHERE customer_id IS NOT NULL
      AND email IS NOT NULL
)

SELECT
    {{ dbt_utils.generate_surrogate_key(['customer_id']) }} AS customer_key,
    *,
    -- Derived fields
    CONCAT(first_name, ' ', last_name)              AS full_name,
    DATE_PART('day', CURRENT_DATE - registration_date)::INT AS days_since_registration
FROM cleaned
