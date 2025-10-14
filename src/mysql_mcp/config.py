"""Configuration loader for MySQL MCP Server."""

import os
import sys
from pathlib import Path
from typing import Any, Dict

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


class Config:
    """Configuration manager for MySQL MCP Server."""

    def __init__(self, config_path: str = "config.toml"):
        """Load configuration from TOML file.

        Args:
            config_path: Path to config.toml file
        """
        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self._load_config()
        self._apply_env_overrides()

    def _load_config(self) -> None:
        """Load and parse TOML configuration file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, "rb") as f:
            self._config = tomllib.load(f)

    def _apply_env_overrides(self) -> None:
        """Apply environment variable overrides to configuration.

        Supported environment variables:
        - MYSQL_HOST: Override MySQL host
        - MYSQL_PORT: Override MySQL port
        - MYSQL_USER: Override MySQL user
        - MYSQL_PASSWORD: Override MySQL password
        - MYSQL_DATABASE: Set specific database (adds to allowed_databases)
        - MYSQL_CONNECTION_TIMEOUT: Override connection timeout
        - MYSQL_QUERY_TIMEOUT: Override query timeout
        - MYSQL_ALLOW_WRITE: Override allow_write permission (true/false)
        - MYSQL_ALLOW_DELETE: Override allow_delete permission (true/false)
        """
        # Ensure sections exist
        if "mysql" not in self._config:
            self._config["mysql"] = {}
        if "permissions" not in self._config:
            self._config["permissions"] = {}

        # MySQL connection settings
        if host := os.getenv("MYSQL_HOST"):
            self._config["mysql"]["host"] = host
        if port := os.getenv("MYSQL_PORT"):
            self._config["mysql"]["port"] = int(port)
        if user := os.getenv("MYSQL_USER"):
            self._config["mysql"]["user"] = user
        if password := os.getenv("MYSQL_PASSWORD"):
            self._config["mysql"]["password"] = password
        if conn_timeout := os.getenv("MYSQL_CONNECTION_TIMEOUT"):
            self._config["mysql"]["connection_timeout"] = int(conn_timeout)
        if query_timeout := os.getenv("MYSQL_QUERY_TIMEOUT"):
            self._config["mysql"]["query_timeout"] = int(query_timeout)

        # Database filtering
        if database := os.getenv("MYSQL_DATABASE"):
            # Add to allowed_databases (or set if not exists)
            allowed_dbs = self._config["permissions"].get("allowed_databases", [])
            if not allowed_dbs:
                self._config["permissions"]["allowed_databases"] = [database]
            elif database not in allowed_dbs:
                allowed_dbs.append(database)

        # Permissions
        if allow_write := os.getenv("MYSQL_ALLOW_WRITE"):
            self._config["permissions"]["allow_write"] = allow_write.lower() in ("true", "1", "yes")
        if allow_delete := os.getenv("MYSQL_ALLOW_DELETE"):
            self._config["permissions"]["allow_delete"] = allow_delete.lower() in (
                "true",
                "1",
                "yes",
            )

    @property
    def mysql(self) -> Dict[str, Any]:
        """Get MySQL connection configuration."""
        return self._config.get("mysql", {})

    @property
    def permissions(self) -> Dict[str, Any]:
        """Get permissions configuration."""
        return self._config.get("permissions", {})

    @property
    def logging(self) -> Dict[str, Any]:
        """Get logging configuration."""
        return self._config.get("logging", {})

    def is_tool_enabled(self, tool_name: str) -> bool:
        """Check if a tool is enabled.

        Args:
            tool_name: Name of the tool to check

        Returns:
            True if tool is enabled, False otherwise
        """
        enabled_tools = self.permissions.get("enabled_tools", [])
        return tool_name in enabled_tools

    def is_database_allowed(self, database: str) -> bool:
        """Check if database access is allowed.

        Args:
            database: Database name to check

        Returns:
            True if database is allowed, False otherwise
        """
        allowed_databases = self.permissions.get("allowed_databases", [])
        # Empty list means all databases are allowed
        if not allowed_databases:
            return True
        return database in allowed_databases

    def is_write_allowed(self) -> bool:
        """Check if write operations are allowed.

        Returns:
            True if write operations are allowed
        """
        return self.permissions.get("allow_write", False)

    def is_delete_allowed(self) -> bool:
        """Check if delete operations are allowed.

        Returns:
            True if delete operations are allowed
        """
        return self.permissions.get("allow_delete", False)

    def get_log_dir(self) -> Path:
        """Get log directory path.

        Returns:
            Path to log directory
        """
        log_dir = self.logging.get("log_dir", "./logs")
        return Path(log_dir)

    def is_logging_enabled(self) -> bool:
        """Check if logging is enabled.

        Returns:
            True if logging is enabled
        """
        return self.logging.get("enabled", True)


# Global config instance
_config_instance: Config | None = None


def get_config(config_path: str = "config.toml") -> Config:
    """Get global configuration instance.

    Args:
        config_path: Path to config.toml file

    Returns:
        Config instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = Config(config_path)
    return _config_instance
