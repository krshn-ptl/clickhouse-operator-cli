"""Unified ClickHouse client supporting multiple connection types."""

import logging
from typing import Optional, Dict, Any, List
from clickhouse_driver import Client as ClickHouseDriverClient
from clickhouse_driver.errors import Error as ClickHouseError

from ch_operator.config import ClickHouseConfig
from ch_operator.common.errors import ConnectionError
from ch_operator.common.retry import retry_clickhouse_operation
from ch_operator.common.dry_run import check_dry_run, log_dry_run_operation

logger = logging.getLogger(__name__)


class ClickHouseClient:
    """Unified ClickHouse client supporting kubernetes_service, remote, and direct connections."""
    
    def __init__(self, config: ClickHouseConfig):
        """
        Initialize ClickHouse client.
        
        Args:
            config: ClickHouse configuration
        """
        self.config = config
        self._client: Optional[ClickHouseDriverClient] = None
    
    def connect(self) -> None:
        """Establish connection to ClickHouse."""
        try:
            # Determine connection parameters based on connection_type
            host = self._get_host()
            port = self._get_port()
            
            self._client = ClickHouseDriverClient(
                host=host,
                port=port,
                user=self.config.user,
                password=self.config.password,
                secure=self.config.secure,
                database=self.config.database,
                connect_timeout=10,
                send_receive_timeout=300
            )
            
            # Test connection
            self._client.execute("SELECT 1")
            logger.info(f"Connected to ClickHouse at {host}:{port}")
        except Exception as e:
            raise ConnectionError(f"Failed to connect to ClickHouse: {e}")
    
    def _get_host(self) -> str:
        """Get host based on connection type."""
        if self.config.connection_type == "kubernetes_service":
            # For Kubernetes, use service name
            # Format: <service-name>.<namespace>.svc.cluster.local
            # For now, use the host from config (should be set appropriately)
            return self.config.host
        elif self.config.connection_type == "remote":
            # For remote connections (Cloud), use host as-is
            return self.config.host
        else:
            # Direct connection
            return self.config.host
    
    def _get_port(self) -> int:
        """Get port based on connection type and secure flag."""
        if self.config.secure:
            return 9440 if self.config.port == 8123 else self.config.port
        return self.config.port
    
    @retry_clickhouse_operation()
    def execute_query(self, query: str, dry_run: bool = False, **kwargs) -> Any:
        """
        Execute a ClickHouse query.
        
        Args:
            query: SQL query to execute
            dry_run: If True, log but don't execute
            **kwargs: Additional query parameters
            
        Returns:
            Query result
        """
        if dry_run:
            check_dry_run(dry_run, "execute_query", query=query[:100] + "..." if len(query) > 100 else query)
            return None
        
        if not self._client:
            self.connect()
        
        try:
            result = self._client.execute(query, **kwargs)
            logger.debug(f"Query executed successfully: {query[:100]}")
            return result
        except ClickHouseError as e:
            raise ConnectionError(f"ClickHouse query failed: {e}")
    
    @retry_clickhouse_operation()
    def execute_ddl(self, ddl: str, dry_run: bool = False) -> None:
        """
        Execute DDL statement.
        
        Args:
            ddl: DDL statement
            dry_run: If True, log but don't execute
        """
        if dry_run:
            check_dry_run(dry_run, "execute_ddl", ddl=ddl[:200] + "..." if len(ddl) > 200 else ddl)
            return
        
        self.execute_query(ddl)
    
    def get_databases(self, dry_run: bool = False) -> List[str]:
        """Get list of databases."""
        if dry_run:
            check_dry_run(dry_run, "get_databases")
            return []
        
        result = self.execute_query("SHOW DATABASES")
        return [row[0] for row in result]
    
    def get_tables(self, database: str, dry_run: bool = False) -> List[str]:
        """Get list of tables in a database."""
        if dry_run:
            check_dry_run(dry_run, "get_tables", database=database)
            return []
        
        result = self.execute_query(f"SHOW TABLES FROM {database}")
        return [row[0] for row in result]
    
    def get_table_ddl(self, database: str, table: str, dry_run: bool = False) -> str:
        """Get CREATE TABLE DDL for a table."""
        if dry_run:
            check_dry_run(dry_run, "get_table_ddl", database=database, table=table)
            return ""
        
        result = self.execute_query(f"SHOW CREATE TABLE {database}.{table}")
        if result:
            return result[0][0]
        return ""
    
    def get_database_ddl(self, database: str, dry_run: bool = False) -> str:
        """Get CREATE DATABASE DDL."""
        if dry_run:
            check_dry_run(dry_run, "get_database_ddl", database=database)
            return ""
        
        result = self.execute_query(f"SHOW CREATE DATABASE {database}")
        if result:
            return result[0][0]
        return ""
    
    def get_users(self, dry_run: bool = False) -> List[str]:
        """Get list of users."""
        if dry_run:
            check_dry_run(dry_run, "get_users")
            return []
        
        result = self.execute_query("SHOW USERS")
        return [row[0] for row in result]
    
    def get_user_ddl(self, user: str, dry_run: bool = False) -> str:
        """Get CREATE USER DDL."""
        if dry_run:
            check_dry_run(dry_run, "get_user_ddl", user=user)
            return ""
        
        result = self.execute_query(f"SHOW CREATE USER {user}")
        if result:
            return result[0][0]
        return ""
    
    def get_grants(self, user: str, dry_run: bool = False) -> List[Dict[str, Any]]:
        """Get grants for a user."""
        if dry_run:
            check_dry_run(dry_run, "get_grants", user=user)
            return []
        
        result = self.execute_query(f"SHOW GRANTS FOR {user}")
        grants = []
        for row in result:
            # Parse grant statement
            grant_stmt = row[0]
            # Simple parsing - can be enhanced
            grants.append({"user": user, "grant": grant_stmt})
        return grants
    
    def get_materialized_views(self, database: str, dry_run: bool = False) -> List[str]:
        """Get list of materialized views in a database."""
        if dry_run:
            check_dry_run(dry_run, "get_materialized_views", database=database)
            return []
        
        try:
            result = self.execute_query(
                f"SELECT name FROM system.tables WHERE database = '{database}' AND engine = 'MaterializedView'",
                dry_run=dry_run
            )
            return [row[0] for row in result] if result else []
        except Exception:
            return []
    
    def get_views(self, database: str, dry_run: bool = False) -> List[str]:
        """Get list of views in a database."""
        if dry_run:
            check_dry_run(dry_run, "get_views", database=database)
            return []
        
        try:
            result = self.execute_query(
                f"SELECT name FROM system.tables WHERE database = '{database}' AND engine = 'View'",
                dry_run=dry_run
            )
            return [row[0] for row in result] if result else []
        except Exception:
            return []
    
    def get_table_settings(self, database: str, table: str, dry_run: bool = False) -> Dict[str, Any]:
        """Get table settings."""
        if dry_run:
            check_dry_run(dry_run, "get_table_settings", database=database, table=table)
            return {}
        
        result = self.execute_query(
            f"SELECT name, value FROM system.table_engines WHERE database = '{database}' AND table = '{table}'"
        )
        settings = {}
        for row in result:
            settings[row[0]] = row[1]
        return settings
    
    def modify_table_settings(self, database: str, table: str, settings: Dict[str, Any], dry_run: bool = False) -> None:
        """Modify table settings."""
        if dry_run:
            check_dry_run(dry_run, "modify_table_settings", database=database, table=table, settings=settings)
            return
        
        settings_str = ", ".join(f"{k} = {v}" for k, v in settings.items())
        ddl = f"ALTER TABLE {database}.{table} MODIFY SETTING {settings_str}"
        self.execute_ddl(ddl)
    
    def get_cluster_info(self, dry_run: bool = False) -> Dict[str, Any]:
        """Get cluster information."""
        if dry_run:
            check_dry_run(dry_run, "get_cluster_info")
            return {}
        
        result = self.execute_query("SELECT * FROM system.clusters")
        clusters = {}
        for row in result:
            cluster_name = row[0]
            if cluster_name not in clusters:
                clusters[cluster_name] = {
                    "name": cluster_name,
                    "shards": [],
                    "replicas": []
                }
            clusters[cluster_name]["shards"].append({
                "shard_num": row[1],
                "replica_num": row[2],
                "host": row[3],
                "port": row[4]
            })
        return clusters
    
    def close(self) -> None:
        """Close connection."""
        if self._client:
            self._client.disconnect()
            self._client = None

