-- ============================================================
-- RetailFlow Data Warehouse - Database Initialization
-- Demonstrates: SQL DDL, Schema Design, Indexing Strategy
-- ============================================================

-- Create schemas for data warehouse layers
CREATE SCHEMA IF NOT EXISTS raw_data;       -- Landing zone for ingested data
CREATE SCHEMA IF NOT EXISTS staging;        -- Cleaned and validated data
CREATE SCHEMA IF NOT EXISTS intermediate;   -- Business logic transformations
CREATE SCHEMA IF NOT EXISTS marts;          -- Final analytics-ready tables

-- ============================================================
-- RAW DATA LAYER - Landing zone for ingested data
-- ============================================================

CREATE TABLE IF NOT EXISTS raw_data.raw_customers (
    customer_id         VARCHAR(50),
    first_name          VARCHAR(100),
    last_name           VARCHAR(100),
    email               VARCHAR(255),
    phone               VARCHAR(50),
    address             TEXT,
    city                VARCHAR(100),
    state               VARCHAR(50),
    zip_code            VARCHAR(20),
    country             VARCHAR(100),
    registration_date   VARCHAR(50),
    customer_segment    VARCHAR(50),
    _loaded_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    _source_file        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS raw_data.raw_products (
    product_id          VARCHAR(50),
    product_name        VARCHAR(255),
    category            VARCHAR(100),
    sub_category        VARCHAR(100),
    brand               VARCHAR(100),
    unit_price          VARCHAR(50),
    cost_price          VARCHAR(50),
    weight_kg           VARCHAR(50),
    supplier_id         VARCHAR(50),
    is_active           VARCHAR(10),
    created_date        VARCHAR(50),
    _loaded_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    _source_file        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS raw_data.raw_orders (
    order_id            VARCHAR(50),
    customer_id         VARCHAR(50),
    order_date          VARCHAR(50),
    ship_date           VARCHAR(50),
    delivery_date       VARCHAR(50),
    status              VARCHAR(50),
    shipping_method     VARCHAR(100),
    payment_method      VARCHAR(100),
    total_amount        VARCHAR(50),
    discount_amount     VARCHAR(50),
    shipping_cost       VARCHAR(50),
    _loaded_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    _source_file        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS raw_data.raw_order_items (
    order_item_id       VARCHAR(50),
    order_id            VARCHAR(50),
    product_id          VARCHAR(50),
    quantity            VARCHAR(20),
    unit_price          VARCHAR(50),
    discount_pct        VARCHAR(20),
    line_total          VARCHAR(50),
    _loaded_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    _source_file        VARCHAR(255)
);

-- ============================================================
-- INDEXES for query performance
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_raw_orders_customer ON raw_data.raw_orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_raw_orders_date ON raw_data.raw_orders(order_date);
CREATE INDEX IF NOT EXISTS idx_raw_order_items_order ON raw_data.raw_order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_raw_order_items_product ON raw_data.raw_order_items(product_id);

-- ============================================================
-- AUDIT TABLE - Track pipeline runs
-- ============================================================

CREATE TABLE IF NOT EXISTS raw_data.pipeline_audit_log (
    audit_id            SERIAL PRIMARY KEY,
    pipeline_name       VARCHAR(255) NOT NULL,
    run_id              VARCHAR(100),
    step_name           VARCHAR(255),
    status              VARCHAR(50) NOT NULL,  -- STARTED, SUCCESS, FAILED
    records_processed   INTEGER,
    error_message       TEXT,
    started_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at        TIMESTAMP,
    duration_seconds    NUMERIC(10, 2)
);

-- ============================================================
-- DATA QUALITY RESULTS TABLE
-- ============================================================

CREATE TABLE IF NOT EXISTS raw_data.data_quality_results (
    check_id            SERIAL PRIMARY KEY,
    check_name          VARCHAR(255) NOT NULL,
    table_name          VARCHAR(255) NOT NULL,
    check_type          VARCHAR(100),  -- null_check, unique_check, range_check, etc.
    passed              BOOLEAN NOT NULL,
    records_checked     INTEGER,
    records_failed      INTEGER,
    failure_pct         NUMERIC(5, 2),
    details             TEXT,
    checked_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Grant permissions
GRANT ALL ON SCHEMA raw_data TO retailflow;
GRANT ALL ON SCHEMA staging TO retailflow;
GRANT ALL ON SCHEMA intermediate TO retailflow;
GRANT ALL ON SCHEMA marts TO retailflow;
GRANT ALL ON ALL TABLES IN SCHEMA raw_data TO retailflow;
GRANT ALL ON ALL SEQUENCES IN SCHEMA raw_data TO retailflow;
