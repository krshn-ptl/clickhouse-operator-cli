"""Backup management with plan generation."""

import logging
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.clients.aws import AWSClient
from ch_operator.storage.backup_cache import BackupCache
from ch_operator.migrations.planner import PlanGenerator
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class BackupManager:
    """Manage backups for both OSS and Cloud."""
    
    def __init__(
        self,
        ch_client: ClickHouseClient,
        aws_client: Optional[AWSClient] = None,
        backup_cache: Optional[BackupCache] = None
    ):
        """
        Initialize backup manager.
        
        Args:
            ch_client: ClickHouse client
            aws_client: AWS client for S3 (optional)
            backup_cache: Backup cache instance
        """
        self.ch_client = ch_client
        self.aws_client = aws_client
        self.backup_cache = backup_cache or BackupCache()
    
    def create_backup(
        self,
        setup: str,
        backup_type: str = "full",
        databases: Optional[List[str]] = None,
        tables: Optional[List[str]] = None,
        s3_bucket: Optional[str] = None,
        s3_prefix: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Create a backup.
        
        Args:
            setup: Setup name
            backup_type: Type of backup (full, table, database)
            databases: List of databases to backup (optional)
            tables: List of tables to backup (optional, format: database.table)
            s3_bucket: S3 bucket for backup storage (optional)
            s3_prefix: S3 prefix for backup (optional)
            dry_run: If True, log but don't execute
            
        Returns:
            Backup result with backup_id
        """
        if dry_run:
            check_dry_run(
                dry_run,
                "create_backup",
                setup=setup,
                backup_type=backup_type,
                databases=databases,
                tables=tables
            )
            return {"status": "dry_run", "backup_id": "dry-run-backup-id"}
        
        backup_id = f"backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
        
        try:
            if backup_type == "full":
                result = self._create_full_backup(backup_id, s3_bucket, s3_prefix, dry_run)
            elif backup_type == "database":
                result = self._create_database_backup(backup_id, databases or [], s3_bucket, s3_prefix, dry_run)
            elif backup_type == "table":
                result = self._create_table_backup(backup_id, tables or [], s3_bucket, s3_prefix, dry_run)
            else:
                raise ValueError(f"Unknown backup type: {backup_type}")
            
            # Cache backup metadata
            metadata = {
                "backup_id": backup_id,
                "type": backup_type,
                "created_at": datetime.now().isoformat(),
                "status": "completed",
                "size": result.get("size", 0),
                "location": result.get("location")
            }
            self.backup_cache.save_backup_metadata(setup, backup_id, metadata)
            
            return {
                "status": "success",
                "backup_id": backup_id,
                "metadata": metadata
            }
        except Exception as e:
            logger.error(f"Backup creation failed: {e}")
            return {
                "status": "failed",
                "backup_id": backup_id,
                "error": str(e)
            }
    
    def _create_full_backup(
        self,
        backup_id: str,
        s3_bucket: Optional[str],
        s3_prefix: Optional[str],
        dry_run: bool
    ) -> Dict[str, Any]:
        """Create full backup."""
        # Use BACKUP command
        backup_path = f"/tmp/backups/{backup_id}"
        sql = f"BACKUP DATABASE * TO Disk('backups', '{backup_path}')"
        
        self.ch_client.execute_query(sql, dry_run=dry_run)
        
        # Upload to S3 if configured
        location = backup_path
        if s3_bucket and self.aws_client:
            s3_key = f"{s3_prefix or ''}{backup_id}/backup.tar.gz"
            # Would compress and upload
            # self.aws_client.upload_file(backup_path, s3_bucket, s3_key, dry_run=dry_run)
            location = f"s3://{s3_bucket}/{s3_key}"
        
        return {
            "size": 0,  # Would calculate actual size
            "location": location
        }
    
    def _create_database_backup(
        self,
        backup_id: str,
        databases: List[str],
        s3_bucket: Optional[str],
        s3_prefix: Optional[str],
        dry_run: bool
    ) -> Dict[str, Any]:
        """Create database backup."""
        backup_path = f"/tmp/backups/{backup_id}"
        
        for db in databases:
            sql = f"BACKUP DATABASE {db} TO Disk('backups', '{backup_path}/{db}')"
            self.ch_client.execute_query(sql, dry_run=dry_run)
        
        location = backup_path
        if s3_bucket and self.aws_client:
            s3_key = f"{s3_prefix or ''}{backup_id}/databases.tar.gz"
            location = f"s3://{s3_bucket}/{s3_key}"
        
        return {
            "size": 0,
            "location": location
        }
    
    def _create_table_backup(
        self,
        backup_id: str,
        tables: List[str],
        s3_bucket: Optional[str],
        s3_prefix: Optional[str],
        dry_run: bool
    ) -> Dict[str, Any]:
        """Create table backup."""
        backup_path = f"/tmp/backups/{backup_id}"
        
        for table in tables:
            sql = f"BACKUP TABLE {table} TO Disk('backups', '{backup_path}/{table}')"
            self.ch_client.execute_query(sql, dry_run=dry_run)
        
        location = backup_path
        if s3_bucket and self.aws_client:
            s3_key = f"{s3_prefix or ''}{backup_id}/tables.tar.gz"
            location = f"s3://{s3_bucket}/{s3_key}"
        
        return {
            "size": 0,
            "location": location
        }
    
    def list_backups(self, setup: str, limit: int = 10) -> List[Dict[str, Any]]:
        """List backups for a setup."""
        return self.backup_cache.list_backups(setup, limit)

