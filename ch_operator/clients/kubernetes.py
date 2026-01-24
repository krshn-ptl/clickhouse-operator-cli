"""Kubernetes client for conditional ConfigMap updates and state reading."""

import logging
from typing import Optional, Dict, Any
from kubernetes import client, config
from kubernetes.client.rest import ApiException

from ch_operator.config import KubernetesConfig
from ch_operator.common.errors import KubernetesError
from ch_operator.common.retry import retry_kubernetes_operation
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class KubernetesClient:
    """Kubernetes client for managing ConfigMaps and reading state."""
    
    def __init__(self, k8s_config: Optional[KubernetesConfig]):
        """
        Initialize Kubernetes client.
        
        Args:
            k8s_config: Kubernetes configuration (None if not using Kubernetes)
        """
        self.config = k8s_config
        self._core_v1: Optional[client.CoreV1Api] = None
        self._apps_v1: Optional[client.AppsV1Api] = None
        
        if k8s_config:
            self._initialize_client()
    
    def _initialize_client(self) -> None:
        """Initialize Kubernetes API client."""
        try:
            if self.config.in_cluster:
                config.load_incluster_config()
            else:
                config.load_kube_config(config_file=self.config.kubeconfig)
            
            self._core_v1 = client.CoreV1Api()
            self._apps_v1 = client.AppsV1Api()
            logger.info("Kubernetes client initialized")
        except Exception as e:
            raise KubernetesError(f"Failed to initialize Kubernetes client: {e}")
    
    def is_available(self) -> bool:
        """Check if Kubernetes client is available."""
        return self.config is not None and self._core_v1 is not None
    
    @retry_kubernetes_operation()
    def get_configmap(self, name: str, namespace: Optional[str] = None, dry_run: bool = False) -> Optional[Dict[str, Any]]:
        """
        Get ConfigMap.
        
        Args:
            name: ConfigMap name
            namespace: Namespace (uses config namespace if not provided)
            dry_run: If True, log but don't execute
            
        Returns:
            ConfigMap data or None
        """
        if not self.is_available():
            return None
        
        if dry_run:
            check_dry_run(dry_run, "get_configmap", name=name, namespace=namespace or self.config.namespace)
            return None
        
        namespace = namespace or self.config.namespace
        
        try:
            cm = self._core_v1.read_namespaced_config_map(name, namespace)
            return {
                "name": cm.metadata.name,
                "namespace": cm.metadata.namespace,
                "data": cm.data or {}
            }
        except ApiException as e:
            if e.status == 404:
                return None
            raise KubernetesError(f"Failed to get ConfigMap: {e}")
    
    @retry_kubernetes_operation()
    def update_configmap(self, name: str, data: Dict[str, str], namespace: Optional[str] = None, dry_run: bool = False) -> None:
        """
        Update ConfigMap.
        
        Args:
            name: ConfigMap name
            data: ConfigMap data
            namespace: Namespace (uses config namespace if not provided)
            dry_run: If True, log but don't execute
        """
        if not self.is_available():
            logger.warning("Kubernetes client not available, skipping ConfigMap update")
            return
        
        if dry_run:
            check_dry_run(dry_run, "update_configmap", name=name, namespace=namespace or self.config.namespace, data_keys=list(data.keys()))
            return
        
        namespace = namespace or self.config.namespace
        
        try:
            # Get existing ConfigMap
            cm = self._core_v1.read_namespaced_config_map(name, namespace)
            
            # Update data
            if cm.data is None:
                cm.data = {}
            cm.data.update(data)
            
            # Update ConfigMap
            self._core_v1.patch_namespaced_config_map(name, namespace, cm)
            logger.info(f"Updated ConfigMap {name} in namespace {namespace}")
        except ApiException as e:
            if e.status == 404:
                # Create if doesn't exist
                self._create_configmap(name, data, namespace)
            else:
                raise KubernetesError(f"Failed to update ConfigMap: {e}")
    
    def _create_configmap(self, name: str, data: Dict[str, str], namespace: str) -> None:
        """Create a new ConfigMap."""
        cm = client.V1ConfigMap(
            metadata=client.V1ObjectMeta(name=name, namespace=namespace),
            data=data
        )
        self._core_v1.create_namespaced_config_map(namespace, cm)
        logger.info(f"Created ConfigMap {name} in namespace {namespace}")
    
    @retry_kubernetes_operation()
    def get_replica_count(self, deployment_name: str, namespace: Optional[str] = None, dry_run: bool = False) -> Optional[int]:
        """
        Get replica count for a deployment.
        
        Args:
            deployment_name: Deployment name
            namespace: Namespace (uses config namespace if not provided)
            dry_run: If True, log but don't execute
            
        Returns:
            Replica count or None
        """
        if not self.is_available():
            return None
        
        if dry_run:
            check_dry_run(dry_run, "get_replica_count", deployment=deployment_name, namespace=namespace or self.config.namespace)
            return None
        
        namespace = namespace or self.config.namespace
        
        try:
            deployment = self._apps_v1.read_namespaced_deployment(deployment_name, namespace)
            return deployment.spec.replicas
        except ApiException as e:
            if e.status == 404:
                return None
            raise KubernetesError(f"Failed to get replica count: {e}")
    
    @retry_kubernetes_operation()
    def get_statefulset_replicas(self, statefulset_name: str, namespace: Optional[str] = None, dry_run: bool = False) -> Optional[int]:
        """
        Get replica count for a StatefulSet.
        
        Args:
            statefulset_name: StatefulSet name
            namespace: Namespace (uses config namespace if not provided)
            dry_run: If True, log but don't execute
            
        Returns:
            Replica count or None
        """
        if not self.is_available():
            return None
        
        if dry_run:
            check_dry_run(dry_run, "get_statefulset_replicas", statefulset=statefulset_name, namespace=namespace or self.config.namespace)
            return None
        
        namespace = namespace or self.config.namespace
        
        try:
            statefulset = self._apps_v1.read_namespaced_stateful_set(statefulset_name, namespace)
            return statefulset.spec.replicas
        except ApiException as e:
            if e.status == 404:
                return None
            raise KubernetesError(f"Failed to get StatefulSet replicas: {e}")

