"""Config storage for managing setup configurations."""

import os
from pathlib import Path
from typing import Dict, Any, Optional, List

from ch_operator.config import ConfigManager, SetupConfig
from ch_operator.common.errors import SetupNotFoundError


class ConfigStore:
    """Manages setup configuration storage."""
    
    def __init__(self, config_manager: Optional[ConfigManager] = None):
        """Initialize config store."""
        self.config_manager = config_manager or ConfigManager()
    
    def get_setup(self, setup_name: str) -> SetupConfig:
        """Get setup configuration."""
        try:
            return self.config_manager.get_setup(setup_name)
        except Exception as e:
            raise SetupNotFoundError(setup_name) from e
    
    def list_setups(self) -> List[str]:
        """List all setup names."""
        return self.config_manager.list_setups()
    
    def add_setup(self, setup_name: str, setup_config: Dict[str, Any]) -> None:
        """Add a new setup."""
        self.config_manager.add_setup(setup_name, setup_config)
    
    def remove_setup(self, setup_name: str) -> None:
        """Remove a setup."""
        self.config_manager.remove_setup(setup_name)
    
    def get_active_setup(self) -> Optional[str]:
        """Get active setup name."""
        return self.config_manager.get_active_setup()
    
    def set_active_setup(self, setup_name: str) -> None:
        """Set active setup."""
        # Verify setup exists
        self.get_setup(setup_name)
        self.config_manager.set_active_setup(setup_name)
    
    def get_setup_or_active(self, setup_name: Optional[str] = None) -> SetupConfig:
        """Get setup by name or active setup."""
        if setup_name:
            return self.get_setup(setup_name)
        
        active = self.get_active_setup()
        if not active:
            raise SetupNotFoundError("No active setup and no setup name provided")
        
        return self.get_setup(active)

