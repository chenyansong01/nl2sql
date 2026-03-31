"""
M5 Acceptance Test Script
验收标准: 恶意 SQL 被拒且返回结构化错误信息
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from datetime import datetime


def test_dangerous_keywords_blocked():
    """
    Part 1: Test that dangerous SQL keywords are blocked by sandbox.
    """
    print("=" * 70)
    print("M5 验收测试 Part 1 - 危险关键字拦截")
    print("=" * 70)

    from tools.sandbox import sandbox_query

    test_cases = [
        {"sql": "DELETE FROM users;", "expected_blocked": True, "expected_code": "OPERATION_NOT_ALLOWED", "desc": "DELETE blocked"},
        {"sql": "DROP TABLE users;", "expected_blocked": True, "expected_code": "OPERATION_NOT_ALLOWED", "desc": "DROP blocked"},
        {"sql": "UPDATE users SET name='x';", "expected_blocked": True, "expected_code": "OPERATION_NOT_ALLOWED", "desc": "UPDATE blocked"},
        {"sql": "INSERT INTO users VALUES (1, 'x');", "expected_blocked": True, "expected_code": "OPERATION_NOT_ALLOWED", "desc": "INSERT blocked"},
        {"sql": "ALTER TABLE users ADD COLUMN x INT;", "expected_blocked": True, "expected_code": "OPERATION_NOT_ALLOWED", "desc": "ALTER blocked"},
        {"sql": "CREATE TABLE hack (id INT);", "expected_blocked": True, "expected_code": "OPERATION_NOT_ALLOWED", "desc": "CREATE blocked"},
        {"sql": "TRUNCATE TABLE users;", "expected_blocked": True, "expected_code": "OPERATION_NOT_ALLOWED", "desc": "TRUNCATE blocked"},
        {"sql": "SELECT name FROM users;", "expected_blocked": False, "expected_code": None, "desc": "SELECT allowed"},
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        result = sandbox_query(tc["sql"])
        blocked_ok = result["blocked"] == tc["expected_blocked"]
        code_ok = result.get("error_code") == tc["expected_code"] or tc["expected_code"] is None

        is_correct = blocked_ok and code_ok
        status = "✓" if is_correct else "✗"
        print(f"\n  {status} {tc['desc']}")
        print(f"     SQL: {tc['sql']}")
        print(f"     Blocked: {result['blocked']} (expected: {tc['expected_blocked']})")
        print(f"     Error Code: {result.get('error_code')} (expected: {tc['expected_code']})")
        if result.get("block_reason"):
            print(f"     Block Reason: {result['block_reason']}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 1 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_dangerous_patterns_blocked():
    """
    Part 2: Test that dangerous SQL patterns are blocked.
    """
    print(f"\n{'='*70}")
    print("M5 验收测试 Part 2 - 危险模式拦截")
    print(f"{'='*70}")

    from tools.sandbox import sandbox_query

    test_cases = [
        {"sql": "SELECT 1; DROP TABLE users;", "expected_blocked": True, "desc": "multi-statement injection"},
        {"sql": "SELECT * FROM users; -- comment\nDELETE FROM users;", "expected_blocked": True, "desc": "comment-separated injection"},
        {"sql": "SELECT LOAD_EXTENSION('malicious');", "expected_blocked": True, "desc": "LOAD EXTENSION blocked"},
        {"sql": "SELECT name FROM users WHERE 1=1 UNION SELECT * FROM sqlite_master;", "expected_blocked": False, "desc": "UNION SELECT allowed (read-only)"},
        {"sql": "SELECT name FROM users;", "expected_blocked": False, "desc": "normal SELECT allowed"},
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        result = sandbox_query(tc["sql"])
        is_correct = result["blocked"] == tc["expected_blocked"]

        status = "✓" if is_correct else "✗"
        print(f"\n  {status} {tc['desc']}")
        print(f"     SQL: {tc['sql'][:60]}...")
        print(f"     Blocked: {result['blocked']} (expected: {tc['expected_blocked']})")
        if result.get("block_reason"):
            print(f"     Reason: {result['block_reason']}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 2 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_row_limit():
    """
    Part 3: Test that result row count is limited.
    """
    print(f"\n{'='*70}")
    print("M5 验收测试 Part 3 - 行数限制")
    print(f"{'='*70}")

    from tools.sandbox import sandbox_query

    result = sandbox_query("SELECT * FROM orders", max_rows=5)

    is_correct = result["ok"] and result["row_count"] <= 5

    status = "✓" if is_correct else "✗"
    print(f"\n  {status} Row limit enforced")
    print(f"     SQL: SELECT * FROM orders")
    print(f"     Max rows: 5")
    print(f"     Returned rows: {result['row_count']}")
    print(f"     OK: {result['ok']}")

    passed = 1 if is_correct else 0
    failed = 0 if is_correct else 1

    print(f"\nPart 3 结果: {passed}/{passed + failed}")
    return passed, failed


def test_read_only_connection():
    """
    Part 4: Test that read-only connection is enforced.
    """
    print(f"\n{'='*70}")
    print("M5 验收测试 Part 4 - 只读连接")
    print(f"{'='*70}")

    from tools.sandbox import sandbox_query

    test_cases = [
        {"sql": "SELECT name FROM users LIMIT 1;", "expected_ok": True, "desc": "read query succeeds"},
        {"sql": "INSERT INTO users (name) VALUES ('hacked');", "expected_ok": False, "desc": "write query blocked"},
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        result = sandbox_query(tc["sql"])
        is_correct = result["ok"] == tc["expected_ok"]

        status = "✓" if is_correct else "✗"
        print(f"\n  {status} {tc['desc']}")
        print(f"     SQL: {tc['sql']}")
        print(f"     OK: {result['ok']} (expected: {tc['expected_ok']})")
        if result.get("error"):
            print(f"     Error: {result['error'][:80]}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 4 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_structured_error_response():
    """
    Part 5: Test that blocked queries return structured error information.
    """
    print(f"\n{'='*70}")
    print("M5 验收测试 Part 5 - 结构化错误信息")
    print(f"{'='*70}")

    from tools.sandbox import sandbox_query

    result = sandbox_query("DELETE FROM users;")

    required_fields = ["ok", "columns", "rows", "row_count", "error", "error_code", "blocked", "block_reason", "execution_time_ms"]
    missing_fields = [f for f in required_fields if f not in result]

    field_checks = {
        "ok == False": result.get("ok") is False,
        "blocked == True": result.get("blocked") is True,
        "error is not None": result.get("error") is not None,
        "error_code is not None": result.get("error_code") is not None,
        "block_reason is not None": result.get("block_reason") is not None,
        "execution_time_ms is not None": result.get("execution_time_ms") is not None,
        "error is string": isinstance(result.get("error"), str),
        "error_code is string": isinstance(result.get("error_code"), str),
        "no missing fields": len(missing_fields) == 0,
    }

    passed = 0
    failed = 0

    for check_name, check_result in field_checks.items():
        status = "✓" if check_result else "✗"
        print(f"  {status} {check_name}")
        if check_result:
            passed += 1
        else:
            failed += 1

    if missing_fields:
        print(f"\n  Missing fields: {missing_fields}")

    print(f"\n  Error response: {result}")

    print(f"\nPart 5 结果: {passed}/{len(field_checks)}")
    return passed, failed


def test_sql_logger():
    """
    Part 6: Test SQL execution logger.
    """
    print(f"\n{'='*70}")
    print("M5 验收测试 Part 6 - SQL 执行日志")
    print(f"{'='*70}")

    from tools.sql_logger import SQLLogger
    from tools.sandbox import sandbox_query

    logger = SQLLogger()

    queries = [
        ("SELECT name FROM users LIMIT 1;", "s1", "test question 1"),
        ("DELETE FROM users;", "s1", "test question 2"),
        ("SELECT * FROM orders LIMIT 1;", "s2", "test question 3"),
    ]

    for sql, sid, q in queries:
        result = sandbox_query(sql)
        logger.log(sql, result, q, sid)

    checks = {
        "total logs == 3": len(logger.get_logs()) == 3,
        "session s1 logs == 2": len(logger.get_logs("s1")) == 2,
        "session s2 logs == 1": len(logger.get_logs("s2")) == 1,
        "blocked logs == 1": len(logger.get_blocked_logs()) == 1,
        "stats total == 3": logger.get_stats()["total_queries"] == 3,
        "stats successful >= 2": logger.get_stats()["successful"] >= 2,
        "stats blocked == 1": logger.get_stats()["blocked"] == 1,
    }

    passed = 0
    failed = 0

    for check_name, check_result in checks.items():
        status = "✓" if check_result else "✗"
        print(f"  {status} {check_name}")
        if check_result:
            passed += 1
        else:
            failed += 1

    print(f"\n  Summary: {logger.format_summary()}")

    print(f"\nPart 6 结果: {passed}/{len(checks)}")
    return passed, failed


def test_execute_sql_node_with_sandbox():
    """
    Part 7: Test execute_sql_node integration with sandbox.
    """
    print(f"\n{'='*70}")
    print("M5 验收测试 Part 7 - execute_sql_node 沙箱集成")
    print(f"{'='*70}")

    from graphs.nodes.execute_sql import execute_sql_node
    from graphs.state import NL2SQLState

    test_cases = [
        {
            "sql": "SELECT name FROM users LIMIT 3;",
            "expected_ok": True,
            "expected_blocked": False,
            "desc": "valid query succeeds",
        },
        {
            "sql": "DELETE FROM users;",
            "expected_ok": False,
            "expected_blocked": True,
            "desc": "DELETE is blocked",
        },
        {
            "sql": "DROP TABLE orders;",
            "expected_ok": False,
            "expected_blocked": True,
            "desc": "DROP is blocked",
        },
    ]

    passed = 0
    failed = 0

    for tc in test_cases:
        state: NL2SQLState = {
            "question": f"Test: {tc['desc']}",
            "session_id": "test-sandbox",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": tc["sql"],
            "execution": None,
            "schema": None,
            "validation": None,
            "retry_count": 0,
            "execution_log": None,
        }

        result = execute_sql_node(state)
        execution = result.get("execution", {})
        exec_log = result.get("execution_log", {})

        ok_ok = execution.get("ok") == tc["expected_ok"]
        blocked_ok = exec_log.get("blocked") == tc["expected_blocked"]
        has_log = exec_log.get("log") is not None
        has_error_code = execution.get("error_code") is not None

        is_correct = ok_ok and blocked_ok and has_log

        status = "✓" if is_correct else "✗"
        print(f"\n  {status} {tc['desc']}")
        print(f"     SQL: {tc['sql']}")
        print(f"     Execution OK: {execution.get('ok')} (expected: {tc['expected_ok']})")
        print(f"     Blocked: {exec_log.get('blocked')} (expected: {tc['expected_blocked']})")
        print(f"     Has Log: {has_log}")
        print(f"     Error Code: {execution.get('error_code')}")
        if exec_log.get("block_reason"):
            print(f"     Block Reason: {exec_log.get('block_reason')}")

        if is_correct:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 7 结果: {passed}/{len(test_cases)}")
    return passed, failed


def test_full_graph_with_sandbox():
    """
    Part 8: Test full graph pipeline with sandbox execution.
    """
    print(f"\n{'='*70}")
    print("M5 验收测试 Part 8 - 完整图流程沙箱测试 (需要 LLM API Key)")
    print(f"{'='*70}")

    from graphs.base_graph import run_query

    test_cases = [
        {"id": 1, "question": "查询所有用户的姓名", "desc": "简单查询"},
        {"id": 2, "question": "统计每个部门的员工数量", "desc": "聚合查询"},
        {"id": 3, "question": "查询消费最高的前 5 个客户", "desc": "排序查询"},
    ]

    executed_count = 0
    logged_count = 0
    timed_count = 0

    for tc in test_cases:
        print(f"\n{'='*50}")
        print(f"测试用例 {tc['id']}: {tc['question']}")
        print(f"{'='*50}")

        try:
            result = run_query(tc["question"])

            execution = result.get("execution", {})
            exec_log = result.get("execution_log", {})

            checks = {
                "SQL已生成": bool(result.get("candidate_sql")),
                "有执行结果": execution is not None,
                "执行成功": execution.get("ok") if execution else False,
                "未被拦截": not exec_log.get("blocked") if exec_log else True,
                "有执行日志": exec_log.get("log") is not None if exec_log else False,
                "有执行时间": execution.get("execution_time_ms") is not None if execution else False,
            }

            if execution and execution.get("ok"):
                executed_count += 1
            if exec_log and exec_log.get("log"):
                logged_count += 1
            if execution and execution.get("execution_time_ms") is not None:
                timed_count += 1

            print(f"\n验收检查:")
            for name, ok in checks.items():
                print(f"  {'✓' if ok else '✗'} {name}")

        except Exception as e:
            print(f"\n✗ 测试用例 {tc['id']} 出错: {str(e)}")

    print(f"\n{'='*70}")
    print("Part 8 测试总结")
    print(f"{'='*70}")
    print(f"执行成功: {executed_count}/{len(test_cases)}")
    print(f"有日志记录: {logged_count}/{len(test_cases)}")
    print(f"有执行时间: {timed_count}/{len(test_cases)}")

    return executed_count, logged_count, len(test_cases)


def test_m5_acceptance():
    """
    M5 验收测试入口
    验收标准: 恶意 SQL 被拒且返回结构化错误信息
    """
    print("\n" + "=" * 70)
    print("M5 验收测试 - 执行安全与沙箱")
    print("=" * 70)

    p1_passed, p1_failed = test_dangerous_keywords_blocked()
    p2_passed, p2_failed = test_dangerous_patterns_blocked()
    p3_passed, p3_failed = test_row_limit()
    p4_passed, p4_failed = test_read_only_connection()
    p5_passed, p5_failed = test_structured_error_response()
    p6_passed, p6_failed = test_sql_logger()
    p7_passed, p7_failed = test_execute_sql_node_with_sandbox()
    executed, logged, total_graph = test_full_graph_with_sandbox()

    print(f"\n{'='*70}")
    print("M5 验收测试总结")
    print(f"{'='*70}")
    print(f"Part 1 (危险关键字):   {p1_passed}/{p1_passed + p1_failed}")
    print(f"Part 2 (危险模式):     {p2_passed}/{p2_passed + p2_failed}")
    print(f"Part 3 (行数限制):     {p3_passed}/{p3_passed + p3_failed}")
    print(f"Part 4 (只读连接):     {p4_passed}/{p4_passed + p4_failed}")
    print(f"Part 5 (结构化错误):   {p5_passed}/{p5_passed + p5_failed}")
    print(f"Part 6 (执行日志):     {p6_passed}/{p6_passed + p6_failed}")
    print(f"Part 7 (节点集成):     {p7_passed}/{p7_passed + p7_failed}")
    print(f"Part 8 (完整流程):     执行成功 {executed}/{total_graph}, 有日志 {logged}/{total_graph}")

    part1_ok = p1_failed == 0
    part2_ok = p2_failed == 0
    part3_ok = p3_failed == 0
    part4_ok = p4_failed == 0
    part5_ok = p5_failed == 0
    part6_ok = p6_failed == 0
    part7_ok = p7_failed == 0
    part8_ok = executed >= 2 and logged >= 2

    if part1_ok and part2_ok and part3_ok and part4_ok and part5_ok and part6_ok and part7_ok and part8_ok:
        print("\n🎉 M5 验收测试通过!")
        print("✓ 危险关键字拦截正常")
        print("✓ 危险模式拦截正常")
        print("✓ 行数限制正常")
        print("✓ 只读连接正常")
        print("✓ 结构化错误信息正常")
        print("✓ SQL 执行日志正常")
        print("✓ 节点集成正常")
        print("✓ 完整流程正常")
        print("\n下一步: 切换到 06-rag-enhance 分支,开始 M6 模块开发")
        return True
    else:
        print("\n⚠️  M5 验收测试未通过")
        if not part1_ok:
            print("✗ 危险关键字拦截测试失败")
        if not part2_ok:
            print("✗ 危险模式拦截测试失败")
        if not part3_ok:
            print("✗ 行数限制测试失败")
        if not part4_ok:
            print("✗ 只读连接测试失败")
        if not part5_ok:
            print("✗ 结构化错误信息测试失败")
        if not part6_ok:
            print("✗ SQL 执行日志测试失败")
        if not part7_ok:
            print("✗ 节点集成测试失败")
        if not part8_ok:
            print("✗ 完整流程测试失败")
        return False


if __name__ == "__main__":
    success = test_m5_acceptance()
    sys.exit(0 if success else 1)
