"""Complete user management with plan generation."""

import logging
from typing import Dict, Any, List, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.schema.model import User, Grant
from ch_operator.schema.generator import DDLGenerator
from ch_operator.migrations.planner import PlanGenerator
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class UserManager:
    """Manage users with plan generation."""
    
    def __init__(
        self,
        client: ClickHouseClient,
        ddl_generator: DDLGenerator,
        plan_generator: PlanGenerator
    ):
        """
        Initialize user manager.
        
        Args:
            client: ClickHouse client
            ddl_generator: DDL generator instance
            plan_generator: Plan generator instance
        """
        self.client = client
        self.ddl_generator = ddl_generator
        self.plan_generator = plan_generator
    
    def create_user(
        self,
        user: User,
        password: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """Create a user."""
        if dry_run:
            check_dry_run(dry_run, "create_user", user=user.name)
            return {"status": "dry_run"}
        
        sql = self.ddl_generator.generate_create_user(user, password)
        self.client.execute_ddl(sql, dry_run=dry_run)
        return {"status": "success"}
    
    def list_users(self, dry_run: bool = False) -> List[str]:
        """List all users."""
        return self.client.get_users(dry_run=dry_run)

