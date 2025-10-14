"""Session logging for MySQL MCP Server."""

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import Config


class QueryLog:
    """Single query log entry."""

    def __init__(
        self,
        tool: str,
        database: Optional[str] = None,
        sql: Optional[str] = None,
        success: bool = True,
        error: Optional[str] = None,
        result: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[float] = None,
    ):
        self.timestamp = datetime.now()
        self.tool = tool
        self.database = database
        self.sql = sql
        self.success = success
        self.error = error
        self.result = result
        self.duration_ms = duration_ms

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "tool": self.tool,
            "database": self.database,
            "sql": self.sql,
            "success": self.success,
            "error": self.error,
            "result": self.result,
            "duration_ms": self.duration_ms,
        }

    def to_log_line(self) -> str:
        """Convert to human-readable log line."""
        time_str = self.timestamp.strftime("%H:%M:%S")
        status = "✓" if self.success else "✗"

        if self.error:
            return f"[{time_str}] {status} Error: {self.error}"

        if self.tool == "query":
            rows = self.result.get("row_count", 0) if self.result else 0
            duration = f"{int(self.duration_ms)}ms" if self.duration_ms else "N/A"
            return (
                f"[{time_str}] {status} Tool: {self.tool} | "
                f"DB: {self.database} | SQL: {self.sql[:50]}... | "
                f"Result: {rows} rows ({duration})"
            )
        elif self.tool == "list_databases":
            count = len(self.result) if self.result else 0
            return f"[{time_str}] {status} Tool: {self.tool} | Result: {count} databases"
        elif self.tool == "list_tables":
            count = len(self.result) if self.result else 0
            return (
                f"[{time_str}] {status} Tool: {self.tool} | "
                f"DB: {self.database} | Result: {count} tables"
            )
        elif self.tool == "describe_table":
            count = len(self.result) if self.result else 0
            return (
                f"[{time_str}] {status} Tool: {self.tool} | "
                f"DB: {self.database} | Result: {count} columns"
            )

        return f"[{time_str}] {status} Tool: {self.tool}"


