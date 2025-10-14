# MySQL MCP Server

A Model Context Protocol (MCP) server for MySQL database operations, built with Anthropic's MCP SDK. Designed for seamless integration with Claude Code and other MCP clients.

## Features

### Core Tools
- 🔧 **13 MCP Tools**:
  - **Basic**: `query`, `list_databases`, `list_tables`, `describe_table`
  - **Performance Analysis**: `explain_query`, `show_indexes`, `get_table_stats`
  - **Data Management**: `export_data` (JSON/CSV), `create_backup` (mysqldump)
  - **Schema Inspection**: `get_foreign_keys`, `get_database_schema` (with Mermaid ER diagrams)
  - **Administration**: `show_processlist`, `kill_query`

### Capabilities
- 🔒 **Permission Control**: Configurable read-only, write, and delete permissions
- 🪵 **Session Logging**: Automatic query logging with session management
- ⚡ **Built with MCP SDK**: Uses official Anthropic MCP SDK
- 🎯 **Database Filtering**: Restrict access to specific databases
- ⏱️ **Query Timeout Protection**: Configurable connection and query timeouts
- 📈 **Performance Analysis**: EXPLAIN query plans, index inspection, table statistics
- 💾 **Data Export**: Export query results to JSON or CSV formats
- 🗂️ **Schema Visualization**: Complete database schema with Mermaid ER diagrams
- 🛠️ **Database Administration**: Process monitoring and query termination

## Quick Start (TL;DR)

### ⚡ One-Command Installation

**Option 1: Global Installation (Single Config)**
```bash
# Install with UV - works for all projects
claude mcp add mysql-mcp -s user -- uv run --directory /path/to/myql_mcp_sever python src/main.py
```

**Option 2: Per-Project with Environment Variables (Recommended)**
```bash
# No need for separate config files! Use environment variables
# In Project A directory
claude mcp add mysql -s project -e MYSQL_DATABASE=project_a_db -- uv run --directory /path/to/myql_mcp_sever python src/main.py

# In Project B directory
claude mcp add mysql -s project -e MYSQL_DATABASE=project_b_db -- uv run --directory /path/to/myql_mcp_sever python src/main.py
```

**Option 3: Separate Config Files (Traditional)**
```bash
# Create config.ec-site.toml with specific settings
claude mcp add mysql-ec-site -s user -- uv run --directory /path/to/myql_mcp_sever python src/main.py config.ec-site.toml
```

### Prerequisites
```bash
# Install UV (one-time setup)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Sync dependencies (one-time setup)
cd /Users/kietnguyen/projects/myql-mcp
uv sync
```

## Why UV? ⚡

UV is an extremely fast Python package manager (10-100x faster than pip):
- **Fast installation**: Downloads and installs packages in parallel
- **Lockfile**: `uv.lock` ensures reproducible installs
- **Integrated**: Works with `pyproject.toml` standard
- **Compatible**: Drop-in replacement for pip/venv

**Installation**: `curl -LsSf https://astral.sh/uv/install.sh | sh`

## Detailed Setup

### 1. Install Dependencies

#### Option A: Using UV (⚡ Recommended)
```bash
# Install UV if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Sync dependencies from pyproject.toml + uv.lock
uv sync

# Or just install without dev dependencies
uv sync --no-dev
```

#### Option B: Using pip (Traditional)
```bash
pip3 install -r requirements.txt
```

**UV Benefits:**
- 🚀 10-100x faster than pip
- 🔒 Lockfile for reproducible builds (`uv.lock`)
- 📦 Better dependency resolution
- 🎯 Integrated with `pyproject.toml`

### 2. Configure MySQL Connection

#### Option A: Simple Single Database (Default)

Copy and edit `config.toml`:

```bash
cp config.example.toml config.toml
vim config.toml
```

```toml
[mysql]
host = "localhost"
port = 3306
user = "root"
password = "your_password"
connection_timeout = 10
query_timeout = 30

[permissions]
allow_write = false  # Enable INSERT, UPDATE
allow_delete = false # Enable DELETE
allowed_databases = []  # Empty = all databases allowed
```

#### Option B: Project-Specific Configuration

For a specific project/database:

```bash
cp configs/project-specific.toml config.myproject.toml
vim config.myproject.toml
```

```toml
[mysql]
host = "localhost"
port = 3306
user = "project_user"
password = "project_password"

[permissions]
allowed_databases = ["my_project_db"]  # Only this database
allow_write = false
```

#### Option C: Multiple Environments

Setup for dev/staging/prod:

