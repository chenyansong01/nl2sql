"""
M9 - 自然语言答案生成验收测试
"""
import sys
import json
from datetime import datetime
from typing import Dict, Any, List

sys.path.insert(0, '/workspace')

from graphs.state import NL2SQLState
from graphs.nodes.answer_builder import (
    answer_builder_node,
    extract_table_names,
    determine_query_type,
    build_answer_fallback
)


def test_answer_builder_with_data():
    """
    Part 1: 测试有数据时的答案生成
    """
    print("\n" + "="*70)
    print("Part 1: 有数据时的答案生成测试")
    print("="*70)
    
    state: NL2SQLState = {
        "question": "查询所有用户的姓名",
        "session_id": "test-1",
        "timestamp": datetime.now().isoformat(),
        "intent": None,
        "candidate_sql": "SELECT name FROM users;",
        "execution": {
            "ok": True,
            "rows": [("张三",), ("李四",), ("王五",)],
            "columns": ["name"],
            "row_count": 3,
            "blocked": False
        },
        "schema": None,
        "validation": None,
        "retry_count": 0,
        "execution_log": None,
        "rag_evidence": None,
        "ambiguity_detection": None,
        "question_classification": None,
        "needs_clarification": False,
        "clarification_question": None,
        "clarification_type": None,
        "clarification_response": None,
        "normalized_question": None,
        "extracted_intent": None,
        "dialog_manager": None,
        "dialog_round": 0,
        "table_analysis": None,
        "relations": None,
        "relation_graph": None,
        "join_path": None,
        "table_aliases": None,
        "join_statements": None,
        "join_plan": None,
        "multi_table_need": None
    }
    
    result = answer_builder_node(state)
    
    answer = result.get("answer", {})
    answered_at = result.get("answered_at")
    
    print(f"Answer generated: {bool(answer)}")
    print(f"Answered at: {answered_at}")
    
    if not answer:
        print("❌ 答案生成失败")
        return False
    
    required_fields = ['conclusion', 'key_values', 'summary', 'sql_explanation', 
                      'query_type', 'data_highlights', 'confidence', 'has_data', 'row_count']
    
    missing_fields = [f for f in required_fields if f not in answer]
    if missing_fields:
        print(f"❌ 缺少必要字段：{missing_fields}")
        return False
    
    print(f"✅ 答案结构完整")
    print(f"  Conclusion: {answer.get('conclusion', '')[:100]}...")
    print(f"  Query Type: {answer.get('query_type', '')}")
    print(f"  Has Data: {answer.get('has_data', False)}")
    print(f"  Confidence: {answer.get('confidence', 0)}")
    
    if answer.get('has_data') != True:
        print(f"❌ has_data 字段错误")
        return False
    
    if answer.get('row_count') != 3:
        print(f"❌ row_count 字段错误")
        return False
    
    print("✅ 答案生成正确")
    return True


def test_answer_builder_empty_result():
    """
    Part 2: 测试空结果时的答案生成
    """
    print("\n" + "="*70)
    print("Part 2: 空结果时的答案生成测试")
    print("="*70)
    
    state: NL2SQLState = {
        "question": "查询不存在的记录",
        "session_id": "test-2",
        "timestamp": datetime.now().isoformat(),
        "intent": None,
        "candidate_sql": "SELECT * FROM users WHERE id = 999999;",
        "execution": {
            "ok": True,
            "rows": [],
            "columns": ["id", "name"],
            "row_count": 0,
            "blocked": False
        },
        "schema": None,
        "validation": None,
        "retry_count": 0,
        "execution_log": None,
        "rag_evidence": None,
        "ambiguity_detection": None,
        "question_classification": None,
        "needs_clarification": False,
        "clarification_question": None,
        "clarification_type": None,
        "clarification_response": None,
        "normalized_question": None,
        "extracted_intent": None,
        "dialog_manager": None,
        "dialog_round": 0,
        "table_analysis": None,
        "relations": None,
        "relation_graph": None,
        "join_path": None,
        "table_aliases": None,
        "join_statements": None,
        "join_plan": None,
        "multi_table_need": None
    }
    
    result = answer_builder_node(state)
    
    answer = result.get("answer", {})
    
    if not answer:
        print("❌ 答案生成失败")
        return False
    
    if answer.get('has_data') != False:
        print(f"❌ has_data 字段错误：预期 False, 实际 {answer.get('has_data')}")
        return False
    
    if answer.get('row_count') != 0:
        print(f"❌ row_count 字段错误")
        return False
    
    if '未查询到符合条件的数据' not in answer.get('conclusion', ''):
        print(f"❌ conclusion 不符合空结果场景")
        return False
    
    print("✅ 空结果处理正确")
    print(f"  Conclusion: {answer.get('conclusion', '')}")
    return True