class SessionLogger:
    """Logger for MCP server session."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, config: Optional[Config] = None):
        """Singleton pattern for session logger."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, config: Optional[Config] = None):
        """Initialize session logger.

        Args:
            config: Configuration instance
        """
        if self._initialized:
            return

        self.config = config
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.logs: List[QueryLog] = []
        self._log_file: Optional[Path] = None

        if config and config.is_logging_enabled():
            log_dir = config.get_log_dir()
            log_dir.mkdir(parents=True, exist_ok=True)
            self._log_file = log_dir / f"session_{self.session_id}.log"

            # Write session header
            self._write_to_file(
                f"{'='*60}\n"
                f"MySQL MCP Server - Session Log\n"
                f"Session: {self.session_id}\n"
                f"Started: {datetime.now().isoformat()}\n"
                f"{'='*60}\n\n"
            )

        self._initialized = True

    def log_query(
        self,
        tool: str,
        database: Optional[str] = None,
        sql: Optional[str] = None,
        success: bool = True,
        error: Optional[str] = None,
        result: Optional[Any] = None,
        duration_ms: Optional[float] = None,
    ) -> None:
        """Log a query execution.

        Args:
            tool: Tool name
            database: Database name
            sql: SQL query
            success: Whether query succeeded
            error: Error message if failed
            result: Query result
            duration_ms: Execution duration in milliseconds
        """
        log_entry = QueryLog(
            tool=tool,
            database=database,
            sql=sql,
            success=success,
            error=error,
            result=result,
            duration_ms=duration_ms,
        )

        self.logs.append(log_entry)

        if self._log_file:
            self._write_to_file(log_entry.to_log_line() + "\n")

            # Write detailed results if configured
            if self.config and self.config.logging.get("log_results", True):
                # Write full details in JSON
                self._write_to_file(f"  Details: {json.dumps(log_entry.to_dict(), indent=2)}\n")

                # Write human-readable query results
                if result and not error:
                    self._write_to_file(self._format_result(tool, result) + "\n")

                self._write_to_file("\n")

    def _format_result(self, tool: str, result: Any) -> str:
        """Format query result for human-readable logging.

        Args:
            tool: Tool name
            result: Query result

        Returns:
            Formatted result string
        """
        output = "  Query Results:\n"

        if tool == "query":
            # Query results with data
            if isinstance(result, dict) and "data" in result:
                data = result.get("data", [])
                row_count = result.get("row_count", 0)

                if row_count == 0:
                    output += "    (No rows returned)\n"
                elif row_count <= 10:
                    # Show all rows if 10 or less
                    output += f"    Returned {row_count} row(s):\n"
                    for i, row in enumerate(data, 1):
                        output += f"    Row {i}: {json.dumps(row, ensure_ascii=False)}\n"
                else:
                    # Show first 5 and last 5 if more than 10
                    output += f"    Returned {row_count} row(s) (showing first 5 and last 5):\n"
                    for i, row in enumerate(data[:5], 1):
                        output += f"    Row {i}: {json.dumps(row, ensure_ascii=False)}\n"
                    output += "    ...\n"
                    for i, row in enumerate(data[-5:], row_count - 4):
                        output += f"    Row {i}: {json.dumps(row, ensure_ascii=False)}\n"

        elif tool == "list_databases":
            # List of databases
            if isinstance(result, list):
                output += f"    Databases ({len(result)}):\n"
                for db in result:
                    output += f"      - {db}\n"

        elif tool == "list_tables":
            # List of tables
            if isinstance(result, list):
                output += f"    Tables ({len(result)}):\n"
                for table in result:
                    output += f"      - {table}\n"

        elif tool == "describe_table":
            # Table structure
            if isinstance(result, list):
                output += f"    Columns ({len(result)}):\n"
                for col in result:
                    col_name = col.get("Field", "")
                    col_type = col.get("Type", "")
                    col_null = col.get("Null", "")
                    col_key = col.get("Key", "")
                    output += f"      - {col_name} ({col_type})"
                    if col_key:
                        output += f" [{col_key}]"
                    if col_null == "NO":
                        output += " NOT NULL"
                    output += "\n"

        return output

    def _write_to_file(self, content: str) -> None:
        """Write content to log file.

        Args:
            content: Content to write
        """
        if self._log_file:
            with open(self._log_file, "a", encoding="utf-8") as f:
                f.write(content)

    def get_logs(self) -> List[Dict[str, Any]]:
        """Get all logs as dictionaries.

        Returns:
            List of log entries
        """
        return [log.to_dict() for log in self.logs]

    def get_stats(self) -> Dict[str, Any]:
        """Get session statistics.

        Returns:
            Dictionary containing session stats
        """
        total_queries = len(self.logs)
        successful = sum(1 for log in self.logs if log.success)
        errors = total_queries - successful

        # Calculate average duration
        durations = [log.duration_ms for log in self.logs if log.duration_ms is not None]
        avg_duration = sum(durations) / len(durations) if durations else 0

        # Most used database
        databases = [log.database for log in self.logs if log.database]
        most_used_db = max(set(databases), key=databases.count) if databases else None

        # Most used tool
        tools = [log.tool for log in self.logs]
        most_used_tool = max(set(tools), key=tools.count) if tools else None

        return {
            "session_id": self.session_id,
            "total_queries": total_queries,
            "successful": successful,
            "errors": errors,
            "avg_duration_ms": round(avg_duration, 2),
            "most_used_db": most_used_db,
            "most_used_tool": most_used_tool,
        }

    def clear_logs(self) -> None:
        """Clear all logs and delete log file."""
        self.logs.clear()

        if self._log_file and self._log_file.exists():
            self._log_file.unlink()

    def close(self) -> None:
        """Close logger and clean up."""
        if self._log_file:
            self._write_to_file(
                f"\n{'='*60}\n" f"Session ended: {datetime.now().isoformat()}\n" f"{'='*60}\n"
            )

        # Clear logs on session end
        self.clear_logs()


def get_logger(config: Optional[Config] = None) -> SessionLogger:
    """Get global logger instance.

    Args:
        config: Configuration instance

    Returns:
        SessionLogger instance
    """
    return SessionLogger(config)
