/*
    Custom Data Test: Ensure no negative revenue orders exist
    dbt will flag this test as failed if any rows are returned
*/

SELECT
    order_id,
    total_amount,
    net_revenue
FROM {{ ref('fct_orders') }}
WHERE net_revenue < 0
  AND order_status NOT IN ('Cancelled', 'Returned')
