"""Migration engine for orchestrating schema migrations using plan workflow."""

import logging
from typing import Optional, Dict, Any

from ch_operator.config import SetupConfig
from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.clients.kubernetes import KubernetesClient
from ch_operator.schema.parser import SchemaParser
from ch_operator.schema.comparator import SchemaComparator
from ch_operator.schema.generator import DDLGenerator
from ch_operator.migrations.planner import PlanGenerator
from ch_operator.migrations.validator import PlanValidator
from ch_operator.migrations.applier import PlanApplier
from ch_operator.storage.plan_store import PlanStore
from ch_operator.storage.schema_store import SchemaStore
from ch_operator.common.errors import MigrationError

logger = logging.getLogger(__name__)


class MigrationEngine:
    """Main orchestration for schema migrations."""
    
    def __init__(self, setup_config: SetupConfig):
        """
        Initialize migration engine.
        
        Args:
            setup_config: Setup configuration
        """
        self.config = setup_config
        
        # Initialize clients
        self.ch_client = ClickHouseClient(setup_config.clickhouse)
        self.k8s_client = KubernetesClient(setup_config.kubernetes) if setup_config.kubernetes else None
        
        # Initialize components
        self.parser = SchemaParser()
        self.comparator = SchemaComparator(self.ch_client)
        
        use_on_cluster = setup_config.cluster.use_on_cluster if setup_config.cluster else False
        cluster_name = setup_config.cluster.name if setup_config.cluster else None
        
        self.ddl_generator = DDLGenerator(use_on_cluster, cluster_name)
        self.plan_generator = PlanGenerator(self.ddl_generator)
        self.plan_validator = PlanValidator(self.ch_client)
        self.plan_applier = PlanApplier(self.ch_client)
        
        # Initialize storage
        self.plan_store = PlanStore()
        self.schema_store = SchemaStore()
    
    def migrate(
        self,
        ddl_file_path: str,
        password_map: Optional[Dict[str, str]] = None,
        dry_run: bool = False,
        auto_approve: bool = False
    ) -> Dict[str, Any]:
        """
        Execute schema migration workflow: plan → validate → apply.
        
        Args:
            ddl_file_path: Path to DDL file
            password_map: Map of user names to passwords
            dry_run: If True, don't execute changes
            auto_approve: If True, skip validation approval
            
        Returns:
            Migration result
        """
        try:
            # 1. Parse file schema
            logger.info(f"Parsing DDL file: {ddl_file_path}")
            use_on_cluster = self.config.cluster.use_on_cluster if self.config.cluster else False
            cluster_name = self.config.cluster.name if self.config.cluster else None
            
            file_schema = self.parser.parse_ddl_file(ddl_file_path, use_on_cluster, cluster_name)
            
            # 2. Fetch live schema
            logger.info("Fetching live schema from ClickHouse")
            live_schema = self.comparator.fetch_live_schema(
                self.ch_client,
                use_on_cluster,
                cluster_name,
                dry_run=dry_run
            )
            
            # 3. Compare schemas
            logger.info("Comparing schemas")
            schema_diff = self.comparator.compare(file_schema, live_schema)
            
            if not schema_diff.has_changes():
                logger.info("No schema changes detected")
                return {
                    "status": "no_changes",
                    "message": "Schema is up to date"
                }
            
            # 4. Generate plan
            logger.info("Generating migration plan")
            plan = self.plan_generator.generate_plan(
                schema_diff,
                self.config.name,
                operation="schema_migrate",
                password_map=password_map
            )
            
            # Save plan
            plan_path = self.plan_store.save_plan(self.config.name, plan)
            logger.info(f"Plan saved: {plan_path}")
            
            # 5. Validate plan
            logger.info("Validating plan")
            validation_result = self.plan_validator.validate(plan, dry_run=dry_run)
            
            if not validation_result['valid']:
                error_msg = f"Plan validation failed: {validation_result['errors']}"
                logger.error(error_msg)
                raise MigrationError(error_msg)
            
            if validation_result['warnings']:
                logger.warning(f"Plan validation warnings: {validation_result['warnings']}")
            
            # 6. Apply plan (if not dry-run and approved)
            if dry_run:
                logger.info("[DRY-RUN] Would apply plan")
                execution_result = {"status": "dry_run", "steps_executed": 0}
            elif auto_approve or self._should_apply(plan, validation_result):
                logger.info("Applying plan")
                execution_result = self.plan_applier.apply(plan, dry_run=dry_run)
                
                # Update plan status
                self.plan_store.update_plan_status(
                    self.config.name,
                    plan['plan_id'],
                    execution_result['status'],
                    execution_result
                )
            else:
                logger.info("Plan not applied (requires approval)")
                execution_result = {"status": "pending_approval"}
            
            # 7. Update ConfigMap if configured (OSS only)
            if (not dry_run and 
                self.k8s_client and 
                self.k8s_client.is_available() and
                self.config.kubernetes):
                self._update_configmap_if_needed(ddl_file_path, dry_run)
            
            # 8. Save schema version
            if not dry_run and execution_result.get('status') == 'success':
                self.schema_store.save_schema(self.config.name, file_schema)
            
            return {
                "status": execution_result.get('status', 'pending'),
                "plan_id": plan['plan_id'],
                "plan_path": plan_path,
                "validation": validation_result,
                "execution": execution_result
            }
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            raise MigrationError(f"Migration failed: {e}") from e
    
    def _should_apply(self, plan: Dict[str, Any], validation_result: Dict[str, Any]) -> bool:
        """Determine if plan should be applied (simplified - would check risk, etc.)."""
        # In real implementation, would check:
        # - Overall risk level
        # - User approval
        # - Safety checks
        summary = plan.get('summary', {})
        overall_risk = summary.get('overall_risk', 'low')
        
        # Auto-approve low-risk plans
        if overall_risk == 'low' and len(validation_result.get('errors', [])) == 0:
            return True
        
        # Require approval for medium/high risk
        return False
    
    def _update_configmap_if_needed(self, ddl_file_path: str, dry_run: bool = False) -> None:
        """Update Kubernetes ConfigMap if configured."""
        if not self.config.kubernetes:
            return
        
        try:
            # Read DDL file
            with open(ddl_file_path, 'r') as f:
                ddl_content = f.read()
            
            # Update ConfigMap
            self.k8s_client.update_configmap(
                self.config.kubernetes.configmap,
                {"cluster-init.sql": ddl_content},
                self.config.kubernetes.namespace,
                dry_run=dry_run
            )
            logger.info("Updated Kubernetes ConfigMap")
        except Exception as e:
            logger.warning(f"Failed to update ConfigMap: {e}")

