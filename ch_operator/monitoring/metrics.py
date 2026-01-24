"""Metrics collection for query performance, replication lag, storage."""

import logging
from typing import Dict, Any, List, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class MetricsCollector:
    """Collect metrics from ClickHouse."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize metrics collector.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def collect_all_metrics(self, dry_run: bool = False) -> Dict[str, Any]:
        """
        Collect all metrics.
        
        Args:
            dry_run: If True, log but don't execute
            
        Returns:
            Dictionary of all metrics
        """
        if dry_run:
            check_dry_run(dry_run, "collect_all_metrics")
            return {}
        
        return {
            "query_performance": self.collect_query_performance(dry_run=dry_run),
            "replication_lag": self.collect_replication_lag(dry_run=dry_run),
            "storage": self.collect_storage_metrics(dry_run=dry_run),
            "system": self.collect_system_metrics(dry_run=dry_run)
        }
    
    def collect_query_performance(self, dry_run: bool = False) -> Dict[str, Any]:
        """Collect query performance metrics."""
        if dry_run:
            check_dry_run(dry_run, "collect_query_performance")
            return {}
        
        try:
            result = self.client.execute_query(
                "SELECT "
                "count() as total_queries, "
                "avg(query_duration_ms) as avg_duration_ms, "
                "quantile(0.95)(query_duration_ms) as p95_duration_ms, "
                "max(query_duration_ms) as max_duration_ms "
                "FROM system.query_log "
                "WHERE event_time > now() - INTERVAL 1 HOUR",
                dry_run=dry_run
            )
            
            if result and result[0]:
                row = result[0]
                return {
                    "total_queries": row[0],
                    "avg_duration_ms": row[1],
                    "p95_duration_ms": row[2],
                    "max_duration_ms": row[3]
                }
            
            return {}
        except Exception as e:
            logger.warning(f"Query performance collection failed: {e}")
            return {}
    
    def collect_replication_lag(self, dry_run: bool = False) -> Dict[str, Any]:
        """Collect replication lag metrics."""
        if dry_run:
            check_dry_run(dry_run, "collect_replication_lag")
            return {}
        
        try:
            result = self.client.execute_query(
                "SELECT database, table, absolute_delay, total_replicas, active_replicas "
                "FROM system.replicas "
                "WHERE absolute_delay > 0",
                dry_run=dry_run
            )
            
            if result:
                lag_details = []
                max_lag = 0
                for row in result:
                    lag = int(row[2]) if row[2] else 0
                    if lag > max_lag:
                        max_lag = lag
                    lag_details.append({
                        "database": row[0],
                        "table": row[1],
                        "absolute_delay": lag,
                        "total_replicas": row[3],
                        "active_replicas": row[4]
                    })
                
                return {
                    "max_lag_seconds": max_lag,
                    "lagged_tables": len(lag_details),
                    "details": lag_details
                }
            
            return {"max_lag_seconds": 0, "lagged_tables": 0}
        except Exception as e:
            logger.warning(f"Replication lag collection failed (may not have replication): {e}")
            return {"max_lag_seconds": 0, "note": "Replication not available"}
    
    def collect_storage_metrics(self, dry_run: bool = False) -> Dict[str, Any]:
        """Collect storage metrics."""
        if dry_run:
            check_dry_run(dry_run, "collect_storage_metrics")
            return {}
        
        try:
            result = self.client.execute_query(
                "SELECT "
                "sum(bytes) as total_bytes, "
                "sum(rows) as total_rows, "
                "count() as total_parts "
                "FROM system.parts",
                dry_run=dry_run
            )
            
            if result and result[0]:
                row = result[0]
                return {
                    "total_bytes": row[0],
                    "total_rows": row[1],
                    "total_parts": row[2]
                }
            
            return {}
        except Exception as e:
            logger.error(f"Storage metrics collection failed: {e}")
            return {}
    
    def collect_system_metrics(self, dry_run: bool = False) -> Dict[str, Any]:
        """Collect system metrics."""
        if dry_run:
            check_dry_run(dry_run, "collect_system_metrics")
            return {}
        
        try:
            # Memory usage
            memory_result = self.client.execute_query(
                "SELECT metric, value FROM system.metrics WHERE metric IN "
                "('MemoryTracking', 'MemoryTrackingForMerges', 'MemoryTrackingForQueries')",
                dry_run=dry_run
            )
            
            memory = {}
            if memory_result:
                for row in memory_result:
                    memory[row[0]] = row[1]
            
            # CPU usage (simplified)
            cpu_result = self.client.execute_query(
                "SELECT value FROM system.metrics WHERE metric = 'CPUUsage'",
                dry_run=dry_run
            )
            
            cpu_usage = cpu_result[0][0] if cpu_result and cpu_result[0] else None
            
            return {
                "memory": memory,
                "cpu_usage": cpu_usage
            }
        except Exception as e:
            logger.warning(f"System metrics collection failed: {e}")
            return {}

