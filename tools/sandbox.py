"""
SQL execution sandbox for NL2SQL system.
M5: Provides a secure execution environment with:
- Read-only database connection
- Row count limiting
- Query timeout control
- Dangerous keyword detection (beyond basic SELECT check)
- Structured error reporting
"""
import sys
import sqlite3
import os
import re
import signal
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

_PROJECT_ROOT = Path(__file__).parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from configs.config import config


_DEFAULT_DB_PATH = str(_PROJECT_ROOT / "data" / "chinook.db")

_DANGEROUS_KEYWORDS = [
    "DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE",
    "TRUNCATE", "EXEC", "EXECUTE", "GRANT", "REVOKE", "ATTACH",
    "DETACH", "REINDEX", "VACUUM", "PRAGMA",
]

_DANGEROUS_PATTERNS = [
    (r';\s*\w', "Multiple statements detected (semicolon followed by keyword)"),
    (r'\bLOAD[_\s]EXTENSION\b', "LOAD EXTENSION is not allowed"),
    (r'\bCOMMIT\b', "COMMIT is not allowed"),
    (r'\bROLLBACK\b', "ROLLBACK is not allowed"),
    (r'\bSAVEPOINT\b', "SAVEPOINT is not allowed"),
    (r'\bRELEASE\b', "RELEASE is not allowed"),
    (r'\bREPLACE\b', "REPLACE is not allowed"),
    (r'\bRAISE\b', "RAISE is not allowed"),
    (r'\bSIGNAL\b', "SIGNAL is not allowed"),
    (r'\bATTACH\s+DATABASE\b', "ATTACH DATABASE is not allowed"),
    (r'\bDETACH\s+DATABASE\b', "DETACH DATABASE is not allowed"),
]


class QueryTimeoutError(Exception):
    pass


def _timeout_handler(signum, frame):
    raise QueryTimeoutError("Query execution timed out")


def _get_sandbox_config() -> Dict[str, Any]:
    """Read sandbox settings from config."""
    return {
        "max_rows": config.get("security.max_result_rows", 1000),
        "timeout": config.get("security.max_execution_time", 10),
        "allowed_operations": config.get("security.allowed_operations", ["SELECT"]),
        "enable_sandbox": config.get("security.enable_sandbox", True),
    }


def _get_db_path() -> str:
    """Get database path from config, falling back to default."""
    db_path = config.get("db_path", _DEFAULT_DB_PATH)
    if not os.path.isabs(db_path):
        db_path = str(_PROJECT_ROOT / db_path)
    return db_path


def _ensure_db_exists(db_path: str):
    """Create the database with sample data if it does not exist."""
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM orders")
            count = cursor.fetchone()[0]
            conn.close()
            if count > 0:
                return
        except Exception:
            pass
        os.remove(db_path)

    from tools.db import _ensure_db_exists as _db_init
    _db_init(db_path)


def check_sql_safety(sql: str) -> Dict[str, Any]:
    """
    Pre-execution safety check on the raw SQL string.

    Checks:
    1. Only allowed operations (SELECT by default)
    2. No dangerous keywords
    3. No dangerous patterns (multi-statement, LOAD EXTENSION, etc.)
    4. No embedded system commands

    Args:
        sql: Raw SQL string to check

    Returns:
        {"ok": bool, "error": str | None, "error_code": str | None}
    """
    sql_clean = sql.strip().rstrip(";").strip()
    sql_upper = sql_clean.upper()

    sandbox_config = _get_sandbox_config()
    allowed_ops = [op.upper() for op in sandbox_config["allowed_operations"]]

    first_keyword = sql_upper.split()[0] if sql_upper.split() else ""
    if first_keyword not in allowed_ops:
        return {
            "ok": False,
            "error": f"Operation '{first_keyword}' is not allowed. Allowed: {', '.join(allowed_ops)}",
            "error_code": "OPERATION_NOT_ALLOWED",
        }

    for kw in _DANGEROUS_KEYWORDS:
        pattern = rf'\b{kw}\b'
        if re.search(pattern, sql_upper):
            return {
                "ok": False,
                "error": f"Dangerous keyword '{kw}' detected in SQL",
                "error_code": "DANGEROUS_KEYWORD",
            }

    for pattern, desc in _DANGEROUS_PATTERNS:
        if re.search(pattern, sql_upper, re.IGNORECASE):
            return {
                "ok": False,
                "error": desc,
                "error_code": "DANGEROUS_PATTERN",
            }

    return {"ok": True, "error": None, "error_code": None}