```bash
# Development
cp configs/development.toml config.dev.toml

# Production (read-only)
cp configs/production.toml config.prod.toml
```

Add each environment:
```bash
# Dev environment
claude mcp add mysql-dev --scope local -- uv run --directory $(pwd) python src/main.py config.dev.toml

# Prod environment (read-only)
claude mcp add mysql-prod --scope user -- uv run --directory $(pwd) python src/main.py config.prod.toml
```

**See [configs/README.md](configs/README.md) for more configuration examples!**

### 3. Run the Server (Testing)

#### With UV:
```bash
# Run with UV (uses pyproject.toml dependencies)
uv run python src/main.py

# Or with custom config
uv run python src/main.py /path/to/config.toml
```

#### With Python:
```bash
python3 src/main.py

# Or with custom config
python3 src/main.py /path/to/config.toml
```

### 4. Configure Claude Code

You have **two options** to configure MCP server:

#### **Option A: Using CLI with UV (⚡ Recommended)**

```bash
# Add MCP server using UV runtime
claude mcp add mysql-mcp \
  --scope user \
  --transport stdio \
  -- uv run --directory /absolute/path/to/myql-mcp python src/main.py
```

**Why use `uv run`?**
- Automatically uses correct Python version
- Loads dependencies from `pyproject.toml`
- Isolated environment
- No need for virtual env activation

#### **Option A2: Using CLI with Python (Traditional)**

```bash
# Add MCP server using direct Python
claude mcp add mysql-mcp \
  --scope user \
  --transport stdio \
  -- python3 /absolute/path/to/myql-mcp/src/main.py
```

**CLI Options:**
- `--scope`: Configuration scope
  - `local` - Current directory only (recommended for testing)
  - `user` - All projects for your user (~/.claude/config.json)
  - `project` - Specific project (.mcp.json in project root)
- `--transport`: Connection type (default: stdio)
  - `stdio` - Standard input/output (for local Python/Node servers)
  - `sse` - Server-Sent Events (for remote servers)
  - `http` - HTTP REST API
- `--env`: Set environment variables (e.g., `-e DB_PASSWORD=secret`)

**Common Commands:**
```bash
# List all configured MCP servers
claude mcp list

# Get details about a specific server
claude mcp get mysql

# Remove a server
claude mcp remove mysql

# Add with environment variables
claude mcp add mysql \
  --scope user \
  --env MYSQL_HOST=localhost \
  --env MYSQL_PORT=3306 \
  -- python /absolute/path/to/myql-mcp/src/main.py
```

#### **Option B: Manual JSON Configuration**

Add to your Claude Code MCP settings:
- **User scope**: `~/.claude/config.json`
- **Project scope**: `.mcp.json` in project root

```json
{
  "mcpServers": {
    "mysql": {
      "command": "python",
      "args": ["/absolute/path/to/myql-mcp/src/main.py"],
      "cwd": "/absolute/path/to/myql-mcp"
    }
  }
}
```

**With environment variables:**
```json
{
  "mcpServers": {
    "mysql": {
      "command": "python",
      "args": ["/absolute/path/to/myql-mcp/src/main.py"],
      "cwd": "/absolute/path/to/myql-mcp",
      "env": {
        "CUSTOM_CONFIG": "/path/to/custom/config.toml"
      }
    }
  }
}
```

### 5. Verify Installation

```bash
# List configured servers
claude mcp list

# Should show:
# mysql (stdio) - /path/to/myql-mcp/src/main.py

# Test the server manually
python src/main.py
# Should see: 🚀 MySQL MCP Server starting...
#             📊 Session ID: YYYYMMDD_HHMMSS
```

## Usage Examples

### Using in Claude Code

Once configured, you can use the MCP tools directly in Claude Code:

**Example 1: List all databases**
```
Hey Claude, can you list all available MySQL databases?
```

**Example 2: Show tables in a database**
```
Show me all tables in the ec-site database
```

**Example 3: Query data**
```
Can you query the first 10 users from the ec_accounts table in ec-site database?
```

**Example 4: Describe table structure**
```
What's the structure of the mgmt_department table in ec-site?
```

**Example 5: Complex query**
```
Run this query on ec-site:
SELECT a.id, a.email, c.site_kbn
FROM ec_accounts a
INNER JOIN ec_account_configs c ON a.id = c.account_id
WHERE a.is_deleted = 0
LIMIT 5
```

**Example 6: Performance analysis (NEW)**
```
This query seems slow. Can you analyze it with EXPLAIN?
SELECT * FROM orders WHERE customer_email LIKE '%gmail%'
```

