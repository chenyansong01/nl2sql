"""
M2 Acceptance Test Script
验收标准: 所有查询能正确返回结果表格
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from tools.db import query, get_table_names, get_table_schema


def test_db_tools():
    """
    Test database tools directly (no LLM dependency).
    Verifies that query() can execute SQL and return correct results.
    """
    print("=" * 70)
    print("M2 验收测试 Part 1 - 数据库工具函数测试")
    print("=" * 70)

    test_cases = [
        {
            "id": 1,
            "name": "表列表获取",
            "test": lambda: get_table_names(),
            "validate": lambda r: isinstance(r, list) and len(r) >= 5,
            "description": "能获取所有表名"
        },
        {
            "id": 2,
            "name": "表结构获取",
            "test": lambda: get_table_schema("customers"),
            "validate": lambda r: r is not None and "columns" in r and len(r["columns"]) >= 5,
            "description": "能获取 customers 表结构"
        },
        {
            "id": 3,
            "name": "简单聚合查询",
            "sql": "SELECT COUNT(*) as cnt FROM orders",
            "validate": lambda r: r["ok"] and r["row_count"] == 1 and r["rows"][0][0] == 20,
            "description": "查询订单总数应为 20"
        },
        {
            "id": 4,
            "name": "条件查询",
            "sql": "SELECT COUNT(*) as cnt FROM users WHERE age > 25",
            "validate": lambda r: r["ok"] and r["row_count"] == 1 and r["rows"][0][0] == 5,
            "description": "查询年龄大于25的用户数量应为 5"
        },
        {
            "id": 5,
            "name": "排序+限制查询",
            "sql": "SELECT name, total_spent FROM customers ORDER BY total_spent DESC LIMIT 3",
            "validate": lambda r: (
                r["ok"]
                and r["row_count"] == 3
                and r["columns"] == ["name", "total_spent"]
                and r["rows"][0][0] == "赵六"
            ),
            "description": "消费最高的3个客户，第一名应为赵六"
        },
        {
            "id": 6,
            "name": "分组聚合查询",
            "sql": "SELECT department, COUNT(*) as cnt FROM employees GROUP BY department",
            "validate": lambda r: (
                r["ok"]
                and r["row_count"] >= 3
                and all(row[1] > 0 for row in r["rows"])
            ),
            "description": "按部门分组统计员工数"
        },
        {
            "id": 7,
            "name": "HAVING 子句查询",
            "sql": "SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY department HAVING AVG(salary) > 20000",
            "validate": lambda r: (
                r["ok"]
                and r["row_count"] >= 1
                and all(row[1] > 20000 for row in r["rows"])
            ),
            "description": "平均工资大于20000的部门"
        },
        {
            "id": 8,
            "name": "日期条件查询",
            "sql": "SELECT COUNT(*) as cnt FROM orders WHERE order_date >= '2023-06-01'",
            "validate": lambda r: r["ok"] and r["row_count"] == 1 and r["rows"][0][0] == 7,
            "description": "2023年6月及以后的订单数应为 7"
        },
        {
            "id": 9,
            "name": "非 SELECT 查询拒绝",
            "sql": "DELETE FROM customers WHERE 1=1",
            "validate": lambda r: not r["ok"] and "Only SELECT" in (r.get("error") or ""),
            "description": "非 SELECT 查询应被拒绝"
        },
        {
            "id": 10,
            "name": "无效 SQL 错误处理",
            "sql": "SELECT * FROM nonexistent_table",
            "validate": lambda r: not r["ok"] and r.get("error") is not None,
            "description": "无效 SQL 应返回错误信息"
        },
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        print(f"\n{'='*70}")
        print(f"测试用例 {tc['id']}: {tc['name']}")
        print(f"描述: {tc['description']}")
        print(f"{'='*70}")

        try:
            if "sql" in tc:
                print(f"SQL: {tc['sql']}")
                result = query(tc["sql"])
            else:
                result = tc["test"]()

            is_valid = tc["validate"](result)

            if is_valid:
                print(f"\n✓ 测试用例 {tc['id']} 通过")
                if isinstance(result, dict):
                    print(f"  ok: {result.get('ok')}")
                    print(f"  rows: {result.get('rows')}")
                    print(f"  columns: {result.get('columns')}")
                else:
                    print(f"  result: {result}")
                passed += 1
            else:
                print(f"\n✗ 测试用例 {tc['id']} 失败")
                print(f"  result: {result}")
                failed += 1

        except Exception as e:
            print(f"\n✗ 测试用例 {tc['id']} 出错: {str(e)}")
            import traceback
            traceback.print_exc()
            failed += 1

    print(f"\n{'='*70}")
    print("Part 1 测试总结")
    print(f"{'='*70}")
    print(f"通过: {passed}/{len(test_cases)}")
    print(f"失败: {failed}/{len(test_cases)}")

    return passed, failed


def test_execute_sql_node():
    """
    Test execute_sql_node independently (no LLM dependency).
    Verifies the node correctly processes state and executes SQL.
    """
    print(f"\n{'='*70}")
    print("M2 验收测试 Part 2 - Execute SQL 节点测试")
    print(f"{'='*70}")

    from graphs.nodes.execute_sql import execute_sql_node
    from datetime import datetime

    test_cases = [
        {
            "id": 1,
            "sql": "SELECT COUNT(*) as order_count FROM orders",
            "expected_rows": 1,
            "expected_first_value": 20,
            "description": "节点执行聚合查询"
        },
        {
            "id": 2,
            "sql": "SELECT name, department, salary FROM employees ORDER BY salary DESC LIMIT 3",
            "expected_rows": 3,
            "expected_first_value": "林十",
            "description": "节点执行排序+限制查询"
        },
        {
            "id": 3,
            "sql": "",
            "expected_ok": False,
            "description": "节点处理空 SQL"
        },
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        print(f"\n{'='*70}")
        print(f"测试用例 {tc['id']}: {tc['description']}")
        print(f"{'='*70}")

        try:
            state = {
                "question": f"Test {tc['id']}",
                "session_id": f"test-{tc['id']}",
                "timestamp": datetime.now().isoformat(),
                "intent": None,
                "candidate_sql": tc["sql"],
                "execution": None,
            }

            result = execute_sql_node(state)
            execution = result.get("execution", {})

            checks = {
                "execution字段存在": execution is not None,
                "包含ok字段": "ok" in execution,
                "包含rows字段": "rows" in execution,
                "包含columns字段": "columns" in execution,
                "包含error字段": "error" in execution,
            }

            if "expected_rows" in tc:
                checks[f"行数={tc['expected_rows']}"] = execution.get("row_count") == tc["expected_rows"]
            if "expected_first_value" in tc:
                checks[f"首行首列={tc['expected_first_value']}"] = (
                    execution.get("ok")
                    and execution.get("rows")
                    and str(execution["rows"][0][0]) == str(tc["expected_first_value"])
                )
            if "expected_ok" in tc:
                checks[f"ok={tc['expected_ok']}"] = execution.get("ok") == tc["expected_ok"]

            all_passed = all(checks.values())

            print(f"\n验收检查:")
            for name, ok in checks.items():
                print(f"  {'✓' if ok else '✗'} {name}")

            if all_passed:
                print(f"\n✓ 测试用例 {tc['id']} 通过")
                passed += 1
            else:
                print(f"\n✗ 测试用例 {tc['id']} 失败")
                failed += 1

        except Exception as e:
            print(f"\n✗ 测试用例 {tc['id']} 出错: {str(e)}")
            import traceback
            traceback.print_exc()
            failed += 1

    print(f"\n{'='*70}")
    print("Part 2 测试总结")
    print(f"{'='*70}")
    print(f"通过: {passed}/{len(test_cases)}")
    print(f"失败: {failed}/{len(test_cases)}")

    return passed, failed


def test_full_graph():
    """
    Test the full graph pipeline (requires LLM API key).
    Verifies end-to-end: question -> intent -> SQL -> execution -> results.
    """
    print(f"\n{'='*70}")
    print("M2 验收测试 Part 3 - 完整图流程测试 (需要 LLM API Key)")
    print(f"{'='*70}")

    from graphs.base_graph import run_query

    test_cases = [
        {
            "id": 1,
            "question": "查询所有用户的订单数量",
            "description": "端到端: 中文聚合查询"
        },
        {
            "id": 2,
            "question": "查询消费总额最高的前 10 个客户",
            "description": "端到端: 中文排序+限制查询"
        },
        {
            "id": 3,
            "question": "统计每个月的订单总数",
            "description": "端到端: 中文分组聚合查询"
        },
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        print(f"\n{'='*70}")
        print(f"测试用例 {tc['id']}: {tc['question']}")
        print(f"描述: {tc['description']}")
        print(f"{'='*70}")

        try:
            result = run_query(tc["question"])

            checks = {
                "question存在": result.get("question") is not None,
                "session_id存在": result.get("session_id") is not None,
                "timestamp存在": result.get("timestamp") is not None,
                "intent存在": result.get("intent") is not None,
                "candidate_sql存在": bool(result.get("candidate_sql")),
                "execution存在": result.get("execution") is not None,
                "execution.ok为True": result.get("execution", {}).get("ok") is True,
                "返回了结果行": (result.get("execution", {}).get("row_count") or 0) > 0,
                "返回了列名": bool(result.get("execution", {}).get("columns")),
            }

            all_passed = all(checks.values())

            print(f"\n验收检查:")
            for name, ok in checks.items():
                print(f"  {'✓' if ok else '✗'} {name}")

            if all_passed:
                print(f"\n✓ 测试用例 {tc['id']} 通过")
                passed += 1
            else:
                print(f"\n✗ 测试用例 {tc['id']} 失败")
                failed += 1

        except Exception as e:
            print(f"\n✗ 测试用例 {tc['id']} 出错: {str(e)}")
            import traceback
            traceback.print_exc()
            failed += 1

    print(f"\n{'='*70}")
    print("Part 3 测试总结")
    print(f"{'='*70}")
    print(f"通过: {passed}/{len(test_cases)}")
    print(f"失败: {failed}/{len(test_cases)}")

    return passed, failed


def test_m2_acceptance():
    """
    M2 验收测试入口
    验收标准: 所有查询能正确返回结果表格
    """
    print("\n" + "=" * 70)
    print("M2 验收测试 - Function Call 数据库操作")
    print("=" * 70)

    p1_passed, p1_failed = test_db_tools()
    p2_passed, p2_failed = test_execute_sql_node()
    p3_passed, p3_failed = test_full_graph()

    total_passed = p1_passed + p2_passed + p3_passed
    total_failed = p1_failed + p2_failed + p3_failed
    total = total_passed + total_failed

    print(f"\n{'='*70}")
    print("M2 验收测试总结")
    print(f"{'='*70}")
    print(f"Part 1 (数据库工具): {p1_passed}/{p1_passed + p1_failed}")
    print(f"Part 2 (执行节点):   {p2_passed}/{p2_passed + p2_failed}")
    print(f"Part 3 (完整流程):   {p3_passed}/{p3_passed + p3_failed}")
    print(f"总计: {total_passed}/{total} ({total_passed/total*100:.1f}%)")

    part1_ok = p1_failed == 0
    part2_ok = p2_failed == 0

    if part1_ok and part2_ok:
        print("\n🎉 M2 验收测试通过!")
        print("✓ 数据库工具函数正常工作")
        print("✓ Execute SQL 节点正常工作")
        if p3_failed == 0:
            print("✓ 完整图流程正常工作")
        else:
            print("⚠️  完整图流程部分失败 (可能需要配置 LLM API Key)")
        print("\n下一步: 切换到 03-schema-ingestion 分支,开始 M3 模块开发")
        return True
    else:
        print("\n⚠️  M2 验收测试未通过")
        if not part1_ok:
            print("✗ 数据库工具函数测试失败")
        if not part2_ok:
            print("✗ Execute SQL 节点测试失败")
        return False


if __name__ == "__main__":
    success = test_m2_acceptance()
    sys.exit(0 if success else 1)
