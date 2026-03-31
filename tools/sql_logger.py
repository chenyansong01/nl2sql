"""
SQL execution logger for NL2SQL system.
M5: Records SQL execution history with structured logging,
including blocked queries and interception reasons.
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

_PROJECT_ROOT = Path(__file__).parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


class SQLLogger:
    """
    In-memory SQL execution logger.

    Records each SQL execution with:
    - SQL text
    - Execution result (ok/blocked/error)
    - Error code and reason
    - Execution time
    - Timestamp
    """

    def __init__(self):
        self._logs: List[Dict[str, Any]] = []

    def log(
        self,
        sql: str,
        result: Dict[str, Any],
        question: str = "",
        session_id: str = "",
    ) -> Dict[str, Any]:
        """
        Log a SQL execution event.

        Args:
            sql: The SQL that was executed or blocked
            result: The sandbox_query result dict
            question: Original user question
            session_id: Session identifier

        Returns:
            The log entry that was created
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "session_id": session_id,
            "question": question,
            "sql": sql,
            "ok": result.get("ok", False),
            "blocked": result.get("blocked", False),
            "block_reason": result.get("block_reason"),
            "error": result.get("error"),
            "error_code": result.get("error_code"),
            "row_count": result.get("row_count", 0),
            "execution_time_ms": result.get("execution_time_ms"),
        }

        self._logs.append(entry)
        return entry

    def get_logs(self, session_id: str = None) -> List[Dict[str, Any]]:
        """
        Get execution logs, optionally filtered by session_id.

        Args:
            session_id: If provided, only return logs for this session

        Returns:
            List of log entries
        """
        if session_id:
            return [log for log in self._logs if log.get("session_id") == session_id]
        return list(self._logs)

    def get_blocked_logs(self, session_id: str = None) -> List[Dict[str, Any]]:
        """Get only blocked query logs."""
        logs = self.get_logs(session_id)
        return [log for log in logs if log.get("blocked")]

    def get_error_logs(self, session_id: str = None) -> List[Dict[str, Any]]:
        """Get only error logs (not blocked, but failed execution)."""
        logs = self.get_logs(session_id)
        return [log for log in logs if not log.get("ok") and not log.get("blocked")]

    def get_stats(self) -> Dict[str, Any]:
        """Get summary statistics of all logged queries."""
        total = len(self._logs)
        if total == 0:
            return {
                "total_queries": 0,
                "successful": 0,
                "blocked": 0,
                "errors": 0,
                "avg_execution_time_ms": 0,
            }

        successful = sum(1 for log in self._logs if log.get("ok"))
        blocked = sum(1 for log in self._logs if log.get("blocked"))
        errors = total - successful

        times = [log.get("execution_time_ms") for log in self._logs if log.get("execution_time_ms") is not None]
        avg_time = sum(times) / len(times) if times else 0

        return {
            "total_queries": total,
            "successful": successful,
            "blocked": blocked,
            "errors": errors,
            "avg_execution_time_ms": round(avg_time, 2),
        }

    def clear(self):
        """Clear all logs."""
        self._logs.clear()

    def format_log_entry(self, entry: Dict[str, Any]) -> str:
        """Format a single log entry for display."""
        status = "✓" if entry.get("ok") else ("⛔" if entry.get("blocked") else "✗")
        time_str = f"{entry.get('execution_time_ms', 0):.1f}ms" if entry.get("execution_time_ms") is not None else "N/A"

        parts = [
            f"[{status}]",
            f"SQL: {entry.get('sql', '')[:60]}{'...' if len(entry.get('sql', '')) > 60 else ''}",
            f"Time: {time_str}",
        ]

        if entry.get("blocked"):
            parts.append(f"Blocked: {entry.get('block_reason')}")

        if entry.get("error") and not entry.get("blocked"):
            parts.append(f"Error: {entry.get('error')}")

        return " | ".join(parts)

    def format_summary(self) -> str:
        """Format execution summary for display."""
        stats = self.get_stats()
        lines = [
            f"Total: {stats['total_queries']}",
            f"Success: {stats['successful']}",
            f"Blocked: {stats['blocked']}",
            f"Errors: {stats['errors']}",
            f"Avg Time: {stats['avg_execution_time_ms']}ms",
        ]
        return " | ".join(lines)


_global_logger = SQLLogger()


def get_logger() -> SQLLogger:
    """Get the global SQL logger instance."""
    return _global_logger


def log_execution(
    sql: str,
    result: Dict[str, Any],
    question: str = "",
    session_id: str = "",
) -> Dict[str, Any]:
    """
    Convenience function to log a SQL execution.

    Args:
        sql: The SQL that was executed or blocked
        result: The sandbox_query result dict
        question: Original user question
        session_id: Session identifier

    Returns:
        The log entry that was created
    """
    return _global_logger.log(sql, result, question, session_id)


if __name__ == "__main__":
    print("=" * 70)
    print("M5 - SQL Logger Test")
    print("=" * 70)

    logger = SQLLogger()

    test_entries = [
        {
            "sql": "SELECT name FROM users LIMIT 3;",
            "result": {"ok": True, "blocked": False, "row_count": 3, "execution_time_ms": 5.2, "error": None, "error_code": None},
            "question": "查询用户",
            "session_id": "s1",
        },
        {
            "sql": "DELETE FROM users;",
            "result": {"ok": False, "blocked": True, "block_reason": "Dangerous keyword 'DELETE'", "error": "Dangerous keyword 'DELETE' detected", "error_code": "DANGEROUS_KEYWORD", "execution_time_ms": 0.1},
            "question": "删除用户",
            "session_id": "s1",
        },
        {
            "sql": "SELECT * FROM nonexistent;",
            "result": {"ok": False, "blocked": False, "error": "no such table: nonexistent", "error_code": "EXECUTION_ERROR", "execution_time_ms": 1.3},
            "question": "查询不存在的表",
            "session_id": "s2",
        },
    ]

    for entry in test_entries:
        log = logger.log(**entry)
        print(f"\n{logger.format_log_entry(log)}")

    print(f"\n--- Summary ---")
    print(logger.format_summary())

    print(f"\n--- Blocked Logs ---")
    for log in logger.get_blocked_logs():
        print(f"  {logger.format_log_entry(log)}")

    print(f"\n--- Session s1 Logs ---")
    for log in logger.get_logs("s1"):
        print(f"  {logger.format_log_entry(log)}")

    print("\n" + "=" * 70)
    print("Logger Test Complete!")
    print("=" * 70)
