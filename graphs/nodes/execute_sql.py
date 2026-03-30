"""
SQL execution node for NL2SQL system.
M2: Executes generated SQL against the database and returns results.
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

from tools.db import query


def execute_sql_node(state: NL2SQLState) -> NL2SQLState:
    """
    Execute the candidate SQL against the database.

    M2: Takes candidate_sql from state, executes it via tools/db.query(),
    and stores the execution result in state['execution'].

    Args:
        state: Current state containing candidate_sql

    Returns:
        Updated state with execution results
    """
    candidate_sql = state.get("candidate_sql", "")

    print(f"\n=== Execute SQL Node ===")
    print(f"SQL: {candidate_sql}")

    if not candidate_sql:
        print("No SQL to execute")
        execution = {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": "No candidate SQL provided"
        }
        return {**state, "execution": execution}

    max_rows = 1000
    try:
        result = query(candidate_sql, max_rows=max_rows)
    except Exception as e:
        print(f"Error calling query(): {e}")
        result = {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": str(e)
        }

    print(f"Success: {result['ok']}")
    print(f"Row Count: {result['row_count']}")

    if result["ok"]:
        if result["columns"]:
            print(f"Columns: {result['columns']}")
        if result["rows"]:
            display_rows = result["rows"][:5]
            for row in display_rows:
                print(f"  {row}")
            if result["row_count"] > 5:
                print(f"  ... ({result['row_count'] - 5} more rows)")
    else:
        print(f"Error: {result['error']}")

    return {**state, "execution": result}


if __name__ == "__main__":
    from datetime import datetime

    test_sqls = [
        "SELECT COUNT(*) FROM orders",
        "SELECT name, total_spent FROM customers ORDER BY total_spent DESC LIMIT 3",
        "SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY department",
    ]

    print("=" * 70)
    print("M2 - Execute SQL Node Test")
    print("=" * 70)

    for i, sql in enumerate(test_sqls, 1):
        print(f"\n### Test Case {i} ###")

        state: NL2SQLState = {
            "question": f"Test question {i}",
            "session_id": f"test-{i}",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": sql,
            "execution": None,
        }

        result = execute_sql_node(state)
        exec_result = result.get("execution", {})
        print(f"\nExecution OK: {exec_result.get('ok')}")
        print(f"Rows: {exec_result.get('row_count', 0)}")

    print("\n" + "=" * 70)
    print("Test Complete!")
    print("=" * 70)
