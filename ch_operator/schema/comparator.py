"""Complete schema comparator for detecting differences between file and live schemas."""

import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from ch_operator.schema.model import (
    Schema, Database, Table, MaterializedView, View, User, Role, Grant
)
from ch_operator.schema.parser import SchemaParser
from ch_operator.clients.clickhouse import ClickHouseClient

logger = logging.getLogger(__name__)


class Diff(BaseModel):
    """Generic diff structure for any object type."""
    added: List[Any] = Field(default_factory=list)
    removed: List[Any] = Field(default_factory=list)
    modified: List[Any] = Field(default_factory=list)


class TableChange(BaseModel):
    """Represents changes to a table."""
    table: str  # database.table
    changes: List[str]  # List of change descriptions
    old_table: Optional[Table] = None
    new_table: Optional[Table] = None


class SchemaDiff(BaseModel):
    """Complete schema difference report."""
    databases: Diff = Field(default_factory=Diff)
    tables: Diff = Field(default_factory=Diff)
    materialized_views: Diff = Field(default_factory=Diff)
    views: Diff = Field(default_factory=Diff)
    users: Diff = Field(default_factory=Diff)
    roles: Diff = Field(default_factory=Diff)
    grants: Diff = Field(default_factory=Diff)
    
    def has_changes(self) -> bool:
        """Check if there are any changes."""
        return (
            self.databases.added or self.databases.removed or self.databases.modified or
            self.tables.added or self.tables.removed or self.tables.modified or
            self.materialized_views.added or self.materialized_views.removed or self.materialized_views.modified or
            self.views.added or self.views.removed or self.views.modified or
            self.users.added or self.users.removed or self.users.modified or
            self.roles.added or self.roles.removed or self.roles.modified or
            self.grants.added or self.grants.removed or self.grants.modified
        )


