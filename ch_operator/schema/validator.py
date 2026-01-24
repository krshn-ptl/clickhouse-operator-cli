"""Complete schema validator for all ClickHouse object types."""

import logging
from typing import List, Dict, Any, Optional

from ch_operator.schema.model import Schema, Database, Table, User, Role, Grant
from ch_operator.common.errors import SchemaValidationError

logger = logging.getLogger(__name__)


class SchemaValidator:
    """Validate schemas for all object types."""
    
    def __init__(self, use_on_cluster: bool = False, cluster_name: Optional[str] = None):
        """
        Initialize schema validator.
        
        Args:
            use_on_cluster: Whether ON CLUSTER is expected
            cluster_name: Cluster name if use_on_cluster is True
        """
        self.use_on_cluster = use_on_cluster
        self.cluster_name = cluster_name
    
    def validate(self, schema: Schema) -> Dict[str, Any]:
        """
        Validate a complete schema.
        
        Args:
            schema: Schema to validate
            
        Returns:
            Validation result with errors and warnings
        """
        errors = []
        warnings = []
        
        # Validate databases
        db_errors, db_warnings = self._validate_databases(schema.databases)
        errors.extend(db_errors)
        warnings.extend(db_warnings)
        
        # Validate tables
        table_errors, table_warnings = self._validate_tables(schema.tables)
        errors.extend(table_errors)
        warnings.extend(table_warnings)
        
        # Validate users
        user_errors, user_warnings = self._validate_users(schema.users)
        errors.extend(user_errors)
        warnings.extend(user_warnings)
        
        # Validate grants
        grant_errors, grant_warnings = self._validate_grants(schema.grants, schema.users)
        errors.extend(grant_errors)
        warnings.extend(grant_warnings)
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def _validate_databases(self, databases: List[Database]) -> tuple[List[str], List[str]]:
        """Validate databases."""
        errors = []
        warnings = []
        
        db_names = set()
        for db in databases:
            # Check for duplicate names
            if db.name in db_names:
                errors.append(f"Duplicate database name: {db.name}")
            db_names.add(db.name)
            
            # Validate ON CLUSTER usage
            if self.use_on_cluster and not db.on_cluster:
                warnings.append(f"Database {db.name} missing ON CLUSTER clause")
            elif not self.use_on_cluster and db.on_cluster:
                warnings.append(f"Database {db.name} has ON CLUSTER but use_on_cluster is False")
        
        return errors, warnings
    
    def _validate_tables(self, tables: List[Table]) -> tuple[List[str], List[str]]:
        """Validate tables."""
        errors = []
        warnings = []
        
        table_names = set()
        db_names = set()
        
        for table in tables:
            # Track databases
            db_names.add(table.database)
            
            # Check for duplicate names
            full_name = table.full_name
            if full_name in table_names:
                errors.append(f"Duplicate table name: {full_name}")
            table_names.add(full_name)
            
            # Validate engine compatibility
            engine_errors, engine_warnings = self._validate_engine(table)
            errors.extend(engine_errors)
            warnings.extend(engine_warnings)
            
            # Validate ON CLUSTER usage
            if self.use_on_cluster and not table.on_cluster:
                warnings.append(f"Table {full_name} missing ON CLUSTER clause")
            elif not self.use_on_cluster and table.on_cluster:
                warnings.append(f"Table {full_name} has ON CLUSTER but use_on_cluster is False")
            
            # Validate required fields for MergeTree engines
            if 'MergeTree' in table.engine.type and not table.order_by:
                errors.append(f"Table {full_name} with {table.engine.type} engine requires ORDER BY")
        
        # Check that all table databases exist (would need schema.databases)
        # This is a simplified check
        
        return errors, warnings
    
    def _validate_engine(self, table: Table) -> tuple[List[str], List[str]]:
        """Validate table engine."""
        errors = []
        warnings = []
        
        engine_type = table.engine.type
        
        # Validate Replicated engines have proper parameters
        if 'Replicated' in engine_type:
            if len(table.engine.params) < 2:
                errors.append(
                    f"Table {table.full_name}: Replicated engine requires at least 2 parameters "
                    "(zk_path and replica_name)"
                )
        
        # Validate engine-specific requirements
        if engine_type == 'ReplacingMergeTree':
            if len(table.engine.params) < 1:
                warnings.append(
                    f"Table {table.full_name}: ReplacingMergeTree typically requires version column"
                )
        
        return errors, warnings
    
    def _validate_users(self, users: List[User]) -> tuple[List[str], List[str]]:
        """Validate users."""
        errors = []
        warnings = []
        
        user_names = set()
        for user in users:
            # Check for duplicate names
            if user.name in user_names:
                errors.append(f"Duplicate user name: {user.name}")
            user_names.add(user.name)
            
            # Validate password template
            if '{{' in user.password_template and '}}' not in user.password_template:
                errors.append(f"User {user.name}: Invalid password template format")
            
            # Validate ON CLUSTER usage
            if self.use_on_cluster and not user.on_cluster:
                warnings.append(f"User {user.name} missing ON CLUSTER clause")
            elif not self.use_on_cluster and user.on_cluster:
                warnings.append(f"User {user.name} has ON CLUSTER but use_on_cluster is False")
        
        return errors, warnings
    
    def _validate_grants(self, grants: List[Grant], users: List[User]) -> tuple[List[str], List[str]]:
        """Validate grants."""
        errors = []
        warnings = []
        
        user_names = {u.name for u in users}
        
        for grant in grants:
            # Check that user exists
            if grant.user not in user_names:
                errors.append(f"Grant references non-existent user: {grant.user}")
            
            # Validate privileges
            valid_privileges = [
                'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'ALTER', 'CREATE', 'DROP',
                'TRUNCATE', 'OPTIMIZE', 'SHOW', 'KILL QUERY', 'ACCESS MANAGEMENT',
                'SYSTEM', 'INTROSPECTION', 'SOURCES', 'ALL'
            ]
            
            for priv in grant.privileges:
                if priv.upper() not in [p.upper() for p in valid_privileges]:
                    warnings.append(f"Unknown privilege: {priv}")
            
            # Validate ON CLUSTER usage
            if self.use_on_cluster and not grant.on_cluster:
                warnings.append(f"Grant for {grant.user} missing ON CLUSTER clause")
            elif not self.use_on_cluster and grant.on_cluster:
                warnings.append(f"Grant for {grant.user} has ON CLUSTER but use_on_cluster is False")
        
        return errors, warnings

