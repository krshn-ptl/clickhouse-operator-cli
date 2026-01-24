"""Replication monitoring - only works if replication available."""

import logging
from typing import Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class ReplicationMonitor:
    """Monitor replication status."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize replication monitor.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def check_replication_status(self, dry_run: bool = False) -> Dict[str, Any]:
        """Check replication status."""
        if dry_run:
            check_dry_run(dry_run, "check_replication_status")
            return {"status": "dry_run"}
        
        try:
            result = self.client.execute_query(
                "SELECT database, table, is_leader, is_readonly, absolute_delay, total_replicas, active_replicas "
                "FROM system.replicas",
                dry_run=dry_run
            )
            
            if not result:
                return {"available": False, "message": "Replication not available"}
            
            replicas = []
            for row in result:
                replicas.append({
                    "database": row[0],
                    "table": row[1],
                    "is_leader": row[2],
                    "is_readonly": row[3],
                    "absolute_delay": row[4],
                    "total_replicas": row[5],
                    "active_replicas": row[6]
                })
            
            return {
                "available": True,
                "replicas": replicas
            }
        except Exception as e:
            logger.warning(f"Replication check failed (may not have replication): {e}")
            return {"available": False, "error": str(e)}

