"""
RetailFlow Pipeline DAG - Apache Airflow
Demonstrates: Orchestration, Task Dependencies, Error Handling, SLA Monitoring

Pipeline Steps:
1. Generate synthetic e-commerce data (or pull from API)
2. Load raw data into warehouse
3. Run data quality checks on raw layer
4. Execute dbt transformations (staging -> intermediate -> marts)
5. Run dbt tests
6. Notify on completion/failure
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.trigger_rule import TriggerRule

import sys
import os

# Add project root to path
sys.path.insert(0, "/opt/airflow")

# ============================================================
# Default Args - Applied to all tasks
# ============================================================
default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "execution_timeout": timedelta(minutes=30),
}

# ============================================================
# DAG Definition
# ============================================================
with DAG(
    dag_id="retailflow_pipeline",
    default_args=default_args,
    description="End-to-end e-commerce data pipeline: ingest, validate, transform, serve",
    schedule_interval="0 6 * * *",  # Daily at 6 AM UTC
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["retailflow", "etl", "production"],
    doc_md="""
    ## RetailFlow Daily Pipeline

    **Owner:** Data Engineering Team
    **Schedule:** Daily at 6:00 AM UTC
    **SLA:** Complete within 45 minutes

    ### Pipeline Flow
    ```
    generate_data -> ingest_to_warehouse -> quality_checks -> dbt_run -> dbt_test -> pipeline_complete
    ```

    ### Data Sources
    - Synthetic e-commerce data (customers, products, orders)

    ### Outputs
    - Dimensional model in `marts` schema
    - Daily sales aggregations for dashboard
    """,
) as dag:

    # ============================================================
    # Task 1: Generate Synthetic Data
    # ============================================================
    def _generate_data(**context):
        """Generate fresh synthetic data for the pipeline run."""
        from src.ingestion.generate_data import run_data_generation

        execution_date = context["ds"]
        output_dir = "/opt/airflow/data/raw"

        results = run_data_generation(
            output_dir=output_dir,
            n_customers=5000,
            n_orders=25000,
        )

        # Push record counts to XCom for downstream monitoring
        context["ti"].xcom_push(key="customer_count", value=len(results["customers"]))
        context["ti"].xcom_push(key="order_count", value=len(results["orders"]))
        return "Data generation complete"

    generate_data = PythonOperator(
        task_id="generate_data",
        python_callable=_generate_data,
        doc_md="Generate synthetic e-commerce datasets (customers, products, orders, items)",
    )

    # ============================================================
    # Task 2: Ingest Data to Warehouse
    # ============================================================
    def _ingest_to_warehouse(**context):
        """Load CSV files into PostgreSQL raw layer."""
        from src.ingestion.api_ingestion import DataIngester

        ingester = DataIngester()
        results = ingester.run_full_ingestion(data_dir="/opt/airflow/data/raw")

        total = sum(results.values())
        context["ti"].xcom_push(key="total_records_loaded", value=total)
        return f"Ingested {total:,} records"

    ingest_to_warehouse = PythonOperator(
        task_id="ingest_to_warehouse",
        python_callable=_ingest_to_warehouse,
        doc_md="Load raw CSV data into PostgreSQL warehouse using batch inserts",
    )

    # ============================================================
    # Task 3: Data Quality Checks
    # ============================================================
    def _run_quality_checks(**context):
        """Execute data quality validation suite on raw data."""
        from src.quality.data_quality_checks import DataQualityChecker

        checker = DataQualityChecker()
        results = checker.run_all_checks()

        context["ti"].xcom_push(key="quality_results", value=results)

        if not results["all_passed"]:
            raise ValueError(
                f"Data quality checks failed: {results['failed']}/{results['total_checks']} checks failed"
            )
        return f"All {results['total_checks']} quality checks passed"

    quality_checks = PythonOperator(
        task_id="quality_checks",
        python_callable=_run_quality_checks,
        doc_md="Run null checks, uniqueness, range validation, and referential integrity",
    )

    # ============================================================
    # Task 4: dbt Dependencies Install
    # ============================================================
    dbt_deps = BashOperator(
        task_id="dbt_deps",
        bash_command="cd /opt/airflow/dbt_retail && dbt deps --profiles-dir .",
        doc_md="Install dbt packages (dbt_utils)",
    )

    # ============================================================
    # Task 5: dbt Run - Execute Transformations
    # ============================================================
    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command="cd /opt/airflow/dbt_retail && dbt run --profiles-dir . --full-refresh",
        doc_md="Execute dbt models: staging -> intermediate -> marts",
    )

    # ============================================================
    # Task 6: dbt Test - Validate Transformations
    # ============================================================
    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command="cd /opt/airflow/dbt_retail && dbt test --profiles-dir .",
        doc_md="Run dbt schema tests and custom data tests",
    )

    # ============================================================
    # Task 7: Pipeline Complete Notification
    # ============================================================
    def _pipeline_complete(**context):
        """Log pipeline completion metrics."""
        ti = context["ti"]
        records = ti.xcom_pull(task_ids="ingest_to_warehouse", key="total_records_loaded")
        quality = ti.xcom_pull(task_ids="quality_checks", key="quality_results")

        print("=" * 60)
        print("PIPELINE COMPLETE")
        print(f"  Records loaded: {records:,}")
        print(f"  Quality checks: {quality['passed']}/{quality['total_checks']} passed")
        print(f"  Execution date: {context['ds']}")
        print("=" * 60)

    pipeline_complete = PythonOperator(
        task_id="pipeline_complete",
        python_callable=_pipeline_complete,
        trigger_rule=TriggerRule.ALL_SUCCESS,
        doc_md="Log final pipeline metrics and send completion notification",
    )

    # ============================================================
    # Task Dependencies (Pipeline Flow)
    # ============================================================
    generate_data >> ingest_to_warehouse >> quality_checks >> dbt_deps >> dbt_run >> dbt_test >> pipeline_complete
