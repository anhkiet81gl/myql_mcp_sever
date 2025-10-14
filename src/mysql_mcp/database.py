"""Database connection and query execution for MySQL MCP Server."""

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

import mysql.connector
from mysql.connector import Error

from .config import Config


class MySQLDatabase:
    """MySQL database connection and query manager."""

    def __init__(self, config: Config):
        """Initialize database manager.

        Args:
            config: Configuration instance
        """
        self.config = config
        self._connection: Optional[mysql.connector.MySQLConnection] = None

    def _get_connection(self, database: Optional[str] = None) -> mysql.connector.MySQLConnection:
        """Get MySQL connection.

        Args:
            database: Optional database name to connect to

        Returns:
            MySQL connection object

        Raises:
            Error: If connection fails
        """
        mysql_config = self.config.mysql

        connection_params = {
            "host": mysql_config.get("host", "localhost"),
            "port": int(mysql_config.get("port", 3306)),
            "user": mysql_config.get("user", "root"),
            "password": mysql_config.get("password", ""),
            "connection_timeout": mysql_config.get("connection_timeout", 10),
        }

        if database:
            connection_params["database"] = database

        return mysql.connector.connect(**connection_params)

    def _is_read_only_query(self, sql: str) -> bool:
        """Check if SQL statement is read-only.

        Args:
            sql: SQL statement to check

        Returns:
            True if query is read-only
        """
        # Remove comments and extra whitespace
        sql_clean = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
        sql_clean = re.sub(r"--.*$", "", sql_clean, flags=re.MULTILINE)
        sql_clean = sql_clean.strip().upper()

        # Read-only commands
        read_only_commands = ["SELECT", "SHOW", "DESCRIBE", "DESC", "EXPLAIN"]

        for cmd in read_only_commands:
            if sql_clean.startswith(cmd):
                return True

        return False

    def _is_write_query(self, sql: str) -> bool:
        """Check if SQL statement is a write operation (INSERT, UPDATE).

        Args:
            sql: SQL statement to check

        Returns:
            True if query is write operation
        """
        sql_clean = sql.strip().upper()
        write_commands = ["INSERT", "UPDATE"]

        for cmd in write_commands:
            if sql_clean.startswith(cmd):
                return True

        return False

    def _is_delete_query(self, sql: str) -> bool:
        """Check if SQL statement is a delete operation.

        Args:
            sql: SQL statement to check

        Returns:
            True if query is delete operation
        """
        sql_clean = sql.strip().upper()
        delete_commands = ["DELETE", "DROP", "TRUNCATE"]

        for cmd in delete_commands:
            if sql_clean.startswith(cmd):
                return True

        return False

    def _serialize_value(self, obj: Any) -> Any:
        """Serialize value for JSON output.

        Args:
            obj: Value to serialize

        Returns:
            JSON-serializable value
        """
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        if isinstance(obj, Decimal):
            return float(obj)
        if isinstance(obj, bytes):
            return obj.decode("utf-8")
        return obj

    def execute_query(self, sql: str, database: Optional[str] = None) -> Dict[str, Any]:
        """Execute SQL query and return results.

        Args:
            sql: SQL statement to execute
            database: Database name (optional)

        Returns:
            Dictionary containing query results or error

        Raises:
            ValueError: If query is not allowed by permissions
        """
        # Check database permission
        if database and not self.config.is_database_allowed(database):
            raise ValueError(f"Database '{database}' is not in allowed_databases list")

        # Check query permissions
        if self._is_delete_query(sql) and not self.config.is_delete_allowed():
            raise ValueError(
                "DELETE operations are not allowed. Set allow_delete=true in config.toml"
            )

        if self._is_write_query(sql) and not self.config.is_write_allowed():
            raise ValueError(
                "WRITE operations are not allowed. Set allow_write=true in config.toml"
            )

        if not (
            self._is_read_only_query(sql) or self._is_write_query(sql) or self._is_delete_query(sql)
        ):
            raise ValueError(
                "Query type not recognized. Only SELECT, SHOW, DESCRIBE, EXPLAIN, "
                "INSERT, UPDATE, DELETE are allowed"
            )

        connection = None
        try:
            connection = self._get_connection(database)
            cursor = connection.cursor()

            # Set query timeout
            query_timeout = self.config.mysql.get("query_timeout", 30)
            cursor.execute(f"SET SESSION MAX_EXECUTION_TIME={query_timeout * 1000}")

            # Execute query
            cursor.execute(sql)

            # Handle different query types
            if self._is_write_query(sql) or self._is_delete_query(sql):
                connection.commit()
                return {
                    "success": True,
                    "affected_rows": cursor.rowcount,
                    "database": database,
                }

            # Fetch results for read queries
            results = cursor.fetchall()

            if not results:
                return {"database": database, "row_count": 0, "data": []}

            # Get column names
            columns = [desc[0] for desc in cursor.description]

            # Convert to list of dictionaries
            data = []
            for row in results:
                row_dict = {}
                for idx, col in enumerate(columns):
                    row_dict[col] = self._serialize_value(row[idx])
                data.append(row_dict)

            # Normalize SHOW TABLES output
            if sql.strip().upper().startswith("SHOW TABLES"):
                normalized_data = []
                for item in data:
                    table_name = list(item.values())[0]
                    normalized_data.append({"table_name": table_name})
                data = normalized_data

            return {"database": database, "row_count": len(results), "data": data}

        except Error as e:
            raise RuntimeError(f"MySQL Error: {str(e)}")
        finally:
            if connection and connection.is_connected():
                cursor.close()
                connection.close()

    def list_databases(self) -> List[str]:
        """List all available databases.

        Returns:
            List of database names
        """
        result = self.execute_query("SHOW DATABASES")
        databases = [row["Database"] for row in result["data"]]

        # Filter by allowed databases if configured
        allowed_databases = self.config.permissions.get("allowed_databases", [])
        if allowed_databases:
            databases = [db for db in databases if db in allowed_databases]

        return databases

    def list_tables(self, database: str) -> List[str]:
        """List all tables in a database.

        Args:
            database: Database name

        Returns:
            List of table names
        """
        result = self.execute_query("SHOW TABLES", database)
        return [row["table_name"] for row in result["data"]]

    def describe_table(self, database: str, table: str) -> List[Dict[str, Any]]:
        """Describe table structure.

        Args:
            database: Database name
            table: Table name

        Returns:
            List of column definitions
        """
        result = self.execute_query(f"DESCRIBE `{table}`", database)
        return result["data"]

    def explain_query(self, sql: str, database: Optional[str] = None) -> Dict[str, Any]:
        """Analyze query execution plan with EXPLAIN.

        Args:
            sql: SQL SELECT statement to analyze
            database: Database name (optional)

        Returns:
            Dictionary containing EXPLAIN results and analysis
        """
        # Validate it's a SELECT query
        sql_clean = sql.strip().upper()
        if not sql_clean.startswith("SELECT"):
            raise ValueError("EXPLAIN only works with SELECT queries")

        # Execute EXPLAIN
        explain_sql = f"EXPLAIN {sql}"
        result = self.execute_query(explain_sql, database)

        # Add human-readable analysis
        analysis = []
        for row in result["data"]:
            # Check for performance issues
            if row.get("type") == "ALL":
                analysis.append("⚠️ Full table scan detected - consider adding index")
            if row.get("Extra") and "Using filesort" in row.get("Extra", ""):
                analysis.append("⚠️ Filesort detected - query may be slow on large datasets")
            if row.get("Extra") and "Using temporary" in row.get("Extra", ""):
                analysis.append("⚠️ Temporary table used - may impact performance")
            if row.get("key") is None and row.get("possible_keys"):
                analysis.append("⚠️ No index used despite available indexes")

        return {
            "database": database,
            "query": sql,
            "explain_plan": result["data"],
            "analysis": analysis if analysis else ["✓ Query looks optimized"],
            "row_count": result["row_count"],
        }

    def show_indexes(self, database: str, table: str) -> Dict[str, Any]:
        """Show all indexes for a table.

        Args:
            database: Database name
            table: Table name

        Returns:
            Dictionary containing index information
        """
        result = self.execute_query(f"SHOW INDEX FROM `{table}`", database)

        # Group indexes by name
        indexes = {}
        for row in result["data"]:
            idx_name = row["Key_name"]
            if idx_name not in indexes:
                indexes[idx_name] = {
                    "name": idx_name,
                    "unique": row["Non_unique"] == 0,
                    "type": row["Index_type"],
                    "columns": [],
                }
            indexes[idx_name]["columns"].append(
                {
                    "name": row["Column_name"],
                    "sequence": row["Seq_in_index"],
                    "collation": row["Collation"],
                }
            )

        return {
            "database": database,
            "table": table,
            "indexes": list(indexes.values()),
            "index_count": len(indexes),
        }

    def get_table_stats(self, database: str, table: str) -> Dict[str, Any]:
        """Get table statistics and metadata.

        Args:
            database: Database name
            table: Table name

        Returns:
            Dictionary containing table statistics
        """
        # Get table status
        result = self.execute_query(f"SHOW TABLE STATUS LIKE '{table}'", database)

        if not result["data"]:
            raise ValueError(f"Table '{table}' not found in database '{database}'")

        stats = result["data"][0]

        # Get row count with SELECT COUNT(*)
        count_result = self.execute_query(f"SELECT COUNT(*) as count FROM `{table}`", database)
        actual_rows = count_result["data"][0]["count"]

        # Format sizes in human-readable format
        def format_size(bytes_val):
            if bytes_val is None:
                return "N/A"
            for unit in ["B", "KB", "MB", "GB"]:
                if bytes_val < 1024:
                    return f"{bytes_val:.2f} {unit}"
                bytes_val /= 1024
            return f"{bytes_val:.2f} TB"

        data_length = stats.get("Data_length", 0) or 0
        index_length = stats.get("Index_length", 0) or 0
        total_size = data_length + index_length

        return {
            "database": database,
            "table": table,
            "engine": stats.get("Engine"),
            "row_count": actual_rows,
            "avg_row_length": stats.get("Avg_row_length"),
            "data_size": format_size(data_length),
            "index_size": format_size(index_length),
            "total_size": format_size(total_size),
            "auto_increment": stats.get("Auto_increment"),
            "collation": stats.get("Collation"),
            "created": self._serialize_value(stats.get("Create_time")),
            "updated": self._serialize_value(stats.get("Update_time")),
        }

    def export_data(
        self,
        sql: str,
        format: str = "json",
        database: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Export query results to specified format.

        Args:
            sql: SQL SELECT statement to execute
            format: Output format ('json' or 'csv')
            database: Database name (optional)
            limit: Maximum number of rows to export (optional)

        Returns:
            Dictionary containing exported data
        """
        # Validate it's a SELECT query
        sql_clean = sql.strip().upper()
        if not sql_clean.startswith("SELECT"):
            raise ValueError("Export only works with SELECT queries")

        # Add LIMIT if specified
        if limit and "LIMIT" not in sql_clean:
            sql = f"{sql.rstrip(';')} LIMIT {limit}"

        # Execute query
        result = self.execute_query(sql, database)

        if format.lower() == "json":
            import json

            return {
                "database": database,
                "format": "json",
                "row_count": result["row_count"],
                "data": json.dumps(result["data"], indent=2, ensure_ascii=False),
            }

        elif format.lower() == "csv":
            import csv
            from io import StringIO

            if not result["data"]:
                return {
                    "database": database,
                    "format": "csv",
                    "row_count": 0,
                    "data": "",
                }

            output = StringIO()
            writer = csv.DictWriter(output, fieldnames=result["data"][0].keys())
            writer.writeheader()
            writer.writerows(result["data"])

            return {
                "database": database,
                "format": "csv",
                "row_count": result["row_count"],
                "data": output.getvalue(),
            }

        else:
            raise ValueError(f"Unsupported format: {format}. Use 'json' or 'csv'")

    def get_foreign_keys(self, database: str, table: str) -> Dict[str, Any]:
        """Get foreign key relationships for a table.

        Args:
            database: Database name
            table: Table name

        Returns:
            Dictionary containing foreign key information
        """
        # Query information_schema for foreign keys
        query = """
            SELECT
                CONSTRAINT_NAME,
                COLUMN_NAME,
                REFERENCED_TABLE_NAME,
                REFERENCED_COLUMN_NAME,
                UPDATE_RULE,
                DELETE_RULE
            FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = %s
              AND TABLE_NAME = %s
              AND REFERENCED_TABLE_NAME IS NOT NULL
            ORDER BY CONSTRAINT_NAME, ORDINAL_POSITION
        """

        connection = None
        try:
            connection = self._get_connection(database)
            cursor = connection.cursor()
            cursor.execute(query, (database, table))
            results = cursor.fetchall()

            # Group foreign keys by constraint name
            foreign_keys = {}
            for row in results:
                constraint_name = row[0]
                if constraint_name not in foreign_keys:
                    foreign_keys[constraint_name] = {
                        "constraint_name": constraint_name,
                        "columns": [],
                        "referenced_table": row[2],
                        "referenced_columns": [],
                        "update_rule": row[4],
                        "delete_rule": row[5],
                    }
                foreign_keys[constraint_name]["columns"].append(row[1])
                foreign_keys[constraint_name]["referenced_columns"].append(row[3])

            return {
                "database": database,
                "table": table,
                "foreign_keys": list(foreign_keys.values()),
                "foreign_key_count": len(foreign_keys),
            }

        except Error as e:
            raise RuntimeError(f"MySQL Error: {str(e)}")
        finally:
            if connection and connection.is_connected():
                cursor.close()
                connection.close()

    def show_processlist(self, full: bool = False) -> Dict[str, Any]:
        """Show currently running MySQL processes/queries.

        Args:
            full: If True, show full query text (default: False)

        Returns:
            Dictionary containing process list information
        """
        query = "SHOW FULL PROCESSLIST" if full else "SHOW PROCESSLIST"
        result = self.execute_query(query)

        # Add analysis
        analysis = []
        long_queries = [row for row in result["data"] if row.get("Time") and int(row["Time"]) > 10]
        if long_queries:
            analysis.append(f"⚠️ {len(long_queries)} queries running longer than 10 seconds")

        locked_queries = [
            row
            for row in result["data"]
            if row.get("State") and "lock" in row.get("State", "").lower()
        ]
        if locked_queries:
            analysis.append(f"⚠️ {len(locked_queries)} queries waiting for locks")

        return {
            "processes": result["data"],
            "process_count": result["row_count"],
            "analysis": analysis if analysis else ["✓ No performance issues detected"],
        }

    def create_backup(
        self,
        database: str,
        tables: Optional[List[str]] = None,
        include_data: bool = True,
    ) -> Dict[str, Any]:
        """Create a SQL backup of database or specific tables.

        Args:
            database: Database name
            tables: List of table names (None = all tables)
            include_data: Include INSERT statements (default: True)

        Returns:
            Dictionary containing SQL backup
        """
        import subprocess

        # Check database permission
        if not self.config.is_database_allowed(database):
            raise ValueError(f"Database '{database}' is not in allowed_databases list")

        mysql_config = self.config.mysql

        # Build mysqldump command
        cmd = [
            "mysqldump",
            f"--host={mysql_config.get('host', 'localhost')}",
            f"--port={mysql_config.get('port', 3306)}",
            f"--user={mysql_config.get('user', 'root')}",
            f"--password={mysql_config.get('password', '')}",
            "--single-transaction",
            "--routines",
            "--triggers",
        ]

        if not include_data:
            cmd.append("--no-data")

        cmd.append(database)

        if tables:
            cmd.extend(tables)

        try:
            # Execute mysqldump
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,  # 5 minute timeout
            )

            if result.returncode != 0:
                raise RuntimeError(f"mysqldump failed: {result.stderr}")

            backup_sql = result.stdout

            # Get backup statistics
            line_count = len(backup_sql.split("\n"))
            size_bytes = len(backup_sql.encode("utf-8"))

            def format_size(bytes_val):
                for unit in ["B", "KB", "MB", "GB"]:
                    if bytes_val < 1024:
                        return f"{bytes_val:.2f} {unit}"
                    bytes_val /= 1024
                return f"{bytes_val:.2f} TB"

            return {
                "database": database,
                "tables": tables if tables else "all",
                "include_data": include_data,
                "backup_sql": backup_sql,
                "statistics": {
                    "line_count": line_count,
                    "size": format_size(size_bytes),
                },
            }

        except subprocess.TimeoutExpired:
            raise RuntimeError("Backup operation timed out after 5 minutes")
        except FileNotFoundError:
            raise RuntimeError("mysqldump command not found. Please install MySQL client tools.")

    def get_database_schema(self, database: str, format: str = "json") -> Dict[str, Any]:
        """Get complete database schema with relationships.

        Args:
            database: Database name
            format: Output format ('json' or 'mermaid')

        Returns:
            Dictionary containing complete schema information
        """
        # Check database permission
        if not self.config.is_database_allowed(database):
            raise ValueError(f"Database '{database}' is not in allowed_databases list")

        # Get all tables
        tables = self.list_tables(database)

        schema = {"database": database, "tables": {}}

        # Collect information for each table
        for table in tables:
            # Get columns
            columns_result = self.execute_query(f"DESCRIBE `{table}`", database)
            columns = columns_result["data"]

            # Get foreign keys
            fk_query = """
                SELECT
                    CONSTRAINT_NAME,
                    COLUMN_NAME,
                    REFERENCED_TABLE_NAME,
                    REFERENCED_COLUMN_NAME,
                    UPDATE_RULE,
                    DELETE_RULE
                FROM information_schema.KEY_COLUMN_USAGE
                WHERE TABLE_SCHEMA = %s
                  AND TABLE_NAME = %s
                  AND REFERENCED_TABLE_NAME IS NOT NULL
                ORDER BY CONSTRAINT_NAME, ORDINAL_POSITION
            """

            connection = None
            try:
                connection = self._get_connection(database)
                cursor = connection.cursor()
                cursor.execute(fk_query, (database, table))
                fk_results = cursor.fetchall()

                # Group foreign keys
                foreign_keys = {}
                for row in fk_results:
                    constraint_name = row[0]
                    if constraint_name not in foreign_keys:
                        foreign_keys[constraint_name] = {
                            "constraint_name": constraint_name,
                            "columns": [],
                            "referenced_table": row[2],
                            "referenced_columns": [],
                            "update_rule": row[4],
                            "delete_rule": row[5],
                        }
                    foreign_keys[constraint_name]["columns"].append(row[1])
                    foreign_keys[constraint_name]["referenced_columns"].append(row[3])

                # Get indexes
                idx_result = self.execute_query(f"SHOW INDEX FROM `{table}`", database)
                indexes = {}
                for row in idx_result["data"]:
                    idx_name = row["Key_name"]
                    if idx_name not in indexes:
                        indexes[idx_name] = {
                            "name": idx_name,
                            "unique": row["Non_unique"] == 0,
                            "type": row["Index_type"],
                            "columns": [],
                        }
                    indexes[idx_name]["columns"].append(row["Column_name"])

                schema["tables"][table] = {
                    "columns": columns,
                    "foreign_keys": list(foreign_keys.values()),
                    "indexes": list(indexes.values()),
                }

            finally:
                if connection and connection.is_connected():
                    cursor.close()
                    connection.close()

        # Format output
        if format.lower() == "mermaid":
            return {
                "database": database,
                "format": "mermaid",
                "diagram": self._generate_mermaid_diagram(schema),
            }
        else:
            return {
                "database": database,
                "format": "json",
                "schema": schema,
                "table_count": len(tables),
            }

    def _generate_mermaid_diagram(self, schema: Dict[str, Any]) -> str:
        """Generate Mermaid ER diagram from schema.

        Args:
            schema: Schema dictionary

        Returns:
            Mermaid diagram string
        """
        lines = ["erDiagram"]

        # Add tables with columns
        for table_name, table_info in schema["tables"].items():
            lines.append(f"    {table_name} {{")
            for col in table_info["columns"]:
                col_type = col["Type"]
                col_name = col["Field"]
                key_marker = ""
                if col["Key"] == "PRI":
                    key_marker = " PK"
                elif col["Key"] == "UNI":
                    key_marker = " UK"
                lines.append(f'        {col_type} {col_name}{key_marker} "{col.get("Null", "")}"')
            lines.append("    }")

        # Add relationships
        for table_name, table_info in schema["tables"].items():
            for fk in table_info["foreign_keys"]:
                ref_table = fk["referenced_table"]
                # Determine relationship cardinality
                # Using standard notation: ||--o{ (one to many)
                lines.append(f"    {ref_table} ||--o{{ {table_name} : has")

        return "\n".join(lines)

    def kill_query(self, process_id: int) -> Dict[str, Any]:
        """Kill a running MySQL query/connection.

        Args:
            process_id: Process ID from SHOW PROCESSLIST

        Returns:
            Dictionary containing kill status
        """
        # Get process info first
        processlist = self.show_processlist(full=False)
        target_process = None

        for proc in processlist["processes"]:
            if proc.get("Id") == process_id:
                target_process = proc
                break

        if not target_process:
            raise ValueError(f"Process ID {process_id} not found")

        # Execute KILL command
        try:
            self.execute_query(f"KILL {process_id}")
            return {
                "success": True,
                "process_id": process_id,
                "killed_query": target_process.get("Info", "N/A"),
                "user": target_process.get("User", "N/A"),
                "host": target_process.get("Host", "N/A"),
                "database": target_process.get("db", "N/A"),
            }
        except Exception as e:
            return {
                "success": False,
                "process_id": process_id,
                "error": str(e),
            }