**Example 7: Check indexes (NEW)**
```
Show me all indexes on the users table in ec-site database
```

**Example 8: Table statistics (NEW)**
```
How big is the orders table? Show me the statistics
```

**Example 9: Export data**
```
Export the first 100 active users to CSV format
SELECT id, email, created_at FROM users WHERE status = 'active' LIMIT 100
```

**Example 10: Get database schema**
```
Show me the complete schema for the ec-site database with an ER diagram
```

**Example 11: Monitor running queries**
```
What queries are currently running on the database?
```

**Example 12: Kill a slow query**
```
Kill process ID 12345
```

## Available Tools

### 1. `query`
Execute SQL queries on MySQL database.

**Parameters:**
- `sql` (required): SQL statement to execute
- `database` (optional): Database name

**Example:**
```json
{
  "sql": "SELECT * FROM users LIMIT 10",
  "database": "ec-site"
}
```

### 2. `list_databases`
List all available MySQL databases.

**Parameters:** None

**Returns:** Array of database names

### 3. `list_tables`
List all tables in a specific database.

**Parameters:**
- `database` (required): Database name

**Returns:** Array of table names

### 4. `describe_table`
Describe the structure of a table.

**Parameters:**
- `database` (required): Database name
- `table` (required): Table name

**Returns:** Array of column definitions

### 5. `explain_query` (NEW - Performance Analysis)
Analyze SQL query execution plan using MySQL EXPLAIN.

**Parameters:**
- `sql` (required): SQL SELECT statement to analyze
- `database` (optional): Database name

**Example:**
```json
{
  "sql": "SELECT * FROM users WHERE email LIKE '%@gmail.com'",
  "database": "ec-site"
}
```

**Returns:**
- Execution plan details (table access type, key usage)
- Performance warnings (full table scan, filesort, temporary tables)
- Index usage recommendations

**Use cases:**
- Identify slow queries before they cause problems
- Find missing indexes
- Optimize complex JOIN queries

### 6. `show_indexes` (NEW - Index Inspection)
Show all indexes for a table.

**Parameters:**
- `database` (required): Database name
- `table` (required): Table name

**Example:**
```json
{
  "database": "ec-site",
  "table": "users"
}
```

**Returns:**
- Index names and types (BTREE, HASH)
- Unique vs non-unique indexes
- Column composition and sequence
- Collation information

**Use cases:**
- Verify indexes exist before querying
- Understand composite index order
- Check index coverage for queries

### 7. `get_table_stats` (NEW - Table Statistics)
Get comprehensive table statistics and metadata.

**Parameters:**
- `database` (required): Database name
- `table` (required): Table name

**Example:**
```json
{
  "database": "ec-site",
  "table": "orders"
}
```

**Returns:**
- Accurate row count (via SELECT COUNT(*))
- Data size and index size (human-readable format)
- Storage engine (InnoDB, MyISAM, etc.)
- Auto-increment value
- Collation
- Created/updated timestamps

**Use cases:**
- Monitor table growth
- Capacity planning
- Database health checks
- Before/after optimization comparison

### 8. `export_data` (NEW - Data Export)
Export query results to JSON or CSV format.

**Parameters:**
- `sql` (required): SQL SELECT statement to execute
- `format` (optional): Output format - "json" or "csv" (default: "json")
- `database` (optional): Database name
- `limit` (optional): Maximum number of rows to export

**Example (JSON):**
```json
{
  "sql": "SELECT * FROM products WHERE category = 'electronics'",
  "format": "json",
  "database": "ec-site",
  "limit": 1000
}
```

**Example (CSV):**
```json
{
  "sql": "SELECT id, name, price FROM products",
  "format": "csv",
  "database": "ec-site"
}
```

**Returns:** Formatted data ready for file export or analysis

**Use cases:**
- Extract data for reporting
- Create backups of specific datasets
- Export for Excel/spreadsheet analysis
- Share query results with team

### 9. `get_foreign_keys` (Schema Inspection)
Get foreign key relationships for a table.

**Parameters:**
- `database` (required): Database name
- `table` (required): Table name

**Example:**
```json
{
  "database": "ec-site",
  "table": "orders"
}
```

**Returns:**
- Foreign key constraint names
- Source and referenced columns
- Referenced tables
- ON UPDATE/DELETE rules

**Use cases:**
- Understand table relationships
- Plan data migrations
- Verify referential integrity
- Document database structure

### 10. `show_processlist` (Administration)
Show currently running MySQL processes and queries.

**Parameters:**
- `full` (optional): Show full query text (default: false)

**Example:**
```json
{
  "full": true
}
```

