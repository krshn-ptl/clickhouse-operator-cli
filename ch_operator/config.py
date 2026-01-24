"""Unified configuration management with YAML loading and validation."""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field, validator

from ch_operator.common.errors import ConfigurationError
from ch_operator.common.validation import validate_setup_config


class ClickHouseConfig(BaseModel):
    """ClickHouse connection configuration."""
    host: str
    port: int = 8123
    user: str
    password: Optional[str] = None
    secure: bool = False
    connection_type: str = Field(default="direct", description="kubernetes_service, remote, or direct")
    database: Optional[str] = None
    
    @validator('connection_type')
    def validate_connection_type(cls, v):
        """Validate connection type."""
        if v not in ['kubernetes_service', 'remote', 'direct']:
            raise ValueError(f"Invalid connection_type: {v}")
        return v


class KubernetesConfig(BaseModel):
    """Kubernetes configuration (optional)."""
    namespace: str
    configmap: str
    in_cluster: bool = True
    kubeconfig: Optional[str] = None


class ClusterConfig(BaseModel):
    """Cluster configuration."""
    name: Optional[str] = None
    use_on_cluster: bool = Field(default=False, description="Whether to use ON CLUSTER in DDL")
    engine_type: Optional[str] = Field(default=None, description="Default engine type (per-table overrides)")


class SchemaConfig(BaseModel):
    """Schema configuration."""
    ddl_file: str = Field(..., description="Path to DDL file")
    version_store: Optional[str] = Field(None, description="Path to version store")


class SettingsConfig(BaseModel):
    """Settings management configuration."""
    managed: bool = Field(default=True, description="Whether to manage table settings")
    update_on_scale: bool = Field(default=True, description="Update settings when scaling")


class ScalingConfig(BaseModel):
    """Scaling configuration."""
    supported: bool = Field(default=True, description="Whether scaling is supported")
    kubernetes_managed: bool = Field(default=True, description="Whether to use Kubernetes for scaling")


class SetupConfig(BaseModel):
    """Complete setup configuration."""
    name: str
    clickhouse: ClickHouseConfig
    kubernetes: Optional[KubernetesConfig] = None
    cluster: ClusterConfig = Field(default_factory=ClusterConfig)
    schema: SchemaConfig
    settings: SettingsConfig = Field(default_factory=SettingsConfig)
    scaling: ScalingConfig = Field(default_factory=ScalingConfig)
    backup: Optional[Dict[str, Any]] = None
    monitoring: Optional[Dict[str, Any]] = None


class GlobalConfig(BaseModel):
    """Global configuration."""
    logging: Dict[str, Any] = Field(default_factory=lambda: {
        "level": "INFO",
        "format": "json",
        "file": "~/.ch-operator/logs/ch-operator.log"
    })
    output: Dict[str, Any] = Field(default_factory=lambda: {
        "format": "table",
        "color": True
    })
    retry: Dict[str, Any] = Field(default_factory=lambda: {
        "max_attempts": 3,
        "backoff": "exponential",
        "jitter": True
    })
    timeouts: Dict[str, int] = Field(default_factory=lambda: {
        "clickhouse": 30,
        "kubernetes": 30,
        "aws": 30
    })


class ConfigManager:
    """Manages configuration loading and validation."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize config manager.
        
        Args:
            config_path: Path to config file (default: ~/.ch-operator/config.yaml)
        """
        if config_path is None:
            config_path = os.path.expanduser("~/.ch-operator/config.yaml")
        
        self.config_path = Path(config_path)
        self.config_dir = self.config_path.parent
        self._config: Optional[Dict[str, Any]] = None
        self._global_config: Optional[GlobalConfig] = None
    
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        if not self.config_path.exists():
            return {"setups": {}}
        
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f) or {}
            self._config = config
            return config
        except yaml.YAMLError as e:
            raise ConfigurationError(f"Failed to parse config file: {e}")
        except Exception as e:
            raise ConfigurationError(f"Failed to load config file: {e}")
    
    def save_config(self, config: Dict[str, Any]) -> None:
        """Save configuration to file."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(self.config_path, 'w') as f:
                yaml.dump(config, f, default_flow_style=False, sort_keys=False)
            self._config = config
        except Exception as e:
            raise ConfigurationError(f"Failed to save config file: {e}")
    
    def get_setup(self, setup_name: str) -> SetupConfig:
        """Get setup configuration by name."""
        config = self.load_config()
        setups = config.get("setups", {})
        
        if setup_name not in setups:
            raise ConfigurationError(f"Setup '{setup_name}' not found")
        
        setup_data = setups[setup_name]
        setup_data['name'] = setup_name
        
        # Validate and create SetupConfig
        try:
            return SetupConfig(**setup_data)
        except Exception as e:
            raise ConfigurationError(f"Invalid setup configuration: {e}")
    
    def list_setups(self) -> List[str]:
        """List all setup names."""
        config = self.load_config()
        return list(config.get("setups", {}).keys())
    
    def add_setup(self, setup_name: str, setup_config: Dict[str, Any]) -> None:
        """Add a new setup configuration."""
        config = self.load_config()
        
        if "setups" not in config:
            config["setups"] = {}
        
        # Validate setup config
        setup_config['name'] = setup_name
        try:
            SetupConfig(**setup_config)
        except Exception as e:
            raise ConfigurationError(f"Invalid setup configuration: {e}")
        
        config["setups"][setup_name] = setup_config
        self.save_config(config)
    
    def remove_setup(self, setup_name: str) -> None:
        """Remove a setup configuration."""
        config = self.load_config()
        
        if setup_name not in config.get("setups", {}):
            raise ConfigurationError(f"Setup '{setup_name}' not found")
        
        del config["setups"][setup_name]
        self.save_config(config)
    
    def get_global_config(self) -> GlobalConfig:
        """Get global configuration."""
        if self._global_config is None:
            config = self.load_config()
            global_data = config.get("global", {})
            self._global_config = GlobalConfig(**global_data)
        return self._global_config
    
    def get_active_setup(self) -> Optional[str]:
        """Get currently active setup name."""
        config = self.load_config()
        return config.get("active_setup")
    
    def set_active_setup(self, setup_name: str) -> None:
        """Set active setup."""
        config = self.load_config()
        config["active_setup"] = setup_name
        self.save_config(config)

