"""Comprehensive integration tests for migration workflow."""

import pytest
import os
import tempfile
from pathlib import Path

from ch_operator.config import SetupConfig, ClickHouseConfig, ClusterConfig, SchemaConfig
from ch_operator.migrations.engine import MigrationEngine
from ch_operator.schema.parser import SchemaParser
from ch_operator.schema.comparator import SchemaComparator
from ch_operator.storage.plan_store import PlanStore


@pytest.mark.integration
class TestMigrationWorkflow:
    """Integration tests for complete migration workflow."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.ddl_file = Path(self.temp_dir) / "test_ddl.sql"
        
        # Create test DDL file
        self.ddl_file.write_text("""
        CREATE DATABASE IF NOT EXISTS test_db;
        
        CREATE TABLE IF NOT EXISTS test_db.events
        (
            id UInt64,
            timestamp DateTime
        )
        ENGINE = MergeTree()
        ORDER BY id;
        """)
    
    def teardown_method(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @pytest.mark.skip(reason="Requires actual ClickHouse instance")
    def test_plan_workflow(self):
        """Test complete plan workflow with real ClickHouse."""
        # This test requires a real ClickHouse instance
        # Set up test configuration
        config = SetupConfig(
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
                ddl_file=str(self.ddl_file)
            )
        )
        
        # Initialize migration engine
        engine = MigrationEngine(config)
        
        # Generate plan
        result = engine.migrate(
            str(self.ddl_file),
            dry_run=True,
            auto_approve=False
        )
        
        assert result is not None
        assert "plan_id" in result or "status" in result
    
    @pytest.mark.skip(reason="Requires actual ClickHouse instance")
    def test_dry_run(self):
        """Test that dry-run doesn't execute changes."""
        config = SetupConfig(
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
                ddl_file=str(self.ddl_file)
            )
        )
        
        engine = MigrationEngine(config)
        
        # Dry-run should not make changes
        result = engine.migrate(
            str(self.ddl_file),
            dry_run=True,
            auto_approve=False
        )
        
        assert result is not None
        # In dry-run, no actual changes should be made
    
    def test_plan_storage(self):
        """Test plan storage functionality."""
        plan_store = PlanStore()
        
        # Create test plan
        test_plan = {
            "plan_id": "test-plan-123",
            "setup": "test-setup",
            "operation": "schema_migrate",
            "steps": [],
            "summary": {}
        }
        
        # Save plan
        plan_path = plan_store.save_plan("test-setup", test_plan)
        assert os.path.exists(plan_path)
        
        # Load plan
        loaded_plan = plan_store.load_plan("test-setup", "test-plan-123")
        assert loaded_plan is not None
        assert loaded_plan["plan_id"] == "test-plan-123"
        
        # List plans
        plans = plan_store.list_plans("test-setup")
        assert len(plans) > 0
        
        # Get latest plan
        latest = plan_store.get_latest_plan("test-setup")
        assert latest is not None
    
    def test_schema_parsing(self):
        """Test schema parsing from DDL file."""
        parser = SchemaParser()
        
        schema = parser.parse_ddl_file(
            str(self.ddl_file),
            use_on_cluster=False,
            cluster_name=None
        )
        
        assert schema is not None
        assert len(schema.databases) >= 1
        assert len(schema.tables) >= 1
    
    def test_schema_comparison(self):
        """Test schema comparison."""
        parser = SchemaParser()
        comparator = SchemaComparator()
        
        # Parse file schema
        file_schema = parser.parse_ddl_file(
            str(self.ddl_file),
            use_on_cluster=False,
            cluster_name=None
        )
        
        # Create empty live schema
        live_schema = parser.parse_ddl_file(
            "",
            use_on_cluster=False,
            cluster_name=None
        )
        
        # Compare
        diff = comparator.compare(file_schema, live_schema)
        
        assert diff is not None
        assert diff.has_changes()
        assert len(diff.databases.added) >= 1
        assert len(diff.tables.added) >= 1
    
    @pytest.mark.skip(reason="Requires actual ClickHouse instance")
    def test_plan_validation(self):
        """Test plan validation."""
        # This would test plan validation against real ClickHouse
        pass
    
    @pytest.mark.skip(reason="Requires actual ClickHouse instance")
    def test_plan_application(self):
        """Test plan application."""
        # This would test applying plans to real ClickHouse
        pass
    
    def test_multiple_object_types(self):
        """Test parsing DDL with multiple object types."""
        complex_ddl = """
        CREATE DATABASE IF NOT EXISTS test_db;
        
        CREATE TABLE IF NOT EXISTS test_db.events
        (
            id UInt64,
            timestamp DateTime
        )
        ENGINE = MergeTree()
        ORDER BY id;
        
        CREATE MATERIALIZED VIEW IF NOT EXISTS test_db.events_mv
        TO test_db.events_summary
        AS SELECT
            toDate(timestamp) AS date,
            count() AS cnt
        FROM test_db.events
        GROUP BY date;
        
        CREATE USER IF NOT EXISTS test_user
        IDENTIFIED WITH sha256_password BY '{{PASSWORD}}';
        
        GRANT SELECT ON test_db.* TO test_user;
        """
        
        ddl_file = Path(self.temp_dir) / "complex_ddl.sql"
        ddl_file.write_text(complex_ddl)
        
        parser = SchemaParser()
        schema = parser.parse_ddl_file(
            str(ddl_file),
            use_on_cluster=False,
            cluster_name=None
        )
        
        assert len(schema.databases) >= 1
        assert len(schema.tables) >= 1
        assert len(schema.materialized_views) >= 1
        assert len(schema.users) >= 1
        assert len(schema.grants) >= 1
    
    def test_error_handling(self):
        """Test error handling in workflow."""
        # Test with invalid DDL
        invalid_ddl_file = Path(self.temp_dir) / "invalid_ddl.sql"
        invalid_ddl_file.write_text("INVALID SQL SYNTAX")
        
        parser = SchemaParser()
        
        # Should handle errors gracefully
        try:
            schema = parser.parse_ddl_file(
                str(invalid_ddl_file),
                use_on_cluster=False,
                cluster_name=None
            )
            # Parser should handle invalid syntax
        except Exception:
            # Expected to handle errors
            pass