**Returns:**
- Process ID, user, host, database
- Query text and execution time
- Process state
- Performance warnings (long queries, locks)

**Use cases:**
- Monitor database activity
- Identify slow queries
- Detect locked resources
- Debug performance issues

### 11. `create_backup` (Data Management)
Create SQL backup using mysqldump.

**Parameters:**
- `database` (required): Database name
- `tables` (optional): List of table names (default: all tables)
- `include_data` (optional): Include INSERT statements (default: true)

**Example:**
```json
{
  "database": "ec-site",
  "tables": ["users", "orders"],
  "include_data": true
}
```

**Returns:**
- SQL backup text
- Backup size and statistics

**Use cases:**
- Create database backups
- Export schema only (include_data: false)
- Backup specific tables
- Database migration preparation

### 12. `get_database_schema` (Schema Visualization)
Get complete database schema with all relationships.

**Parameters:**
- `database` (required): Database name
- `format` (optional): Output format - "json" or "mermaid" (default: "json")

**Example:**
```json
{
  "database": "ec-site",
  "format": "mermaid"
}
```

**Returns:**
- All tables with columns and data types
- Foreign key relationships
- Indexes for each table
- Mermaid ER diagram (if format: "mermaid")

**Use cases:**
- Visualize database structure
- Generate ER diagrams
- Document database architecture
- Plan schema changes

### 13. `kill_query` (Administration)
Kill a running MySQL query or connection.

**Parameters:**
- `process_id` (required): Process ID from SHOW PROCESSLIST

**Example:**
```json
{
  "process_id": 12345
}
```

**Returns:**
- Success status
- Killed query information
- User and host details

**Use cases:**
- Stop runaway queries
- Free locked resources
- Emergency database management
- Performance troubleshooting

## MCP Configuration Scopes

Understanding the three configuration scopes:

### 1. Local Scope (`--scope local`)
- **Location**: Current directory only
- **Config file**: `./.mcp.json`
- **Best for**: Testing, project-specific overrides
- **Example**:
  ```bash
  # Only works when you're in this directory
  cd /path/to/project
  claude mcp add mysql --scope local -- python ./src/main.py
  ```

### 2. User Scope (`--scope user`) [Recommended]
- **Location**: User's home directory
- **Config file**: `~/.claude/config.json`
- **Best for**: Personal tools you use across all projects
- **Example**:
  ```bash
  # Works everywhere for this user
  claude mcp add mysql --scope user -- python /absolute/path/to/myql-mcp/src/main.py
  ```

### 3. Project Scope (`--scope project`)
- **Location**: Project root directory
- **Config file**: `./.mcp.json`
- **Best for**: Shared team configurations
- **Example**:
  ```bash
  # Team can commit .mcp.json to git
  cd /path/to/team-project
  claude mcp add mysql --scope project -- python /shared/path/to/myql-mcp/src/main.py
  ```

**Recommendation**: Use `user` scope for personal MySQL MCP server so it's available everywhere, or `project` scope with environment variables for per-project database isolation.

## Configuration Reference

### Environment Variable Overrides

**New in v0.1.0**: You can override any config value using environment variables, allowing a single `config.toml` to serve multiple projects!

**Supported Environment Variables:**
```bash
# MySQL Connection
MYSQL_HOST=localhost              # Override MySQL host
MYSQL_PORT=3306                   # Override MySQL port
MYSQL_USER=root                   # Override MySQL user
MYSQL_PASSWORD=secret             # Override MySQL password
MYSQL_CONNECTION_TIMEOUT=10       # Connection timeout (seconds)
MYSQL_QUERY_TIMEOUT=30            # Query timeout (seconds)

# Database Access Control
MYSQL_DATABASE=myproject_db       # Restrict to specific database (adds to allowed_databases)

# Permissions
MYSQL_ALLOW_WRITE=true           # Allow INSERT, UPDATE (true/false/1/0/yes/no)
MYSQL_ALLOW_DELETE=false         # Allow DELETE, DROP, TRUNCATE
```

**Example: Multi-Project Setup Without Multiple Config Files**
```bash
# Base config.toml has your MySQL credentials
# Each project adds its own database restriction via env var

# Project A
cd /path/to/project-a
claude mcp add mysql -s project -e MYSQL_DATABASE=project_a_db -- uv run --directory /path/to/myql_mcp_sever python src/main.py

# Project B
cd /path/to/project-b
claude mcp add mysql -s project -e MYSQL_DATABASE=project_b_db -- uv run --directory /path/to/myql_mcp_sever python src/main.py
```

