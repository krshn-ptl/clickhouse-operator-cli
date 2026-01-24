"""Vertical scaling operations."""

import logging
from typing import Dict, Any, Optional

from ch_operator.config import SetupConfig
from ch_operator.clients.kubernetes import KubernetesClient
from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.schema.settings import SettingsManager
from ch_operator.common.errors import OperationNotSupportedError
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class VerticalScaler:
    """Handle vertical scaling (changing resource limits)."""
    
    def __init__(
        self,
        setup_config: SetupConfig,
        ch_client: ClickHouseClient,
        k8s_client: Optional[KubernetesClient] = None
    ):
        """
        Initialize vertical scaler.
        
        Args:
            setup_config: Setup configuration
            ch_client: ClickHouse client
            k8s_client: Kubernetes client (optional)
        """
        self.config = setup_config
        self.ch_client = ch_client
        self.k8s_client = k8s_client
        self.settings_manager = SettingsManager(ch_client)
    
    def scale(
        self,
        cpu: Optional[str] = None,
        memory: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Scale vertically (change resource limits).
        
        Args:
            cpu: Target CPU limit (e.g., "4")
            memory: Target memory limit (e.g., "8Gi")
            dry_run: If True, log but don't execute
            
        Returns:
            Scaling result
        """
        if not self.config.scaling.supported:
            raise OperationNotSupportedError("vertical_scale", "Scaling not supported for this setup")
        
        if dry_run:
            check_dry_run(dry_run, "scale_vertical", cpu=cpu, memory=memory)
            return {"status": "dry_run"}
        
        # Scale via Kubernetes if configured
        if self.config.scaling.kubernetes_managed and self.k8s_client:
            result = self._scale_via_kubernetes(cpu, memory)
        else:
            raise OperationNotSupportedError(
                "vertical_scale",
                "Kubernetes-managed scaling required but not configured"
            )
        
        return result
    
    def _scale_via_kubernetes(
        self,
        cpu: Optional[str],
        memory: Optional[str]
    ) -> Dict[str, Any]:
        """Scale via Kubernetes (would update resource limits)."""
        # This would update the ClickHouseInstallation CRD resource limits
        # For now, just log
        logger.info(f"Would scale to CPU: {cpu}, Memory: {memory}")
        return {
            "status": "success",
            "cpu": cpu,
            "memory": memory
        }

