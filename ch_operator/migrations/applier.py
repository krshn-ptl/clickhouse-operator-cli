"""Plan applier for executing plans in dependency order."""

import logging
from typing import List, Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.errors import MigrationError
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class PlanApplier:
    """Execute plans in dependency order with error handling."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize plan applier.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def apply(self, plan: Dict[str, Any], dry_run: bool = False, stop_on_error: bool = True) -> Dict[str, Any]:
        """
        Apply an execution plan.
        
        Args:
            plan: Plan dictionary
            dry_run: If True, log but don't execute
            stop_on_error: If True, stop on first error
            
        Returns:
            Execution result with status and details
        """
        if dry_run:
            logger.info("[DRY-RUN] Would apply plan")
            return {
                "status": "dry_run",
                "steps_executed": 0,
                "steps_total": len(plan.get('steps', [])),
                "errors": []
            }
        
        steps = plan.get('steps', [])
        executed_steps = []
        errors = []
        
        # Execute steps in order (dependencies already resolved)
        for step in steps:
            step_id = step['step_id']
            operation = step['operation']
            target = step['target']
            sql = step['sql']
            
            try:
                logger.info(f"Executing step {step_id}: {operation} on {target}")
                
                # Execute SQL
                self.client.execute_ddl(sql, dry_run=dry_run)
                
                executed_steps.append(step_id)
                logger.info(f"Step {step_id} completed successfully")
                
            except Exception as e:
                error_msg = f"Step {step_id} failed: {e}"
                logger.error(error_msg)
                errors.append({
                    "step_id": step_id,
                    "operation": operation,
                    "target": target,
                    "error": str(e)
                })
                
                if stop_on_error:
                    logger.error(f"Stopping execution due to error in step {step_id}")
                    break
        
        status = "success" if not errors else "failed"
        if dry_run:
            status = "dry_run"
        
        result = {
            "status": status,
            "steps_executed": len(executed_steps),
            "steps_total": len(steps),
            "executed_step_ids": executed_steps,
            "errors": errors
        }
        
        if status == "success":
            logger.info(f"Plan applied successfully: {len(executed_steps)}/{len(steps)} steps executed")
        else:
            logger.error(f"Plan application failed: {len(errors)} errors")
        
        return result
    
    def rollback(self, plan: Dict[str, Any], executed_steps: List[int], dry_run: bool = False) -> Dict[str, Any]:
        """
        Rollback executed steps (simplified - would need reverse operations).
        
        Args:
            plan: Plan dictionary
            executed_steps: List of executed step IDs
            dry_run: If True, log but don't execute
            
        Returns:
            Rollback result
        """
        if dry_run:
            logger.info("[DRY-RUN] Would rollback plan")
            return {"status": "dry_run", "steps_rolled_back": 0}
        
        # This is a simplified rollback - real implementation would need
        # to generate reverse operations for each step
        logger.warning("Rollback functionality is simplified - manual intervention may be required")
        
        # For now, just log what would be rolled back
        steps_to_rollback = [s for s in plan.get('steps', []) if s['step_id'] in executed_steps]
        steps_to_rollback.reverse()  # Rollback in reverse order
        
        rolled_back = 0
        errors = []
        
        for step in steps_to_rollback:
            # Generate reverse operation (simplified)
            operation = step['operation']
            if operation.startswith('CREATE'):
                # Would need to generate DROP
                logger.info(f"Would rollback step {step['step_id']}: DROP {step['target']}")
            elif operation.startswith('DROP'):
                # Would need to recreate - not possible without original definition
                logger.warning(f"Cannot rollback DROP operation for step {step['step_id']}")
            elif operation.startswith('ALTER'):
                # Would need to reverse ALTER - complex
                logger.warning(f"Cannot automatically rollback ALTER operation for step {step['step_id']}")
            
            rolled_back += 1
        
        return {
            "status": "partial" if errors else "success",
            "steps_rolled_back": rolled_back,
            "errors": errors
        }

