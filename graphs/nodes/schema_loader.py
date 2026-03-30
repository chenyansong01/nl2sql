"""
Schema loader node for NL2SQL system.
M3: Dynamically extracts database schema and injects it into state.
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState

from tools.db import get_full_schema, get_table_names


def schema_loader_node(state: NL2SQLState) -> NL2SQLState:
    """
    Extract database schema and write it into state['schema'].

    M3: Reads the real database structure at runtime so that
    generate_sql_node can inject it into the LLM prompt dynamically,
    ensuring the LLM only uses tables and columns that actually exist.

    Args:
        state: Current state

    Returns:
        Updated state with schema field populated
    """
    print(f"\n=== Schema Loader Node ===")

    schema_text = get_full_schema()
    tables = get_table_names()
    tables = [t for t in tables if not t.startswith("sqlite_")]

    print(f"Tables found: {tables}")
    print(f"Schema length: {len(schema_text)} chars")

    return {**state, "schema": schema_text}


if __name__ == "__main__":
    from datetime import datetime

    state: NL2SQLState = {
        "question": "测试问题",
        "session_id": "test",
        "timestamp": datetime.now().isoformat(),
        "intent": None,
        "candidate_sql": None,
        "execution": None,
        "schema": None,
    }

    result = schema_loader_node(state)
    print(f"\nSchema:\n{result['schema']}")
