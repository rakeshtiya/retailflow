"""
Unit Tests for Data Quality Module
Demonstrates: pytest, database mocking, quality framework testing
"""

import os
import sys
import pytest
from unittest.mock import MagicMock, patch
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.quality.data_quality_checks import DataQualityChecker, QualityCheckResult


class TestQualityCheckResult:
    """Test the QualityCheckResult dataclass."""

    def test_passing_result(self):
        result = QualityCheckResult(
            check_name="test_check",
            table_name="test_table",
            check_type="null_check",
            passed=True,
            records_checked=100,
            records_failed=0,
            failure_pct=0.0,
            details="All records valid",
        )
        assert result.passed is True
        assert result.failure_pct == 0.0

    def test_failing_result(self):
        result = QualityCheckResult(
            check_name="test_check",
            table_name="test_table",
            check_type="null_check",
            passed=False,
            records_checked=100,
            records_failed=5,
            failure_pct=5.0,
            details="5 null values found",
        )
        assert result.passed is False
        assert result.records_failed == 5


class TestDataQualityChecker:
    """Test the quality checker with mocked database."""

    @pytest.fixture
    def mock_checker(self):
        """Create a checker with mocked database connection."""
        mock_engine = MagicMock()
        checker = DataQualityChecker(engine=mock_engine)

        # Mock the _log_result to avoid DB writes in tests
        original_log = checker._log_result
        def mock_log(result):
            checker.results.append(result)
        checker._log_result = mock_log

        return checker

    def test_null_check_passes(self, mock_checker):
        """Test not_null check when no nulls exist."""
        mock_df = pd.DataFrame({"total": [100], "null_count": [0]})

        with patch.object(mock_checker, "_run_query", return_value=mock_df):
            mock_checker.check_not_null("raw_data", "test_table", "test_col")

        assert len(mock_checker.results) == 1
        assert mock_checker.results[0].passed is True

    def test_null_check_fails(self, mock_checker):
        """Test not_null check when nulls are found."""
        mock_df = pd.DataFrame({"total": [100], "null_count": [10]})

        with patch.object(mock_checker, "_run_query", return_value=mock_df):
            mock_checker.check_not_null("raw_data", "test_table", "test_col")

        assert len(mock_checker.results) == 1
        assert mock_checker.results[0].passed is False
        assert mock_checker.results[0].failure_pct == 10.0

    def test_unique_check_passes(self, mock_checker):
        """Test unique check with no duplicates."""
        mock_df = pd.DataFrame({"total": [100], "duplicate_count": [0]})

        with patch.object(mock_checker, "_run_query", return_value=mock_df):
            mock_checker.check_unique("raw_data", "test_table", "test_col")

        assert mock_checker.results[0].passed is True

    def test_unique_check_fails(self, mock_checker):
        """Test unique check with duplicates found."""
        mock_df = pd.DataFrame({"total": [100], "duplicate_count": [3]})

        with patch.object(mock_checker, "_run_query", return_value=mock_df):
            mock_checker.check_unique("raw_data", "test_table", "test_col")

        assert mock_checker.results[0].passed is False

    def test_row_count_passes(self, mock_checker):
        """Test row count meets minimum threshold."""
        mock_df = pd.DataFrame({"total": [500]})

        with patch.object(mock_checker, "_run_query", return_value=mock_df):
            mock_checker.check_row_count("raw_data", "test_table", min_rows=100)

        assert mock_checker.results[0].passed is True

    def test_row_count_fails(self, mock_checker):
        """Test row count below minimum threshold."""
        mock_df = pd.DataFrame({"total": [5]})

        with patch.object(mock_checker, "_run_query", return_value=mock_df):
            mock_checker.check_row_count("raw_data", "test_table", min_rows=100)

        assert mock_checker.results[0].passed is False