### MySQL Configuration
```toml
[mysql]
host = "localhost"          # MySQL server host
port = 3306                 # MySQL server port
user = "root"               # MySQL username
password = "password"       # MySQL password
connection_timeout = 10     # Connection timeout (seconds)
query_timeout = 30          # Query execution timeout (seconds)
```

### Permissions
```toml
[permissions]
allow_write = false         # Allow INSERT, UPDATE operations
allow_delete = false        # Allow DELETE, DROP, TRUNCATE operations
allowed_databases = []      # List of allowed databases (empty = all)
enabled_tools = [           # List of enabled MCP tools
    "query",
    "list_databases",
    "list_tables",
    "describe_table",
    "explain_query",
    "show_indexes",
    "get_table_stats",
    "export_data",
    "get_foreign_keys",
    "show_processlist",
    "create_backup",
    "get_database_schema",
    "kill_query"
]
```

### Logging
```toml
[logging]
enabled = true              # Enable logging
log_queries = true          # Log SQL queries
log_results = true          # Log query results
log_errors = true           # Log errors
log_dir = "./logs"          # Log directory
```

## Project Structure

```
myql-mcp/
├── config.toml                 # Configuration file
├── pyproject.toml              # UV project config
├── requirements.txt            # Python dependencies
├── README.md                   # This file
│
├── src/
│   ├── main.py                # Entry point
│   └── mysql_mcp/
│       ├── __init__.py
│       ├── server.py          # MCP server implementation
│       ├── config.py          # Configuration loader
│       ├── database.py        # MySQL connection & queries
│       ├── tools.py           # MCP tools implementation
│       └── logger.py          # Session logging
│
└── logs/                       # Session logs (auto-created)
```

## Security Features

- **Read-Only by Default**: Write operations disabled unless explicitly enabled
- **Database Whitelisting**: Restrict access to specific databases
- **Query Timeout**: Prevent long-running queries
- **SQL Injection Protection**: Uses parameterized queries where applicable
- **Tool Filtering**: Enable/disable specific tools
- **Safe Query Termination**: Validates process IDs before killing queries

## Session Management

- **Session Start**: When MCP server starts (when Claude Code connects)
- **Session End**: When MCP server stops (when Claude Code disconnects)
- **Auto-cleanup**: Logs are cleared when session ends
- **Session ID**: Timestamp-based unique identifier
- **Query Logging**: All operations logged with duration and results

## Troubleshooting

### Connection Refused
- Verify MySQL server is running
- Check MySQL credentials in `config.toml`
- Ensure MySQL port is accessible

### Permission Denied
- Check `allowed_databases` in `config.toml`
- Verify `allow_write` and `allow_delete` settings
- Ensure MySQL user has required privileges

### Tool Not Available
- Check `enabled_tools` list in `config.toml`
- Restart MCP server after config changes

### MCP Server Not Showing in Claude Code
```bash
# Check if server is configured
claude mcp list

# If not listed, add it again
claude mcp add mysql --scope user -- python /absolute/path/to/myql-mcp/src/main.py

# Get details about the server
claude mcp get mysql
```

### Server Fails to Start
```bash
# Test server manually first
cd /Users/kietnguyen/projects/myql-mcp
python src/main.py

# Check for errors in output
# Common issues:
# - MySQL connection failed → Check config.toml credentials
# - Module not found → Run: uv sync
```

### Wrong Python Version
```bash
# MCP might use different Python than expected
# Specify full path to Python:
claude mcp add mysql --scope user -- /usr/bin/python3 /absolute/path/to/myql-mcp/src/main.py

# Or use virtual environment Python:
claude mcp add mysql --scope user -- /path/to/venv/bin/python /absolute/path/to/myql-mcp/src/main.py
```

### Environment Variables Not Working
```bash
# Use --env flag to pass environment variables
claude mcp add mysql \
  --scope user \
  --env MYSQL_HOST=192.168.1.100 \
  --env MYSQL_PORT=3307 \
  -- python /absolute/path/to/myql-mcp/src/main.py
```

## Development

### Install Dev Dependencies
```bash
pip install -r requirements.txt
```

### Run Tests (if implemented)
```bash
pytest
```

### Code Formatting
```bash
black src/
ruff check src/
```

## License

MIT License - Feel free to use and modify as needed.

## Credits

Built with:
- [Anthropic MCP SDK](https://github.com/anthropics/anthropic-sdk-python)
- [FastAPI](https://fastapi.tiangolo.com/)
- [mysql-connector-python](https://dev.mysql.com/doc/connector-python/en/)

---

**Happy Querying! 🚀**
