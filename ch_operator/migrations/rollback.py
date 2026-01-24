"""Rollback support for migrations using plan history."""

import logging
from datetime import datetime
from typing import Optional, Dict, Any, List

from ch_operator.storage.plan_store import PlanStore
from ch_operator.storage.schema_store import SchemaStore
from ch_operator.schema.comparator import SchemaComparator
from ch_operator.schema.generator import DDLGenerator
from ch_operator.migrations.planner import PlanGenerator
from ch_operator.migrations.applier import PlanApplier
from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.errors import MigrationError

logger = logging.getLogger(__name__)


class MigrationRollback:
    """Handle migration rollback using plan history."""
    
    def __init__(
        self,
        client: ClickHouseClient,
        plan_store: PlanStore,
        schema_store: SchemaStore
    ):
        """
        Initialize migration rollback.
        
        Args:
            client: ClickHouse client
            plan_store: Plan store instance
            schema_store: Schema store instance
        """
        self.client = client
        self.plan_store = plan_store
        self.schema_store = schema_store
        self.comparator = SchemaComparator(client)
        self.applier = PlanApplier(client)
    
    def rollback(
        self,
        setup: str,
        plan_id: Optional[str] = None,
        to_version: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Rollback to a previous schema version.
        
        Args:
            setup: Setup name
            plan_id: Plan ID to rollback (rolls back that specific plan)
            to_version: Schema version to rollback to
            dry_run: If True, log but don't execute
            
        Returns:
            Rollback result
        """
        if plan_id:
            return self._rollback_plan(setup, plan_id, dry_run)
        elif to_version:
            return self._rollback_to_version(setup, to_version, dry_run)
        else:
            # Rollback latest plan
            latest_plan = self.plan_store.get_latest_plan(setup)
            if not latest_plan:
                raise MigrationError(f"No plans found for setup {setup}")
            return self._rollback_plan(setup, latest_plan['plan_id'], dry_run)
    
    def _rollback_plan(
        self,
        setup: str,
        plan_id: str,
        dry_run: bool
    ) -> Dict[str, Any]:
        """Rollback a specific plan."""
        plan = self.plan_store.load_plan(setup, plan_id)
        if not plan:
            raise MigrationError(f"Plan {plan_id} not found")
        
        if plan.get('status') != 'success':
            raise MigrationError(f"Plan {plan_id} was not successfully applied, cannot rollback")
        
        execution_result = plan.get('execution_result', {})
        executed_steps = execution_result.get('executed_step_ids', [])
        
        if not executed_steps:
            logger.info(f"No executed steps to rollback for plan {plan_id}")
            return {"status": "no_changes", "message": "No steps to rollback"}
        
        # Generate reverse plan
        reverse_plan = self._generate_reverse_plan(plan, executed_steps)
        
        if dry_run:
            logger.info("[DRY-RUN] Would rollback plan")
            return {"status": "dry_run", "reverse_plan": reverse_plan}
        
        # Apply reverse plan
        rollback_result = self.applier.apply(reverse_plan, dry_run=dry_run)
        
        # Update plan status
        self.plan_store.update_plan_status(setup, plan_id, "rolled_back", rollback_result)
        
        return {
            "status": rollback_result.get('status'),
            "plan_id": plan_id,
            "rollback_result": rollback_result
        }
    
    def _rollback_to_version(
        self,
        setup: str,
        version: str,
        dry_run: bool
    ) -> Dict[str, Any]:
        """Rollback to a specific schema version."""
        target_schema = self.schema_store.load_schema(setup, version)
        if not target_schema:
            raise MigrationError(f"Schema version {version} not found")
        
        # Get current live schema
        use_on_cluster = False  # Would get from config
        cluster_name = None
        live_schema = self.comparator.fetch_live_schema(
            self.client,
            use_on_cluster,
            cluster_name,
            dry_run=dry_run
        )
        
        # Compare to generate rollback plan
        schema_diff = self.comparator.compare(target_schema, live_schema)
        
        # Generate rollback plan
        ddl_generator = DDLGenerator(use_on_cluster, cluster_name)
        plan_generator = PlanGenerator(ddl_generator)
        
        rollback_plan = plan_generator.generate_plan(
            schema_diff,
            setup,
            operation="rollback"
        )
        
        if dry_run:
            logger.info("[DRY-RUN] Would rollback to version")
            return {"status": "dry_run", "plan": rollback_plan}
        
        # Apply rollback plan
        rollback_result = self.applier.apply(rollback_plan, dry_run=dry_run)
        
        return {
            "status": rollback_result.get('status'),
            "target_version": version,
            "rollback_result": rollback_result
        }
    
    def _generate_reverse_plan(
        self,
        plan: Dict[str, Any],
        executed_steps: List[int]
    ) -> Dict[str, Any]:
        """Generate reverse plan from executed steps."""
        # Create reverse steps
        reverse_steps = []
        step_id = 1
        
        # Get executed steps in reverse order
        executed_steps_data = [
            s for s in plan.get('steps', []) if s['step_id'] in executed_steps
        ]
        executed_steps_data.reverse()
        
        for step in executed_steps_data:
            operation = step['operation']
            
            # Generate reverse operation
            if operation.startswith('CREATE'):
                reverse_op = operation.replace('CREATE', 'DROP')
                reverse_sql = step['sql'].replace('CREATE', 'DROP').replace('IF NOT EXISTS', 'IF EXISTS')
            elif operation.startswith('DROP'):
                # Cannot reverse DROP without original definition
                logger.warning(f"Cannot reverse DROP operation for step {step['step_id']}")
                continue
            elif operation.startswith('ALTER'):
                # Cannot automatically reverse ALTER
                logger.warning(f"Cannot automatically reverse ALTER operation for step {step['step_id']}")
                continue
            else:
                continue
            
            reverse_steps.append({
                "step_id": step_id,
                "operation": reverse_op,
                "target": step['target'],
                "sql": reverse_sql,
                "type": "destructive",
                "dependencies": []
            })
            step_id += 1
        
        return {
            "plan_id": f"rollback-{plan['plan_id']}",
            "setup": plan['setup'],
            "operation": "rollback",
            "steps": reverse_steps,
            "summary": {
                "total_steps": len(reverse_steps)
            }
        }

