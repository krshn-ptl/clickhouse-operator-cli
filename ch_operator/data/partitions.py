"""Partition management with plan generation."""

import logging
from typing import Dict, Any, List, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.migrations.planner import PlanGenerator
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class PartitionManager:
    """Manage table partitions."""
    
    def __init__(self, client: ClickHouseClient, plan_generator: Optional[PlanGenerator] = None):
        """
        Initialize partition manager.
        
        Args:
            client: ClickHouse client
            plan_generator: Plan generator instance (optional)
        """
        self.client = client
        self.plan_generator = plan_generator
    
    def list_partitions(
        self,
        database: str,
        table: str,
        dry_run: bool = False
    ) -> List[Dict[str, Any]]:
        """
        List partitions for a table.
        
        Args:
            database: Database name
            table: Table name
            dry_run: If True, log but don't execute
            
        Returns:
            List of partition dictionaries
        """
        if dry_run:
            check_dry_run(dry_run, "list_partitions", database=database, table=table)
            return []
        
        try:
            result = self.client.execute_query(
                f"SELECT partition, name, rows, bytes, modification_time "
                f"FROM system.parts "
                f"WHERE database = '{database}' AND table = '{table}' AND active = 1 "
                f"ORDER BY partition",
                dry_run=dry_run
            )
            
            partitions = []
            for row in result:
                partitions.append({
                    "partition": row[0],
                    "name": row[1],
                    "rows": row[2],
                    "bytes": row[3],
                    "modification_time": row[4]
                })
            
            return partitions
        except Exception as e:
            logger.error(f"Failed to list partitions: {e}")
            return []
    
    def drop_partition(
        self,
        database: str,
        table: str,
        partition: str,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Drop a partition.
        
        Args:
            database: Database name
            table: Table name
            partition: Partition identifier
            dry_run: If True, log but don't execute
            
        Returns:
            Operation result
        """
        if dry_run:
            check_dry_run(dry_run, "drop_partition", database=database, table=table, partition=partition)
            return {"status": "dry_run"}
        
        try:
            sql = f"ALTER TABLE {database}.{table} DROP PARTITION '{partition}'"
            self.client.execute_ddl(sql, dry_run=dry_run)
            
            return {"status": "success", "partition": partition}
        except Exception as e:
            logger.error(f"Failed to drop partition: {e}")
            return {"status": "failed", "error": str(e)}
    
    def attach_partition(
        self,
        database: str,
        table: str,
        partition: str,
        from_table: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Attach a partition.
        
        Args:
            database: Database name
            table: Table name
            partition: Partition identifier
            from_table: Source table (optional)
            dry_run: If True, log but don't execute
            
        Returns:
            Operation result
        """
        if dry_run:
            check_dry_run(dry_run, "attach_partition", database=database, table=table, partition=partition)
            return {"status": "dry_run"}
        
        try:
            if from_table:
                sql = f"ALTER TABLE {database}.{table} ATTACH PARTITION '{partition}' FROM {from_table}"
            else:
                sql = f"ALTER TABLE {database}.{table} ATTACH PARTITION '{partition}'"
            
            self.client.execute_ddl(sql, dry_run=dry_run)
            
            return {"status": "success", "partition": partition}
        except Exception as e:
            logger.error(f"Failed to attach partition: {e}")
            return {"status": "failed", "error": str(e)}

