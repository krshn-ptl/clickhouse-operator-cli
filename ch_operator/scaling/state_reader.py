"""Kubernetes state reader for getting replica and shard counts."""

import logging
from typing import Optional, Dict, Any

from ch_operator.clients.kubernetes import KubernetesClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class KubernetesStateReader:
    """Read Kubernetes state for replica and shard counts."""
    
    def __init__(self, k8s_client: Optional[KubernetesClient]):
        """
        Initialize state reader.
        
        Args:
            k8s_client: Kubernetes client (None if not using Kubernetes)
        """
        self.k8s_client = k8s_client
    
    def get_replica_count(
        self,
        deployment_name: str,
        namespace: Optional[str] = None,
        dry_run: bool = False
    ) -> Optional[int]:
        """
        Get replica count for a deployment.
        
        Args:
            deployment_name: Deployment name
            namespace: Namespace
            dry_run: If True, log but don't execute
            
        Returns:
            Replica count or None
        """
        if not self.k8s_client or not self.k8s_client.is_available():
            return None
        
        if dry_run:
            check_dry_run(dry_run, "get_replica_count", deployment=deployment_name, namespace=namespace)
            return None
        
        return self.k8s_client.get_replica_count(deployment_name, namespace, dry_run=dry_run)
    
    def get_statefulset_replicas(
        self,
        statefulset_name: str,
        namespace: Optional[str] = None,
        dry_run: bool = False
    ) -> Optional[int]:
        """
        Get replica count for a StatefulSet.
        
        Args:
            statefulset_name: StatefulSet name
            namespace: Namespace
            dry_run: If True, log but don't execute
            
        Returns:
            Replica count or None
        """
        if not self.k8s_client or not self.k8s_client.is_available():
            return None
        
        if dry_run:
            check_dry_run(dry_run, "get_statefulset_replicas", statefulset=statefulset_name, namespace=namespace)
            return None
        
        return self.k8s_client.get_statefulset_replicas(statefulset_name, namespace, dry_run=dry_run)
    
    def get_cluster_info(
        self,
        namespace: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Get cluster information (replicas, shards).
        
        Args:
            namespace: Namespace
            dry_run: If True, log but don't execute
            
        Returns:
            Cluster info dictionary
        """
        if not self.k8s_client or not self.k8s_client.is_available():
            return {}
        
        if dry_run:
            check_dry_run(dry_run, "get_cluster_info", namespace=namespace)
            return {}
        
        # This would need to query ClickHouseInstallation CRD or similar
        # For now, return empty dict
        logger.warning("get_cluster_info not fully implemented - requires CRD access")
        return {}

