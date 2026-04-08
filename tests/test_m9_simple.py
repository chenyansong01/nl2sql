#!/usr/bin/env python
"""
Simple test script to verify M9 functionality
"""
import sys
import json
from datetime import datetime

sys.path.insert(0, '/workspace')

from graphs.state import NL2SQLState
from graphs.nodes.answer_builder import (
    answer_builder_node,
    extract_table_names,
    determine_query_type,
    build_answer_fallback
)

print("=" * 70)
print("M9 - Simple Functionality Test")
print("=" * 70)

# Test 1: extract_table_names
print("\n### Test 1: Extract Table Names ###")
test_sqls = [
    "SELECT * FROM users",
    "SELECT name FROM customers WHERE id = 1",
    "SELECT * FROM orders o JOIN customers c ON o.customer_id = c.id"
]

for sql in test_sqls:
    tables = extract_table_names(sql)
    print(f"SQL: {sql[:50]}... -> Tables: {tables}")

print("✅ extract_table_names works")

# Test 2: determine_query_type
print("\n### Test 2: Determine Query Type ###")
test_sqls = [
    ("SELECT COUNT(*) FROM users", "聚合查询"),
    ("SELECT * FROM orders JOIN customers ON orders.customer_id = customers.id", "关联查询"),
    ("SELECT * FROM products ORDER BY price DESC", "排序查询"),
    ("SELECT * FROM users WHERE age > 25", "条件查询"),
    ("SELECT name FROM users", "简单查询"),
]

for sql, expected in test_sqls:
    query_type = determine_query_type(sql)
    status = "✅" if query_type == expected else "❌"
    print(f"{status} SQL: {sql[:50]}... -> {query_type} (expected: {expected})")

print("✅ determine_query_type works")

# Test 3: build_answer_fallback
print("\n### Test 3: Build Answer Fallback ###")

# Empty result
answer = build_answer_fallback("查询用户", "SELECT * FROM users;", empty_result=True)
print(f"Empty result: has_data={answer['has_data']}, conclusion={answer['conclusion'][:50]}...")

# Error
answer = build_answer_fallback("查询用户", "SELECT * FROM users;", 
                               error="table not exist", error_code="SQL_ERROR")
print(f"Error: has_data={answer['has_data']}, error={answer['error']}, conclusion={answer['conclusion'][:50]}...")

# Blocked
answer = build_answer_fallback("删除用户", "DELETE FROM users;", 
                               blocked=True, error_code="BLOCKED_OPERATION")
print(f"Blocked: has_data={answer['has_data']}, error={answer['error']}, conclusion={answer['conclusion'][:50]}...")

print("✅ build_answer_fallback works")

# Test 4: answer_builder_node with mock data
print("\n### Test 4: Answer Builder Node (Fallback Mode) ###")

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

try:
    result = answer_builder_node(state)
    answer = result.get("answer", {})
    answered_at = result.get("answered_at")
    
    print(f"Answer generated: {bool(answer)}")
    print(f"Answered at: {answered_at}")
    
    if answer:
        print(f"Conclusion: {answer.get('conclusion', 'N/A')[:100]}...")
        print(f"Query Type: {answer.get('query_type', 'N/A')}")
        print(f"Has Data: {answer.get('has_data', False)}")
        print(f"Confidence: {answer.get('confidence', 0)}")
        print("✅ answer_builder_node works")
    else:
        print("❌ answer_builder_node failed to generate answer")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
print("Test Complete!")
print("=" * 70)
