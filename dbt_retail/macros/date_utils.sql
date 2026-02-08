/*
    Custom dbt Macros
    Demonstrates: Jinja templating, reusable SQL logic, DRY principles
*/

{% macro fiscal_quarter(date_column) %}
    CASE
        WHEN DATE_PART('month', {{ date_column }}) IN (1, 2, 3) THEN 'Q1'
        WHEN DATE_PART('month', {{ date_column }}) IN (4, 5, 6) THEN 'Q2'
        WHEN DATE_PART('month', {{ date_column }}) IN (7, 8, 9) THEN 'Q3'
        WHEN DATE_PART('month', {{ date_column }}) IN (10, 11, 12) THEN 'Q4'
    END
{% endmacro %}


{% macro safe_divide(numerator, denominator, decimal_places=2) %}
    ROUND(
        CAST({{ numerator }} AS NUMERIC) /
        NULLIF(CAST({{ denominator }} AS NUMERIC), 0),
        {{ decimal_places }}
    )
{% endmacro %}


{% macro date_spine(start_date, end_date) %}
    SELECT
        generate_series(
            '{{ start_date }}'::DATE,
            '{{ end_date }}'::DATE,
            '1 day'::INTERVAL
        )::DATE AS date_day
{% endmacro %}
