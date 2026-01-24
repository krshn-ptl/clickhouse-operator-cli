"""Comprehensive unit tests for schema comparator."""

import pytest
from ch_operator.schema.comparator import SchemaComparator, SchemaDiff
from ch_operator.schema.model import Schema, Database, Table, MaterializedView, View, User, Grant, Engine, Column


class TestSchemaComparator:
    """Test suite for SchemaComparator."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.comparator = SchemaComparator()
    
    def test_compare_databases_added(self):
        """Test comparing databases - added."""
        file_schema = Schema(databases=[
            Database(name="db1"),
            Database(name="db2")
        ])
        live_schema = Schema(databases=[
            Database(name="db1")
        ])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.databases.added) == 1
        assert diff.databases.added[0].name == "db2"
        assert len(diff.databases.removed) == 0
        assert len(diff.databases.modified) == 0
    
    def test_compare_databases_removed(self):
        """Test comparing databases - removed."""
        file_schema = Schema(databases=[
            Database(name="db1")
        ])
        live_schema = Schema(databases=[
            Database(name="db1"),
            Database(name="db2")
        ])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.databases.removed) == 1
        assert diff.databases.removed[0].name == "db2"
        assert len(diff.databases.added) == 0
    
    def test_compare_databases_modified(self):
        """Test comparing databases - modified settings."""
        file_schema = Schema(databases=[
            Database(name="db1", settings={"setting1": "value1"})
        ])
        live_schema = Schema(databases=[
            Database(name="db1", settings={"setting1": "value2"})
        ])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.databases.modified) == 1
        assert diff.databases.modified[0].name == "db1"
    
    def test_compare_tables_added(self):
        """Test comparing tables - added."""
        file_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[Column(name="id", type="UInt64")]
        )
        file_schema = Schema(tables=[file_table])
        live_schema = Schema(tables=[])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.tables.added) == 1
        assert diff.tables.added[0].full_name == "test.table1"
    
    def test_compare_tables_removed(self):
        """Test comparing tables - removed."""
        live_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[Column(name="id", type="UInt64")]
        )
        file_schema = Schema(tables=[])
        live_schema = Schema(tables=[live_table])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.tables.removed) == 1
        assert diff.tables.removed[0].full_name == "test.table1"
    
    def test_compare_tables_engine_change(self):
        """Test comparing tables - engine type change."""
        file_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="ReplicatedMergeTree", params=[]),
            columns=[Column(name="id", type="UInt64")]
        )
        live_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[Column(name="id", type="UInt64")]
        )
        
        file_schema = Schema(tables=[file_table])
        live_schema = Schema(tables=[live_table])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.tables.modified) > 0
        change = diff.tables.modified[0]
        assert change.table == "test.table1"
        assert any("engine_type" in str(change.changes) for change in diff.tables.modified)
    
    def test_compare_tables_column_added(self):
        """Test comparing tables - column added."""
        file_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[
                Column(name="id", type="UInt64"),
                Column(name="name", type="String")
            ]
        )
        live_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[Column(name="id", type="UInt64")]
        )
        
        file_schema = Schema(tables=[file_table])
        live_schema = Schema(tables=[live_table])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.tables.modified) > 0
        change = diff.tables.modified[0]
        assert any("added_column" in str(change.changes) for change in diff.tables.modified)
    
    def test_compare_tables_column_removed(self):
        """Test comparing tables - column removed."""
        file_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[Column(name="id", type="UInt64")]
        )
        live_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[
                Column(name="id", type="UInt64"),
                Column(name="name", type="String")
            ]
        )
        
        file_schema = Schema(tables=[file_table])
        live_schema = Schema(tables=[live_table])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.tables.modified) > 0
        change = diff.tables.modified[0]
        assert any("removed_column" in str(change.changes) for change in diff.tables.modified)
    
    def test_compare_materialized_views_added(self):
        """Test comparing materialized views - added."""
        file_mv = MaterializedView(
            database="test",
            name="mv1",
            target_table="test.target",
            query="SELECT * FROM test.source"
        )
        file_schema = Schema(materialized_views=[file_mv])
        live_schema = Schema(materialized_views=[])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.materialized_views.added) == 1
        assert diff.materialized_views.added[0].full_name == "test.mv1"
    
    def test_compare_materialized_views_modified(self):
        """Test comparing materialized views - query modified."""
        file_mv = MaterializedView(
            database="test",
            name="mv1",
            target_table="test.target",
            query="SELECT id, name FROM test.source"
        )
        live_mv = MaterializedView(
            database="test",
            name="mv1",
            target_table="test.target",
            query="SELECT id FROM test.source"
        )
        
        file_schema = Schema(materialized_views=[file_mv])
        live_schema = Schema(materialized_views=[live_mv])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.materialized_views.modified) == 1
    
    def test_compare_views_added(self):
        """Test comparing views - added."""
        file_view = View(
            database="test",
            name="view1",
            query="SELECT * FROM test.table"
        )
        file_schema = Schema(views=[file_view])
        live_schema = Schema(views=[])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.views.added) == 1
        assert diff.views.added[0].full_name == "test.view1"
    
    def test_compare_users_added(self):
        """Test comparing users - added."""
        file_user = User(
            name="user1",
            auth_method="sha256_password",
            password_template="{{PASSWORD}}"
        )
        file_schema = Schema(users=[file_user])
        live_schema = Schema(users=[])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.users.added) == 1
        assert diff.users.added[0].name == "user1"
    
    def test_compare_users_modified(self):
        """Test comparing users - profile modified."""
        file_user = User(
            name="user1",
            auth_method="sha256_password",
            password_template="{{PASSWORD}}",
            profile="profile1"
        )
        live_user = User(
            name="user1",
            auth_method="sha256_password",
            password_template="{{PASSWORD}}",
            profile="profile2"
        )
        
        file_schema = Schema(users=[file_user])
        live_schema = Schema(users=[live_user])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.users.modified) == 1
        assert diff.users.modified[0].name == "user1"
    
    def test_compare_grants_added(self):
        """Test comparing grants - added."""
        file_grant = Grant(
            privileges=["SELECT", "INSERT"],
            object="test.*",
            user="user1"
        )
        file_schema = Schema(grants=[file_grant])
        live_schema = Schema(grants=[])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.grants.added) == 1
        assert diff.grants.added[0].user == "user1"
    
    def test_compare_grants_removed(self):
        """Test comparing grants - removed."""
        live_grant = Grant(
            privileges=["SELECT"],
            object="test.*",
            user="user1"
        )
        file_schema = Schema(grants=[])
        live_schema = Schema(grants=[live_grant])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.grants.removed) == 1
        assert diff.grants.removed[0].user == "user1"
    
    def test_compare_no_changes(self):
        """Test comparing schemas with no changes."""
        db = Database(name="db1")
        table = Table(
            database="db1",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[Column(name="id", type="UInt64")]
        )
        
        file_schema = Schema(databases=[db], tables=[table])
        live_schema = Schema(databases=[db], tables=[table])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert not diff.has_changes()
        assert len(diff.databases.added) == 0
        assert len(diff.tables.added) == 0
    
    def test_has_changes(self):
        """Test has_changes method."""
        file_schema = Schema(databases=[Database(name="db1")])
        live_schema = Schema(databases=[])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert diff.has_changes()
    
    def test_compare_partition_by_change(self):
        """Test comparing tables - partition_by change."""
        file_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[Column(name="id", type="UInt64")],
            partition_by="toYYYYMM(timestamp)"
        )
        live_table = Table(
            database="test",
            name="table1",
            engine=Engine(type="MergeTree", params=[]),
            columns=[Column(name="id", type="UInt64")],
            partition_by="toDate(timestamp)"
        )
        
        file_schema = Schema(tables=[file_table])
        live_schema = Schema(tables=[live_table])
        
        diff = self.comparator.compare(file_schema, live_schema)
        
        assert len(diff.tables.modified) > 0
        change = diff.tables.modified[0]
        assert any("partition_by" in str(change.changes) for change in diff.tables.modified)
