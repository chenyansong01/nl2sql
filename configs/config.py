"""
Configuration loader for NL2SQL system.
Loads settings from .env and configs/dev.yaml
"""
import os
import yaml
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict, Any


# Load .env file
load_dotenv()


class Config:
    """Configuration manager for NL2SQL system."""

    def __init__(self, env: str = "dev"):
        """
        Initialize configuration.

        Args:
            env: Environment name (dev, prod, etc.)
        """
        self.env = env
        self._load_yaml_config()
        self._load_env_vars()

    def _load_yaml_config(self):
        """Load configuration from YAML file."""
        config_path = Path(__file__).parent.parent / "configs" / f"{self.env}.yaml"

        if not config_path.exists():
            print(f"Warning: Config file {config_path} not found. Using defaults.")
            self.yaml_config = {}
            return

        with open(config_path, "r", encoding="utf-8") as f:
            self.yaml_config = yaml.safe_load(f) or {}

    def _load_env_vars(self):
        """Load configuration from environment variables."""
        self.env_config = {
            "openai_api_key": os.getenv("OPENAI_API_KEY", ""),
            "openai_model": os.getenv("OPENAI_MODEL", "gpt-4"),
            "openai_temperature": float(os.getenv("OPENAI_TEMPERATURE", "0.0")),
            "db_type": os.getenv("DB_TYPE", "sqlite"),
            "db_path": os.getenv("DB_PATH", "data/chinook.db"),
            "log_level": os.getenv("LOG_LEVEL", "INFO"),
            "max_retries": int(os.getenv("MAX_RETRIES", "3")),
            "timeout": int(os.getenv("TIMEOUT", "30")),
        }

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key.

        Args:
            key: Configuration key (supports dot notation, e.g., 'llm.model')
            default: Default value if key not found

        Returns:
            Configuration value
        """
        # Try env vars first
        if key in self.env_config:
            return self.env_config[key]

        # Try YAML config with dot notation
        keys = key.split(".")
        value = self.yaml_config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default

    def get_all(self) -> Dict[str, Any]:
        """Get all configuration as a dictionary."""
        return {
            "env": self.env,
            "yaml_config": self.yaml_config,
            "env_config": self.env_config
        }


# Global config instance
config = Config()


if __name__ == "__main__":
    """Test configuration loading."""
    print("=== Configuration Test ===\n")

    print(f"Environment: {config.env}")
    print(f"\nSystem Name: {config.get('system.name')}")
    print(f"System Version: {config.get('system.version')}")
    print(f"Log Level: {config.get('log_level')}")
    print(f"LLM Model: {config.get('llm.model')}")
    print(f"Database Type: {config.get('db_type')}")
    print(f"OpenAI API Key Set: {'Yes' if config.get('openai_api_key') else 'No'}")

    print("\n=== Full Config ===")
    import json
    all_config = config.get_all()
    # Hide sensitive info
    if all_config['env_config'].get('openai_api_key'):
        all_config['env_config']['openai_api_key'] = '***HIDDEN***'
    print(json.dumps(all_config, indent=2, ensure_ascii=False))
