"""Health checks for cluster status, replica sync, disk space."""

import logging
from typing import Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class HealthChecker:
    """Perform health checks on ClickHouse cluster."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize health checker.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def check_health(self, dry_run: bool = False) -> Dict[str, Any]:
        """
        Perform comprehensive health check.
        
        Args:
            dry_run: If True, log but don't execute
            
        Returns:
            Health check results
        """
        if dry_run:
            check_dry_run(dry_run, "check_health")
            return {"status": "dry_run", "healthy": True}
        
        results = {
            "cluster_status": self.check_cluster_status(dry_run=dry_run),
            "replica_sync": self.check_replica_sync(dry_run=dry_run),
            "disk_space": self.check_disk_space(dry_run=dry_run),
            "connection": self.check_connection(dry_run=dry_run)
        }
        
        # Overall health
        results["healthy"] = all(
            r.get("healthy", False) for r in results.values() if isinstance(r, dict)
        )
        
        return results
    
    def check_cluster_status(self, dry_run: bool = False) -> Dict[str, Any]:
        """Check cluster status."""
        if dry_run:
            check_dry_run(dry_run, "check_cluster_status")
            return {"healthy": True}
        
        try:
            cluster_info = self.client.get_cluster_info(dry_run=dry_run)
            return {
                "healthy": True,
                "clusters": len(cluster_info),
                "details": cluster_info
            }
        except Exception as e:
            logger.error(f"Cluster status check failed: {e}")
            return {"healthy": False, "error": str(e)}
    
    def check_replica_sync(self, dry_run: bool = False) -> Dict[str, Any]:
        """Check replica synchronization."""
        if dry_run:
            check_dry_run(dry_run, "check_replica_sync")
            return {"healthy": True}
        
        try:
            # Query system.replicas for lag
            result = self.client.execute_query(
                "SELECT database, table, is_leader, is_readonly, zookeeper_exception "
                "FROM system.replicas WHERE is_readonly = 1 OR zookeeper_exception != ''",
                dry_run=dry_run
            )
            
            if result:
                return {
                    "healthy": False,
                    "unsynced_replicas": len(result),
                    "details": [dict(row) for row in result]
                }
            
            return {"healthy": True}
        except Exception as e:
            logger.warning(f"Replica sync check failed (may not have replication): {e}")
            return {"healthy": True, "note": "Replication not available"}
    
    def check_disk_space(self, dry_run: bool = False) -> Dict[str, Any]:
        """Check disk space."""
        if dry_run:
            check_dry_run(dry_run, "check_disk_space")
            return {"healthy": True}
        
        try:
            result = self.client.execute_query(
                "SELECT name, path, free_space, total_space, "
                "round(free_space / total_space * 100, 2) as free_percent "
                "FROM system.disks",
                dry_run=dry_run
            )
            
            if result:
                disks = []
                all_healthy = True
                for row in result:
                    free_percent = float(row[4]) if len(row) > 4 else 100
                    healthy = free_percent > 10  # Less than 10% free is unhealthy
                    if not healthy:
                        all_healthy = False
                    disks.append({
                        "name": row[0],
                        "path": row[1],
                        "free_space": row[2],
                        "total_space": row[3],
                        "free_percent": free_percent,
                        "healthy": healthy
                    })
                
                return {
                    "healthy": all_healthy,
                    "disks": disks
                }
            
            return {"healthy": True}
        except Exception as e:
            logger.error(f"Disk space check failed: {e}")
            return {"healthy": False, "error": str(e)}
    
    def check_connection(self, dry_run: bool = False) -> Dict[str, Any]:
        """Check connection to ClickHouse."""
        if dry_run:
            check_dry_run(dry_run, "check_connection")
            return {"healthy": True}
        
        try:
            self.client.execute_query("SELECT 1", dry_run=dry_run)
            return {"healthy": True}
        except Exception as e:
            logger.error(f"Connection check failed: {e}")
            return {"healthy": False, "error": str(e)}

