"""Main entry point for MySQL MCP Server."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import mysql_mcp
sys.path.insert(0, str(Path(__file__).parent))

from mysql_mcp.server import main as server_main


def main():
    """Entry point for the application."""
    config_path = sys.argv[1] if len(sys.argv) > 1 else "config.toml"
    asyncio.run(server_main(config_path))


if __name__ == "__main__":
    main()
