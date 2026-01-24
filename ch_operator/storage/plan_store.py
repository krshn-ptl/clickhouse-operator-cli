"""Plan storage for maintaining plan history."""

import os
import json
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class PlanStore:
    """Store and manage execution plans."""
    
    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize plan store.
        
        Args:
            base_path: Base path for plan storage (default: ~/.ch-operator/plans)
        """
        if base_path is None:
            base_path = os.path.expanduser("~/.ch-operator/plans")
        
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def save_plan(self, setup: str, plan: Dict[str, Any]) -> str:
        """
        Save a plan to disk.
        
        Args:
            setup: Setup name
            plan: Plan dictionary
            
        Returns:
            Path to saved plan file
        """
        setup_dir = self.base_path / setup
        setup_dir.mkdir(parents=True, exist_ok=True)
        
        plan_id = plan.get('plan_id', f"plan-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        plan_file = setup_dir / f"{plan_id}.json"
        
        # Add metadata
        plan['saved_at'] = datetime.now().isoformat()
        plan['setup'] = setup
        
        with open(plan_file, 'w') as f:
            json.dump(plan, f, indent=2, default=str)
        
        logger.info(f"Saved plan {plan_id} for setup {setup}")
        return str(plan_file)
    
    def load_plan(self, setup: str, plan_id: str) -> Optional[Dict[str, Any]]:
        """
        Load a plan from disk.
        
        Args:
            setup: Setup name
            plan_id: Plan ID
            
        Returns:
            Plan dictionary or None if not found
        """
        plan_file = self.base_path / setup / f"{plan_id}.json"
        
        if not plan_file.exists():
            return None
        
        try:
            with open(plan_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load plan {plan_id}: {e}")
            return None
    
    def list_plans(self, setup: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        List plans for a setup.
        
        Args:
            setup: Setup name
            limit: Maximum number of plans to return
            
        Returns:
            List of plan metadata dictionaries
        """
        setup_dir = self.base_path / setup
        
        if not setup_dir.exists():
            return []
        
        plans = []
        for plan_file in sorted(setup_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                with open(plan_file, 'r') as f:
                    plan = json.load(f)
                    plans.append({
                        "plan_id": plan.get('plan_id', plan_file.stem),
                        "operation": plan.get('operation'),
                        "generated_at": plan.get('generated_at'),
                        "saved_at": plan.get('saved_at'),
                        "status": plan.get('status', 'pending'),
                        "steps_count": len(plan.get('steps', []))
                    })
            except Exception as e:
                logger.warning(f"Failed to read plan file {plan_file}: {e}")
        
        return plans[:limit]
    
    def update_plan_status(self, setup: str, plan_id: str, status: str, execution_result: Optional[Dict[str, Any]] = None) -> None:
        """
        Update plan status and execution result.
        
        Args:
            setup: Setup name
            plan_id: Plan ID
            status: New status (pending, applied, failed, cancelled)
            execution_result: Execution result dictionary
        """
        plan = self.load_plan(setup, plan_id)
        if not plan:
            logger.warning(f"Plan {plan_id} not found for status update")
            return
        
        plan['status'] = status
        plan['updated_at'] = datetime.now().isoformat()
        
        if execution_result:
            plan['execution_result'] = execution_result
        
        self.save_plan(setup, plan)
        logger.info(f"Updated plan {plan_id} status to {status}")
    
    def get_latest_plan(self, setup: str) -> Optional[Dict[str, Any]]:
        """
        Get the latest plan for a setup.
        
        Args:
            setup: Setup name
            
        Returns:
            Latest plan dictionary or None
        """
        plans = self.list_plans(setup, limit=1)
        if not plans:
            return None
        
        return self.load_plan(setup, plans[0]['plan_id'])

