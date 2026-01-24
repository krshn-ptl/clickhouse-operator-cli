"""Optimization suggestions with index and partition recommendations."""

import logging
from typing import List, Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class PerformanceOptimizer:
    """Provide optimization suggestions."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize performance optimizer.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def get_optimization_suggestions(
        self,
        database: Optional[str] = None,
        table: Optional[str] = None,
        dry_run: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Get optimization suggestions.
        
        Args:
            database: Database name (optional)
            table: Table name (optional, format: database.table)
            dry_run: If True, log but don't execute
            
        Returns:
            List of optimization suggestions
        """
        if dry_run:
            check_dry_run(dry_run, "get_optimization_suggestions", database=database, table=table)
            return []
        
        suggestions = []
        
        # Index suggestions
        index_suggestions = self._suggest_indexes(database, table, dry_run)
        suggestions.extend(index_suggestions)
        
        # Partition suggestions
        partition_suggestions = self._suggest_partitions(database, table, dry_run)
        suggestions.extend(partition_suggestions)
        
        return suggestions
    
    def _suggest_indexes(
        self,
        database: Optional[str],
        table: Optional[str],
        dry_run: bool
    ) -> List[Dict[str, Any]]:
        """Suggest index optimizations."""
        suggestions = []
        
        try:
            # Analyze query patterns to suggest indexes
            # This is simplified - real implementation would analyze query logs
            query = "SELECT database, table, column, count() as usage_count FROM system.query_log WHERE type = 2 GROUP BY database, table, column ORDER BY usage_count DESC LIMIT 10"
            
            if database:
                query += f" AND database = '{database}'"
            if table:
                query += f" AND table = '{table}'"
            
            result = self.client.execute_query(query, dry_run=dry_run)
            
            for row in result:
                suggestions.append({
                    "type": "index",
                    "database": row[0],
                    "table": row[1],
                    "column": row[2],
                    "recommendation": f"Consider adding index on {row[2]}",
                    "reason": f"Column used in {row[3]} queries"
                })
        except Exception as e:
            logger.warning(f"Index suggestion failed: {e}")
        
        return suggestions
    
    def _suggest_partitions(
        self,
        database: Optional[str],
        table: Optional[str],
        dry_run: bool
    ) -> List[Dict[str, Any]]:
        """Suggest partition optimizations."""
        suggestions = []
        
        try:
            # Analyze partition sizes
            query = "SELECT database, table, partition, rows, bytes FROM system.parts WHERE active = 1"
            
            if database:
                query += f" AND database = '{database}'"
            if table:
                query += f" AND table = '{table}'"
            
            query += " ORDER BY bytes DESC LIMIT 10"
            
            result = self.client.execute_query(query, dry_run=dry_run)
            
            for row in result:
                rows = row[3]
                bytes_size = row[4]
                
                # Suggest partitioning if partition is too large
                if bytes_size > 10 * 1024 * 1024 * 1024:  # 10GB
                    suggestions.append({
                        "type": "partition",
                        "database": row[0],
                        "table": row[1],
                        "partition": row[2],
                        "recommendation": f"Consider splitting partition {row[2]}",
                        "reason": f"Partition size is {bytes_size / (1024**3):.2f}GB"
                    })
        except Exception as e:
            logger.warning(f"Partition suggestion failed: {e}")
        
        return suggestions

