"""
M1 Acceptance Test Script
验收标准: 10 条单表查询的 exact match ≥ 70%
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from graphs.base_graph import run_query


def validate_sql_syntax(sql: str) -> bool:
    """
    验证 SQL 语法是否正确

    Args:
        sql: SQL 语句

    Returns:
        是否语法正确
    """
    try:
        import sqlglot
        sqlglot.parse(sql)
        return True
    except:
        return False


def test_m1_acceptance():
    """
    M1 验收测试
    """
    print("="*70)
    print("M1 验收测试 - 提示词工程实现 NL2SQL")
    print("="*70)

    # 测试用例：单表查询
    test_cases = [
        {
            "id": 1,
            "question": "查询所有用户的订单数量",
            "expected_sql_pattern": "SELECT.*COUNT.*FROM.*orders",
            "description": "简单聚合查询"
        },
        {
            "id": 2,
            "question": "查询销售额最高的前 10 个客户",
            "expected_sql_pattern": "SELECT.*FROM.*customers.*ORDER BY.*DESC.*LIMIT 10",
            "description": "排序+限制查询"
        },
        {
            "id": 3,
            "question": "统计每个月的订单总数",
            "expected_sql_pattern": "SELECT.*COUNT.*FROM.*orders.*GROUP BY",
            "description": "分组聚合查询"
        },
        {
            "id": 4,
            "question": "查询年龄大于 25 的用户",
            "expected_sql_pattern": "SELECT.*FROM.*users.*WHERE.*age.*>.*25",
            "description": "简单条件查询"
        },
        {
            "id": 5,
            "question": "查询所有员工的姓名和部门",
            "expected_sql_pattern": "SELECT.*name.*department.*FROM.*employees",
            "description": "多字段查询"
        },
        {
            "id": 6,
            "question": "查询购买了 'iPhone' 的客户",
            "expected_sql_pattern": "SELECT.*FROM.*customers.*WHERE.*LIKE.*iPhone",
            "description": "模糊查询"
        },
        {
            "id": 7,
            "question": "查询 2023 年的所有订单",
            "expected_sql_pattern": "SELECT.*FROM.*orders.*WHERE.*2023",
            "description": "日期条件查询"
        },
        {
            "id": 8,
            "question": "查询平均工资大于 5000 的部门",
            "expected_sql_pattern": "SELECT.*AVG.*salary.*FROM.*employees.*GROUP BY.*HAVING",
            "description": "HAVING 子句查询"
        },
        {
            "id": 9,
            "question": "查询所有产品，按价格升序排列",
            "expected_sql_pattern": "SELECT.*FROM.*products.*ORDER BY.*ASC",
            "description": "升序排序查询"
        },
        {
            "id": 10,
            "question": "查询状态为 'active' 的用户数量",
            "expected_sql_pattern": "SELECT.*COUNT.*FROM.*users.*WHERE.*status.*=.*active",
            "description": "条件+聚合查询"
        }
    ]

    import re

    passed = 0
    failed = 0
    syntax_errors = 0

    for test_case in test_cases:
        print(f"\n{'='*70}")
        print(f"测试用例 {test_case['id']}: {test_case['question']}")
        print(f"描述: {test_case['description']}")
        print(f"{'='*70}")

        try:
            result = run_query(test_case['question'])

            candidate_sql = result.get("candidate_sql", "")

            # 验证结果
            checks = {
                "question存在": result.get("question") is not None,
                "session_id存在": result.get("session_id") is not None,
                "timestamp存在": result.get("timestamp") is not None,
                "intent存在": result.get("intent") is not None,
                "candidate_sql存在": candidate_sql is not None and len(candidate_sql) > 0,
                "SQL语法正确": validate_sql_syntax(candidate_sql) if candidate_sql else False,
            }

            # 检查 SQL 模式匹配
            if candidate_sql and checks["SQL语法正确"]:
                pattern_match = re.search(test_case["expected_sql_pattern"], candidate_sql, re.IGNORECASE)
                checks["SQL模式匹配"] = pattern_match is not None
            else:
                checks["SQL模式匹配"] = False

            all_passed = all(checks.values())

            print(f"\n验收检查:")
            for check_name, check_result in checks.items():
                status = "✓" if check_result else "✗"
                print(f"  {status} {check_name}")

            print(f"\n生成的 SQL: {candidate_sql}")
            print(f"期望模式: {test_case['expected_sql_pattern']}")

            if all_passed:
                print(f"\n✓ 测试用例 {test_case['id']} 通过")
                passed += 1
            else:
                print(f"\n✗ 测试用例 {test_case['id']} 失败")
                failed += 1

                # 统计语法错误
                if not checks["SQL语法正确"]:
                    syntax_errors += 1

        except Exception as e:
            print(f"\n✗ 测试用例 {test_case['id']} 出错: {str(e)}")
            import traceback
            traceback.print_exc()
            failed += 1

    # 输出总结
    print(f"\n{'='*70}")
    print("测试总结")
    print(f"{'='*70}")
    print(f"通过: {passed}/{len(test_cases)} ({passed/len(test_cases)*100:.1f}%)")
    print(f"失败: {failed}/{len(test_cases)} ({failed/len(test_cases)*100:.1f}%)")
    print(f"语法错误: {syntax_errors}/{len(test_cases)}")

    # 验收标准：exact match ≥ 70%
    pass_rate = passed / len(test_cases)
    if pass_rate >= 0.7:
        print("\n🎉 恭喜! M1 验收测试通过!")
        print(f"✓ 准确率: {pass_rate*100:.1f}% ≥ 70%")
        print("✓ 提示词工程实现成功")
        print("✓ LLM 能够生成正确的 SQL 语句")
        print("\n下一步: 切换到 02-func-call-db 分支,开始 M2 模块开发")
        return True
    else:
        print(f"\n⚠️  验收测试未通过")
        print(f"✗ 准确率: {pass_rate*100:.1f}% < 70%")
        print(f"✗ 需要优化提示词模板或调整 LLM 参数")
        print("\n建议:")
        print("1. 检查 LLM API Key 是否正确配置")
        print("2. 优化 prompts/nl2sql.txt 中的 Few-shot 示例")
        print("3. 调整 LLM 的 temperature 参数（建议 0.0-0.3）")
        print("4. 尝试使用更强的 LLM 模型")
        return False


if __name__ == "__main__":
    success = test_m1_acceptance()
    sys.exit(0 if success else 1)