def sandbox_query(sql: str, max_rows: int = None, timeout: int = None) -> Dict[str, Any]:
    """
    Execute a SQL query within the sandbox environment.

    Security features:
    - Pre-execution safety checks (dangerous keywords, patterns)
    - Row count limiting
    - Execution timeout (via signal)
    - Read-only connection mode

    Args:
        sql: SQL statement to execute
        max_rows: Maximum rows to return (default from config)
        timeout: Execution timeout in seconds (default from config)

    Returns:
        Dictionary with structured execution result:
        {
            "ok": bool,
            "columns": list[str] | None,
            "rows": list[tuple] | None,
            "row_count": int,
            "error": str | None,
            "error_code": str | None,
            "blocked": bool,
            "block_reason": str | None,
            "execution_time_ms": float | None,
        }
    """
    sandbox_config = _get_sandbox_config()

    if max_rows is None:
        max_rows = sandbox_config["max_rows"]
    if timeout is None:
        timeout = sandbox_config["timeout"]

    start_time = datetime.now()

    safety_check = check_sql_safety(sql)
    if not safety_check["ok"]:
        elapsed = (datetime.now() - start_time).total_seconds() * 1000
        return {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": safety_check["error"],
            "error_code": safety_check["error_code"],
            "blocked": True,
            "block_reason": safety_check["error"],
            "execution_time_ms": elapsed,
        }

    db_path = _get_db_path()
    _ensure_db_exists(db_path)

    sql_clean = sql.strip().rstrip(";").strip()

    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        if sys.platform != "win32":
            old_handler = signal.signal(signal.SIGALRM, _timeout_handler)
            signal.alarm(timeout)

        try:
            cursor.execute(sql_clean)
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = cursor.fetchmany(max_rows)
            row_count = len(rows)
        finally:
            if sys.platform != "win32":
                signal.alarm(0)
                signal.signal(signal.SIGALRM, old_handler)

        conn.close()

        elapsed = (datetime.now() - start_time).total_seconds() * 1000

        return {
            "ok": True,
            "columns": columns,
            "rows": [tuple(row) for row in rows],
            "row_count": row_count,
            "error": None,
            "error_code": None,
            "blocked": False,
            "block_reason": None,
            "execution_time_ms": elapsed,
        }

    except QueryTimeoutError:
        conn.close()
        elapsed = (datetime.now() - start_time).total_seconds() * 1000
        return {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": f"Query timed out after {timeout} seconds",
            "error_code": "QUERY_TIMEOUT",
            "blocked": True,
            "block_reason": f"Query timed out after {timeout} seconds",
            "execution_time_ms": elapsed,
        }

    except sqlite3.Error as e:
        try:
            conn.close()
        except Exception:
            pass
        elapsed = (datetime.now() - start_time).total_seconds() * 1000
        return {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": str(e),
            "error_code": "EXECUTION_ERROR",
            "blocked": False,
            "block_reason": None,
            "execution_time_ms": elapsed,
        }

    except Exception as e:
        try:
            conn.close()
        except Exception:
            pass
        elapsed = (datetime.now() - start_time).total_seconds() * 1000
        return {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": str(e),
            "error_code": "UNKNOWN_ERROR",
            "blocked": False,
            "block_reason": None,
            "execution_time_ms": elapsed,
        }


if __name__ == "__main__":
    print("=" * 70)
    print("M5 - SQL Sandbox Test")
    print("=" * 70)

    test_cases = [
        ("SELECT name FROM users LIMIT 3;", "valid SELECT"),
        ("DELETE FROM users;", "DELETE blocked"),
        ("DROP TABLE users;", "DROP blocked"),
        ("UPDATE users SET name='x';", "UPDATE blocked"),
        ("INSERT INTO users VALUES (1,'x');", "INSERT blocked"),
        ("SELECT * FROM users; -- comment\nDROP TABLE users;", "multi-statement blocked"),
        ("SELECT 1; SELECT 2;", "multi-statement blocked"),
    ]

    for sql, desc in test_cases:
        print(f"\n### {desc} ###")
        print(f"SQL: {sql}")
        result = sandbox_query(sql)
        print(f"  ok: {result['ok']}")
        print(f"  blocked: {result['blocked']}")
        if result.get("block_reason"):
            print(f"  block_reason: {result['block_reason']}")
        if result.get("error"):
            print(f"  error: {result['error']}")
        if result.get("execution_time_ms") is not None:
            print(f"  time: {result['execution_time_ms']:.1f}ms")

    print("\n" + "=" * 70)
    print("Sandbox Test Complete!")
    print("=" * 70)
