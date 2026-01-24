"""Per-table settings management."""

import logging
from typing import Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class SettingsManager:
    """Manage table settings per table (not per setup)."""
    
    def __init__(self, client: ClickHouseClient):
        """
        Initialize settings manager.
        
        Args:
            client: ClickHouse client
        """
        self.client = client
    
    def update_table_settings(
        self,
        database: str,
        table: str,
        settings: Dict[str, Any],
        dry_run: bool = False
    ) -> None:
        """
        Update settings for a specific table.
        
        Args:
            database: Database name
            table: Table name
            settings: Settings dictionary
            dry_run: If True, log but don't execute
        """
        if dry_run:
            check_dry_run(dry_run, "update_table_settings", database=database, table=table, settings=settings)
            return
        
        # Get current settings
        current_settings = self.client.get_table_settings(database, table, dry_run=dry_run)
        
        # Update only changed settings
        settings_to_update = {}
        for key, value in settings.items():
            if current_settings.get(key) != value:
                settings_to_update[key] = value
        
        if settings_to_update:
            self.client.modify_table_settings(database, table, settings_to_update, dry_run=dry_run)
            logger.info(f"Updated settings for {database}.{table}: {settings_to_update}")
        else:
            logger.info(f"No setting changes for {database}.{table}")
    
    def get_table_settings(
        self,
        database: str,
        table: str,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Get current settings for a table.
        
        Args:
            database: Database name
            table: Table name
            dry_run: If True, return empty dict
            
        Returns:
            Settings dictionary
        """
        if dry_run:
            check_dry_run(dry_run, "get_table_settings", database=database, table=table)
            return {}
        
        return self.client.get_table_settings(database, table, dry_run=dry_run)
    
    def update_settings_for_scaling(
        self,
        database: str,
        table: str,
        replica_count: int,
        shard_count: int,
        dry_run: bool = False
    ) -> None:
        """
        Update table settings based on scaling parameters.
        
        Args:
            database: Database name
            table: Table name
            replica_count: Number of replicas
            shard_count: Number of shards
            dry_run: If True, log but don't execute
        """
        if dry_run:
            check_dry_run(
                dry_run,
                "update_settings_for_scaling",
                database=database,
                table=table,
                replica_count=replica_count,
                shard_count=shard_count
            )
            return
        
        # Calculate recommended settings based on scale
        # This is simplified - real implementation would have more sophisticated logic
        total_nodes = replica_count * shard_count
        
        recommended_settings = {
            "max_bytes_to_merge_at_max_space_in_pool": 10 * 1024 * 1024 * 1024,  # 10GB
            "parts_to_delay_insert": 300,
            "parts_to_throw_insert": 600
        }
        
        # Adjust based on node count
        if total_nodes > 10:
            recommended_settings["max_bytes_to_merge_at_max_space_in_pool"] = 20 * 1024 * 1024 * 1024
        
        self.update_table_settings(database, table, recommended_settings, dry_run=dry_run)

