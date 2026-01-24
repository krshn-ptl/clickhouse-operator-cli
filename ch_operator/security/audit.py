"""Audit log viewing for querying audit logs."""

import logging
from typing import List, Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class AuditLogViewer:
    """View audit logs."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize audit log viewer.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def query_audit_logs(
        self,
        user: Optional[str] = None,
        database: Optional[str] = None,
        limit: int = 100,
        dry_run: bool = False
    ) -> List[Dict[str, Any]]:
        """Query audit logs."""
        if dry_run:
            check_dry_run(dry_run, "query_audit_logs", user=user, database=database)
            return []
        
        query = "SELECT * FROM system.query_log WHERE type = 2"
        if user:
            query += f" AND user = '{user}'"
        if database:
            query += f" AND databases LIKE '%{database}%'"
        query += f" ORDER BY event_time DESC LIMIT {limit}"
        
        result = self.client.execute_query(query, dry_run=dry_run)
        return [dict(row) for row in result] if result else []

