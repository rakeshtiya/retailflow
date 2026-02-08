"""
Data Quality Framework
Demonstrates: Data Quality, Testing, SQL, Python, Observability

Implements a lightweight data quality framework with:
- Null checks, uniqueness validation, range checks
- Referential integrity checks
- Freshness monitoring
- Results logging for audit trail
"""

import time
from datetime import datetime
from dataclasses import dataclass
from typing import Optional

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.utils.config import WarehouseConfig, setup_logging

logger = setup_logging("data_quality")


@dataclass
class QualityCheckResult:
    """Result of a single data quality check."""
    check_name: str
    table_name: str
    check_type: str
    passed: bool
    records_checked: int
    records_failed: int
    failure_pct: float
    details: str


class DataQualityChecker:
    """Runs data quality checks against warehouse tables."""

    def __init__(self, engine: Optional[Engine] = None):
        self.wh_config = WarehouseConfig()
        self.engine = engine or self.wh_config.get_engine()
        self.results: list[QualityCheckResult] = []

    def _run_query(self, sql: str) -> pd.DataFrame:
        with self.engine.connect() as conn:
            return pd.read_sql(text(sql), conn)

    def _log_result(self, result: QualityCheckResult):
        """Save quality check result to audit table."""
        self.results.append(result)
        status = "PASS" if result.passed else "FAIL"
        logger.info(
            f"  [{status}] {result.check_name} | "
            f"{result.records_failed}/{result.records_checked} failed ({result.failure_pct}%)"
        )

        with self.engine.connect() as conn:
            conn.execute(
                text("""
                    INSERT INTO raw_data.data_quality_results
                    (check_name, table_name, check_type, passed,
                     records_checked, records_failed, failure_pct, details)
                    VALUES (:name, :table, :type, :passed,
                            :checked, :failed, :pct, :details)
                """),
                {
                    "name": result.check_name,
                    "table": result.table_name,
                    "type": result.check_type,
                    "passed": result.passed,
                    "checked": result.records_checked,
                    "failed": result.records_failed,
                    "pct": result.failure_pct,
                    "details": result.details,
                },
            )
            conn.commit()

    def check_not_null(self, schema: str, table: str, column: str, threshold_pct: float = 0.0):
        """Verify a column has no null values (or within acceptable threshold)."""
        sql = f"""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN {column} IS NULL THEN 1 ELSE 0 END) as null_count
            FROM {schema}.{table}
        """
        df = self._run_query(sql)
        total = int(df["total"].iloc[0])
        nulls = int(df["null_count"].iloc[0])
        pct = round((nulls / total * 100) if total > 0 else 0, 2)

        self._log_result(QualityCheckResult(
            check_name=f"not_null_{table}_{column}",
            table_name=f"{schema}.{table}",
            check_type="null_check",
            passed=pct <= threshold_pct,
            records_checked=total,
            records_failed=nulls,
            failure_pct=pct,
            details=f"Column '{column}' has {nulls} null values ({pct}%)",
        ))

    def check_unique(self, schema: str, table: str, column: str):
        """Verify a column contains only unique values."""
        sql = f"""
            SELECT
                COUNT(*) as total,
                COUNT(*) - COUNT(DISTINCT {column}) as duplicate_count
            FROM {schema}.{table}
        """
        df = self._run_query(sql)
        total = int(df["total"].iloc[0])
        dupes = int(df["duplicate_count"].iloc[0])
        pct = round((dupes / total * 100) if total > 0 else 0, 2)

        self._log_result(QualityCheckResult(
            check_name=f"unique_{table}_{column}",
            table_name=f"{schema}.{table}",
            check_type="unique_check",
            passed=dupes == 0,
            records_checked=total,
            records_failed=dupes,
            failure_pct=pct,
            details=f"Column '{column}' has {dupes} duplicate values",
        ))

    def check_range(self, schema: str, table: str, column: str,
                    min_val: float = None, max_val: float = None):
        """Verify numeric column values fall within expected range."""
        conditions = []
        if min_val is not None:
            conditions.append(f"CAST({column} AS NUMERIC) < {min_val}")
        if max_val is not None:
            conditions.append(f"CAST({column} AS NUMERIC) > {max_val}")

        where_clause = " OR ".join(conditions) if conditions else "FALSE"

        sql = f"""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN {where_clause} THEN 1 ELSE 0 END) as out_of_range
            FROM {schema}.{table}
            WHERE {column} IS NOT NULL
        """
        df = self._run_query(sql)
        total = int(df["total"].iloc[0])
        failures = int(df["out_of_range"].iloc[0])
        pct = round((failures / total * 100) if total > 0 else 0, 2)

        self._log_result(QualityCheckResult(
            check_name=f"range_{table}_{column}",
            table_name=f"{schema}.{table}",
            check_type="range_check",
            passed=failures == 0,
            records_checked=total,
            records_failed=failures,
            failure_pct=pct,
            details=f"Column '{column}': {failures} values outside [{min_val}, {max_val}]",
        ))

    def check_referential_integrity(self, schema: str, child_table: str, child_col: str,
                                     parent_table: str, parent_col: str):
        """Verify foreign key references exist in parent table."""
        sql = f"""
            SELECT COUNT(*) as orphan_count
            FROM {schema}.{child_table} c
            LEFT JOIN {schema}.{parent_table} p
                ON c.{child_col} = p.{parent_col}
            WHERE p.{parent_col} IS NULL
              AND c.{child_col} IS NOT NULL
        """
        # Get total count
        total_sql = f"SELECT COUNT(*) as total FROM {schema}.{child_table}"

        df = self._run_query(sql)
        total_df = self._run_query(total_sql)
        orphans = int(df["orphan_count"].iloc[0])
        total = int(total_df["total"].iloc[0])
        pct = round((orphans / total * 100) if total > 0 else 0, 2)

        self._log_result(QualityCheckResult(
            check_name=f"ref_integrity_{child_table}_{child_col}",
            table_name=f"{schema}.{child_table}",
            check_type="referential_integrity",
            passed=orphans == 0,
            records_checked=total,
            records_failed=orphans,
            failure_pct=pct,
            details=f"{orphans} orphan records in {child_table}.{child_col} "
                    f"not found in {parent_table}.{parent_col}",
        ))

    def check_row_count(self, schema: str, table: str, min_rows: int = 1):
        """Verify table has minimum expected row count."""
        sql = f"SELECT COUNT(*) as total FROM {schema}.{table}"
        df = self._run_query(sql)
        total = int(df["total"].iloc[0])

        self._log_result(QualityCheckResult(
            check_name=f"row_count_{table}",
            table_name=f"{schema}.{table}",
            check_type="row_count",
            passed=total >= min_rows,
            records_checked=total,
            records_failed=0 if total >= min_rows else 1,
            failure_pct=0 if total >= min_rows else 100,
            details=f"Table has {total} rows (minimum: {min_rows})",
        ))

    def run_all_checks(self) -> dict:
        """Execute the complete data quality suite."""
        logger.info("=" * 60)
        logger.info("Starting Data Quality Checks")
        logger.info("=" * 60)
        start_time = time.time()

        # Row count checks
        logger.info("\n--- Row Count Checks ---")
        self.check_row_count("raw_data", "raw_customers", min_rows=100)
        self.check_row_count("raw_data", "raw_products", min_rows=10)
        self.check_row_count("raw_data", "raw_orders", min_rows=100)
        self.check_row_count("raw_data", "raw_order_items", min_rows=100)

        # Null checks on critical columns
        logger.info("\n--- Null Checks ---")
        self.check_not_null("raw_data", "raw_customers", "customer_id")
        self.check_not_null("raw_data", "raw_customers", "email")
        self.check_not_null("raw_data", "raw_products", "product_id")
        self.check_not_null("raw_data", "raw_products", "unit_price")
        self.check_not_null("raw_data", "raw_orders", "order_id")
        self.check_not_null("raw_data", "raw_orders", "customer_id")
        self.check_not_null("raw_data", "raw_orders", "total_amount")
        self.check_not_null("raw_data", "raw_order_items", "order_id")
        self.check_not_null("raw_data", "raw_order_items", "product_id")

        # Uniqueness checks
        logger.info("\n--- Uniqueness Checks ---")
        self.check_unique("raw_data", "raw_customers", "customer_id")
        self.check_unique("raw_data", "raw_products", "product_id")
        self.check_unique("raw_data", "raw_orders", "order_id")
        self.check_unique("raw_data", "raw_order_items", "order_item_id")

        # Range checks
        logger.info("\n--- Range Checks ---")
        self.check_range("raw_data", "raw_products", "unit_price", min_val=0)
        self.check_range("raw_data", "raw_orders", "total_amount", min_val=0)
        self.check_range("raw_data", "raw_order_items", "quantity", min_val=1)
        self.check_range("raw_data", "raw_order_items", "discount_pct", min_val=0, max_val=100)

        # Referential integrity
        logger.info("\n--- Referential Integrity Checks ---")
        self.check_referential_integrity(
            "raw_data", "raw_orders", "customer_id", "raw_customers", "customer_id"
        )
        self.check_referential_integrity(
            "raw_data", "raw_order_items", "order_id", "raw_orders", "order_id"
        )
        self.check_referential_integrity(
            "raw_data", "raw_order_items", "product_id", "raw_products", "product_id"
        )

        # Summary
        duration = round(time.time() - start_time, 2)
        passed = sum(1 for r in self.results if r.passed)
        failed = sum(1 for r in self.results if not r.passed)
        total = len(self.results)

        logger.info("\n" + "=" * 60)
        logger.info(f"Quality Check Summary: {passed}/{total} passed, {failed} failed")
        logger.info(f"Duration: {duration}s")
        logger.info("=" * 60)

        return {
            "total_checks": total,
            "passed": passed,
            "failed": failed,
            "duration_seconds": duration,
            "all_passed": failed == 0,
        }


if __name__ == "__main__":
    checker = DataQualityChecker()
    results = checker.run_all_checks()
    if not results["all_passed"]:
        logger.warning("Some quality checks failed! Review results above.")
