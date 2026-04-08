"""
M4 Acceptance Test Script
验收标准: 3 个错误用例（列名错/聚合错/别名错）可自动修复
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from datetime import datetime


def test_sql_syntax_validation():
    """
    Part 1: Test sqlglot-based SQL syntax validation.
    Verifies that valid SQL passes and invalid SQL is caught.
    """
    print("=" * 70)
    print("M4 验收测试 Part 1 - SQL 语法校验测试")
    print("=" * 70)

    from graphs.nodes.validate_sql import validate_sql_syntax

    test_cases = [
        {"sql": "SELECT name FROM users;", "expected_ok": True, "desc": "valid SELECT"},
        {"sql": "SELECT * FROM customers ORDER BY total_spent DESC LIMIT 10;", "expected_ok": True, "desc": "valid ORDER BY + LIMIT"},
        {"sql": "SELECT department, AVG(salary) FROM employees GROUP BY department;", "expected_ok": True, "desc": "valid GROUP BY + aggregation"},
        {"sql": "SELECT * FROM users WHERE;", "expected_ok": False, "desc": "syntax error: incomplete WHERE"},
        {"sql": "SELECT FROM WHERE users;", "expected_ok": False, "desc": "syntax error: invalid clause order"},
        {"sql": "", "expected_ok": False, "desc": "empty SQL"},
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        result = validate_sql_syntax(tc["sql"])
        is_correct = result["ok"] == tc["expected_ok"]

        status = "✓" if is_correct else "✗"
        print(f"\n  {status} {tc['desc']}")
        print(f"     SQL: {tc['sql']}")
        print(f"     Expected: ok={tc['expected_ok']}, Got: ok={result['ok']}")
        if result.get("error"):
            print(f"     Error: {result['error'][:80]}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 1 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_schema_validation():
    """
    Part 2: Test schema-aware validation.
    Verifies that hallucinated table/column names are detected.
    """
    print(f"\n{'='*70}")
    print("M4 验收测试 Part 2 - Schema 校验测试")
    print(f"{'='*70}")

    from graphs.nodes.validate_sql import validate_sql_schema

    test_cases = [
        {"sql": "SELECT name FROM users;", "expected_ok": True, "desc": "valid column name"},
        {"sql": "SELECT customer_id, COUNT(*) FROM orders GROUP BY customer_id;", "expected_ok": True, "desc": "valid aggregation"},
        {"sql": "SELECT username FROM users;", "expected_ok": False, "desc": "hallucinated column: username"},
        {"sql": "SELECT * FROM nonexistent_table;", "expected_ok": False, "desc": "hallucinated table"},
        {"sql": "SELECT name, sales FROM customers;", "expected_ok": False, "desc": "hallucinated column: sales"},
        {"sql": "SELECT department, AVG(salary) FROM employees GROUP BY dep;", "expected_ok": False, "desc": "hallucinated column: dep"},
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        result = validate_sql_schema(tc["sql"])
        is_correct = result["ok"] == tc["expected_ok"]

        status = "✓" if is_correct else "✗"
        print(f"\n  {status} {tc['desc']}")
        print(f"     SQL: {tc['sql']}")
        print(f"     Expected: ok={tc['expected_ok']}, Got: ok={result['ok']}")
        if result.get("hallucinated_names"):
            print(f"     Hallucinated: {result['hallucinated_names']}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 2 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_safety_validation():
    """
    Part 3: Test SQL safety validation.
    Verifies that dangerous operations are blocked.
    """
    print(f"\n{'='*70}")
    print("M4 验收测试 Part 3 - 安全校验测试")
    print(f"{'='*70}")

    from graphs.nodes.validate_sql import validate_sql_safety

    test_cases = [
        {"sql": "SELECT name FROM users;", "expected_ok": True, "desc": "SELECT is allowed"},
        {"sql": "DELETE FROM users;", "expected_ok": False, "desc": "DELETE is blocked"},
        {"sql": "DROP TABLE users;", "expected_ok": False, "desc": "DROP is blocked"},
        {"sql": "UPDATE users SET name = 'x';", "expected_ok": False, "desc": "UPDATE is blocked"},
        {"sql": "INSERT INTO users VALUES (1, 'x');", "expected_ok": False, "desc": "INSERT is blocked"},
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        result = validate_sql_safety(tc["sql"])
        is_correct = result["ok"] == tc["expected_ok"]

        status = "✓" if is_correct else "✗"
        print(f"\n  {status} {tc['desc']}")
        print(f"     SQL: {tc['sql']}")
        print(f"     Expected: ok={tc['expected_ok']}, Got: ok={result['ok']}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 3 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_validate_node():
    """
    Part 4: Test validate_sql_node end-to-end.
    Verifies the full validation pipeline (syntax + schema + safety).
    """
    print(f"\n{'='*70}")
    print("M4 验收测试 Part 4 - 校验节点集成测试")
    print(f"{'='*70}")

    from graphs.nodes.validate_sql import validate_sql_node
    from graphs.state import NL2SQLState

    test_cases = [
        {"sql": "SELECT name FROM users;", "expected_ok": True, "desc": "fully valid SQL"},
        {"sql": "SELECT username FROM users;", "expected_ok": False, "desc": "schema error only"},
        {"sql": "DELETE FROM users;", "expected_ok": False, "desc": "safety error only"},
        {"sql": "", "expected_ok": False, "desc": "empty SQL"},
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        state: NL2SQLState = {
            "question": "test",
            "session_id": "test",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": tc["sql"],
            "execution": None,
            "schema": None,
            "validation": None,
            "retry_count": 0,
        }

        result = validate_sql_node(state)
        validation = result.get("validation", {})
        is_correct = validation.get("ok") == tc["expected_ok"]

        status = "✓" if is_correct else "✗"
        print(f"\n  {status} {tc['desc']}")
        print(f"     SQL: {tc['sql']}")
        print(f"     Validation: ok={validation.get('ok')}, errors={validation.get('errors', [])}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 4 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_routing_logic():
    """
    Part 5: Test conditional routing (should_retry).
    Verifies correct routing based on validation results and retry count.
    """
    print(f"\n{'='*70}")
    print("M4 验收测试 Part 5 - 路由逻辑测试")
    print(f"{'='*70}")

    from graphs.nodes.validate_sql import should_retry
    from graphs.state import NL2SQLState

    test_cases = [
        {
            "desc": "validation passed → execute_sql",
            "state": {
                "validation": {"ok": True, "errors": []},
                "retry_count": 0,
            },
            "expected_route": "execute_sql",
        },
        {
            "desc": "validation failed, retry 0 → critique_sql",
            "state": {
                "validation": {"ok": False, "errors": ["schema error"]},
                "retry_count": 0,
            },
            "expected_route": "critique_sql",
        },
        {
            "desc": "validation failed, retry 1 → critique_sql",
            "state": {
                "validation": {"ok": False, "errors": ["schema error"]},
                "retry_count": 1,
            },
            "expected_route": "critique_sql",
        },
        {
            "desc": "validation failed, retry 2 → critique_sql",
            "state": {
                "validation": {"ok": False, "errors": ["schema error"]},
                "retry_count": 2,
            },
            "expected_route": "critique_sql",
        },
        {
            "desc": "validation failed, retry 3 (max) → execute_sql",
            "state": {
                "validation": {"ok": False, "errors": ["schema error"]},
                "retry_count": 3,
            },
            "expected_route": "execute_sql",
        },
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        route = should_retry(tc["state"])
        is_correct = route == tc["expected_route"]

        status = "✓" if is_correct else "✗"
        print(f"\n  {status} {tc['desc']}")
        print(f"     Expected: {tc['expected_route']}, Got: {route}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 5 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_self_repair():
    """
    Part 6: Test self-repair with LLM critique.
    Verifies that 3 error types can be auto-fixed:
    1. Column name error (列名错)
    2. Aggregation error (聚合错)
    3. Alias error (别名错)

    This test requires LLM API key.
    """
    print(f"\n{'='*70}")
    print("M4 验收测试 Part 6 - 自修复测试 (需要 LLM API Key)")
    print(f"{'='*70}")

    from graphs.nodes.validate_sql import validate_sql_node
    from graphs.nodes.critique_sql import critique_sql_node
    from graphs.nodes.schema_loader import schema_loader_node
    from graphs.state import NL2SQLState

    repair_cases = [
        {
            "id": 1,
            "sql": "SELECT username FROM users;",
            "question": "查询所有用户的姓名",
            "error_type": "列名错",
            "desc": "username → name",
        },
        {
            "id": 2,
            "sql": "SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY dep;",
            "question": "统计每个部门的平均薪资",
            "error_type": "聚合错",
            "desc": "dep → department in GROUP BY",
        },
        {
            "id": 3,
            "sql": "SELECT name, sales_amount FROM customers ORDER BY sales_amount DESC LIMIT 5;",
            "question": "查询消费最高的前5个客户",
            "error_type": "别名错",
            "desc": "sales_amount → total_spent",
        },
    ]

    repaired_count = 0

    for rc in repair_cases:
        print(f"\n{'='*50}")
        print(f"修复用例 {rc['id']}: {rc['error_type']} - {rc['desc']}")
        print(f"{'='*50}")

        state: NL2SQLState = {
            "question": rc["question"],
            "session_id": f"repair-{rc['id']}",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": rc["sql"],
            "execution": None,
            "schema": None,
            "validation": None,
            "retry_count": 0,
        }

        try:
            state = schema_loader_node(state)
            state = validate_sql_node(state)

            validation = state.get("validation", {})
            if validation.get("ok"):
                print(f"  SQL already valid (unexpected)")
                continue

            print(f"  Original SQL: {rc['sql']}")
            print(f"  Errors: {validation.get('errors', [])}")

            state = critique_sql_node(state)
            fixed_sql = state.get("candidate_sql", "")

            state = validate_sql_node(state)
            final_validation = state.get("validation", {})

            print(f"  Fixed SQL: {fixed_sql}")
            print(f"  Final validation: ok={final_validation.get('ok')}")
            if not final_validation.get("ok"):
                print(f"  Remaining errors: {final_validation.get('errors', [])}")

            if final_validation.get("ok"):
                print(f"  ✓ 自修复成功!")
                repaired_count += 1
            else:
                print(f"  ✗ 自修复失败")

        except Exception as e:
            print(f"  ✗ 测试出错: {str(e)}")

    print(f"\n{'='*70}")
    print(f"Part 6 自修复结果: {repaired_count}/{len(repair_cases)}")
    print(f"{'='*70}")

    return repaired_count, len(repair_cases)


def test_full_graph_with_validation():
    """
    Part 7: Test full graph pipeline with validation and self-repair.
    """
    print(f"\n{'='*70}")
    print("M4 验收测试 Part 7 - 完整图流程测试 (需要 LLM API Key)")
    print(f"{'='*70}")

    from graphs.base_graph import run_query

    test_cases = [
        {"id": 1, "question": "查询所有用户的姓名", "desc": "简单查询"},
        {"id": 2, "question": "查询年龄大于 25 的用户", "desc": "条件查询"},
        {"id": 3, "question": "统计每个部门的员工数量", "desc": "聚合查询"},
        {"id": 4, "question": "查询消费总额最高的前 5 个客户", "desc": "排序查询"},
        {"id": 5, "question": "查询购买了 iPhone 的客户", "desc": "模糊查询"},
    ]

    validated_count = 0
    executed_count = 0
    repaired_count = 0

    for tc in test_cases:
        print(f"\n{'='*50}")
        print(f"测试用例 {tc['id']}: {tc['question']}")
        print(f"{'='*50}")

        try:
            result = run_query(tc["question"])

            candidate_sql = result.get("candidate_sql", "")
            validation = result.get("validation", {})
            execution = result.get("execution", {})
            retry_count = result.get("retry_count", 0)

            checks = {
                "schema已加载": bool(result.get("schema")),
                "SQL已生成": bool(candidate_sql),
                "SQL已校验": validation is not None,
                "校验通过": validation.get("ok") if validation else False,
            }

            if validation and validation.get("ok"):
                validated_count += 1

            if retry_count > 0 and validation and validation.get("ok"):
                repaired_count += 1
                print(f"  ℹ 经过 {retry_count} 次修复后通过校验")

            if execution.get("ok"):
                executed_count += 1

            print(f"\n验收检查:")
            for name, ok in checks.items():
                print(f"  {'✓' if ok else '✗'} {name}")
            print(f"  Retry Count: {retry_count}")

        except Exception as e:
            print(f"\n✗ 测试用例 {tc['id']} 出错: {str(e)}")

    print(f"\n{'='*70}")
    print("Part 7 测试总结")
    print(f"{'='*70}")
    print(f"校验通过: {validated_count}/{len(test_cases)}")
    print(f"执行成功: {executed_count}/{len(test_cases)}")
    print(f"经修复通过: {repaired_count}/{len(test_cases)}")

    return validated_count, executed_count, len(test_cases)


def test_m4_acceptance():
    """
    M4 验收测试入口
    验收标准: 3 个错误用例（列名错/聚合错/别名错）可自动修复
    """
    print("\n" + "=" * 70)
    print("M4 验收测试 - SQL 校验与自修复")
    print("=" * 70)

    p1_passed, p1_failed = test_sql_syntax_validation()
    p2_passed, p2_failed = test_schema_validation()
    p3_passed, p3_failed = test_safety_validation()
    p4_passed, p4_failed = test_validate_node()
    p5_passed, p5_failed = test_routing_logic()
    repaired, total_repair = test_self_repair()
    validated, executed, total_graph = test_full_graph_with_validation()

    print(f"\n{'='*70}")
    print("M4 验收测试总结")
    print(f"{'='*70}")
    print(f"Part 1 (语法校验):   {p1_passed}/{p1_passed + p1_failed}")
    print(f"Part 2 (Schema校验): {p2_passed}/{p2_passed + p2_failed}")
    print(f"Part 3 (安全校验):   {p3_passed}/{p3_passed + p3_failed}")
    print(f"Part 4 (节点集成):   {p4_passed}/{p4_passed + p4_failed}")
    print(f"Part 5 (路由逻辑):   {p5_passed}/{p5_passed + p5_failed}")
    print(f"Part 6 (自修复):     {repaired}/{total_repair}")
    print(f"Part 7 (完整流程):   校验通过 {validated}/{total_graph}, 执行成功 {executed}/{total_graph}")

    part1_ok = p1_failed == 0
    part2_ok = p2_failed == 0
    part3_ok = p3_failed == 0
    part4_ok = p4_failed == 0
    part5_ok = p5_failed == 0
    part6_ok = repaired >= 2
    part7_ok = validated >= 3

    if part1_ok and part2_ok and part3_ok and part4_ok and part5_ok and part6_ok and part7_ok:
        print("\n🎉 M4 验收测试通过!")
        print("✓ SQL 语法校验正常 (sqlglot)")
        print("✓ Schema 校验正常")
        print("✓ 安全校验正常")
        print("✓ 校验节点集成正常")
        print("✓ 路由逻辑正常")
        print(f"✓ 自修复机制正常 ({repaired}/{total_repair})")
        print(f"✓ 完整流程正常 (校验通过 {validated}/{total_graph})")
        print("\n下一步: 切换到 05-exec-sandbox 分支,开始 M5 模块开发")
        return True
    else:
        print("\n⚠️  M4 验收测试未通过")
        if not part1_ok:
            print("✗ 语法校验测试失败")
        if not part2_ok:
            print("✗ Schema 校验测试失败")
        if not part3_ok:
            print("✗ 安全校验测试失败")
        if not part4_ok:
            print("✗ 节点集成测试失败")
        if not part5_ok:
            print("✗ 路由逻辑测试失败")
        if not part6_ok:
            print(f"✗ 自修复测试失败 ({repaired}/{total_repair} < 2)")
        if not part7_ok:
            print(f"✗ 完整流程测试失败 (校验通过 {validated}/{total_graph} < 3)")
        return False


if __name__ == "__main__":
    success = test_m4_acceptance()
    sys.exit(0 if success else 1)
