"""Input validation using Pydantic models."""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator, model_validator


class SetupConfigValidation(BaseModel):
    """Validation model for setup configuration."""
    
    name: str = Field(..., description="Setup name")
    clickhouse: Dict[str, Any] = Field(..., description="ClickHouse connection config")
    cluster: Optional[Dict[str, Any]] = Field(None, description="Cluster configuration")
    schema_config: Optional[Dict[str, Any]] = Field(None, alias="schema", description="Schema configuration")
    kubernetes: Optional[Dict[str, Any]] = Field(None, description="Kubernetes configuration")
    settings: Optional[Dict[str, Any]] = Field(None, description="Settings management config")
    scaling: Optional[Dict[str, Any]] = Field(None, description="Scaling configuration")
    
    @field_validator('clickhouse')
    @classmethod
    def validate_clickhouse(cls, v):
        """Validate ClickHouse configuration."""
        required_fields = ['host', 'port', 'user']
        for field in required_fields:
            if field not in v:
                raise ValueError(f"ClickHouse config missing required field: {field}")
        return v
    
    @model_validator(mode='after')
    def validate_setup_type(self):
        """Validate setup type consistency."""
        clickhouse = self.clickhouse
        kubernetes = self.kubernetes
        cluster = self.cluster or {}
        
        # Validate connection_type
        connection_type = clickhouse.get('connection_type', 'direct')
        if connection_type not in ['kubernetes_service', 'remote', 'direct']:
            raise ValueError(f"Invalid connection_type: {connection_type}")
        
        # If kubernetes_service, kubernetes config should be present
        if connection_type == 'kubernetes_service' and not kubernetes:
            raise ValueError("kubernetes_service connection_type requires kubernetes config")
        
        # If use_on_cluster, cluster config should have name
        if cluster.get('use_on_cluster') and not cluster.get('name'):
            raise ValueError("use_on_cluster requires cluster.name")
        
        return self


class PlanValidation(BaseModel):
    """Validation model for execution plans."""
    
    plan_id: str
    setup: str
    operation: str
    steps: List[Dict[str, Any]]
    summary: Optional[Dict[str, Any]] = None
    
    @field_validator('operation')
    @classmethod
    def validate_operation(cls, v):
        """Validate operation type."""
        valid_operations = [
            'schema_migrate',
            'scale',
            'backup',
            'restore',
            'partition',
            'user',
            'failover'
        ]
        if v not in valid_operations:
            raise ValueError(f"Invalid operation: {v}")
        return v


def validate_setup_config(config: Dict[str, Any]) -> SetupConfigValidation:
    """Validate setup configuration."""
    return SetupConfigValidation(**config)


def validate_plan(plan: Dict[str, Any]) -> PlanValidation:
    """Validate execution plan."""
    return PlanValidation(**plan)

