"""TTL management for TTL policy management and optimization."""

import logging
from typing import Dict, Any, List, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class TTLManager:
    """Manage TTL policies."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize TTL manager.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def get_ttl_info(
        self,
        database: str,
        table: str,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Get TTL information for a table.
        
        Args:
            database: Database name
            table: Table name
            dry_run: If True, log but don't execute
            
        Returns:
            TTL information dictionary
        """
        if dry_run:
            check_dry_run(dry_run, "get_ttl_info", database=database, table=table)
            return {}
        
        try:
            # Get table DDL to extract TTL
            ddl = self.client.get_table_ddl(database, table, dry_run=dry_run)
            
            # Parse TTL from DDL (simplified)
            ttl_info = {
                "has_ttl": "TTL" in ddl.upper(),
                "ddl": ddl
            }
            
            # Get TTL execution stats
            result = self.client.execute_query(
                f"SELECT * FROM system.mutations "
                f"WHERE database = '{database}' AND table = '{table}' "
                f"AND command LIKE '%TTL%' "
                f"ORDER BY create_time DESC LIMIT 10",
                dry_run=dry_run
            )
            
            if result:
                ttl_info["recent_mutations"] = len(result)
            
            return ttl_info
        except Exception as e:
            logger.error(f"Failed to get TTL info: {e}")
            return {}
    
    def optimize_ttl(
        self,
        database: str,
        table: str,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Optimize TTL execution.
        
        Args:
            database: Database name
            table: Table name
            dry_run: If True, log but don't execute
            
        Returns:
            Optimization result
        """
        if dry_run:
            check_dry_run(dry_run, "optimize_ttl", database=database, table=table)
            return {"status": "dry_run"}
        
        try:
            # Trigger TTL optimization
            sql = f"OPTIMIZE TABLE {database}.{table} FINAL"
            self.client.execute_ddl(sql, dry_run=dry_run)
            
            return {"status": "success"}
        except Exception as e:
            logger.error(f"TTL optimization failed: {e}")
            return {"status": "failed", "error": str(e)}

