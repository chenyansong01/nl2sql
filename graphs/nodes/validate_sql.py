"""
SQL validation node for NL2SQL system.
M4: Validates generated SQL using sqlglot for syntax checking and
    schema-aware validation against real database tables/columns.
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import re

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState

from tools.db import get_table_names, get_table_schema


MAX_RETRIES = 3


def validate_sql_syntax(sql: str) -> dict:
    """
    Validate SQL syntax using sqlglot parser.

    Args:
        sql: SQL string to validate

    Returns:
        dict with 'ok', 'error' keys
    """
    import sqlglot
    from sqlglot.errors import ParseError

    sql_clean = sql.strip().rstrip(";").strip()
    if not sql_clean:
        return {"ok": False, "error": "SQL is empty"}

    try:
        sqlglot.parse_one(sql_clean, dialect="sqlite")
        return {"ok": True, "error": None}
    except ParseError as e:
        return {"ok": False, "error": f"Syntax error: {str(e)}"}
    except Exception as e:
        return {"ok": False, "error": f"Parse error: {str(e)}"}


def validate_sql_schema(sql: str) -> dict:
    """
    Validate that SQL references only real tables and columns.
    Table aliases (e.g., 'c' in 'FROM customers c') are excluded from validation.

    Args:
        sql: SQL string to validate

    Returns:
        dict with 'ok', 'error', 'hallucinated_names' keys
    """
    tables = get_table_names()
    tables = [t for t in tables if not t.startswith("sqlite_")]

    valid_names = set()
    for table in tables:
        valid_names.add(table.lower())
        schema = get_table_schema(table)
        if schema:
            for col in schema["columns"]:
                valid_names.add(col["name"].lower())

    sql_clean = sql.strip().rstrip(";").strip()

    table_aliases = set()
    column_aliases = set()
    try:
        import sqlglot
        parsed = sqlglot.parse_one(sql_clean, dialect="sqlite")
        for table_expr in parsed.find_all(sqlglot.exp.Table):
            alias = table_expr.alias
            if alias:
                table_aliases.add(alias.lower())
        for alias_expr in parsed.find_all(sqlglot.exp.Alias):
            alias_name = alias_expr.alias
            if alias_name:
                column_aliases.add(alias_name.lower())
    except Exception:
        pass

    keywords = {
        "select", "from", "where", "and", "or", "not", "in", "as",
        "on", "join", "left", "right", "inner", "outer", "full", "cross",
        "group", "by", "order", "asc", "desc", "limit", "offset",
        "having", "between", "like", "is", "null", "count", "sum",
        "avg", "min", "max", "distinct", "case", "when", "then", "else",
        "end", "true", "false", "integer", "text", "real", "blob",
        "primary", "key", "foreign", "references", "default", "autoincrement",
        "create", "table", "insert", "update", "delete", "drop", "alter",
        "index", "unique", "check", "constraint", "if", "exists",
        "int", "float", "double", "varchar", "char", "boolean", "date",
        "datetime", "timestamp", "all", "any", "some",
        "union", "intersect", "except", "into", "values", "set",
        "substr", "substring", "trim", "ltrim", "rtrim", "length", "upper",
        "lower", "replace", "instr", "abs", "round", "coalesce", "ifnull",
        "nullif", "typeof", "hex", "quote", "randomblob", "zeroblob",
        "total_changes", "changes", "last_insert_rowid",
        "strftime", "julianday", "unixepoch", "datetime", "time", "date",
        "group_concat", "total", "printf", "char", "lpad", "rpad",
        "unicode", "likelihood", "likely", "unlikely",
        "row_number", "rank", "dense_rank", "ntile", "lag", "lead",
        "first_value", "last_value", "nth_value", "over", "partition",
        "rows", "range", "unbounded", "preceding", "following", "current",
        "cast", "collate", "glob", "notnull", "natural",
    }

    sql_no_strings = re.sub(r"'[^']*'", "''", sql_clean)
    sql_no_aliases = re.sub(r'\bAS\s+[a-zA-Z_]\w*', '', sql_no_strings, flags=re.IGNORECASE)
    tokens = re.findall(r'[a-zA-Z_]\w*', sql_no_aliases)

    identifiers = set()
    for token in tokens:
        if token.lower() not in keywords:
            identifiers.add(token.lower())

    identifiers -= table_aliases
    identifiers -= column_aliases

    hallucinated = identifiers - valid_names

    if hallucinated:
        return {
            "ok": False,
            "error": f"References non-existent names: {sorted(hallucinated)}",
            "hallucinated_names": sorted(hallucinated)
        }

    return {"ok": True, "error": None, "hallucinated_names": []}


def validate_sql_safety(sql: str) -> dict:
    """
    Validate that SQL is safe to execute (SELECT only, no dangerous operations).

    Args:
        sql: SQL string to validate

    Returns:
        dict with 'ok', 'error' keys
    """
    sql_upper = sql.strip().upper()

    if not sql_upper.startswith("SELECT"):
        return {"ok": False, "error": "Only SELECT queries are allowed"}

    dangerous_patterns = [
        (r'\bDROP\b', "DROP statement"),
        (r'\bDELETE\b', "DELETE statement"),
        (r'\bUPDATE\b', "UPDATE statement"),
        (r'\bINSERT\b', "INSERT statement"),
        (r'\bALTER\b', "ALTER statement"),
        (r'\bCREATE\b', "CREATE statement"),
        (r'\bTRUNCATE\b', "TRUNCATE statement"),
        (r'\bEXEC\b', "EXEC statement"),
        (r'\bEXECUTE\b', "EXECUTE statement"),
    ]

    for pattern, desc in dangerous_patterns:
        if re.search(pattern, sql_upper):
            return {"ok": False, "error": f"Dangerous operation detected: {desc}"}

    return {"ok": True, "error": None}


def validate_sql_node(state: NL2SQLState) -> NL2SQLState:
    """
    Validate the candidate SQL through multiple checks:
    1. Syntax validation (sqlglot)
    2. Schema validation (table/column existence)
    3. Safety validation (SELECT only)

    M4: This node determines whether the SQL is valid and ready for execution,
    or needs to be sent to the critique node for self-repair.

    Args:
        state: Current state containing candidate_sql

    Returns:
        Updated state with validation result
    """
    candidate_sql = state.get("candidate_sql", "")
    retry_count = state.get("retry_count", 0)

    print(f"\n=== Validate SQL Node ===")
    print(f"SQL: {candidate_sql}")
    print(f"Retry count: {retry_count}")

    if not candidate_sql:
        validation = {
            "ok": False,
            "errors": ["No SQL generated"],
            "syntax_ok": False,
            "schema_ok": False,
            "safety_ok": False,
        }
        print(f"Validation: FAILED - No SQL generated")
        return {**state, "validation": validation}

    errors = []

    syntax_result = validate_sql_syntax(candidate_sql)
    schema_result = validate_sql_schema(candidate_sql)
    safety_result = validate_sql_safety(candidate_sql)

    if not syntax_result["ok"]:
        errors.append(f"Syntax: {syntax_result['error']}")
    if not schema_result["ok"]:
        errors.append(f"Schema: {schema_result['error']}")
    if not safety_result["ok"]:
        errors.append(f"Safety: {safety_result['error']}")

    is_valid = len(errors) == 0

    validation = {
        "ok": is_valid,
        "errors": errors,
        "syntax_ok": syntax_result["ok"],
        "schema_ok": schema_result["ok"],
        "safety_ok": safety_result["ok"],
        "hallucinated_names": schema_result.get("hallucinated_names", []),
        "retry_count": retry_count,
    }

    if is_valid:
        print(f"Validation: PASSED")
    else:
        print(f"Validation: FAILED")
        for err in errors:
            print(f"  - {err}")

    return {**state, "validation": validation}


def should_retry(state: NL2SQLState) -> str:
    """
    Conditional edge function: decide whether to retry (critique) or proceed (execute).

    Routing logic:
    - If validation passed → execute_sql
    - If validation failed and retry_count < MAX_RETRIES → critique_sql
    - If validation failed and retry_count >= MAX_RETRIES → execute_sql (give up, let it fail gracefully)

    Args:
        state: Current state with validation result

    Returns:
        Next node name: "execute_sql" or "critique_sql"
    """
    validation = state.get("validation", {})
    retry_count = state.get("retry_count", 0)

    if validation.get("ok"):
        return "execute_sql"

    if retry_count < MAX_RETRIES:
        print(f"\n>>> Routing to critique_sql (retry {retry_count + 1}/{MAX_RETRIES})")
        return "critique_sql"

    print(f"\n>>> Max retries reached, proceeding to execute_sql anyway")
    return "execute_sql"


if __name__ == "__main__":
    from datetime import datetime

    test_cases = [
        ("SELECT name FROM users;", "valid SQL"),
        ("SELECT username FROM users;", "hallucinated column"),
        ("SELECT * FROM nonexistent;", "hallucinated table"),
        ("SELEC * FORM users;", "syntax error"),
        ("DELETE FROM users;", "dangerous operation"),
        ("SELECT name, sales FROM customers;", "hallucinated column sales"),
        ("SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY department;", "valid aggregation"),
    ]

    print("=" * 70)
    print("M4 - SQL Validation Node Test")
    print("=" * 70)

    for sql, desc in test_cases:
        print(f"\n### {desc} ###")
        print(f"SQL: {sql}")

        state: NL2SQLState = {
            "question": f"Test: {desc}",
            "session_id": "test",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": sql,
            "execution": None,
            "schema": None,
            "validation": None,
            "retry_count": 0,
        }

        result = validate_sql_node(state)
        validation = result.get("validation", {})
        print(f"Valid: {validation.get('ok')}")
        if validation.get("errors"):
            for err in validation["errors"]:
                print(f"  Error: {err}")

        route = should_retry(result)
        print(f"Route: {route}")

    print("\n" + "=" * 70)
    print("Test Complete!")
    print("=" * 70)
