"""
SQL execution node for NL2SQL system.
M2: Executes generated SQL against the database and returns results.
M5: Uses sandbox for secure execution with timeout, row limits, and logging.
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import json

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState

from tools.sandbox import sandbox_query
from tools.sql_logger import log_execution


def execute_sql_node(state: NL2SQLState) -> NL2SQLState:
    """
    Execute the candidate SQL against the database through the sandbox.

    M2: Takes candidate_sql from state, executes it, stores results.
    M5: Uses sandbox_query() for secure execution with:
    - Read-only connection
    - Row count limiting
    - Timeout control
    - Dangerous keyword blocking
    - Structured error reporting
    - Execution logging

    Args:
        state: Current state containing candidate_sql

    Returns:
        Updated state with execution results and execution_log
    """
    candidate_sql = state.get("candidate_sql", "")
    question = state.get("question", "")
    session_id = state.get("session_id", "")

    print(f"\n=== Execute SQL Node (Sandbox) ===")
    print(f"SQL: {candidate_sql}")

    if not candidate_sql:
        print("No SQL to execute")
        result = {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": "No candidate SQL provided",
            "error_code": "NO_SQL",
            "blocked": False,
            "block_reason": None,
            "execution_time_ms": 0,
        }
        log_entry = log_execution(candidate_sql, result, question, session_id)
        execution_log = {
            "log": log_entry,
            "blocked": False,
            "block_reason": None,
        }
        return {**state, "execution": result, "execution_log": execution_log}

    try:
        result = sandbox_query(candidate_sql)
    except Exception as e:
        print(f"Error in sandbox: {e}")
        result = {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": str(e),
            "error_code": "SANDBOX_ERROR",
            "blocked": False,
            "block_reason": None,
            "execution_time_ms": 0,
        }

    log_entry = log_execution(candidate_sql, result, question, session_id)

    execution_log = {
        "log": log_entry,
        "blocked": result.get("blocked", False),
        "block_reason": result.get("block_reason"),
    }

    if result.get("blocked"):
        print(f"⛔ BLOCKED: {result.get('block_reason')}")
        print(f"   Error Code: {result.get('error_code')}")
    elif result.get("ok"):
        print(f"✓ Success: {result['row_count']} rows ({result.get('execution_time_ms', 0):.1f}ms)")
        if result.get("columns"):
            print(f"  Columns: {result['columns']}")
        if result.get("rows"):
            display_rows = result["rows"][:5]
            for row in display_rows:
                print(f"  {row}")
            if result["row_count"] > 5:
                print(f"  ... ({result['row_count'] - 5} more rows)")
    else:
        print(f"✗ Error: {result.get('error')}")
        print(f"   Error Code: {result.get('error_code')}")

    return {**state, "execution": result, "execution_log": execution_log}


if __name__ == "__main__":
    from datetime import datetime

    test_sqls = [
        ("SELECT COUNT(*) FROM orders", "valid query"),
        ("DELETE FROM users;", "blocked DELETE"),
        ("SELECT name, total_spent FROM customers ORDER BY total_spent DESC LIMIT 3", "valid with LIMIT"),
    ]

    print("=" * 70)
    print("M5 - Execute SQL Node Test (Sandbox)")
    print("=" * 70)

    for i, (sql, desc) in enumerate(test_sqls, 1):
        print(f"\n### Test Case {i}: {desc} ###")

        state: NL2SQLState = {
            "question": f"Test: {desc}",
            "session_id": f"test-{i}",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": sql,
            "execution": None,
            "schema": None,
            "validation": None,
            "retry_count": 0,
            "execution_log": None,
        }

        result = execute_sql_node(state)
        exec_result = result.get("execution", {})
        exec_log = result.get("execution_log", {})
        print(f"\n  Execution OK: {exec_result.get('ok')}")
        print(f"  Blocked: {exec_log.get('blocked')}")
        if exec_log.get("block_reason"):
            print(f"  Block Reason: {exec_log.get('block_reason')}")
        print(f"  Rows: {exec_result.get('row_count', 0)}")

    print("\n" + "=" * 70)
    print("Test Complete!")
    print("=" * 70)
