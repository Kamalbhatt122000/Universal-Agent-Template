"""
Configuration Loader for Universal AI Conversational Agent

This module handles loading, validating, and managing agent configurations
from YAML/JSON files with support for hot-reloading and per-client isolation.
"""

import os
import yaml
import json
from pathlib import Path
from typing import Optional, Dict, Any
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import logging

from .models import AgentConfig

logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Raised when configuration loading or validation fails"""
    pass


class ConfigChangeHandler(FileSystemEventHandler):
    """Handler for configuration file changes (hot-reload support)"""
    
    def __init__(self, loader: 'ConfigLoader', config_path: str):
        self.loader = loader
        self.config_path = config_path
    
    def on_modified(self, event):
        if event.src_path == self.config_path:
            logger.info(f"Configuration file changed: {event.src_path}")
            try:
                self.loader.reload()
            except Exception as e:
                logger.error(f"Failed to reload configuration: {e}")


class ConfigLoader:
    """
    Configuration Loader
    
    Loads and validates agent configurations from YAML/JSON files.
    Supports hot-reloading and per-client configuration isolation.
    """
    
    def __init__(
        self,
        config_path: Optional[str] = None,
        defaults_dir: Optional[str] = None,
        enable_hot_reload: bool = False
    ):
        """
        Initialize the configuration loader.
        
        Args:
            config_path: Path to the client configuration file
            defaults_dir: Directory containing default sector configurations
            enable_hot_reload: Enable automatic reloading on file changes
        """
        self.config_path = config_path
        self.defaults_dir = defaults_dir or os.getenv("DEFAULT_CONFIG_DIR", "./config/defaults")
        self.enable_hot_reload = enable_hot_reload
        
        self._config: Optional[AgentConfig] = None
        self._observer: Optional[Observer] = None
        self._callbacks: list = []
    
    def load(self, config_path: Optional[str] = None) -> AgentConfig:
        """
        Load configuration from file.
        
        Args:
            config_path: Optional path override
            
        Returns:
            Validated AgentConfig instance
        """
        path = config_path or self.config_path
        if not path:
            raise ConfigurationError("No configuration path specified")
        
        path = Path(path)
        if not path.exists():
            raise ConfigurationError(f"Configuration file not found: {path}")
        
        # Load raw configuration
        raw_config = self._load_file(path)
        
        # Apply sector defaults if available
        if "sector" in raw_config:
            sector_name = raw_config.get("sector", {}).get("sector", "general")
            raw_config = self._merge_with_defaults(raw_config, sector_name)
        
        # Validate and create config object
        try:
            self._config = AgentConfig(**raw_config)
        except Exception as e:
            raise ConfigurationError(f"Configuration validation failed: {e}")
        
        # Setup hot-reload if enabled
        if self.enable_hot_reload:
            self._setup_hot_reload(str(path))
        
        logger.info(f"Loaded configuration for client: {self._config.client_id}")
        return self._config
    
    def _load_file(self, path: Path) -> Dict[str, Any]:
        """Load configuration from YAML or JSON file"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                if path.suffix in ['.yaml', '.yml']:
                    return yaml.safe_load(f)
                elif path.suffix == '.json':
                    return json.load(f)
                else:
                    raise ConfigurationError(f"Unsupported file format: {path.suffix}")
        except Exception as e:
            raise ConfigurationError(f"Failed to load file {path}: {e}")
    
    def _merge_with_defaults(self, config: Dict, sector: str) -> Dict:
        """Merge configuration with sector defaults"""
        defaults_path = Path(self.defaults_dir) / f"{sector}.yaml"
        
        if not defaults_path.exists():
            defaults_path = Path(self.defaults_dir) / f"{sector}.json"
        
        if defaults_path.exists():
            defaults = self._load_file(defaults_path)
            return self._deep_merge(defaults, config)
        
        return config
    
    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries, with override taking precedence"""
        result = base.copy()
        
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def _setup_hot_reload(self, config_path: str):
        """Setup file watcher for hot-reloading"""
        try:
            from watchdog.observers import Observer
            
            self._observer = Observer()
            handler = ConfigChangeHandler(self, config_path)
            
            watch_dir = str(Path(config_path).parent)
            self._observer.schedule(handler, watch_dir, recursive=False)
            self._observer.start()
            
            logger.info(f"Hot-reload enabled for: {config_path}")
        except ImportError:
            logger.warning("watchdog not installed, hot-reload disabled")
    
    def reload(self) -> AgentConfig:
        """Reload configuration from file"""
        if not self.config_path:
            raise ConfigurationError("No configuration path to reload from")
        
        old_config = self._config
        self._config = self.load(self.config_path)
        
        # Notify callbacks
        for callback in self._callbacks:
            try:
                callback(old_config, self._config)
            except Exception as e:
                logger.error(f"Callback error during reload: {e}")
        
        return self._config
    
    def on_reload(self, callback):
        """Register a callback for configuration reloads"""
        self._callbacks.append(callback)
    
    @property
    def config(self) -> Optional[AgentConfig]:
        """Get current configuration"""
        return self._config
    
    def stop(self):
        """Stop hot-reload watcher"""
        if self._observer:
            self._observer.stop()
            self._observer.join()
    
    def validate_config(self, config_data: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate configuration data without loading.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            AgentConfig(**config_data)
            return True, None
        except Exception as e:
            return False, str(e)
    
    def get_sector_defaults(self, sector: str) -> Optional[Dict[str, Any]]:
        """Get default configuration for a sector"""
        defaults_path = Path(self.defaults_dir) / f"{sector}.yaml"
        
        if not defaults_path.exists():
            defaults_path = Path(self.defaults_dir) / f"{sector}.json"
        
        if defaults_path.exists():
            return self._load_file(defaults_path)
        
        return None


def load_config(config_path: str, enable_hot_reload: bool = False) -> AgentConfig:
    """
    Convenience function to load configuration.
    
    Args:
        config_path: Path to configuration file
        enable_hot_reload: Enable hot-reloading
        
    Returns:
        Validated AgentConfig instance
    """
    loader = ConfigLoader(
        config_path=config_path,
        enable_hot_reload=enable_hot_reload
    )
    return loader.load()