def test_answer_builder_error():
    """
    Part 3: 测试执行错误时的答案生成
    """
    print("\n" + "="*70)
    print("Part 3: 执行错误时的答案生成测试")
    print("="*70)
    
    state: NL2SQLState = {
        "question": "查询用户",
        "session_id": "test-3",
        "timestamp": datetime.now().isoformat(),
        "intent": None,
        "candidate_sql": "SELECT * FROM invalid_table;",
        "execution": {
            "ok": False,
            "rows": None,
            "columns": None,
            "row_count": 0,
            "blocked": False,
            "error": "table invalid_table does not exist",
            "error_code": "SQL_ERROR"
        },
        "schema": None,
        "validation": None,
        "retry_count": 0,
        "execution_log": None,
        "rag_evidence": None,
        "ambiguity_detection": None,
        "question_classification": None,
        "needs_clarification": False,
        "clarification_question": None,
        "clarification_type": None,
        "clarification_response": None,
        "normalized_question": None,
        "extracted_intent": None,
        "dialog_manager": None,
        "dialog_round": 0,
        "table_analysis": None,
        "relations": None,
        "relation_graph": None,
        "join_path": None,
        "table_aliases": None,
        "join_statements": None,
        "join_plan": None,
        "multi_table_need": None
    }
    
    result = answer_builder_node(state)
    
    answer = result.get("answer", {})
    
    if not answer:
        print("❌ 答案生成失败")
        return False
    
    if answer.get('error') != True:
        print(f"❌ error 字段错误")
        return False
    
    if answer.get('has_data') != False:
        print(f"❌ has_data 字段错误")
        return False
    
    if '查询执行失败' not in answer.get('conclusion', ''):
        print(f"❌ conclusion 不符合错误场景")
        return False
    
    print("✅ 错误处理正确")
    print(f"  Conclusion: {answer.get('conclusion', '')}")
    print(f"  Error Code: {answer.get('error_code', 'N/A')}")
    return True


def test_answer_builder_blocked():
    """
    Part 4: 测试被拦截查询的答案生成
    """
    print("\n" + "="*70)
    print("Part 4: 被拦截查询的答案生成测试")
    print("="*70)
    
    state: NL2SQLState = {
        "question": "删除所有用户",
        "session_id": "test-4",
        "timestamp": datetime.now().isoformat(),
        "intent": None,
        "candidate_sql": "DELETE FROM users;",
        "execution": {
            "ok": False,
            "rows": None,
            "columns": None,
            "row_count": 0,
            "blocked": True,
            "error": "DELETE operation not allowed",
            "error_code": "BLOCKED_OPERATION"
        },
        "schema": None,
        "validation": None,
        "retry_count": 0,
        "execution_log": None,
        "rag_evidence": None,
        "ambiguity_detection": None,
        "question_classification": None,
        "needs_clarification": False,
        "clarification_question": None,
        "clarification_type": None,
        "clarification_response": None,
        "normalized_question": None,
        "extracted_intent": None,
        "dialog_manager": None,
        "dialog_round": 0,
        "table_analysis": None,
        "relations": None,
        "relation_graph": None,
        "join_path": None,
        "table_aliases": None,
        "join_statements": None,
        "join_plan": None,
        "multi_table_need": None
    }
    
    result = answer_builder_node(state)
    
    answer = result.get("answer", {})
    
    if not answer:
        print("❌ 答案生成失败")
        return False
    
    if answer.get('error') != True:
        print(f"❌ error 字段错误")
        return False
    
    if '查询被安全系统拦截' not in answer.get('conclusion', ''):
        print(f"❌ conclusion 不符合拦截场景")
        return False
    
    print("✅ 拦截处理正确")
    print(f"  Conclusion: {answer.get('conclusion', '')}")
    return True


def test_extract_table_names():
    """
    Part 5: 测试表名提取
    """
    print("\n" + "="*70)
    print("Part 5: 表名提取测试")
    print("="*70)
    
    test_cases = [
        ("SELECT * FROM users", ["users"]),
        ("SELECT name FROM customers WHERE id = 1", ["customers"]),
        ("SELECT * FROM orders o JOIN customers c ON o.customer_id = c.id", ["orders", "customers"]),
        ("SELECT a.name, b.email FROM users a LEFT JOIN profiles b ON a.id = b.user_id", ["users", "profiles"]),
    ]
    
    passed = 0
    for sql, expected_tables in test_cases:
        tables = extract_table_names(sql)
        if set(tables) == set(expected_tables):
            print(f"✅ SQL: {sql[:50]}... -> {tables}")
            passed += 1
        else:
            print(f"❌ SQL: {sql[:50]}... -> 预期 {expected_tables}, 实际 {tables}")
    
    accuracy = (passed / len(test_cases)) * 100
    print(f"\n准确率：{accuracy:.1f}% ({passed}/{len(test_cases)})")
    return accuracy >= 75


