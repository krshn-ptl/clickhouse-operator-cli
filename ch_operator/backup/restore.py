"""Restore operations with plan generation."""

import logging
from typing import Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.clients.aws import AWSClient
from ch_operator.backup.manager import BackupManager
from ch_operator.storage.backup_cache import BackupCache
from ch_operator.migrations.planner import PlanGenerator
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class RestoreManager:
    """Handle restore operations."""
    
    def __init__(
        self,
        ch_client: ClickHouseClient,
        backup_manager: BackupManager,
        aws_client: Optional[AWSClient] = None,
        backup_cache: Optional[BackupCache] = None
    ):
        """
        Initialize restore manager.
        
        Args:
            ch_client: ClickHouse client
            backup_manager: Backup manager instance
            aws_client: AWS client for S3 (optional)
            backup_cache: Backup cache instance
        """
        self.ch_client = ch_client
        self.backup_manager = backup_manager
        self.aws_client = aws_client
        self.backup_cache = backup_cache or BackupCache()
    
    def restore(
        self,
        setup: str,
        backup_id: str,
        databases: Optional[list] = None,
        tables: Optional[list] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Restore from backup.
        
        Args:
            setup: Setup name
            backup_id: Backup identifier
            databases: Databases to restore (optional, restores all if not specified)
            tables: Tables to restore (optional, format: database.table)
            dry_run: If True, log but don't execute
            
        Returns:
            Restore result
        """
        if dry_run:
            check_dry_run(dry_run, "restore", setup=setup, backup_id=backup_id)
            return {"status": "dry_run"}
        
        # Load backup metadata
        metadata = self.backup_cache.load_backup_metadata(setup, backup_id)
        if not metadata:
            return {"status": "failed", "error": f"Backup {backup_id} not found"}
        
        backup_location = metadata.get("location")
        if not backup_location:
            return {"status": "failed", "error": "Backup location not found"}
        
        try:
            # Download from S3 if needed
            local_path = backup_location
            if backup_location.startswith("s3://"):
                if not self.aws_client:
                    return {"status": "failed", "error": "AWS client not configured"}
                # Parse S3 path
                parts = backup_location.replace("s3://", "").split("/", 1)
                bucket = parts[0]
                key = parts[1] if len(parts) > 1 else ""
                local_path = f"/tmp/restores/{backup_id}"
                self.aws_client.download_file(bucket, key, local_path, dry_run=dry_run)
            
            # Restore using RESTORE command
            if databases:
                for db in databases:
                    sql = f"RESTORE DATABASE {db} FROM Disk('backups', '{local_path}/{db}')"
                    self.ch_client.execute_query(sql, dry_run=dry_run)
            elif tables:
                for table in tables:
                    sql = f"RESTORE TABLE {table} FROM Disk('backups', '{local_path}/{table}')"
                    self.ch_client.execute_query(sql, dry_run=dry_run)
            else:
                # Full restore
                sql = f"RESTORE DATABASE * FROM Disk('backups', '{local_path}')"
                self.ch_client.execute_query(sql, dry_run=dry_run)
            
            return {
                "status": "success",
                "backup_id": backup_id,
                "restored_at": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return {
                "status": "failed",
                "backup_id": backup_id,
                "error": str(e)
            }

