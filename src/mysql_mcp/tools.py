"""MCP tools implementation for MySQL operations."""

import time
from typing import Any, Dict, List, Optional

from .config import Config
from .database import MySQLDatabase
from .logger import SessionLogger


class MySQLTools:
    """MCP tools for MySQL database operations."""

    def __init__(self, config: Config, database: MySQLDatabase, logger: SessionLogger):
        """Initialize MySQL tools.

        Args:
            config: Configuration instance
            database: Database instance
            logger: Logger instance
        """
        self.config = config
        self.database = database
        self.logger = logger

    def query(self, sql: str, database: Optional[str] = None) -> Dict[str, Any]:
        """Execute SQL query.

        Args:
            sql: SQL statement to execute
            database: Database name (optional)

        Returns:
            Query result dictionary
        """
        start_time = time.time()
        try:
            result = self.database.execute_query(sql, database)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="query",
                database=database,
                sql=sql,
                success=True,
                result=result,
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="query",
                database=database,
                sql=sql,
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg, "database": database, "sql": sql}

    def list_databases(self) -> List[str]:
        """List all available databases.

        Returns:
            List of database names
        """
        start_time = time.time()
        try:
            databases = self.database.list_databases()
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="list_databases",
                success=True,
                result=databases,
                duration_ms=duration_ms,
            )

            return databases

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="list_databases", success=False, error=error_msg, duration_ms=duration_ms
            )

            raise

    def list_tables(self, database: str) -> List[str]:
        """List all tables in a database.

        Args:
            database: Database name

        Returns:
            List of table names
        """
        start_time = time.time()
        try:
            tables = self.database.list_tables(database)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="list_tables",
                database=database,
                success=True,
                result=tables,
                duration_ms=duration_ms,
            )

            return tables

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="list_tables",
                database=database,
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            raise

    def describe_table(self, database: str, table: str) -> List[Dict[str, Any]]:
        """Describe table structure.

        Args:
            database: Database name
            table: Table name

        Returns:
            List of column definitions
        """
        start_time = time.time()
        try:
            columns = self.database.describe_table(database, table)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="describe_table",
                database=database,
                sql=f"DESCRIBE {table}",
                success=True,
                result=columns,
                duration_ms=duration_ms,
            )

            return columns

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="describe_table",
                database=database,
                sql=f"DESCRIBE {table}",
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            raise

    def explain_query(self, sql: str, database: Optional[str] = None) -> Dict[str, Any]:
        """Analyze query execution plan with EXPLAIN.

        Args:
            sql: SQL SELECT statement to analyze
            database: Database name (optional)

        Returns:
            Dictionary containing EXPLAIN results and analysis
        """
        start_time = time.time()
        try:
            result = self.database.explain_query(sql, database)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="explain_query",
                database=database,
                sql=sql,
                success=True,
                result=result,
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="explain_query",
                database=database,
                sql=sql,
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg, "database": database, "sql": sql}

    def show_indexes(self, database: str, table: str) -> Dict[str, Any]:
        """Show all indexes for a table.

        Args:
            database: Database name
            table: Table name

        Returns:
            Dictionary containing index information
        """
        start_time = time.time()
        try:
            result = self.database.show_indexes(database, table)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="show_indexes",
                database=database,
                sql=f"SHOW INDEX FROM {table}",
                success=True,
                result=result,
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="show_indexes",
                database=database,
                sql=f"SHOW INDEX FROM {table}",
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg, "database": database, "table": table}

    def get_table_stats(self, database: str, table: str) -> Dict[str, Any]:
        """Get table statistics and metadata.

        Args:
            database: Database name
            table: Table name

        Returns:
            Dictionary containing table statistics
        """
        start_time = time.time()
        try:
            result = self.database.get_table_stats(database, table)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="get_table_stats",
                database=database,
                sql=f"SHOW TABLE STATUS LIKE '{table}'",
                success=True,
                result=result,
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="get_table_stats",
                database=database,
                sql=f"SHOW TABLE STATUS LIKE '{table}'",
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg, "database": database, "table": table}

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
        start_time = time.time()
        try:
            result = self.database.export_data(sql, format, database, limit)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="export_data",
                database=database,
                sql=sql,
                success=True,
                result={"format": format, "row_count": result.get("row_count", 0)},
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="export_data",
                database=database,
                sql=sql,
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg, "database": database, "sql": sql}

    def get_foreign_keys(self, database: str, table: str) -> Dict[str, Any]:
        """Get foreign key relationships for a table.

        Args:
            database: Database name
            table: Table name

        Returns:
            Dictionary containing foreign key information
        """
        start_time = time.time()
        try:
            result = self.database.get_foreign_keys(database, table)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="get_foreign_keys",
                database=database,
                sql=f"Query foreign keys for {table}",
                success=True,
                result=result,
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="get_foreign_keys",
                database=database,
                sql=f"Query foreign keys for {table}",
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg, "database": database, "table": table}

    def show_processlist(self, full: bool = False) -> Dict[str, Any]:
        """Show currently running MySQL processes/queries.

        Args:
            full: If True, show full query text

        Returns:
            Dictionary containing process list information
        """
        start_time = time.time()
        try:
            result = self.database.show_processlist(full)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="show_processlist",
                sql="SHOW PROCESSLIST",
                success=True,
                result={"process_count": result["process_count"]},
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="show_processlist",
                sql="SHOW PROCESSLIST",
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg}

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
        start_time = time.time()
        try:
            result = self.database.create_backup(database, tables, include_data)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="create_backup",
                database=database,
                sql=f"mysqldump {database} {tables if tables else 'all tables'}",
                success=True,
                result={"statistics": result["statistics"]},
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="create_backup",
                database=database,
                sql=f"mysqldump {database}",
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg, "database": database}

    def get_database_schema(self, database: str, format: str = "json") -> Dict[str, Any]:
        """Get complete database schema with relationships.

        Args:
            database: Database name
            format: Output format ('json' or 'mermaid')

        Returns:
            Dictionary containing complete schema information
        """
        start_time = time.time()
        try:
            result = self.database.get_database_schema(database, format)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="get_database_schema",
                database=database,
                sql=f"Get schema for {database}",
                success=True,
                result={"format": format, "table_count": result.get("table_count", 0)},
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="get_database_schema",
                database=database,
                sql=f"Get schema for {database}",
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg, "database": database}

    def kill_query(self, process_id: int) -> Dict[str, Any]:
        """Kill a running MySQL query/connection.

        Args:
            process_id: Process ID from SHOW PROCESSLIST

        Returns:
            Dictionary containing kill status
        """
        start_time = time.time()
        try:
            result = self.database.kill_query(process_id)
            duration_ms = (time.time() - start_time) * 1000

            self.logger.log_query(
                tool="kill_query",
                sql=f"KILL {process_id}",
                success=result.get("success", False),
                result=result,
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            self.logger.log_query(
                tool="kill_query",
                sql=f"KILL {process_id}",
                success=False,
                error=error_msg,
                duration_ms=duration_ms,
            )

            return {"error": error_msg, "process_id": process_id}
