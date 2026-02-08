"""
Configuration management for RetailFlow pipeline.
Demonstrates: Environment-based config, connection management, logging setup.
"""

import os
import logging
from dataclasses import dataclass
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


@dataclass
class WarehouseConfig:
    """Data warehouse connection configuration."""
    host: str = os.getenv("WAREHOUSE_HOST", "localhost")
    port: int = int(os.getenv("WAREHOUSE_PORT", "5432"))
    database: str = os.getenv("WAREHOUSE_DB", "retailflow_warehouse")
    user: str = os.getenv("WAREHOUSE_USER", "retailflow")
    password: str = os.getenv("WAREHOUSE_PASSWORD", "retailflow_pass")

    @property
    def connection_string(self) -> str:
        return f"postgresql+psycopg2://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

    def get_engine(self) -> Engine:
        return create_engine(
            self.connection_string,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
        )


@dataclass
class PipelineConfig:
    """Pipeline runtime configuration."""
    batch_size: int = int(os.getenv("PIPELINE_BATCH_SIZE", "10000"))
    data_dir: str = os.getenv("DATA_DIR", "/opt/airflow/data")
    raw_dir: str = os.getenv("RAW_DIR", "/opt/airflow/data/raw")
    processed_dir: str = os.getenv("PROCESSED_DIR", "/opt/airflow/data/processed")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


def setup_logging(name: str, level: str = "INFO") -> logging.Logger:
    """Configure structured logging for pipeline components."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))

    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(name)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger
