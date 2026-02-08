"""
Data Ingestion Module - CSV to PostgreSQL
Demonstrates: Python, Pandas, SQLAlchemy, Batch Loading, Error Handling, Audit Logging

Loads raw CSV data into the PostgreSQL warehouse with:
- Batch processing for memory efficiency
- Audit logging for pipeline observability
- Idempotent loads (truncate + reload pattern)
"""

import os
import time
from datetime import datetime
from typing import Optional

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.utils.config import WarehouseConfig, PipelineConfig, setup_logging

logger = setup_logging("data_ingestion")


class DataIngester:
    """Handles loading raw data files into the warehouse."""

    def __init__(self, engine: Optional[Engine] = None):
        self.config = PipelineConfig()
        self.wh_config = WarehouseConfig()
        self.engine = engine or self.wh_config.get_engine()
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    def log_audit(self, pipeline_name: str, step_name: str, status: str,
                  records: int = 0, error: str = None, duration: float = None):
        """Record pipeline execution metadata for observability."""
        with self.engine.connect() as conn:
            conn.execute(
                text("""
                    INSERT INTO raw_data.pipeline_audit_log
                    (pipeline_name, run_id, step_name, status, records_processed,
                     error_message, duration_seconds)
                    VALUES (:pipeline, :run_id, :step, :status, :records, :error, :duration)
                """),
                {
                    "pipeline": pipeline_name,
                    "run_id": self.run_id,
                    "step": step_name,
                    "status": status,
                    "records": records,
                    "error": error,
                    "duration": duration,
                },
            )
            conn.commit()

    def load_csv_to_table(
        self,
        csv_path: str,
        table_name: str,
        schema: str = "raw_data",
        truncate_first: bool = True,
        batch_size: int = 5000,
    ) -> int:
        """
        Load CSV file into warehouse table using batch processing.

        Args:
            csv_path: Path to source CSV file
            table_name: Target table name
            schema: Target schema (default: raw_data)
            truncate_first: Whether to truncate before loading (idempotent)
            batch_size: Number of rows per batch insert

        Returns:
            Number of records loaded
        """
        start_time = time.time()
        full_table = f"{schema}.{table_name}"
        step_name = f"load_{table_name}"

        logger.info(f"Loading {csv_path} -> {full_table}")
        self.log_audit("csv_ingestion", step_name, "STARTED")

        try:
            # Read CSV
            df = pd.read_csv(csv_path)
            df["_loaded_at"] = datetime.now()
            df["_source_file"] = os.path.basename(csv_path)

            logger.info(f"Read {len(df)} rows from {csv_path}")

            # Truncate for idempotent reload
            if truncate_first:
                with self.engine.connect() as conn:
                    conn.execute(text(f"TRUNCATE TABLE {full_table}"))
                    conn.commit()
                logger.info(f"Truncated {full_table}")

            # Batch insert using pandas
            total_loaded = 0
            for start in range(0, len(df), batch_size):
                batch = df.iloc[start : start + batch_size]
                batch.to_sql(
                    table_name,
                    self.engine,
                    schema=schema,
                    if_exists="append",
                    index=False,
                    method="multi",
                )
                total_loaded += len(batch)
                logger.info(f"  Loaded batch: {total_loaded}/{len(df)} rows")

            duration = round(time.time() - start_time, 2)
            self.log_audit("csv_ingestion", step_name, "SUCCESS",
                         records=total_loaded, duration=duration)

            logger.info(f"Completed loading {total_loaded} rows to {full_table} in {duration}s")
            return total_loaded

        except Exception as e:
            duration = round(time.time() - start_time, 2)
            self.log_audit("csv_ingestion", step_name, "FAILED",
                         error=str(e), duration=duration)
            logger.error(f"Failed to load {csv_path}: {e}")
            raise

    def run_full_ingestion(self, data_dir: Optional[str] = None) -> dict:
        """Execute full data ingestion pipeline."""
        data_dir = data_dir or self.config.raw_dir

        logger.info("=" * 60)
        logger.info(f"Starting full ingestion | Run ID: {self.run_id}")
        logger.info(f"Source directory: {data_dir}")
        logger.info("=" * 60)

        # Define load order (respecting dependencies)
        load_manifest = [
            ("customers.csv", "raw_customers"),
            ("products.csv", "raw_products"),
            ("orders.csv", "raw_orders"),
            ("order_items.csv", "raw_order_items"),
        ]

        results = {}
        total_start = time.time()

        for csv_file, table_name in load_manifest:
            csv_path = os.path.join(data_dir, csv_file)

            if not os.path.exists(csv_path):
                logger.warning(f"File not found: {csv_path}, skipping...")
                results[table_name] = 0
                continue

            records = self.load_csv_to_table(csv_path, table_name)
            results[table_name] = records

        total_duration = round(time.time() - total_start, 2)
        total_records = sum(results.values())

        logger.info("=" * 60)
        logger.info(f"Ingestion complete | {total_records:,} total records in {total_duration}s")
        for table, count in results.items():
            logger.info(f"  {table}: {count:,} rows")
        logger.info("=" * 60)

        return results


if __name__ == "__main__":
    ingester = DataIngester()
    ingester.run_full_ingestion(data_dir="data/raw")
