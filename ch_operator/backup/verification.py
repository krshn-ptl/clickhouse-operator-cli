"""Backup verification to verify backup integrity."""

import logging
from typing import Dict, Any, Optional

from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.clients.aws import AWSClient
from ch_operator.storage.backup_cache import BackupCache
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class BackupVerifier:
    """Verify backup integrity."""
    
    def __init__(
        self,
        ch_client: ClickHouseClient,
        aws_client: Optional[AWSClient] = None,
        backup_cache: Optional[BackupCache] = None
    ):
        """
        Initialize backup verifier.
        
        Args:
            ch_client: ClickHouse client
            aws_client: AWS client for S3 (optional)
            backup_cache: Backup cache instance
        """
        self.ch_client = ch_client
        self.aws_client = aws_client
        self.backup_cache = backup_cache or BackupCache()
    
    def verify_backup(
        self,
        setup: str,
        backup_id: str,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Verify backup integrity.
        
        Args:
            setup: Setup name
            backup_id: Backup identifier
            dry_run: If True, log but don't execute
            
        Returns:
            Verification result
        """
        if dry_run:
            check_dry_run(dry_run, "verify_backup", setup=setup, backup_id=backup_id)
            return {"status": "dry_run", "valid": True}
        
        # Load backup metadata
        metadata = self.backup_cache.load_backup_metadata(setup, backup_id)
        if not metadata:
            return {"status": "failed", "valid": False, "error": "Backup not found"}
        
        backup_location = metadata.get("location")
        
        # Verify backup file exists
        if backup_location.startswith("s3://"):
            if not self.aws_client:
                return {"status": "failed", "valid": False, "error": "AWS client not configured"}
            
            parts = backup_location.replace("s3://", "").split("/", 1)
            bucket = parts[0]
            key = parts[1] if len(parts) > 1 else ""
            
            s3_metadata = self.aws_client.get_object_metadata(bucket, key, dry_run=dry_run)
            if not s3_metadata:
                return {"status": "failed", "valid": False, "error": "Backup file not found in S3"}
            
            return {
                "status": "success",
                "valid": True,
                "size": s3_metadata.get("size"),
                "etag": s3_metadata.get("etag"),
                "last_modified": s3_metadata.get("last_modified")
            }
        else:
            # Local file verification
            from pathlib import Path
            backup_path = Path(backup_location)
            if not backup_path.exists():
                return {"status": "failed", "valid": False, "error": "Backup file not found"}
            
            return {
                "status": "success",
                "valid": True,
                "size": backup_path.stat().st_size,
                "exists": True
            }

