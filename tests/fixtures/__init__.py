"""Test fixtures for ClickHouse operator tests."""

import pytest
import tempfile
from pathlib import Path


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    import shutil
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def sample_ddl_file(temp_dir):
    """Create a sample DDL file for testing."""
    ddl_file = temp_dir / "sample_ddl.sql"
    ddl_file.write_text("""
    CREATE DATABASE IF NOT EXISTS test_db;
    
    CREATE TABLE IF NOT EXISTS test_db.events
    (
        id UInt64,
        timestamp DateTime,
        event_type String
    )
    ENGINE = MergeTree()
    PARTITION BY toYYYYMM(timestamp)
    ORDER BY (timestamp, id);
    """)
    return ddl_file


@pytest.fixture
def sample_config():
    """Create a sample configuration for testing."""
    from ch_operator.config import SetupConfig, ClickHouseConfig, ClusterConfig, SchemaConfig
    
    return SetupConfig(
        clickhouse=ClickHouseConfig(
            host="localhost",
            port=8123,
            user="default",
            password="",
            connection_type="direct"
        ),
        cluster=ClusterConfig(
            name=None,
            use_on_cluster=False
        ),
        schema=SchemaConfig(
            ddl_file="/tmp/test_ddl.sql"
        )
    )
