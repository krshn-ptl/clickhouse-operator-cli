"""Complete DDL generator for all ClickHouse object types."""

import logging
from typing import List, Optional, Dict, Any

from ch_operator.schema.model import (
    Database, Table, MaterializedView, View, User, Role, Grant,
    Column, Index, TTLRule
)
from ch_operator.schema.comparator import SchemaDiff, TableChange

logger = logging.getLogger(__name__)


class DDLGenerator:
    """Generate DDL statements for all object types."""
    
    def __init__(self, use_on_cluster: bool = False, cluster_name: Optional[str] = None):
        """
        Initialize DDL generator.
        
        Args:
            use_on_cluster: Whether to use ON CLUSTER clause
            cluster_name: Cluster name if use_on_cluster is True
        """
        self.use_on_cluster = use_on_cluster
        self.cluster_name = cluster_name
    
    def generate_migrations(self, schema_diff: SchemaDiff, password_map: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        """
        Generate migration DDL statements from schema diff.
        
        Args:
            schema_diff: Schema differences
            password_map: Map of user names to passwords for substitution
            
        Returns:
            List of migration dictionaries with operation, target, and sql
        """
        migrations = []
        password_map = password_map or {}
        
        # Database migrations
        for db in schema_diff.databases.added:
            migrations.append({
                "operation": "CREATE_DATABASE",
                "target": db.name,
                "sql": self.generate_create_database(db),
                "type": "additive"
            })
        
        for db in schema_diff.databases.removed:
            migrations.append({
                "operation": "DROP_DATABASE",
                "target": db.name,
                "sql": self.generate_drop_database(db),
                "type": "destructive"
            })
        
        # Table migrations
        for table in schema_diff.tables.added:
            migrations.append({
                "operation": "CREATE_TABLE",
                "target": table.full_name,
                "sql": self.generate_create_table(table),
                "type": "additive",
                "engine": table.engine.type
            })
        
        for table in schema_diff.tables.removed:
            migrations.append({
                "operation": "DROP_TABLE",
                "target": table.full_name,
                "sql": self.generate_drop_table(table),
                "type": "destructive"
            })
        
        for change in schema_diff.tables.modified:
            if isinstance(change, TableChange):
                migrations.append({
                    "operation": "ALTER_TABLE",
                    "target": change.table,
                    "sql": self.generate_alter_table(change.new_table, change.old_table),
                    "type": "modification"
                })
        
        # Materialized view migrations
        for mv in schema_diff.materialized_views.added:
            migrations.append({
                "operation": "CREATE_MATERIALIZED_VIEW",
                "target": mv.full_name,
                "sql": self.generate_create_materialized_view(mv),
                "type": "additive"
            })
        
        for mv in schema_diff.materialized_views.removed:
            migrations.append({
                "operation": "DROP_MATERIALIZED_VIEW",
                "target": mv.full_name,
                "sql": self.generate_drop_materialized_view(mv),
                "type": "destructive"
            })
        
        # View migrations
        for view in schema_diff.views.added:
            migrations.append({
                "operation": "CREATE_VIEW",
                "target": view.full_name,
                "sql": self.generate_create_view(view),
                "type": "additive"
            })
        
        for view in schema_diff.views.removed:
            migrations.append({
                "operation": "DROP_VIEW",
                "target": view.full_name,
                "sql": self.generate_drop_view(view),
                "type": "destructive"
            })
        
        # User migrations
        for user in schema_diff.users.added:
            migrations.append({
                "operation": "CREATE_USER",
                "target": user.name,
                "sql": self.generate_create_user(user, password_map.get(user.name)),
                "type": "additive"
            })
        
        for user in schema_diff.users.removed:
            migrations.append({
                "operation": "DROP_USER",
                "target": user.name,
                "sql": self.generate_drop_user(user),
                "type": "destructive"
            })
        
        # Grant migrations
        for grant in schema_diff.grants.added:
            migrations.append({
                "operation": "GRANT",
                "target": f"{grant.user} on {grant.object}",
                "sql": self.generate_grant(grant),
                "type": "additive"
            })
        
        for grant in schema_diff.grants.removed:
            migrations.append({
                "operation": "REVOKE",
                "target": f"{grant.user} on {grant.object}",
                "sql": self.generate_revoke(grant),
                "type": "destructive"
            })
        
        return migrations
    
    def generate_create_database(self, database: Database) -> str:
        """Generate CREATE DATABASE statement."""
        sql = f"CREATE DATABASE IF NOT EXISTS {database.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        if database.settings:
            settings_str = ", ".join(f"{k} = {v}" for k, v in database.settings.items())
            sql += f" SETTINGS {settings_str}"
        
        return sql
    
    def generate_drop_database(self, database: Database) -> str:
        """Generate DROP DATABASE statement."""
        sql = f"DROP DATABASE IF EXISTS {database.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        return sql
    
    def generate_create_table(self, table: Table) -> str:
        """Generate CREATE TABLE statement."""
        sql = f"CREATE TABLE IF NOT EXISTS {table.database}.{table.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        sql += "\n(\n"
        
        # Columns
        col_defs = []
        for col in table.columns:
            col_def = f"    `{col.name}` {col.type}"
            if col.default:
                col_def += f" DEFAULT {col.default}"
            elif col.materialized:
                col_def += f" MATERIALIZED {col.materialized}"
            elif col.alias:
                col_def += f" ALIAS {col.alias}"
            if col.codec:
                col_def += f" CODEC({col.codec})"
            if col.comment:
                col_def += f" COMMENT '{col.comment}'"
            col_defs.append(col_def)
        
        # Indexes
        for idx in table.indexes:
            idx_def = f"    INDEX {idx.name} {idx.columns} TYPE {idx.type}"
            if idx.params:
                params_str = ", ".join(f"{k}={v}" for k, v in idx.params.items())
                idx_def += f"({params_str})"
            idx_def += f" GRANULARITY {idx.granularity}"
            col_defs.append(idx_def)
        
        sql += ",\n".join(col_defs)
        sql += "\n)"
        
        # Engine (preserve per-table engine type)
        sql += f"\nENGINE = {table.engine.type}"
        if table.engine.params:
            params_str = ", ".join(f"'{p}'" if not p.startswith("'") else p for p in table.engine.params)
            sql += f"({params_str})"
        
        # Partition by
        if table.partition_by:
            sql += f"\nPARTITION BY {table.partition_by}"
        
        # Order by
        if table.order_by:
            sql += f"\nORDER BY {table.order_by}"
        
        # Primary key
        if table.primary_key:
            sql += f"\nPRIMARY KEY {table.primary_key}"
        
        # Sample key
        if table.sample_key:
            sql += f"\nSAMPLE BY {table.sample_key}"
        
        # TTL
        if table.ttl:
            ttl_strs = []
            for ttl in table.ttl:
                ttl_str = f"{ttl.expression} + INTERVAL {ttl.action}"
                if ttl.volume:
                    ttl_str += f" TO VOLUME {ttl.volume}"
                ttl_strs.append(ttl_str)
            sql += f"\nTTL {', '.join(ttl_strs)}"
        
        # Settings
        if table.settings:
            settings_str = ",\n    ".join(f"{k} = {v}" for k, v in table.settings.items())
            sql += f"\nSETTINGS\n    {settings_str}"
        
        return sql
    
    def generate_drop_table(self, table: Table) -> str:
        """Generate DROP TABLE statement."""
        sql = f"DROP TABLE IF EXISTS {table.database}.{table.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        return sql
    
    def generate_alter_table(self, new_table: Table, old_table: Table) -> str:
        """Generate ALTER TABLE statements for modifications."""
        # This is simplified - real implementation would need to handle
        # specific ALTER operations (ADD COLUMN, MODIFY COLUMN, etc.)
        sql_parts = []
        
        # Compare columns
        new_cols = {c.name: c for c in new_table.columns}
        old_cols = {c.name: c for c in old_table.columns}
        
        for col_name, new_col in new_cols.items():
            if col_name not in old_cols:
                # Add column
                col_def = f"`{new_col.name}` {new_col.type}"
                if new_col.default:
                    col_def += f" DEFAULT {new_col.default}"
                sql_parts.append(f"ALTER TABLE {new_table.database}.{new_table.name} ADD COLUMN {col_def}")
        
        for col_name in old_cols:
            if col_name not in new_cols:
                # Drop column
                sql_parts.append(f"ALTER TABLE {new_table.database}.{new_table.name} DROP COLUMN `{col_name}`")
        
        # Settings changes
        if new_table.settings != old_table.settings:
            for key, value in new_table.settings.items():
                if old_table.settings.get(key) != value:
                    sql_parts.append(
                        f"ALTER TABLE {new_table.database}.{new_table.name} MODIFY SETTING {key} = {value}"
                    )
        
        return ";\n".join(sql_parts) if sql_parts else ""
    
    def generate_create_materialized_view(self, mv: MaterializedView) -> str:
        """Generate CREATE MATERIALIZED VIEW statement."""
        sql = f"CREATE MATERIALIZED VIEW IF NOT EXISTS {mv.database}.{mv.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        if mv.target_table:
            sql += f"\nTO {mv.target_table}"
        
        sql += f"\nAS {mv.query}"
        
        return sql
    
    def generate_drop_materialized_view(self, mv: MaterializedView) -> str:
        """Generate DROP MATERIALIZED VIEW statement."""
        sql = f"DROP VIEW IF EXISTS {mv.database}.{mv.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        return sql
    
    def generate_create_view(self, view: View) -> str:
        """Generate CREATE VIEW statement."""
        sql = f"CREATE VIEW IF NOT EXISTS {view.database}.{view.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        sql += f"\nAS {view.query}"
        
        return sql
    
    def generate_drop_view(self, view: View) -> str:
        """Generate DROP VIEW statement."""
        sql = f"DROP VIEW IF EXISTS {view.database}.{view.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        return sql
    
    def generate_create_user(self, user: User, password: Optional[str] = None) -> str:
        """Generate CREATE USER statement with password substitution."""
        sql = f"CREATE USER IF NOT EXISTS {user.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        # Password substitution
        if password:
            # Replace template with actual password
            password_str = user.password_template.replace("{{PASSWORD}}", password)
            sql += f"\nIDENTIFIED WITH {user.auth_method} BY '{password_str}'"
        elif "{{" in user.password_template:
            # Keep template if no password provided
            sql += f"\nIDENTIFIED WITH {user.auth_method} BY '{user.password_template}'"
        
        if user.profile:
            sql += f"\nSETTINGS PROFILE {user.profile}"
        
        if user.quota:
            sql += f"\nQUOTA {user.quota}"
        
        if user.settings:
            settings_str = ", ".join(f"{k} = {v}" for k, v in user.settings.items())
            sql += f"\nSETTINGS {settings_str}"
        
        return sql
    
    def generate_drop_user(self, user: User) -> str:
        """Generate DROP USER statement."""
        sql = f"DROP USER IF EXISTS {user.name}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        return sql
    
    def generate_grant(self, grant: Grant) -> str:
        """Generate GRANT statement."""
        privileges_str = ", ".join(grant.privileges)
        sql = f"GRANT {privileges_str} ON {grant.object} TO {grant.user}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        return sql
    
    def generate_revoke(self, grant: Grant) -> str:
        """Generate REVOKE statement."""
        privileges_str = ", ".join(grant.privileges)
        sql = f"REVOKE {privileges_str} ON {grant.object} FROM {grant.user}"
        
        if self.use_on_cluster and self.cluster_name:
            sql += f" ON CLUSTER {self.cluster_name}"
        
        return sql

