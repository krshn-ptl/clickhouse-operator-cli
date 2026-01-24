"""Query analysis for slow query detection and profiling."""

import logging
from typing import List, Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class PerformanceAnalyzer:
    """Analyze query performance."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize performance analyzer.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def analyze_slow_queries(
        self,
        threshold_ms: int = 1000,
        limit: int = 10,
        dry_run: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Detect slow queries.
        
        Args:
            threshold_ms: Threshold in milliseconds
            limit: Maximum number of queries to return
            dry_run: If True, log but don't execute
            
        Returns:
            List of slow query dictionaries
        """
        if dry_run:
            check_dry_run(dry_run, "analyze_slow_queries", threshold_ms=threshold_ms)
            return []
        
        try:
            result = self.client.execute_query(
                f"SELECT "
                f"query, "
                f"query_duration_ms, "
                f"read_rows, "
                f"read_bytes, "
                f"result_rows, "
                f"memory_usage, "
                f"user, "
                f"query_start_time "
                f"FROM system.query_log "
                f"WHERE query_duration_ms > {threshold_ms} "
                f"AND type = 2 "  # QueryFinish
                f"ORDER BY query_duration_ms DESC "
                f"LIMIT {limit}",
                dry_run=dry_run
            )
            
            slow_queries = []
            for row in result:
                slow_queries.append({
                    "query": row[0],
                    "duration_ms": row[1],
                    "read_rows": row[2],
                    "read_bytes": row[3],
                    "result_rows": row[4],
                    "memory_usage": row[5],
                    "user": row[6],
                    "query_start_time": row[7]
                })
            
            return slow_queries
        except Exception as e:
            logger.error(f"Slow query analysis failed: {e}")
            return []
    
    def profile_query(
        self,
        query: str,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Profile a query.
        
        Args:
            query: Query to profile
            dry_run: If True, log but don't execute
            
        Returns:
            Profile result
        """
        if dry_run:
            check_dry_run(dry_run, "profile_query", query=query[:100])
            return {}
        
        try:
            # Use EXPLAIN to get query plan
            explain_result = self.client.execute_query(
                f"EXPLAIN {query}",
                dry_run=dry_run
            )
            
            # Execute with query profiler
            profile_result = self.client.execute_query(
                f"SELECT * FROM (SELECT * FROM system.query_profiler WHERE query_id = '')",
                dry_run=dry_run
            )
            
            return {
                "explain": explain_result,
                "profile": profile_result
            }
        except Exception as e:
            logger.error(f"Query profiling failed: {e}")
            return {}

