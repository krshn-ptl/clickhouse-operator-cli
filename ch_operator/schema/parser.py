"""Complete schema parser for all ClickHouse object types."""

import re
import logging
from typing import List, Optional, Dict, Any
from pathlib import Path

from ch_operator.schema.model import (
    Schema, Database, Table, MaterializedView, View, User, Role, Grant,
    Column, Index, TTLRule, Engine
)
from ch_operator.common.errors import SchemaParseError

logger = logging.getLogger(__name__)


class SchemaParser:
    """Parser for ClickHouse DDL files with all object types."""
    
    def __init__(self):
        """Initialize parser."""
        self.patterns = {
            'database': re.compile(
                r'CREATE\s+DATABASE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)\s*(?:ON\s+CLUSTER\s+(\w+))?',
                re.IGNORECASE
            ),
            'table': re.compile(
                r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.]+)\s*(?:ON\s+CLUSTER\s+(\w+))?\s*\((.*?)\)\s*(ENGINE\s*=\s*(\w+)(?:\(([^)]*)\))?)',
                re.IGNORECASE | re.DOTALL
            ),
            'materialized_view': re.compile(
                r'CREATE\s+MATERIALIZED\s+VIEW\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.]+)\s*(?:ON\s+CLUSTER\s+(\w+))?\s*(?:TO\s+([\w.]+))?\s*AS\s+(SELECT.*?)(?:;|$)',
                re.IGNORECASE | re.DOTALL
            ),
            'view': re.compile(
                r'CREATE\s+VIEW\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.]+)\s*(?:ON\s+CLUSTER\s+(\w+))?\s*AS\s+(SELECT.*?)(?:;|$)',
                re.IGNORECASE | re.DOTALL
            ),
            'user': re.compile(
                r'CREATE\s+USER\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)\s*(?:ON\s+CLUSTER\s+(\w+))?\s*(?:IDENTIFIED\s+WITH\s+(\w+)\s+BY\s+[\'"]([^\'"]+)[\'"])?',
                re.IGNORECASE
            ),
            'grant': re.compile(
                r'GRANT\s+([A-Z_,\s]+)\s+ON\s+([\w.*]+)\s+TO\s+(\w+)\s*(?:ON\s+CLUSTER\s+(\w+))?',
                re.IGNORECASE
            ),
        }
    
    def parse_ddl_file(self, file_path: str, use_on_cluster: bool = False, cluster_name: Optional[str] = None) -> Schema:
        """
        Parse complete DDL file with all object types.
        
        Args:
            file_path: Path to DDL file
            use_on_cluster: Whether to use ON CLUSTER
            cluster_name: Cluster name if use_on_cluster is True
            
        Returns:
            Parsed Schema object
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            raise SchemaParseError(f"Failed to read DDL file: {e}")
        
        # Remove comments
        content = self._remove_comments(content)
        
        # Parse all object types
        databases = self.parse_databases(content, use_on_cluster, cluster_name)
        tables = self.parse_tables(content, use_on_cluster, cluster_name)
        materialized_views = self.parse_materialized_views(content, use_on_cluster, cluster_name)
        views = self.parse_views(content, use_on_cluster, cluster_name)
        users = self.parse_users(content, use_on_cluster, cluster_name)
        roles = self.parse_roles(content, use_on_cluster, cluster_name)
        grants = self.parse_grants(content, use_on_cluster, cluster_name)
        
        return Schema(
            databases=databases,
            tables=tables,
            materialized_views=materialized_views,
            views=views,
            users=users,
            roles=roles,
            grants=grants
        )
    
    def _remove_comments(self, content: str) -> str:
        """Remove SQL comments from content."""
        # Remove single-line comments
        content = re.sub(r'--.*?$', '', content, flags=re.MULTILINE)
        # Remove multi-line comments
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
        return content
    
    def parse_databases(self, content: str, use_on_cluster: bool, cluster_name: Optional[str]) -> List[Database]:
        """Parse CREATE DATABASE statements."""
        databases = []
        
        for match in self.patterns['database'].finditer(content):
            db_name = match.group(1)
            on_cluster = match.group(2) if match.group(2) else (cluster_name if use_on_cluster else None)
            
            databases.append(Database(
                name=db_name,
                on_cluster=on_cluster,
                settings={}
            ))
        
        return databases
    
    def parse_tables(self, content: str, use_on_cluster: bool, cluster_name: Optional[str]) -> List[Table]:
        """Parse CREATE TABLE statements with all engines."""
        tables = []
        
        # Find all CREATE TABLE statements
        table_pattern = re.compile(
            r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.]+)\s*(?:ON\s+CLUSTER\s+(\w+))?\s*\((.*?)\)\s*(ENGINE\s*=\s*(\w+)(?:\(([^)]*)\))?)',
            re.IGNORECASE | re.DOTALL
        )
        
        for match in table_pattern.finditer(content):
            try:
                full_name = match.group(1)
                on_cluster = match.group(2) if match.group(2) else (cluster_name if use_on_cluster else None)
                columns_def = match.group(3)
                engine_def = match.group(4)
                engine_type = match.group(5)
                engine_params_str = match.group(6) if match.group(6) else ""
                
                # Parse database.table
                if '.' in full_name:
                    database, table_name = full_name.split('.', 1)
                else:
                    database = "default"
                    table_name = full_name
                
                # Parse engine parameters
                engine_params = self._parse_engine_params(engine_params_str)
                
                # Parse columns
                columns = self._parse_columns(columns_def)
                
                # Parse indexes
                indexes = self._parse_indexes(columns_def)
                
                # Extract table properties (PARTITION BY, ORDER BY, etc.)
                table_props = self._extract_table_properties(content, match.end())
                
                # Parse TTL
                ttl_rules = self._parse_ttl(table_props.get('ttl', ''))
                
                # Parse settings
                settings = self._parse_settings(table_props.get('settings', ''))
                
                tables.append(Table(
                    database=database,
                    name=table_name,
                    columns=columns,
                    indexes=indexes,
                    engine=Engine(type=engine_type, params=engine_params),
                    partition_by=table_props.get('partition_by'),
                    order_by=table_props.get('order_by'),
                    primary_key=table_props.get('primary_key'),
                    sample_key=table_props.get('sample_key'),
                    ttl=ttl_rules,
                    settings=settings,
                    on_cluster=on_cluster
                ))
            except Exception as e:
                logger.warning(f"Failed to parse table {match.group(1)}: {e}")
                continue
        
        return tables
    
    def _parse_engine_params(self, params_str: str) -> List[str]:
        """Parse engine parameters."""
        if not params_str:
            return []
        
        # Simple parsing - split by comma, handle quoted strings
        params = []
        current = ""
        in_quotes = False
        quote_char = None
        
        for char in params_str:
            if char in ['"', "'"] and not in_quotes:
                in_quotes = True
                quote_char = char
                current += char
            elif char == quote_char and in_quotes:
                in_quotes = False
                quote_char = None
                current += char
            elif char == ',' and not in_quotes:
                if current.strip():
                    params.append(current.strip())
                current = ""
            else:
                current += char
        
        if current.strip():
            params.append(current.strip())
        
        return params
    
    def _parse_columns(self, columns_def: str) -> List[Column]:
        """Parse column definitions."""
        columns = []
        
        # Split by comma, but respect nested parentheses
        column_parts = self._split_respecting_parens(columns_def)
        
        for col_def in column_parts:
            col_def = col_def.strip()
            if not col_def or col_def.upper().startswith('INDEX'):
                continue
            
            # Parse column: name type [DEFAULT|MATERIALIZED|ALIAS] [CODEC] [COMMENT]
            col_match = re.match(
                r'`?(\w+)`?\s+(\w+(?:\([^)]*\))?)\s*(?:DEFAULT\s+([^\s]+))?(?:MATERIALIZED\s+([^\s]+))?(?:ALIAS\s+([^\s]+))?(?:CODEC\(([^)]+)\))?(?:COMMENT\s+[\'"]([^\'"]+)[\'"])?',
                col_def,
                re.IGNORECASE
            )
            
            if col_match:
                name = col_match.group(1)
                col_type = col_match.group(2)
                default = col_match.group(3)
                materialized = col_match.group(4)
                alias = col_match.group(5)
                codec = col_match.group(6)
                comment = col_match.group(7)
                
                columns.append(Column(
                    name=name,
                    type=col_type,
                    default=default,
                    materialized=materialized,
                    alias=alias,
                    codec=codec,
                    comment=comment
                ))
        
        return columns
    
    def _parse_indexes(self, columns_def: str) -> List[Index]:
        """Parse index definitions."""
        indexes = []
        
        # Find INDEX statements
        index_pattern = re.compile(
            r'INDEX\s+(\w+)\s+([^\s]+)\s+TYPE\s+(\w+)(?:\(([^)]*)\))?\s+GRANULARITY\s+(\d+)',
            re.IGNORECASE
        )
        
        for match in index_pattern.finditer(columns_def):
            indexes.append(Index(
                name=match.group(1),
                columns=match.group(2),
                type=match.group(3),
                granularity=int(match.group(5)),
                params=self._parse_index_params(match.group(4)) if match.group(4) else None
            ))
        
        return indexes
    
    def _parse_index_params(self, params_str: str) -> Dict[str, Any]:
        """Parse index parameters."""
        params = {}
        if params_str:
            # Simple key-value parsing
            for param in params_str.split(','):
                if '=' in param:
                    key, value = param.split('=', 1)
                    params[key.strip()] = value.strip()
        return params
    
    def _extract_table_properties(self, content: str, start_pos: int) -> Dict[str, str]:
        """Extract table properties (PARTITION BY, ORDER BY, etc.) from content after table definition."""
        props = {}
        
        # Get the rest of the statement
        remaining = content[start_pos:]
        
        # Find PARTITION BY
        partition_match = re.search(r'PARTITION\s+BY\s+([^;\n]+)', remaining, re.IGNORECASE)
        if partition_match:
            props['partition_by'] = partition_match.group(1).strip()
        
        # Find ORDER BY
        order_match = re.search(r'ORDER\s+BY\s+([^;\n]+)', remaining, re.IGNORECASE)
        if order_match:
            props['order_by'] = order_match.group(1).strip()
        
        # Find PRIMARY KEY
        pk_match = re.search(r'PRIMARY\s+KEY\s+([^;\n]+)', remaining, re.IGNORECASE)
        if pk_match:
            props['primary_key'] = pk_match.group(1).strip()
        
        # Find SAMPLE KEY
        sample_match = re.search(r'SAMPLE\s+KEY\s+([^;\n]+)', remaining, re.IGNORECASE)
        if sample_match:
            props['sample_key'] = sample_match.group(1).strip()
        
        # Find TTL
        ttl_match = re.search(r'TTL\s+([^;\n]+)', remaining, re.IGNORECASE | re.DOTALL)
        if ttl_match:
            props['ttl'] = ttl_match.group(1).strip()
        
        # Find SETTINGS
        settings_match = re.search(r'SETTINGS\s+([^;\n]+)', remaining, re.IGNORECASE | re.DOTALL)
        if settings_match:
            props['settings'] = settings_match.group(1).strip()
        
        return props
    
    def _parse_ttl(self, ttl_str: str) -> List[TTLRule]:
        """Parse TTL rules."""
        if not ttl_str:
            return []
        
        ttl_rules = []
        
        # Simple TTL parsing - can be enhanced
        # Format: expression + INTERVAL N DAY DELETE
        ttl_match = re.match(
            r'([^+]+)\s+\+\s+INTERVAL\s+(\d+)\s+(\w+)\s+(\w+)',
            ttl_str,
            re.IGNORECASE
        )
        
        if ttl_match:
            expression = ttl_match.group(1).strip()
            interval = ttl_match.group(2)
            unit = ttl_match.group(3)
            action = ttl_match.group(4)
            
            ttl_rules.append(TTLRule(
                expression=f"{expression} + INTERVAL {interval} {unit}",
                action=action,
                volume=None
            ))
        
        return ttl_rules
    
    def _parse_settings(self, settings_str: str) -> Dict[str, Any]:
        """Parse table settings."""
        if not settings_str:
            return {}
        
        settings = {}
        
        # Split by comma, handle nested values
        for setting in settings_str.split(','):
            setting = setting.strip()
            if '=' in setting:
                key, value = setting.split('=', 1)
                key = key.strip()
                value = value.strip()
                
                # Try to parse as number
                try:
                    if '.' in value:
                        settings[key] = float(value)
                    else:
                        settings[key] = int(value)
                except ValueError:
                    # Keep as string, remove quotes
                    settings[key] = value.strip("'\"")
        
        return settings
    
    def _split_respecting_parens(self, text: str) -> List[str]:
        """Split text by comma, respecting nested parentheses."""
        parts = []
        current = ""
        depth = 0
        
        for char in text:
            if char == '(':
                depth += 1
                current += char
            elif char == ')':
                depth -= 1
                current += char
            elif char == ',' and depth == 0:
                if current.strip():
                    parts.append(current.strip())
                current = ""
            else:
                current += char
        
        if current.strip():
            parts.append(current.strip())
        
        return parts
    
    def parse_materialized_views(self, content: str, use_on_cluster: bool, cluster_name: Optional[str]) -> List[MaterializedView]:
        """Parse CREATE MATERIALIZED VIEW statements."""
        views = []
        
        pattern = re.compile(
            r'CREATE\s+MATERIALIZED\s+VIEW\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.]+)\s*(?:ON\s+CLUSTER\s+(\w+))?\s*(?:TO\s+([\w.]+))?\s*AS\s+(SELECT.*?)(?:;|$)',
            re.IGNORECASE | re.DOTALL
        )
        
        for match in pattern.finditer(content):
            full_name = match.group(1)
            on_cluster = match.group(2) if match.group(2) else (cluster_name if use_on_cluster else None)
            target_table = match.group(3) if match.group(3) else None
            query = match.group(4).strip()
            
            if '.' in full_name:
                database, view_name = full_name.split('.', 1)
            else:
                database = "default"
                view_name = full_name
            
            if not target_table:
                # Extract from query if not specified
                target_match = re.search(r'TO\s+([\w.]+)', content[match.start():match.end()], re.IGNORECASE)
                if target_match:
                    target_table = target_match.group(1)
            
            views.append(MaterializedView(
                database=database,
                name=view_name,
                target_table=target_table or "",
                query=query,
                on_cluster=on_cluster
            ))
        
        return views
    
    def parse_views(self, content: str, use_on_cluster: bool, cluster_name: Optional[str]) -> List[View]:
        """Parse CREATE VIEW statements."""
        views = []
        
        pattern = re.compile(
            r'CREATE\s+VIEW\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.]+)\s*(?:ON\s+CLUSTER\s+(\w+))?\s*AS\s+(SELECT.*?)(?:;|$)',
            re.IGNORECASE | re.DOTALL
        )
        
        for match in pattern.finditer(content):
            full_name = match.group(1)
            on_cluster = match.group(2) if match.group(2) else (cluster_name if use_on_cluster else None)
            query = match.group(3).strip()
            
            if '.' in full_name:
                database, view_name = full_name.split('.', 1)
            else:
                database = "default"
                view_name = full_name
            
            views.append(View(
                database=database,
                name=view_name,
                query=query,
                on_cluster=on_cluster
            ))
        
        return views
    
    def parse_users(self, content: str, use_on_cluster: bool, cluster_name: Optional[str]) -> List[User]:
        """Parse CREATE USER statements."""
        users = []
        
        pattern = re.compile(
            r'CREATE\s+USER\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)\s*(?:ON\s+CLUSTER\s+(\w+))?\s*(?:IDENTIFIED\s+WITH\s+(\w+)\s+BY\s+[\'"]([^\'"]+)[\'"])?\s*(?:SETTINGS\s+PROFILE\s+(\w+))?',
            re.IGNORECASE
        )
        
        for match in pattern.finditer(content):
            name = match.group(1)
            on_cluster = match.group(2) if match.group(2) else (cluster_name if use_on_cluster else None)
            auth_method = match.group(3) if match.group(3) else "sha256_password"
            password_template = match.group(4) if match.group(4) else "{{PASSWORD}}"
            profile = match.group(5)
            
            users.append(User(
                name=name,
                auth_method=auth_method,
                password_template=password_template,
                profile=profile,
                quota=None,
                on_cluster=on_cluster,
                settings={}
            ))
        
        return users
    
    def parse_roles(self, content: str, use_on_cluster: bool, cluster_name: Optional[str]) -> List[Role]:
        """Parse CREATE ROLE statements."""
        roles = []
        
        pattern = re.compile(
            r'CREATE\s+ROLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)\s*(?:ON\s+CLUSTER\s+(\w+))?',
            re.IGNORECASE
        )
        
        for match in pattern.finditer(content):
            name = match.group(1)
            on_cluster = match.group(2) if match.group(2) else (cluster_name if use_on_cluster else None)
            
            roles.append(Role(
                name=name,
                settings={},
                on_cluster=on_cluster
            ))
        
        return roles
    
    def parse_grants(self, content: str, use_on_cluster: bool, cluster_name: Optional[str]) -> List[Grant]:
        """Parse GRANT statements."""
        grants = []
        
        pattern = re.compile(
            r'GRANT\s+([A-Z_,\s]+)\s+ON\s+([\w.*]+)\s+TO\s+(\w+)\s*(?:ON\s+CLUSTER\s+(\w+))?',
            re.IGNORECASE
        )
        
        for match in pattern.finditer(content):
            privileges_str = match.group(1)
            object_name = match.group(2)
            user = match.group(3)
            on_cluster = match.group(4) if match.group(4) else (cluster_name if use_on_cluster else None)
            
            privileges = [p.strip() for p in privileges_str.split(',')]
            
            grants.append(Grant(
                privileges=privileges,
                object=object_name,
                user=user,
                on_cluster=on_cluster
            ))
        
        return grants

