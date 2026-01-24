"""Backup metadata cache for unified OSS and Cloud backup tracking."""

import os
import json
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class BackupCache:
    """Cache backup metadata for both OSS and Cloud."""
    
    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize backup cache.
        
        Args:
            base_path: Base path for cache storage (default: ~/.ch-operator/backups)
        """
        if base_path is None:
            base_path = os.path.expanduser("~/.ch-operator/backups")
        
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def save_backup_metadata(
        self,
        setup: str,
        backup_id: str,
        metadata: Dict[str, Any]
    ) -> None:
        """
        Save backup metadata.
        
        Args:
            setup: Setup name
            backup_id: Backup identifier
            metadata: Backup metadata dictionary
        """
        setup_dir = self.base_path / setup
        setup_dir.mkdir(parents=True, exist_ok=True)
        
        backup_file = setup_dir / f"{backup_id}.json"
        
        metadata['backup_id'] = backup_id
        metadata['setup'] = setup
        metadata['cached_at'] = datetime.now().isoformat()
        
        with open(backup_file, 'w') as f:
            json.dump(metadata, f, indent=2, default=str)
        
        logger.info(f"Cached backup metadata {backup_id} for setup {setup}")
    
    def load_backup_metadata(
        self,
        setup: str,
        backup_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Load backup metadata.
        
        Args:
            setup: Setup name
            backup_id: Backup identifier
            
        Returns:
            Backup metadata dictionary or None
        """
        backup_file = self.base_path / setup / f"{backup_id}.json"
        
        if not backup_file.exists():
            return None
        
        try:
            with open(backup_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load backup metadata {backup_id}: {e}")
            return None
    
    def list_backups(
        self,
        setup: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        List backups for a setup.
        
        Args:
            setup: Setup name
            limit: Maximum number of backups to return
            
        Returns:
            List of backup metadata dictionaries
        """
        setup_dir = self.base_path / setup
        
        if not setup_dir.exists():
            return []
        
        backups = []
        for backup_file in sorted(setup_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                with open(backup_file, 'r') as f:
                    metadata = json.load(f)
                    backups.append({
                        "backup_id": metadata.get('backup_id', backup_file.stem),
                        "type": metadata.get('type'),
                        "created_at": metadata.get('created_at'),
                        "size": metadata.get('size'),
                        "status": metadata.get('status', 'unknown')
                    })
            except Exception as e:
                logger.warning(f"Failed to read backup file {backup_file}: {e}")
        
        return backups[:limit]
    
    def update_backup_status(
        self,
        setup: str,
        backup_id: str,
        status: str
    ) -> None:
        """
        Update backup status.
        
        Args:
            setup: Setup name
            backup_id: Backup identifier
            status: New status
        """
        metadata = self.load_backup_metadata(setup, backup_id)
        if not metadata:
            logger.warning(f"Backup {backup_id} not found for status update")
            return
        
        metadata['status'] = status
        metadata['updated_at'] = datetime.now().isoformat()
        
        self.save_backup_metadata(setup, backup_id, metadata)

