# RetailFlow - End-to-End E-Commerce Data Pipeline

A production-grade data engineering project that demonstrates a complete ETL/ELT pipeline for e-commerce analytics, from data ingestion to interactive dashboards.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![dbt](https://img.shields.io/badge/dbt-1.7-orange)
![Airflow](https://img.shields.io/badge/Airflow-2.8-green)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![License](https://img.shields.io/badge/License-MIT-yellow)

## Architecture

```
                    RetailFlow Pipeline Architecture

  DATA SOURCES              ORCHESTRATION           WAREHOUSE
  +-----------+           +---------------+       +------------------+
  | CSV Files |           |               |       |   PostgreSQL     |
  | (Faker    |---------->|   Apache      |------>|                  |
  |  generated|           |   Airflow     |       | raw_data schema  |
  +-----------+           |               |       | staging schema   |
  | REST APIs |---------->|  Daily DAG    |------>| marts schema     |
  +-----------+           |  @ 6 AM UTC   |       +------------------+
                          +---------------+              |
                                 |                       v
                          +------+------+         +------------------+
                          |             |         |                  |
                     Data Quality    dbt          |   Streamlit      |
                     Checks        Transform      |   Dashboard      |
                     (Python)      (SQL)          |   (Analytics)    |
                                                  +------------------+

  LAYERS:
  [Raw Data] -> [Staging] -> [Intermediate] -> [Marts] -> [Dashboard]
   VARCHAR       Typed        Enriched         Star        Interactive
   Landing       Cleaned      Joined           Schema      Visualizations
```

## Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Language | **Python 3.11** | Pipeline code, data generation, quality checks |
| SQL | **PostgreSQL 15** | Data warehouse, complex transformations |
| Transformation | **dbt 1.7** | SQL-based ELT with testing and documentation |
| Orchestration | **Apache Airflow 2.8** | Pipeline scheduling, monitoring, DAG management |
| Visualization | **Streamlit + Plotly** | Interactive analytics dashboard |
| Containerization | **Docker Compose** | One-command infrastructure deployment |
| CI/CD | **GitHub Actions** | Automated testing on every push |
| Data Quality | **Custom Python Framework** | Null checks, uniqueness, referential integrity |
| Testing | **pytest** | Unit tests with mocking and fixtures |
| Version Control | **Git + GitHub** | Branching, PRs, collaboration |

## Data Model (Kimball Star Schema)

```
          +------------------+
          |  dim_customers   |
          |  (RFM segments)  |
          +--------+---------+
                   |
                   |  customer_id
                   |
+------------------+------------------+
|              fct_orders              |
|  (revenue, profit, shipping, etc.)  |
+------------------+------------------+
                   |
                   |  product_id
                   |
          +--------+---------+
          |  dim_products    |
          |  (performance)   |
          +------------------+

  +------------------+
  | fct_daily_sales  |
  | (KPIs, trends,   |
  |  moving averages) |
  +------------------+
```

## Quick Start

### Prerequisites
- Docker Desktop (v20+)
- Git

### 1. Clone and Setup

```bash
git clone https://github.com/rakeshtiya/retailflow.git
cd retailflow
chmod +x scripts/setup.sh
./scripts/setup.sh
```

### 2. Run the Pipeline

1. Open Airflow at **http://localhost:8080** (login: admin/admin)
2. Enable the `retailflow_pipeline` DAG
3. Click "Trigger DAG" to run the full pipeline

### 3. View the Dashboard

Open **http://localhost:8501** to explore:
- Executive KPIs with revenue trends
- Customer RFM segmentation analysis
- Product performance matrix
- Pipeline health monitoring

### 4. Stop Services

```bash
docker compose down
```

## Project Structure

```
retailflow/
├── dags/                          # Airflow DAG definitions
│   └── retail_pipeline_dag.py     # Main ETL pipeline DAG
├── src/                           # Python source code
│   ├── ingestion/
│   │   ├── generate_data.py       # Synthetic data generator (Faker)
│   │   └── api_ingestion.py       # CSV-to-warehouse loader
│   ├── quality/
│   │   └── data_quality_checks.py # Data quality framework
│   └── utils/
│       └── config.py              # Configuration management
├── dbt_retail/                    # dbt project
│   ├── models/
│   │   ├── staging/               # Type casting, cleaning
│   │   ├── intermediate/          # Business logic joins
│   │   └── marts/                 # Star schema (dims + facts)
│   ├── tests/                     # Custom data tests
│   └── macros/                    # Reusable SQL macros
├── dashboard/
│   └── app.py                     # Streamlit analytics dashboard
├── tests/                         # Python unit tests
├── scripts/
│   ├── init_db.sql                # Database schema initialization
│   └── setup.sh                   # One-command setup
├── .github/workflows/
│   └── ci.yml                     # GitHub Actions CI/CD
├── docker-compose.yml             # Infrastructure as code
├── Dockerfile                     # Container definition
└── requirements.txt               # Python dependencies
```

## Key Features Demonstrated

### 1. Data Pipeline Architecture
- Multi-layer warehouse design (raw -> staging -> intermediate -> marts)
- Idempotent data loads with truncate-reload pattern
- Batch processing with configurable batch sizes
- Pipeline audit logging for observability

### 2. Data Modeling (Kimball Methodology)
- Star schema with dimension and fact tables
- Surrogate keys using `dbt_utils.generate_surrogate_key`
- Conformed dimensions (customer, product)
- Slowly changing dimension patterns

### 3. Data Quality Framework
- Null checks on critical columns
- Uniqueness validation
- Range checks for numeric fields
- Referential integrity verification
- Results logged to audit table

### 4. dbt Best Practices
- Layered model architecture (staging/intermediate/marts)
- Schema tests (not_null, unique, relationships, accepted_values)
- Custom tests and macros
- Documentation with descriptions

### 5. Advanced SQL
- Window functions (moving averages, running totals, NTILE)
- CTEs for readable transformations
- RFM customer segmentation
- Date spine generation

### 6. Production Practices
- Docker containerization
- CI/CD with GitHub Actions
- Environment-based configuration
- Structured logging
- Unit tests with pytest

## Skills Covered

This project demonstrates competency in the skills most requested by employers for entry-level data engineering roles:

- **SQL** (100% of job postings) - Complex queries, window functions, data modeling
- **Python** (85%) - OOP, data processing, testing, API integration
- **dbt** (35-45%) - Modern ELT transformation framework
- **Apache Airflow** (25-35%) - Pipeline orchestration and scheduling
- **Docker** (20-25%) - Containerization and reproducible environments
- **PostgreSQL** - Relational database management
- **Data Quality** - Validation frameworks and testing
- **Git/GitHub** (25-35%) - Version control and CI/CD
- **Data Visualization** - Streamlit dashboard with Plotly

## Azure Cloud Extension

This project is designed to scale to Azure cloud services:

| Local Component | Azure Equivalent |
|----------------|-----------------|
| PostgreSQL | Azure SQL / Azure Synapse Analytics |
| CSV Files | Azure Blob Storage / Data Lake Gen2 |
| Airflow | Azure Data Factory |
| Docker | Azure Container Instances |
| Streamlit | Azure App Service |
| GitHub Actions | Azure DevOps Pipelines |

## Running Tests

```bash
# Unit tests
pytest tests/ -v --cov=src

# dbt tests (requires running infrastructure)
cd dbt_retail && dbt test --profiles-dir .
```

## License

MIT License - feel free to use this project as a portfolio piece or learning resource.

## Author

**Rakesh Tiya** - Aspiring Data Engineer

- GitHub: [@rakeshtiya](https://github.com/rakeshtiya)
- Email: rakesh.tiya@gmail.com
