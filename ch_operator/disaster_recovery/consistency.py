"""Consistency checks - only works if replication available."""

import logging
from typing import Dict, Any, List

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class ConsistencyChecker:
    """Check data consistency across replicas."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize consistency checker.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def check_consistency(
        self,
        database: str,
        table: str,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """Check consistency across replicas."""
        if dry_run:
            check_dry_run(dry_run, "check_consistency", database=database, table=table)
            return {"status": "dry_run"}
        
        try:
            # Check replica lag
            result = self.client.execute_query(
                f"SELECT absolute_delay, total_replicas, active_replicas "
                f"FROM system.replicas "
                f"WHERE database = '{database}' AND table = '{table}'",
                dry_run=dry_run
            )
            
            if not result:
                return {"available": False, "message": "Replication not available"}
            
            row = result[0]
            return {
                "available": True,
                "absolute_delay": row[0],
                "total_replicas": row[1],
                "active_replicas": row[2],
                "consistent": row[0] == 0 and row[2] == row[1]
            }
        except Exception as e:
            logger.warning(f"Consistency check failed: {e}")
            return {"available": False, "error": str(e)}

