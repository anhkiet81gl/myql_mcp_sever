"""Main MCP server implementation using Anthropic MCP SDK."""

import asyncio
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .config import get_config
from .database import MySQLDatabase
from .logger import get_logger
from .tools import MySQLTools


class MySQLMCPServer:
    """MySQL MCP Server using Anthropic MCP SDK."""

    def __init__(self, config_path: str = "config.toml"):
        """Initialize MCP server.

        Args:
            config_path: Path to configuration file
        """
        self.config = get_config(config_path)
        self.logger = get_logger(self.config)
        self.database = MySQLDatabase(self.config)
        self.tools = MySQLTools(self.config, self.database, self.logger)

        # Create MCP server
        self.server = Server("mysql-mcp-server")

        # Register handlers
        self._register_handlers()

    def _register_handlers(self):
        """Register MCP server handlers."""

        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available tools based on configuration."""
            available_tools = []

            if self.config.is_tool_enabled("query"):
                available_tools.append(
                    Tool(
                        name="query",
                        description=(
                            "Execute SQL query on MySQL database. "
                            "Supports SELECT, SHOW, DESCRIBE for read-only operations. "
                            "INSERT/UPDATE/DELETE available if enabled in config."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "sql": {
                                    "type": "string",
                                    "description": "SQL statement to execute",
                                },
                                "database": {
                                    "type": "string",
                                    "description": "Database name (optional)",
                                },
                            },
                            "required": ["sql"],
                        },
                    )
                )

            if self.config.is_tool_enabled("list_databases"):
                available_tools.append(
                    Tool(
                        name="list_databases",
                        description="List all available MySQL databases",
                        inputSchema={"type": "object", "properties": {}},
                    )
                )

            if self.config.is_tool_enabled("list_tables"):
                available_tools.append(
                    Tool(
                        name="list_tables",
                        description="List all tables in a specific database",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "database": {
                                    "type": "string",
                                    "description": "Database name",
                                }
                            },
                            "required": ["database"],
                        },
                    )
                )

            if self.config.is_tool_enabled("describe_table"):
                available_tools.append(
                    Tool(
                        name="describe_table",
                        description="Describe the structure of a table (columns, types, etc.)",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "database": {
                                    "type": "string",
                                    "description": "Database name",
                                },
                                "table": {"type": "string", "description": "Table name"},
                            },
                            "required": ["database", "table"],
                        },
                    )
                )

            if self.config.is_tool_enabled("explain_query"):
                available_tools.append(
                    Tool(
                        name="explain_query",
                        description=(
                            "Analyze SQL query execution plan using EXPLAIN. "
                            "Shows query optimization details, index usage, and performance warnings. "
                            "Only works with SELECT queries."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "sql": {
                                    "type": "string",
                                    "description": "SQL SELECT statement to analyze",
                                },
                                "database": {
                                    "type": "string",
                                    "description": "Database name (optional)",
                                },
                            },
                            "required": ["sql"],
                        },
                    )
                )

            if self.config.is_tool_enabled("show_indexes"):
                available_tools.append(
                    Tool(
                        name="show_indexes",
                        description=(
                            "Show all indexes for a table. "
                            "Returns index names, types (BTREE/HASH), uniqueness, and column information."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "database": {
                                    "type": "string",
                                    "description": "Database name",
                                },
                                "table": {"type": "string", "description": "Table name"},
                            },
                            "required": ["database", "table"],
                        },
                    )
                )

            if self.config.is_tool_enabled("get_table_stats"):
                available_tools.append(
                    Tool(
                        name="get_table_stats",
                        description=(
                            "Get table statistics and metadata. "
                            "Returns row count, data size, index size, engine type, "
                            "collation, and last update time."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "database": {
                                    "type": "string",
                                    "description": "Database name",
                                },
                                "table": {"type": "string", "description": "Table name"},
                            },
                            "required": ["database", "table"],
                        },
                    )
                )

            if self.config.is_tool_enabled("export_data"):
                available_tools.append(
                    Tool(
                        name="export_data",
                        description=(
                            "Export query results to JSON or CSV format. "
                            "Useful for data extraction and analysis. "
                            "Only works with SELECT queries."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "sql": {
                                    "type": "string",
                                    "description": "SQL SELECT statement to execute",
                                },
                                "format": {
                                    "type": "string",
                                    "description": "Output format: 'json' or 'csv' (default: json)",
                                    "enum": ["json", "csv"],
                                },
                                "database": {
                                    "type": "string",
                                    "description": "Database name (optional)",
                                },
                                "limit": {
                                    "type": "integer",
                                    "description": "Maximum number of rows to export (optional)",
                                },
                            },
                            "required": ["sql"],
                        },
                    )
                )

            if self.config.is_tool_enabled("get_foreign_keys"):
                available_tools.append(
                    Tool(
                        name="get_foreign_keys",
                        description=(
                            "Get foreign key relationships for a table. "
                            "Shows constraint names, referenced tables, columns, "
                            "and ON UPDATE/DELETE rules."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "database": {
                                    "type": "string",
                                    "description": "Database name",
                                },
                                "table": {"type": "string", "description": "Table name"},
                            },
                            "required": ["database", "table"],
                        },
                    )
                )

            if self.config.is_tool_enabled("show_processlist"):
                available_tools.append(
                    Tool(
                        name="show_processlist",
                        description=(
                            "Show currently running MySQL processes and queries. "
                            "Useful for monitoring database activity, "
                            "identifying slow queries, and detecting locks."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "full": {
                                    "type": "boolean",
                                    "description": "Show full query text (default: false)",
                                }
                            },
                        },
                    )
                )

            if self.config.is_tool_enabled("create_backup"):
                available_tools.append(
                    Tool(
                        name="create_backup",
                        description=(
                            "Create a SQL backup of database or specific tables using mysqldump. "
                            "Returns SQL statements that can be used to restore the database. "
                            "Includes schema and optionally data."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "database": {
                                    "type": "string",
                                    "description": "Database name",
                                },
                                "tables": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "description": "List of table names (optional, default: all tables)",
                                },
                                "include_data": {
                                    "type": "boolean",
                                    "description": "Include INSERT statements with data (default: true)",
                                },
                            },
                            "required": ["database"],
                        },
                    )
                )

            if self.config.is_tool_enabled("get_database_schema"):
                available_tools.append(
                    Tool(
                        name="get_database_schema",
                        description=(
                            "Get complete database schema with all tables, columns, "
                            "foreign keys, and indexes. Can output as JSON or Mermaid ER diagram. "
                            "Essential for understanding database structure and relationships."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "database": {
                                    "type": "string",
                                    "description": "Database name",
                                },
                                "format": {
                                    "type": "string",
                                    "description": "Output format: 'json' or 'mermaid' (default: json)",
                                    "enum": ["json", "mermaid"],
                                },
                            },
                            "required": ["database"],
                        },
                    )
                )

            if self.config.is_tool_enabled("kill_query"):
                available_tools.append(
                    Tool(
                        name="kill_query",
                        description=(
                            "Kill a running MySQL query or connection by process ID. "
                            "Use with show_processlist to identify problematic queries. "
                            "Useful for stopping runaway queries or freeing locked resources."
                        ),
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "process_id": {
                                    "type": "integer",
                                    "description": "Process ID from SHOW PROCESSLIST",
                                }
                            },
                            "required": ["process_id"],
                        },
                    )
                )

            return available_tools

        @self.server.call_tool()
        async def call_tool(name: str, arguments: Any) -> list[TextContent]:
            """Handle tool calls."""
            try:
                if name == "query":
                    result = self.tools.query(
                        sql=arguments["sql"], database=arguments.get("database")
                    )
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                elif name == "list_databases":
                    databases = self.tools.list_databases()
                    import json

                    return [TextContent(type="text", text=json.dumps(databases, indent=2))]

                elif name == "list_tables":
                    tables = self.tools.list_tables(database=arguments["database"])
                    import json

                    return [TextContent(type="text", text=json.dumps(tables, indent=2))]

                elif name == "describe_table":
                    columns = self.tools.describe_table(
                        database=arguments["database"], table=arguments["table"]
                    )
                    import json

                    return [TextContent(type="text", text=json.dumps(columns, indent=2))]

                elif name == "explain_query":
                    result = self.tools.explain_query(
                        sql=arguments["sql"], database=arguments.get("database")
                    )
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                elif name == "show_indexes":
                    result = self.tools.show_indexes(
                        database=arguments["database"], table=arguments["table"]
                    )
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                elif name == "get_table_stats":
                    result = self.tools.get_table_stats(
                        database=arguments["database"], table=arguments["table"]
                    )
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                elif name == "export_data":
                    result = self.tools.export_data(
                        sql=arguments["sql"],
                        format=arguments.get("format", "json"),
                        database=arguments.get("database"),
                        limit=arguments.get("limit"),
                    )
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                elif name == "get_foreign_keys":
                    result = self.tools.get_foreign_keys(
                        database=arguments["database"], table=arguments["table"]
                    )
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                elif name == "show_processlist":
                    result = self.tools.show_processlist(full=arguments.get("full", False))
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                elif name == "create_backup":
                    result = self.tools.create_backup(
                        database=arguments["database"],
                        tables=arguments.get("tables"),
                        include_data=arguments.get("include_data", True),
                    )
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                elif name == "get_database_schema":
                    result = self.tools.get_database_schema(
                        database=arguments["database"],
                        format=arguments.get("format", "json"),
                    )
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                elif name == "kill_query":
                    result = self.tools.kill_query(process_id=arguments["process_id"])
                    import json

                    return [TextContent(type="text", text=json.dumps(result, indent=2))]

                else:
                    raise ValueError(f"Unknown tool: {name}")

            except Exception as e:
                import json

                error_response = {"error": str(e), "tool": name, "arguments": arguments}
                return [TextContent(type="text", text=json.dumps(error_response, indent=2))]

    async def run(self):
        """Run the MCP server."""

        print("🚀 MySQL MCP Server starting...", flush=True)
        print(f"📊 Session ID: {self.logger.session_id}", flush=True)

        # Run MCP server
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream, write_stream, self.server.create_initialization_options()
            )

    def cleanup(self):
        """Cleanup resources on shutdown."""
        print("\n🛑 Shutting down MySQL MCP Server...", flush=True)
        self.logger.close()
        print("✅ Cleanup complete", flush=True)


async def main(config_path: str = "config.toml"):
    """Main entry point for MCP server.

    Args:
        config_path: Path to configuration file
    """
    server = MySQLMCPServer(config_path)
    try:
        await server.run()
    except KeyboardInterrupt:
        pass
    finally:
        server.cleanup()


if __name__ == "__main__":
    import sys

    config_path = sys.argv[1] if len(sys.argv) > 1 else "config.toml"
    asyncio.run(main(config_path))
