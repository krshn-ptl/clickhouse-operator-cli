"""Plan validator for validating execution plans before application."""

import logging
from typing import List, Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.errors import PlanValidationError

logger = logging.getLogger(__name__)


class PlanValidator:
    """Validate execution plans."""
    
    def __init__(self, client: Optional[ClickHouseClient] = None):
        """
        Initialize plan validator.
        
        Args:
            client: ClickHouse client for validation checks
        """
        self.client = client
    
    def validate(self, plan: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
        """
        Validate an execution plan.
        
        Args:
            plan: Plan dictionary
            dry_run: If True, skip actual validation
            
        Returns:
            Validation result with errors and warnings
        """
        if dry_run:
            logger.info("[DRY-RUN] Would validate plan")
            return {"valid": True, "errors": [], "warnings": []}
        
        errors = []
        warnings = []
        
        # Validate plan structure
        if not plan.get('plan_id'):
            errors.append("Plan missing plan_id")
        if not plan.get('steps'):
            errors.append("Plan has no steps")
        
        # Validate dependencies
        dep_errors = self._validate_dependencies(plan.get('steps', []))
        errors.extend(dep_errors)
        
        # Validate SQL syntax (basic check)
        sql_errors = self._validate_sql(plan.get('steps', []))
        errors.extend(sql_errors)
        
        # Validate object existence for modifications
        if self.client:
            existence_errors = self._validate_object_existence(plan.get('steps', []))
            errors.extend(existence_errors)
        
        # Check for high-risk operations
        high_risk_warnings = self._check_high_risk_operations(plan.get('steps', []))
        warnings.extend(high_risk_warnings)
        
        valid = len(errors) == 0
        
        result = {
            "valid": valid,
            "errors": errors,
            "warnings": warnings
        }
        
        if not valid:
            logger.warning(f"Plan validation failed with {len(errors)} errors")
        else:
            logger.info(f"Plan validation passed with {len(warnings)} warnings")
        
        return result
    
    def _validate_dependencies(self, steps: List[Dict[str, Any]]) -> List[str]:
        """Validate that all dependencies are satisfied."""
        errors = []
        step_ids = {step['step_id'] for step in steps}
        
        for step in steps:
            deps = step.get('dependencies', [])
            for dep_id in deps:
                if dep_id not in step_ids:
                    errors.append(f"Step {step['step_id']} has invalid dependency {dep_id}")
                elif dep_id >= step['step_id']:
                    errors.append(f"Step {step['step_id']} depends on future step {dep_id}")
        
        return errors
    
    def _validate_sql(self, steps: List[Dict[str, Any]]) -> List[str]:
        """Basic SQL syntax validation."""
        errors = []
        
        for step in steps:
            sql = step.get('sql', '')
            if not sql:
                errors.append(f"Step {step['step_id']} has no SQL")
                continue
            
            # Basic checks
            if step['operation'].startswith('CREATE') and 'CREATE' not in sql.upper():
                errors.append(f"Step {step['step_id']} CREATE operation missing CREATE keyword")
            elif step['operation'].startswith('DROP') and 'DROP' not in sql.upper():
                errors.append(f"Step {step['step_id']} DROP operation missing DROP keyword")
            elif step['operation'].startswith('ALTER') and 'ALTER' not in sql.upper():
                errors.append(f"Step {step['step_id']} ALTER operation missing ALTER keyword")
        
        return errors
    
    def _validate_object_existence(self, steps: List[Dict[str, Any]]) -> List[str]:
        """Validate that objects exist for modification operations."""
        errors = []
        
        if not self.client:
            return errors
        
        for step in steps:
            operation = step['operation']
            target = step['target']
            
            # For ALTER/DROP operations, check if object exists
            if operation.startswith('ALTER') or operation.startswith('DROP'):
                if '.' in target:
                    db_name, obj_name = target.split('.', 1)
                    try:
                        if operation.startswith('TABLE') or operation.startswith('VIEW'):
                            tables = self.client.get_tables(db_name, dry_run=False)
                            if obj_name not in tables:
                                errors.append(f"Step {step['step_id']}: Object {target} does not exist")
                        elif operation.startswith('USER'):
                            users = self.client.get_users(dry_run=False)
                            if obj_name not in users:
                                errors.append(f"Step {step['step_id']}: User {target} does not exist")
                    except Exception as e:
                        warnings.append(f"Step {step['step_id']}: Could not verify object existence: {e}")
        
        return errors
    
    def _check_high_risk_operations(self, steps: List[Dict[str, Any]]) -> List[str]:
        """Check for high-risk operations and generate warnings."""
        warnings = []
        
        for step in steps:
            if step.get('risk_level') == 'high':
                warnings.append(
                    f"Step {step['step_id']} ({step['operation']} on {step['target']}) is high risk"
                )
        
        # Check for multiple DROP operations
        drop_steps = [s for s in steps if s['operation'].startswith('DROP')]
        if len(drop_steps) > 5:
            warnings.append(f"Plan contains {len(drop_steps)} DROP operations - review carefully")
        
        return warnings

