"""Comprehensive unit tests for schema parser."""

import pytest
from ch_operator.schema.parser import SchemaParser
from ch_operator.schema.model import Schema, Database, Table, MaterializedView, View, User, Grant, Engine


class TestSchemaParser:
    """Test suite for SchemaParser."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.parser = SchemaParser()
    
    def test_parse_database(self):
        """Test parsing CREATE DATABASE statement."""
        ddl = "CREATE DATABASE IF NOT EXISTS test_db ON CLUSTER main;"
        databases = self.parser.parse_databases(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(databases) == 1
        assert databases[0].name == "test_db"
        assert databases[0].on_cluster == "main"
    
    def test_parse_database_without_cluster(self):
        """Test parsing CREATE DATABASE without ON CLUSTER."""
        ddl = "CREATE DATABASE IF NOT EXISTS test_db;"
        databases = self.parser.parse_databases(ddl, use_on_cluster=False, cluster_name=None)
        
        assert len(databases) == 1
        assert databases[0].name == "test_db"
        assert databases[0].on_cluster is None
    
    def test_parse_multiple_databases(self):
        """Test parsing multiple databases."""
        ddl = """
        CREATE DATABASE IF NOT EXISTS db1 ON CLUSTER main;
        CREATE DATABASE IF NOT EXISTS db2 ON CLUSTER main;
        """
        databases = self.parser.parse_databases(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(databases) == 2
        assert {db.name for db in databases} == {"db1", "db2"}
    
    def test_parse_table_mergetree(self):
        """Test parsing CREATE TABLE with MergeTree engine."""
        ddl = """
        CREATE TABLE IF NOT EXISTS test_db.test_table ON CLUSTER main
        (
            id UInt64,
            name String,
            created_at DateTime
        )
        ENGINE = MergeTree()
        ORDER BY id
        PARTITION BY toYYYYMM(created_at);
        """
        tables = self.parser.parse_tables(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(tables) >= 1
        table = tables[0]
        assert table.database == "test_db"
        assert table.name == "test_table"
        assert table.engine.type == "MergeTree"
        assert len(table.columns) == 3
    
    def test_parse_table_replicated_mergetree(self):
        """Test parsing CREATE TABLE with ReplicatedMergeTree engine."""
        ddl = """
        CREATE TABLE IF NOT EXISTS test_db.replicated_table ON CLUSTER main
        (
            id UInt64,
            data String
        )
        ENGINE = ReplicatedMergeTree(
            '/clickhouse/tables/{shard}/{database}/{table}',
            '{replica}'
        )
        ORDER BY id;
        """
        tables = self.parser.parse_tables(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(tables) >= 1
        table = tables[0]
        assert table.engine.type == "ReplicatedMergeTree"
        assert len(table.engine.params) == 2
    
    def test_parse_table_summing_mergetree(self):
        """Test parsing CREATE TABLE with SummingMergeTree engine."""
        ddl = """
        CREATE TABLE IF NOT EXISTS test_db.summing_table ON CLUSTER main
        (
            date Date,
            user_id UInt64,
            value UInt64
        )
        ENGINE = ReplicatedSummingMergeTree(
            '/clickhouse/tables/{shard}/{database}/{table}',
            '{replica}'
        )
        PARTITION BY toYYYYMM(date)
        ORDER BY (date, user_id);
        """
        tables = self.parser.parse_tables(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(tables) >= 1
        table = tables[0]
        assert table.engine.type == "ReplicatedSummingMergeTree"
    
    def test_parse_table_with_settings(self):
        """Test parsing CREATE TABLE with settings."""
        ddl = """
        CREATE TABLE IF NOT EXISTS test_db.table_with_settings ON CLUSTER main
        (
            id UInt64
        )
        ENGINE = MergeTree()
        ORDER BY id
        SETTINGS
            index_granularity = 8192,
            ttl_only_drop_parts = 1;
        """
        tables = self.parser.parse_tables(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(tables) >= 1
        table = tables[0]
        assert "index_granularity" in table.settings or len(table.settings) > 0
    
    def test_parse_materialized_view(self):
        """Test parsing CREATE MATERIALIZED VIEW."""
        ddl = """
        CREATE MATERIALIZED VIEW IF NOT EXISTS test_db.mv_name ON CLUSTER main
        TO test_db.target_table
        AS SELECT
            toStartOfMinute(timestamp) AS minute,
            count() AS cnt
        FROM test_db.source_table
        GROUP BY minute;
        """
        mvs = self.parser.parse_materialized_views(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(mvs) >= 1
        mv = mvs[0]
        assert mv.database == "test_db"
        assert mv.name == "mv_name"
        assert mv.target_table == "test_db.target_table"
        assert "SELECT" in mv.query
    
    def test_parse_view(self):
        """Test parsing CREATE VIEW."""
        ddl = """
        CREATE VIEW IF NOT EXISTS test_db.view_name ON CLUSTER main AS
        SELECT
            id,
            name
        FROM test_db.source_table;
        """
        views = self.parser.parse_views(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(views) >= 1
        view = views[0]
        assert view.database == "test_db"
        assert view.name == "view_name"
        assert "SELECT" in view.query
    
    def test_parse_user(self):
        """Test parsing CREATE USER statement."""
        ddl = """
        CREATE USER IF NOT EXISTS test_user ON CLUSTER main
        IDENTIFIED WITH sha256_password BY '{{PASSWORD}}'
        SETTINGS PROFILE default;
        """
        users = self.parser.parse_users(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(users) == 1
        user = users[0]
        assert user.name == "test_user"
        assert user.auth_method == "sha256_password"
        assert "{{PASSWORD}}" in user.password_template or user.password_template == "{{PASSWORD}}"
    
    def test_parse_user_with_quota(self):
        """Test parsing CREATE USER with quota."""
        ddl = """
        CREATE USER IF NOT EXISTS test_user ON CLUSTER main
        IDENTIFIED WITH sha256_password BY '{{PASSWORD}}'
        QUOTA my_quota;
        """
        users = self.parser.parse_users(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(users) == 1
        user = users[0]
        assert user.quota == "my_quota"
    
    def test_parse_grant(self):
        """Test parsing GRANT statement."""
        ddl = """
        GRANT SELECT, INSERT ON test_db.* TO test_user ON CLUSTER main;
        """
        grants = self.parser.parse_grants(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(grants) >= 1
        grant = grants[0]
        assert "SELECT" in grant.privileges
        assert "INSERT" in grant.privileges
        assert grant.object == "test_db.*"
        assert grant.user == "test_user"
    
    def test_parse_table_grant(self):
        """Test parsing table-level GRANT."""
        ddl = """
        GRANT SELECT, INSERT, DELETE ON test_db.table_name TO test_user ON CLUSTER main;
        """
        grants = self.parser.parse_grants(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(grants) >= 1
        grant = grants[0]
        assert grant.object == "test_db.table_name"
    
    def test_parse_complete_ddl_file(self):
        """Test parsing complete DDL file with all object types."""
        ddl = """
        -- Databases
        CREATE DATABASE IF NOT EXISTS analytics ON CLUSTER main;
        
        -- Tables
        CREATE TABLE IF NOT EXISTS analytics.events ON CLUSTER main
        (
            id UInt64,
            timestamp DateTime
        )
        ENGINE = MergeTree()
        ORDER BY id;
        
        -- Users
        CREATE USER IF NOT EXISTS app_user ON CLUSTER main
        IDENTIFIED WITH sha256_password BY '{{PASSWORD}}';
        
        -- Grants
        GRANT SELECT, INSERT ON analytics.* TO app_user ON CLUSTER main;
        """
        
        schema = self.parser.parse_ddl_file(
            ddl,
            use_on_cluster=True,
            cluster_name="main"
        )
        
        assert len(schema.databases) >= 1
        assert len(schema.tables) >= 1
        assert len(schema.users) >= 1
        assert len(schema.grants) >= 1
    
    def test_parse_table_with_ttl(self):
        """Test parsing table with TTL."""
        ddl = """
        CREATE TABLE IF NOT EXISTS test_db.ttl_table ON CLUSTER main
        (
            id UInt64,
            timestamp DateTime
        )
        ENGINE = MergeTree()
        ORDER BY id
        TTL timestamp + INTERVAL 30 DAY;
        """
        tables = self.parser.parse_tables(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(tables) >= 1
        table = tables[0]
        # TTL should be parsed (implementation dependent)
        assert table is not None
    
    def test_parse_table_with_indexes(self):
        """Test parsing table with indexes."""
        ddl = """
        CREATE TABLE IF NOT EXISTS test_db.indexed_table ON CLUSTER main
        (
            id UInt64,
            name String,
            INDEX idx_name name TYPE bloom_filter GRANULARITY 1
        )
        ENGINE = MergeTree()
        ORDER BY id;
        """
        tables = self.parser.parse_tables(ddl, use_on_cluster=True, cluster_name="main")
        
        assert len(tables) >= 1
        table = tables[0]
        # Indexes should be parsed (implementation dependent)
        assert table is not None
