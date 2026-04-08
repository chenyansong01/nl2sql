"""
M3 Acceptance Test Script
验收标准: 幻觉字段 ≤ 1 次 (10 条测试中最多 1 次引用不存在的表或列)
"""
import sys
import re
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from tools.db import get_full_schema, get_table_names, get_table_schema, query


def get_all_valid_names():
    """
    Get all valid table names and column names from the database.
    Returns a set of lowercase names for validation.
    """
    tables = get_table_names()
    tables = [t for t in tables if not t.startswith("sqlite_")]

    valid = set()
    for table in tables:
        valid.add(table.lower())
        schema = get_table_schema(table)
        if schema:
            for col in schema["columns"]:
                valid.add(col["name"].lower())

    return valid


def extract_sql_identifiers(sql: str) -> set:
    """
    Extract table and column identifiers from a SQL statement.
    Returns a set of lowercase identifiers.
    """
    sql = sql.strip().rstrip(";").strip()

    sql_upper = sql.upper()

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
        "datetime", "timestamp", "not", "all", "any", "some", "exists",
        "union", "intersect", "except", "into", "values", "set",
    }

    identifiers = set()
    sql_no_strings = re.sub(r"'[^']*'", "''", sql)
    sql_no_aliases = re.sub(r'\bAS\s+[a-zA-Z_]\w*', '', sql_no_strings, flags=re.IGNORECASE)
    tokens = re.findall(r'[a-zA-Z_]\w*', sql_no_aliases)
    for token in tokens:
        if token.lower() not in keywords:
            identifiers.add(token.lower())

    return identifiers


def check_hallucination(sql: str, valid_names: set) -> dict:
    """
    Check if SQL contains hallucinated table or column names.

    Returns:
        {
            "has_hallucination": bool,
            "hallucinated_names": list[str],
            "valid_names": set
        }
    """
    identifiers = extract_sql_identifiers(sql)
    hallucinated = identifiers - valid_names

    return {
        "has_hallucination": len(hallucinated) > 0,
        "hallucinated_names": sorted(hallucinated),
        "valid_names": valid_names
    }


def test_schema_loader():
    """
    Test schema_loader_node independently.
    Verifies that schema is correctly extracted from the database.
    """
    print("=" * 70)
    print("M3 验收测试 Part 1 - Schema 加载测试")
    print("=" * 70)

    from graphs.nodes.schema_loader import schema_loader_node
    from datetime import datetime

    state = {
        "question": "测试",
        "session_id": "test",
        "timestamp": datetime.now().isoformat(),
        "intent": None,
        "candidate_sql": None,
        "execution": None,
        "schema": None,
    }

    result = schema_loader_node(state)
    schema = result.get("schema", "")

    checks = {
        "schema字段非空": bool(schema),
        "包含customers表": "customers" in schema.lower(),
        "包含orders表": "orders" in schema.lower(),
        "包含products表": "products" in schema.lower(),
        "包含employees表": "employees" in schema.lower(),
        "包含users表": "users" in schema.lower(),
        "包含customer_id列": "customer_id" in schema.lower(),
        "包含product_name列": "product_name" in schema.lower(),
        "不包含sqlite_sequence": "sqlite_sequence" not in schema.lower(),
    }

    passed = sum(1 for v in checks.values() if v)
    failed = len(checks) - passed

    print(f"\n验收检查:")
    for name, ok in checks.items():
        print(f"  {'✓' if ok else '✗'} {name}")

    if schema:
        print(f"\nSchema 预览 (前 200 字):\n{schema[:200]}...")

    print(f"\nPart 1 结果: {passed}/{len(checks)}")
    return passed, failed


