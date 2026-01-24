"""Alert checking based on thresholds and current metrics."""

import logging
from typing import Dict, Any, List, Optional

from ch_operator.monitoring.health import HealthChecker
from ch_operator.monitoring.metrics import MetricsCollector

logger = logging.getLogger(__name__)


class AlertChecker:
    """Check for alerts based on thresholds."""
    
    def __init__(
        self,
        health_checker: HealthChecker,
        metrics_collector: MetricsCollector,
        thresholds: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize alert checker.
        
        Args:
            health_checker: Health checker instance
            metrics_collector: Metrics collector instance
            thresholds: Alert thresholds dictionary
        """
        self.health_checker = health_checker
        self.metrics_collector = metrics_collector
        self.thresholds = thresholds or self._default_thresholds()
    
    def check_alerts(self, dry_run: bool = False) -> List[Dict[str, Any]]:
        """
        Check for alerts based on thresholds.
        
        Args:
            dry_run: If True, log but don't execute
            
        Returns:
            List of alert dictionaries
        """
        if dry_run:
            logger.info("[DRY-RUN] Would check alerts")
            return []
        
        alerts = []
        
        # Check health-based alerts
        health = self.health_checker.check_health(dry_run=dry_run)
        if not health.get("healthy", True):
            alerts.append({
                "severity": "critical",
                "type": "health_check_failed",
                "message": "Cluster health check failed",
                "details": health
            })
        
        # Check metrics-based alerts
        metrics = self.metrics_collector.collect_all_metrics(dry_run=dry_run)
        
        # Replication lag alert
        replication_lag = metrics.get("replication_lag", {})
        max_lag = replication_lag.get("max_lag_seconds", 0)
        if max_lag > self.thresholds.get("replication_lag_seconds", 300):
            alerts.append({
                "severity": "warning",
                "type": "high_replication_lag",
                "message": f"Replication lag is {max_lag} seconds",
                "threshold": self.thresholds.get("replication_lag_seconds", 300),
                "current": max_lag
            })
        
        # Query performance alert
        query_perf = metrics.get("query_performance", {})
        p95_duration = query_perf.get("p95_duration_ms", 0)
        if p95_duration > self.thresholds.get("p95_query_duration_ms", 5000):
            alerts.append({
                "severity": "warning",
                "type": "slow_queries",
                "message": f"P95 query duration is {p95_duration}ms",
                "threshold": self.thresholds.get("p95_query_duration_ms", 5000),
                "current": p95_duration
            })
        
        # Disk space alert
        disk_space = health.get("disk_space", {})
        if not disk_space.get("healthy", True):
            alerts.append({
                "severity": "critical",
                "type": "low_disk_space",
                "message": "Disk space is low",
                "details": disk_space
            })
        
        return alerts
    
    def _default_thresholds(self) -> Dict[str, Any]:
        """Get default alert thresholds."""
        return {
            "replication_lag_seconds": 300,  # 5 minutes
            "p95_query_duration_ms": 5000,  # 5 seconds
            "disk_free_percent": 10,  # 10% free
            "memory_usage_percent": 90  # 90% usage
        }