def test_determine_query_type():
    """
    Part 6: 测试查询类型识别
    """
    print("\n" + "="*70)
    print("Part 6: 查询类型识别测试")
    print("="*70)
    
    test_cases = [
        ("SELECT COUNT(*) FROM users", "聚合查询"),
        ("SELECT department, COUNT(*) FROM employees GROUP BY department", "聚合分组查询"),
        ("SELECT * FROM customers c JOIN orders o ON c.id = o.customer_id", "关联查询"),
        ("SELECT * FROM products ORDER BY price DESC", "排序查询"),
        ("SELECT * FROM users WHERE age > 25", "条件查询"),
        ("SELECT name FROM users", "简单查询"),
    ]
    
    passed = 0
    for sql, expected_type in test_cases:
        query_type = determine_query_type(sql)
        if query_type == expected_type:
            print(f"✅ SQL: {sql[:50]}... -> {query_type}")
            passed += 1
        else:
            print(f"❌ SQL: {sql[:50]}... -> 预期 {expected_type}, 实际 {query_type}")
    
    accuracy = (passed / len(test_cases)) * 100
    print(f"\n准确率：{accuracy:.1f}% ({passed}/{len(test_cases)})")
    return accuracy >= 80


def test_fallback_answer():
    """
    Part 7: 测试备用答案生成
    """
    print("\n" + "="*70)
    print("Part 7: 备用答案生成测试")
    print("="*70)
    
    test_empty = build_answer_fallback("查询用户", "SELECT * FROM users;", empty_result=True)
    if test_empty.get('has_data') != False:
        print("❌ 空结果备用答案错误")
        return False
    print("✅ 空结果备用答案正确")
    
    test_error = build_answer_fallback("查询用户", "SELECT * FROM users;", 
                                       error="table not exist", error_code="SQL_ERROR")
    if test_error.get('has_data') != False or test_error.get('error') != True:
        print("❌ 错误备用答案错误")
        return False
    print("✅ 错误备用答案正确")
    
    test_blocked = build_answer_fallback("删除用户", "DELETE FROM users;", 
                                         blocked=True, error_code="BLOCKED_OPERATION")
    if test_blocked.get('has_data') != False or test_blocked.get('error') != True:
        print("❌ 拦截备用答案错误")
        return False
    print("✅ 拦截备用答案正确")
    
    return True


def test_integration():
    """
    Part 8: 测试端到端集成
    """
    print("\n" + "="*70)
    print("Part 8: 端到端集成测试")
    print("="*70)
    
    from graphs.base_graph import run_query
    
    test_question = "查询所有用户的姓名"
    
    result = run_query(test_question, enable_rag=True, enable_dialog=False, enable_join=True)
    
    answer = result.get("answer", {})
    answered_at = result.get("answered_at")
    
    print(f"Answer generated: {bool(answer)}")
    print(f"Answered at: {answered_at}")
    
    if not answer:
        print("❌ 答案生成失败")
        return False
    
    required_fields = ['conclusion', 'key_values', 'summary', 'sql_explanation', 
                      'query_type', 'data_highlights', 'confidence', 'has_data', 'row_count']
    
    missing_fields = [f for f in required_fields if f not in answer]
    if missing_fields:
        print(f"❌ 缺少必要字段：{missing_fields}")
        return False
    
    print("✅ 端到端集成成功")
    print(f"  Conclusion: {answer.get('conclusion', '')[:100]}...")
    return True


def main():
    """
    运行 M9 验收测试
    """
    print("="*70)
    print("M9 - 自然语言答案生成验收测试")
    print("="*70)
    
    tests = [
        ("有数据时的答案生成", test_answer_builder_with_data),
        ("空结果时的答案生成", test_answer_builder_empty_result),
        ("执行错误时的答案生成", test_answer_builder_error),
        ("被拦截查询的答案生成", test_answer_builder_blocked),
        ("表名提取", test_extract_table_names),
        ("查询类型识别", test_determine_query_type),
        ("备用答案生成", test_fallback_answer),
        ("端到端集成", test_integration)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"测试：{test_name}")
        print(f"{'='*50}")
        
        try:
            result = test_func()
            if result:
                print(f"✅ {test_name} 通过")
                passed += 1
            else:
                print(f"❌ {test_name} 失败")
        except Exception as e:
            print(f"❌ {test_name} 异常：{e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*70)
    print("测试结果汇总")
    print("="*70)
    print(f"通过：{passed}/{total}")
    print(f"准确率：{(passed/total)*100:.1f}%")
    
    meets_acceptance = passed >= 6
    print(f"\n是否达到验收标准：{'✅ 是' if meets_acceptance else '❌ 否'}")
    
    return meets_acceptance


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