def test_hallucination_detection():
    """
    Test hallucination detection with known good and bad SQL.
    """
    print(f"\n{'='*70}")
    print("M3 验收测试 Part 2 - 幻觉检测测试")
    print(f"{'='*70}")

    valid_names = get_all_valid_names()
    print(f"Valid names ({len(valid_names)}): {sorted(valid_names)[:15]}...")

    test_cases = [
        {
            "id": 1,
            "sql": "SELECT name FROM users;",
            "has_hallucination": False,
            "description": "正常 SQL，无幻觉"
        },
        {
            "id": 2,
            "sql": "SELECT customer_id, COUNT(*) FROM orders GROUP BY customer_id;",
            "has_hallucination": False,
            "description": "正常聚合 SQL，无幻觉"
        },
        {
            "id": 3,
            "sql": "SELECT * FROM nonexistent_table;",
            "has_hallucination": True,
            "description": "引用不存在的表"
        },
        {
            "id": 4,
            "sql": "SELECT username FROM users;",
            "has_hallucination": True,
            "description": "引用不存在的列 username (应为 name)"
        },
        {
            "id": 5,
            "sql": "SELECT name, sales FROM customers;",
            "has_hallucination": True,
            "description": "引用不存在的列 sales (应为 total_spent)"
        },
        {
            "id": 6,
            "sql": "SELECT department, AVG(salary) FROM employees GROUP BY department;",
            "has_hallucination": False,
            "description": "正常 HAVING SQL，无幻觉"
        },
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        result = check_hallucination(tc["sql"], valid_names)
        is_correct = result["has_hallucination"] == tc["has_hallucination"]

        status = "✓" if is_correct else "✗"
        print(f"\n  {status} 测试 {tc['id']}: {tc['description']}")
        print(f"     SQL: {tc['sql']}")
        print(f"     幻觉: {result['hallucinated_names'] if result['has_hallucination'] else '无'}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 2 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_full_graph():
    """
    Test the full graph pipeline with hallucination detection.
    Verifies that LLM-generated SQL only uses real table/column names.
    """
    print(f"\n{'='*70}")
    print("M3 验收测试 Part 3 - 完整图流程幻觉测试 (需要 LLM API Key)")
    print(f"{'='*70}")

    from graphs.base_graph import run_query

    valid_names = get_all_valid_names()

    test_cases = [
        {
            "id": 1,
            "question": "查询所有用户的姓名",
            "description": "简单查询"
        },
        {
            "id": 2,
            "question": "查询年龄大于 25 的用户",
            "description": "条件查询"
        },
        {
            "id": 3,
            "question": "统计每个部门的员工数量",
            "description": "聚合查询"
        },
        {
            "id": 4,
            "question": "查询消费总额最高的前 10 个客户",
            "description": "排序查询"
        },
        {
            "id": 5,
            "question": "查询年龄在 20 到 30 岁之间的活跃用户",
            "description": "多条件查询"
        },
        {
            "id": 6,
            "question": "查询购买了 iPhone 的客户",
            "description": "模糊查询"
        },
        {
            "id": 7,
            "question": "查询每个客户的订单数量",
            "description": "订单统计"
        },
        {
            "id": 8,
            "question": "查询 2023 年上半年的订单",
            "description": "日期查询"
        },
        {
            "id": 9,
            "question": "查询所有产品，按价格升序排列",
            "description": "排序查询"
        },
        {
            "id": 10,
            "question": "查询状态为 active 的用户数量",
            "description": "条件聚合"
        },
    ]

    hallucination_count = 0
    execution_ok_count = 0

    for tc in test_cases:
        print(f"\n{'='*70}")
        print(f"测试用例 {tc['id']}: {tc['question']}")
        print(f"描述: {tc['description']}")
        print(f"{'='*70}")

        try:
            result = run_query(tc["question"])

            candidate_sql = result.get("candidate_sql", "")
            execution = result.get("execution", {})

            checks = {
                "schema已加载": bool(result.get("schema")),
                "SQL已生成": bool(candidate_sql),
                "SQL可执行": execution.get("ok") is True,
            }

            if candidate_sql:
                h_result = check_hallucination(candidate_sql, valid_names)
                checks["无幻觉字段"] = not h_result["has_hallucination"]

                if h_result["has_hallucination"]:
                    checks["幻觉详情"] = f"幻觉字段: {h_result['hallucinated_names']}"
                    hallucination_count += 1
            else:
                checks["无幻觉字段"] = False
                hallucination_count += 1

            if execution.get("ok"):
                execution_ok_count += 1

            print(f"\n验收检查:")
            for name, ok in checks.items():
                if isinstance(ok, bool):
                    print(f"  {'✓' if ok else '✗'} {name}")
                else:
                    print(f"  ⚠ {ok}")

            print(f"\n生成的 SQL: {candidate_sql}")

        except Exception as e:
            print(f"\n✗ 测试用例 {tc['id']} 出错: {str(e)}")
            hallucination_count += 1

    print(f"\n{'='*70}")
    print("Part 3 测试总结")
    print(f"{'='*70}")
    print(f"幻觉次数: {hallucination_count}/10")
    print(f"执行成功: {execution_ok_count}/10")

    return hallucination_count, execution_ok_count


def test_m3_acceptance():
    """
    M3 验收测试入口
    验收标准: 幻觉字段 ≤ 1 次
    """
    print("\n" + "=" * 70)
    print("M3 验收测试 - Schema 感知")
    print("=" * 70)

    p1_passed, p1_failed = test_schema_loader()
    p2_passed, p2_failed = test_hallucination_detection()
    hallucination_count, execution_ok_count = test_full_graph()

    print(f"\n{'='*70}")
    print("M3 验收测试总结")
    print(f"{'='*70}")
    print(f"Part 1 (Schema 加载): {p1_passed}/{p1_passed + p1_failed}")
    print(f"Part 2 (幻觉检测):   {p2_passed}/{p2_passed + p2_failed}")
    print(f"Part 3 (完整流程):   幻觉 {hallucination_count}/10, 执行成功 {execution_ok_count}/10")

    part1_ok = p1_failed == 0
    part2_ok = p2_failed == 0
    part3_ok = hallucination_count <= 1

    if part1_ok and part2_ok and part3_ok:
        print("\n🎉 M3 验收测试通过!")
        print("✓ Schema 动态加载正常")
        print("✓ 幻觉检测机制正常")
        print(f"✓ LLM 幻觉字段 ≤ 1 次 ({hallucination_count}/10)")
        print("\n下一步: 切换到 04-sql-guardrail 分支,开始 M4 模块开发")
        return True
    else:
        print("\n⚠️  M3 验收测试未通过")
        if not part1_ok:
            print("✗ Schema 加载测试失败")
        if not part2_ok:
            print("✗ 幻觉检测测试失败")
        if not part3_ok:
            print(f"✗ 幻觉字段 > 1 次 ({hallucination_count}/10)")
        return False


if __name__ == "__main__":
    success = test_m3_acceptance()
    sys.exit(0 if success else 1)