class SchemaComparator:
    """Compare file schema with live schema and detect differences."""
    
    def __init__(self, client: Optional[ClickHouseClient] = None):
        """
        Initialize schema comparator.
        
        Args:
            client: ClickHouse client for fetching live schema (optional)
        """
        self.client = client
        self.parser = SchemaParser()
    
    def compare(self, file_schema: Schema, live_schema: Schema) -> SchemaDiff:
        """
        Compare file schema with live schema.
        
        Args:
            file_schema: Schema from DDL file
            live_schema: Schema from live ClickHouse
            
        Returns:
            SchemaDiff with all differences
        """
        diff = SchemaDiff()
        
        # Compare all object types
        diff.databases = self._compare_databases(file_schema.databases, live_schema.databases)
        diff.tables = self._compare_tables(file_schema.tables, live_schema.tables)
        diff.materialized_views = self._compare_materialized_views(
            file_schema.materialized_views, live_schema.materialized_views
        )
        diff.views = self._compare_views(file_schema.views, live_schema.views)
        diff.users = self._compare_users(file_schema.users, live_schema.users)
        diff.roles = self._compare_roles(file_schema.roles, live_schema.roles)
        diff.grants = self._compare_grants(file_schema.grants, live_schema.grants)
        
        return diff
    
    def fetch_live_schema(
        self,
        client: ClickHouseClient,
        use_on_cluster: bool = False,
        cluster_name: Optional[str] = None,
        dry_run: bool = False
    ) -> Schema:
        """
        Fetch live schema from ClickHouse and parse it.
        
        Args:
            client: ClickHouse client
            use_on_cluster: Whether to use ON CLUSTER
            cluster_name: Cluster name if use_on_cluster is True
            dry_run: If True, don't fetch from ClickHouse
            
        Returns:
            Parsed Schema object
        """
        if dry_run:
            logger.info("[DRY-RUN] Would fetch live schema from ClickHouse")
            return Schema()
        
        databases = []
        tables = []
        materialized_views = []
        views = []
        users = []
        grants = []
        
        # Fetch databases
        try:
            db_names = client.get_databases(dry_run=dry_run)
            for db_name in db_names:
                if db_name in ['system', 'information_schema', 'INFORMATION_SCHEMA']:
                    continue
                
                ddl = client.get_database_ddl(db_name, dry_run=dry_run)
                if ddl:
                    # Parse database DDL
                    db_parsed = self.parser.parse_databases(ddl, use_on_cluster, cluster_name)
                    databases.extend(db_parsed)
        except Exception as e:
            logger.warning(f"Failed to fetch databases: {e}")
        
        # Fetch tables for each database
        for db in databases:
            try:
                table_names = client.get_tables(db.name, dry_run=dry_run)
                for table_name in table_names:
                    ddl = client.get_table_ddl(db.name, table_name, dry_run=dry_run)
                    if ddl:
                        # Parse table DDL
                        table_parsed = self.parser.parse_tables(ddl, use_on_cluster, cluster_name)
                        tables.extend(table_parsed)
            except Exception as e:
                logger.warning(f"Failed to fetch tables from {db.name}: {e}")
        
        # Fetch materialized views
        for db in databases:
            try:
                mv_names = client.get_materialized_views(db.name, dry_run=dry_run)
                for mv_name in mv_names:
                    ddl = client.get_table_ddl(db.name, mv_name, dry_run=dry_run)
                    if ddl:
                        mv_parsed = self.parser.parse_materialized_views(ddl, use_on_cluster, cluster_name)
                        materialized_views.extend(mv_parsed)
            except Exception as e:
                logger.warning(f"Failed to fetch materialized views from {db.name}: {e}")
        
        # Fetch views
        for db in databases:
            try:
                view_names = client.get_views(db.name, dry_run=dry_run)
                for view_name in view_names:
                    ddl = client.get_table_ddl(db.name, view_name, dry_run=dry_run)
                    if ddl:
                        view_parsed = self.parser.parse_views(ddl, use_on_cluster, cluster_name)
                        views.extend(view_parsed)
            except Exception as e:
                logger.warning(f"Failed to fetch views from {db.name}: {e}")
        
        # Fetch users
        try:
            user_names = client.get_users(dry_run=dry_run)
            for user_name in user_names:
                ddl = client.get_user_ddl(user_name, dry_run=dry_run)
                if ddl:
                    user_parsed = self.parser.parse_users(ddl, use_on_cluster, cluster_name)
                    users.extend(user_parsed)
        except Exception as e:
            logger.warning(f"Failed to fetch users: {e}")
        
        # Fetch grants
        for user in users:
            try:
                grant_data = client.get_grants(user.name, dry_run=dry_run)
                for grant_info in grant_data:
                    # Parse grant statement
                    grant_parsed = self.parser.parse_grants(grant_info.get('grant', ''), use_on_cluster, cluster_name)
                    grants.extend(grant_parsed)
            except Exception as e:
                logger.warning(f"Failed to fetch grants for {user.name}: {e}")
        
        return Schema(
            databases=databases,
            tables=tables,
            materialized_views=materialized_views,
            views=views,
            users=users,
            roles=[],
            grants=grants
        )
    
    def _compare_databases(self, file_dbs: List[Database], live_dbs: List[Database]) -> Diff:
        """Compare databases."""
        diff = Diff()
        
        file_db_names = {db.name for db in file_dbs}
        live_db_names = {db.name for db in live_dbs}
        
        # Added databases
        for db in file_dbs:
            if db.name not in live_db_names:
                diff.added.append(db)
        
        # Removed databases
        for db in live_dbs:
            if db.name not in file_db_names:
                diff.removed.append(db)
        
        # Modified databases (settings changes)
        for file_db in file_dbs:
            if file_db.name in live_db_names:
                live_db = next(db for db in live_dbs if db.name == file_db.name)
                if file_db.settings != live_db.settings:
                    diff.modified.append(file_db)
        
        return diff
    
    def _compare_tables(self, file_tables: List[Table], live_tables: List[Table]) -> Diff:
        """Compare tables."""
        diff = Diff()
        
        file_table_map = {t.full_name: t for t in file_tables}
        live_table_map = {t.full_name: t for t in live_tables}
        
        # Added tables
        for table in file_tables:
            if table.full_name not in live_table_map:
                diff.added.append(table)
        
        # Removed tables
        for table in live_tables:
            if table.full_name not in file_table_map:
                diff.removed.append(table)
        
        # Modified tables
        for table_name, file_table in file_table_map.items():
            if table_name in live_table_map:
                live_table = live_table_map[table_name]
                changes = self._compare_table_details(file_table, live_table)
                if changes:
                    diff.modified.append(TableChange(
                        table=table_name,
                        changes=changes,
                        old_table=live_table,
                        new_table=file_table
                    ))
        
        return diff
    
    def _compare_table_details(self, file_table: Table, live_table: Table) -> List[str]:
        """Compare table details and return list of changes."""
        changes = []
        
        # Engine type change
        if file_table.engine.type != live_table.engine.type:
            changes.append(f"engine_type: {live_table.engine.type} → {file_table.engine.type}")
        
        # Column changes
        file_cols = {c.name: c for c in file_table.columns}
        live_cols = {c.name: c for c in live_table.columns}
        
        for col_name, file_col in file_cols.items():
            if col_name not in live_cols:
                changes.append(f"added_column: {col_name}")
            else:
                live_col = live_cols[col_name]
                if file_col.type != live_col.type:
                    changes.append(f"column_type_change: {col_name} {live_col.type} → {file_col.type}")
                if file_col.default != live_col.default:
                    changes.append(f"column_default_change: {col_name}")
        
        for col_name in live_cols:
            if col_name not in file_cols:
                changes.append(f"removed_column: {col_name}")
        
        # Index changes
        file_indexes = {idx.name: idx for idx in file_table.indexes}
        live_indexes = {idx.name: idx for idx in live_table.indexes}
        
        for idx_name in file_indexes:
            if idx_name not in live_indexes:
                changes.append(f"added_index: {idx_name}")
        
        for idx_name in live_indexes:
            if idx_name not in file_indexes:
                changes.append(f"removed_index: {idx_name}")
        
        # Partition/Order by changes
        if file_table.partition_by != live_table.partition_by:
            changes.append(f"partition_by: {live_table.partition_by} → {file_table.partition_by}")
        
        if file_table.order_by != live_table.order_by:
            changes.append(f"order_by: {live_table.order_by} → {file_table.order_by}")
        
        # Settings changes
        if file_table.settings != live_table.settings:
            changes.append("settings_changed")
        
        # TTL changes
        if len(file_table.ttl) != len(live_table.ttl):
            changes.append("ttl_changed")
        
        return changes
    
    def _compare_materialized_views(
        self,
        file_mvs: List[MaterializedView],
        live_mvs: List[MaterializedView]
    ) -> Diff:
        """Compare materialized views."""
        diff = Diff()
        
        file_mv_map = {mv.full_name: mv for mv in file_mvs}
        live_mv_map = {mv.full_name: mv for mv in live_mvs}
        
        # Added
        for mv in file_mvs:
            if mv.full_name not in live_mv_map:
                diff.added.append(mv)
        
        # Removed
        for mv in live_mvs:
            if mv.full_name not in file_mv_map:
                diff.removed.append(mv)
        
        # Modified (query changes)
        for mv_name, file_mv in file_mv_map.items():
            if mv_name in live_mv_map:
                live_mv = live_mv_map[mv_name]
                if file_mv.query != live_mv.query or file_mv.target_table != live_mv.target_table:
                    diff.modified.append(file_mv)
        
        return diff
    
    def _compare_views(self, file_views: List[View], live_views: List[View]) -> Diff:
        """Compare views."""
        diff = Diff()
        
        file_view_map = {v.full_name: v for v in file_views}
        live_view_map = {v.full_name: v for v in live_views}
        
        # Added
        for view in file_views:
            if view.full_name not in live_view_map:
                diff.added.append(view)
        
        # Removed
        for view in live_views:
            if view.full_name not in file_view_map:
                diff.removed.append(view)
        
        # Modified (query changes)
        for view_name, file_view in file_view_map.items():
            if view_name in live_view_map:
                live_view = live_view_map[view_name]
                if file_view.query != live_view.query:
                    diff.modified.append(file_view)
        
        return diff
    
    def _compare_users(self, file_users: List[User], live_users: List[User]) -> Diff:
        """Compare users."""
        diff = Diff()
        
        file_user_map = {u.name: u for u in file_users}
        live_user_map = {u.name: u for u in live_users}
        
        # Added
        for user in file_users:
            if user.name not in live_user_map:
                diff.added.append(user)
        
        # Removed
        for user in live_users:
            if user.name not in file_user_map:
                diff.removed.append(user)
        
        # Modified (profile, quota, settings changes)
        for user_name, file_user in file_user_map.items():
            if user_name in live_user_map:
                live_user = live_user_map[user_name]
                if (file_user.profile != live_user.profile or
                    file_user.quota != live_user.quota or
                    file_user.settings != live_user.settings):
                    diff.modified.append(file_user)
        
        return diff
    
    def _compare_roles(self, file_roles: List[Role], live_roles: List[Role]) -> Diff:
        """Compare roles."""
        diff = Diff()
        
        file_role_map = {r.name: r for r in file_roles}
        live_role_map = {r.name: r for r in live_roles}
        
        # Added
        for role in file_roles:
            if role.name not in live_role_map:
                diff.added.append(role)
        
        # Removed
        for role in live_roles:
            if role.name not in file_role_map:
                diff.removed.append(role)
        
        # Modified (settings changes)
        for role_name, file_role in file_role_map.items():
            if role_name in live_role_map:
                live_role = live_role_map[role_name]
                if file_role.settings != live_role.settings:
                    diff.modified.append(file_role)
        
        return diff
    
    def _compare_grants(self, file_grants: List[Grant], live_grants: List[Grant]) -> Diff:
        """Compare grants."""
        diff = Diff()
        
        # Create unique identifiers for grants
        def grant_key(grant: Grant) -> str:
            return f"{grant.user}:{grant.object}:{','.join(sorted(grant.privileges))}"
        
        file_grant_map = {grant_key(g): g for g in file_grants}
        live_grant_map = {grant_key(g): g for g in live_grants}
        
        # Added
        for grant in file_grants:
            key = grant_key(grant)
            if key not in live_grant_map:
                diff.added.append(grant)
        
        # Removed
        for grant in live_grants:
            key = grant_key(grant)
            if key not in file_grant_map:
                diff.removed.append(grant)
        
        return diff

