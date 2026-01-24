"""Schema version storage for tracking schema history."""

import os
import json
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from ch_operator.schema.model import Schema

logger = logging.getLogger(__name__)


class SchemaStore:
    """Store and manage schema versions."""
    
    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize schema store.
        
        Args:
            base_path: Base path for schema storage (default: ~/.ch-operator/schemas)
        """
        if base_path is None:
            base_path = os.path.expanduser("~/.ch-operator/schemas")
        
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def save_schema(self, setup: str, schema: Schema, version: Optional[str] = None) -> str:
        """
        Save a schema version.
        
        Args:
            setup: Setup name
            schema: Schema object
            version: Version identifier (default: timestamp-based)
            
        Returns:
            Version identifier
        """
        if version is None:
            version = f"v{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        
        setup_dir = self.base_path / setup
        setup_dir.mkdir(parents=True, exist_ok=True)
        
        schema_file = setup_dir / f"{version}.json"
        
        # Convert schema to dict
        schema_dict = schema.dict()
        schema_dict['version'] = version
        schema_dict['saved_at'] = datetime.now().isoformat()
        schema_dict['setup'] = setup
        
        with open(schema_file, 'w') as f:
            json.dump(schema_dict, f, indent=2, default=str)
        
        # Update latest pointer
        latest_file = setup_dir / "latest.json"
        with open(latest_file, 'w') as f:
            json.dump({"version": version, "updated_at": datetime.now().isoformat()}, f)
        
        logger.info(f"Saved schema version {version} for setup {setup}")
        return version
    
    def load_schema(self, setup: str, version: Optional[str] = None) -> Optional[Schema]:
        """
        Load a schema version.
        
        Args:
            setup: Setup name
            version: Version identifier (default: latest)
            
        Returns:
            Schema object or None if not found
        """
        setup_dir = self.base_path / setup
        
        if version is None:
            # Load latest
            latest_file = setup_dir / "latest.json"
            if latest_file.exists():
                with open(latest_file, 'r') as f:
                    latest = json.load(f)
                    version = latest.get('version')
            else:
                # Find latest by timestamp
                versions = self.list_versions(setup)
                if not versions:
                    return None
                version = versions[0]
        
        schema_file = setup_dir / f"{version}.json"
        
        if not schema_file.exists():
            return None
        
        try:
            with open(schema_file, 'r') as f:
                schema_dict = json.load(f)
                # Remove metadata
                schema_dict.pop('version', None)
                schema_dict.pop('saved_at', None)
                schema_dict.pop('setup', None)
                return Schema(**schema_dict)
        except Exception as e:
            logger.error(f"Failed to load schema version {version}: {e}")
            return None
    
    def list_versions(self, setup: str, limit: int = 10) -> List[str]:
        """
        List schema versions for a setup.
        
        Args:
            setup: Setup name
            limit: Maximum number of versions to return
            
        Returns:
            List of version identifiers
        """
        setup_dir = self.base_path / setup
        
        if not setup_dir.exists():
            return []
        
        versions = []
        for schema_file in sorted(setup_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            if schema_file.name == "latest.json":
                continue
            versions.append(schema_file.stem)
        
        return versions[:limit]
    
    def get_latest_version(self, setup: str) -> Optional[str]:
        """
        Get the latest schema version for a setup.
        
        Args:
            setup: Setup name
            
        Returns:
            Latest version identifier or None
        """
        versions = self.list_versions(setup, limit=1)
        return versions[0] if versions else None
    
    def get_schema_metadata(self, setup: str, version: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for a schema version.
        
        Args:
            setup: Setup name
            version: Version identifier
            
        Returns:
            Metadata dictionary or None
        """
        schema_file = self.base_path / setup / f"{version}.json"
        
        if not schema_file.exists():
            return None
        
        try:
            with open(schema_file, 'r') as f:
                schema_dict = json.load(f)
                return {
                    "version": schema_dict.get('version'),
                    "saved_at": schema_dict.get('saved_at'),
                    "setup": schema_dict.get('setup'),
                    "databases_count": len(schema_dict.get('databases', [])),
                    "tables_count": len(schema_dict.get('tables', [])),
                    "views_count": len(schema_dict.get('views', [])),
                    "users_count": len(schema_dict.get('users', []))
                }
        except Exception as e:
            logger.error(f"Failed to get schema metadata: {e}")
            return None

