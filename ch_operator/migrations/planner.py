"""Plan generator with dependency resolution and risk assessment."""

import logging
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

from ch_operator.schema.comparator import SchemaDiff
from ch_operator.schema.generator import DDLGenerator

logger = logging.getLogger(__name__)


class PlanGenerator:
    """Generate execution plans with dependency resolution."""
    
    def __init__(self, ddl_generator: DDLGenerator):
        """
        Initialize plan generator.
        
        Args:
            ddl_generator: DDL generator instance
        """
        self.ddl_generator = ddl_generator
    
    def generate_plan(
        self,
        schema_diff: SchemaDiff,
        setup: str,
        operation: str = "schema_migrate",
        password_map: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Generate execution plan from schema diff.
        
        Args:
            schema_diff: Schema differences
            setup: Setup name
            operation: Operation type
            password_map: Map of user names to passwords
            
        Returns:
            Plan dictionary
        """
        plan_id = f"plan-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
        
        # Generate migrations
        migrations = self.ddl_generator.generate_migrations(schema_diff, password_map)
        
        # Resolve dependencies and order steps
        steps = self._order_steps_by_dependencies(migrations)
        
        # Calculate risk levels
        for step in steps:
            step['risk_level'] = self._calculate_risk(step)
        
        # Generate summary
        summary = self._generate_summary(schema_diff, steps)
        
        plan = {
            "plan_id": plan_id,
            "setup": setup,
            "operation": operation,
            "generated_at": datetime.now().isoformat(),
            "steps": steps,
            "summary": summary,
            "status": "pending"
        }
        
        logger.info(f"Generated plan {plan_id} with {len(steps)} steps")
        return plan
    
    def _order_steps_by_dependencies(self, migrations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Order migration steps by dependencies.
        
        Order: databases → tables → materialized views → views → users → grants
        """
        ordered_steps = []
        step_id = 1
        
        # Group by operation type
        databases = [m for m in migrations if m['operation'].startswith('DATABASE')]
        tables = [m for m in migrations if m['operation'].startswith('TABLE')]
        materialized_views = [m for m in migrations if m['operation'].startswith('MATERIALIZED_VIEW')]
        views = [m for m in migrations if m['operation'].startswith('VIEW')]
        users = [m for m in migrations if m['operation'].startswith('USER')]
        grants = [m for m in migrations if m['operation'] in ['GRANT', 'REVOKE']]
        
        # Process in dependency order
        for migration in databases:
            ordered_steps.append(self._create_step(step_id, migration, []))
            step_id += 1
        
        # Tables depend on databases
        for migration in tables:
            # Extract database name from target
            target = migration['target']
            if '.' in target:
                db_name = target.split('.')[0]
                deps = [s['step_id'] for s in ordered_steps if s['target'] == db_name]
            else:
                deps = []
            ordered_steps.append(self._create_step(step_id, migration, deps))
            step_id += 1
        
        # Materialized views depend on tables
        for migration in materialized_views:
            # Extract dependencies from target table
            deps = self._find_table_dependencies(migration, ordered_steps)
            ordered_steps.append(self._create_step(step_id, migration, deps))
            step_id += 1
        
        # Views depend on tables/views
        for migration in views:
            deps = self._find_table_dependencies(migration, ordered_steps)
            ordered_steps.append(self._create_step(step_id, migration, deps))
            step_id += 1
        
        # Users (no dependencies)
        for migration in users:
            ordered_steps.append(self._create_step(step_id, migration, []))
            step_id += 1
        
        # Grants depend on users and objects
        for migration in grants:
            # Extract user name from target
            target = migration['target']
            user_name = target.split(' on ')[0] if ' on ' in target else target
            deps = [s['step_id'] for s in ordered_steps if s['target'] == user_name or user_name in s['target']]
            ordered_steps.append(self._create_step(step_id, migration, deps))
            step_id += 1
        
        return ordered_steps
    
    def _create_step(self, step_id: int, migration: Dict[str, Any], dependencies: List[int]) -> Dict[str, Any]:
        """Create a plan step from migration."""
        step = {
            "step_id": step_id,
            "operation": migration['operation'],
            "target": migration['target'],
            "sql": migration['sql'],
            "type": migration['type'],
            "dependencies": dependencies
        }
        
        if 'engine' in migration:
            step['engine'] = migration['engine']
        
        return step
    
    def _find_table_dependencies(self, migration: Dict[str, Any], existing_steps: List[Dict[str, Any]]) -> List[int]:
        """Find table dependencies for views/materialized views."""
        # Simple dependency finding - can be enhanced with SQL parsing
        deps = []
        sql = migration.get('sql', '')
        
        # Look for table references in SQL
        for step in existing_steps:
            if step['operation'].startswith('TABLE'):
                target = step['target']
                if target in sql:
                    deps.append(step['step_id'])
        
        return deps
    
    def _calculate_risk(self, step: Dict[str, Any]) -> str:
        """Calculate risk level for a step."""
        operation = step['operation']
        step_type = step['type']
        
        if step_type == 'destructive':
            return 'high'
        elif step_type == 'modification':
            return 'medium'
        elif operation == 'DROP':
            return 'high'
        elif operation.startswith('ALTER'):
            return 'medium'
        else:
            return 'low'
    
    def _generate_summary(self, schema_diff: SchemaDiff, steps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate plan summary."""
        summary = {
            "databases": {
                "create": len(schema_diff.databases.added),
                "modify": len(schema_diff.databases.modified),
                "drop": len(schema_diff.databases.removed)
            },
            "tables": {
                "create": len(schema_diff.tables.added),
                "modify": len(schema_diff.tables.modified),
                "drop": len(schema_diff.tables.removed),
                "by_engine": {}
            },
            "materialized_views": {
                "create": len(schema_diff.materialized_views.added),
                "modify": len(schema_diff.materialized_views.modified),
                "drop": len(schema_diff.materialized_views.removed)
            },
            "views": {
                "create": len(schema_diff.views.added),
                "modify": len(schema_diff.views.modified),
                "drop": len(schema_diff.views.removed)
            },
            "users": {
                "create": len(schema_diff.users.added),
                "modify": len(schema_diff.users.modified),
                "drop": len(schema_diff.users.removed)
            },
            "grants": {
                "create": len(schema_diff.grants.added),
                "revoke": len(schema_diff.grants.removed)
            },
            "total_steps": len(steps),
            "risk_distribution": {
                "low": len([s for s in steps if s['risk_level'] == 'low']),
                "medium": len([s for s in steps if s['risk_level'] == 'medium']),
                "high": len([s for s in steps if s['risk_level'] == 'high'])
            }
        }
        
        # Count engines
        for step in steps:
            if 'engine' in step:
                engine = step['engine']
                if engine not in summary['tables']['by_engine']:
                    summary['tables']['by_engine'][engine] = 0
                summary['tables']['by_engine'][engine] += 1
        
        # Calculate overall risk
        if summary['risk_distribution']['high'] > 0:
            summary['overall_risk'] = 'high'
        elif summary['risk_distribution']['medium'] > 0:
            summary['overall_risk'] = 'medium'
        else:
            summary['overall_risk'] = 'low'
        
        return summary

