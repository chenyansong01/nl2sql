"""
M8 - 多表联结验收测试
"""
import sys
import json
from datetime import datetime
from typing import Dict, Any, List

# Add project root to Python path
sys.path.insert(0, '/workspace')

from graphs.state import NL2SQLState
from graphs.nodes.analyze_relations import analyze_relations_node
from graphs.nodes.generate_join_path import generate_join_path_node
from tools.join_optimizer import detect_multi_table_need, suggest_tables, build_join_plan
from tools.fewshot_templates import get_relevant_templates


def test_analyze_relations():
    """
    Part 1: 测试数据库关系分析
    """
    print("\n" + "="*70)
    print("Part 1: 数据库关系分析测试")
    print("="*70)
    
    test_schema = """
    ### customers 表
    | 列名 | 说明 |
    |------|------|
    | customer_id | INTEGER | 主键 |
    | name | TEXT | 客户姓名 |
    | email | TEXT | 邮箱 |
    | phone | TEXT | 电话 |
    | total_spent | REAL | 消费总额 |
    | status | TEXT | 状态 |
    
    ### orders 表
    | 列名 | 说明 |
    |------|------|
    | order_id | INTEGER | 主键 |
    | customer_id | INTEGER | 外键，关联 customers.customer_id |
    | order_date | DATE | 订单日期 |
    | total_amount | REAL | 订单金额 |
    | status | TEXT | 订单状态 |
    
    ### products 表
    | 列名 | 说明 |
    |------|------|
    | product_id | INTEGER | 主键 |
    | product_name | TEXT | 产品名称 |
    | category | TEXT | 类别 |
    | price | REAL | 价格 |
    | stock | INTEGER | 库存 |
    
    ### order_items 表
    | 列名 | 说明 |
    |------|------|
    | order_item_id | INTEGER | 主键 |
    | order_id | INTEGER | 外键，关联 orders.order_id |
    | product_id | INTEGER | 外键，关联 products.product_id |
    | quantity | INTEGER | 数量 |
    | price | REAL | 单价 |
    """
    
    test_question = "查询每个客户的订单总金额"
    
    state: NL2SQLState = {
        "question": test_question,
        "session_id": "test-1",
        "timestamp": datetime.now().isoformat(),
        "schema": test_schema,
        "intent": None,
        "candidate_sql": None,
        "execution": None,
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
        "dialog_round": 0
    }
    
    result = analyze_relations_node(state)
    
    # 验证结果
    table_analysis = result.get("table_analysis", {})
    relations = result.get("relations", [])
    relation_graph = result.get("relation_graph", {})
    
    print(f"Tables found: {len(table_analysis.get('tables', {}))}")
    print(f"Relations found: {len(relations)}")
    print(f"Relation graph: {len(relation_graph)} tables")
    
    # 检查关系
    expected_relations = 3  # orders -> customers, order_items -> orders, order_items -> products
    if len(relations) == expected_relations:
        print("✅ 关系提取正确")
    else:
        print(f"❌ 关系提取错误: 预期 {expected_relations}, 实际 {len(relations)}")
    
    # 检查关系图
    expected_tables = 4  # customers, orders, products, order_items
    if len(relation_graph) == expected_tables:
        print("✅ 关系图构建正确")
    else:
        print(f"❌ 关系图构建错误: 预期 {expected_tables}, 实际 {len(relation_graph)}")
    
    return len(relations) == expected_relations and len(relation_graph) == expected_tables


def test_generate_join_path():
    """
    Part 2: 测试 JOIN 路径生成
    """
    print("\n" + "="*70)
    print("Part 2: JOIN 路径生成测试")
    print("="*70)
    
    test_question = "查询每个客户的订单总金额"
    
    test_relations = [
        {
            'source_table': 'orders',
            'source_column': 'customer_id',
            'target_table': 'customers',
            'target_column': 'customer_id',
            'relation_type': 'one_to_many'
        },
        {
            'source_table': 'order_items',
            'source_column': 'order_id',
            'target_table': 'orders',
            'target_column': 'order_id',
            'relation_type': 'one_to_many'
        },
        {
            'source_table': 'order_items',
            'source_column': 'product_id',
            'target_table': 'products',
            'target_column': 'product_id',
            'relation_type': 'many_to_many'
        }
    ]
    
    test_relation_graph = {
        'customers': ['orders'],
        'orders': ['customers', 'order_items'],
        'order_items': ['orders', 'products'],
        'products': ['order_items']
    }
    
    test_tables = {
        'customers': {
            'name': 'customers',
            'fields': [{'name': 'customer_id'}, {'name': 'name'}],
            'primary_key': 'customer_id',
            'foreign_keys': [],
            'all_columns': ['customer_id', 'name']
        },
        'orders': {
            'name': 'orders',
            'fields': [{'name': 'order_id'}, {'name': 'customer_id'}],
            'primary_key': 'order_id',
            'foreign_keys': [{'column': 'customer_id', 'references': {'table': 'customers', 'column': 'customer_id'}}],
            'all_columns': ['order_id', 'customer_id']
        }
    }
    
    state: NL2SQLState = {
        "question": test_question,
        "session_id": "test-1",
        "timestamp": datetime.now().isoformat(),
        "schema": "",
        "intent": None,
        "candidate_sql": None,
        "execution": None,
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
        "table_analysis": {
            "tables": test_tables,
            "relations": test_relations,
            "relation_graph": test_relation_graph,
            "needed_tables": ['customers', 'orders']
        },
        "relations": test_relations,
        "relation_graph": test_relation_graph
    }
    
    result = generate_join_path_node(state)
    
    # 验证结果
    join_path = result.get("join_path", {})
    join_statements = result.get("join_statements", [])
    table_aliases = result.get("table_aliases", {})
    
    print(f"Main table: {join_path.get('main_table')}")
    print(f"Optimized order: {join_path.get('optimized_order')}")
    print(f"Join statements: {len(join_statements)}")
    print(f"Table aliases: {len(table_aliases)}")
    
    # 检查主表
    if join_path.get('main_table') == 'customers':
        print("✅ 主表识别正确")
    else:
        print(f"❌ 主表识别错误: 预期 'customers', 实际 {join_path.get('main_table')}")
    
    # 检查 JOIN 语句
    expected_statements = 2  # 主表 + 1 个 JOIN
    if len(join_statements) == expected_statements:
        print("✅ JOIN 语句生成正确")
    else:
        print(f"❌ JOIN 语句生成错误: 预期 {expected_statements}, 实际 {len(join_statements)}")
    
    return join_path.get('main_table') == 'customers' and len(join_statements) == expected_statements


def test_join_optimizer():
    """
    Part 3: 测试智能 JOIN 优化
    """
    print("\n" + "="*70)
    print("Part 3: 智能 JOIN 优化测试")
    print("="*70)
    
    # 测试多表需求检测
    test_questions = [
        "查询每个客户的订单总金额",
        "查询产品列表",
        "查询订单详情",
        "查询客户信息",
        "查询每个产品的销售数量"
    ]
    
    expected_results = [True, False, False, False, True]
    passed = 0
    
    for i, (question, expected) in enumerate(zip(test_questions, expected_results), 1):
        result = detect_multi_table_need(question)
        if result == expected:
            print(f"✅ 测试用例 {i}: '{question}' - {'需要多表' if result else '单表即可'}")
            passed += 1
        else:
            print(f"❌ 测试用例 {i}: '{question}' - 预期 {'需要多表' if expected else '单表即可'}, 实际 {'需要多表' if result else '单表即可'}")
    
    # 测试表建议
    available_tables = ["customers", "orders", "products", "order_items", "employees"]
    test_question = "查询每个客户的订单总金额"
    suggested_tables = suggest_tables(test_question, available_tables)
    expected_tables = ["customers", "orders"]
    
    if set(suggested_tables) == set(expected_tables):
        print("✅ 表建议正确")
        passed += 1
    else:
        print(f"❌ 表建议错误: 预期 {expected_tables}, 实际 {suggested_tables}")
    
    accuracy = (passed / (len(test_questions) + 1)) * 100
    print(f"准确率: {accuracy:.1f}% ({passed}/{len(test_questions) + 1})")
    
    return accuracy >= 80


def test_fewshot_templates():
    """
    Part 4: 测试增强 Few-shot 模板
    """
    print("\n" + "="*70)
    print("Part 4: 增强 Few-shot 模板测试")
    print("="*70)
    
    test_question = "查询每个客户的订单总金额"
    test_tables = ["customers", "orders"]
    
    templates = get_relevant_templates(test_question, test_tables)
    
    print(f"相关模板长度: {len(templates)} 字符")
    if templates:
        print("✅ 相关模板生成成功")
        # 检查模板是否包含关键字
        if "JOIN" in templates and "GROUP BY" in templates:
            print("✅ 模板包含必要的关键字")
            return True
        else:
            print("❌ 模板缺少必要的关键字")
            return False
    else:
        print("❌ 相关模板生成失败")
        return False


def test_integration():
    """
    Part 5: 测试端到端集成
    """
    print("\n" + "="*70)
    print("Part 5: 端到端集成测试")
    print("="*70)
    
    # 确保项目根目录在 Python 路径中
    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent
    print(f"DEBUG: Project root: {project_root}")
    print(f"DEBUG: Current sys.path: {sys.path}")
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
        print(f"DEBUG: Added project root to sys.path: {str(project_root)}")
    
    # 打印导入前的路径
    print(f"DEBUG: Before import - sys.path: {sys.path}")
    
    from graphs.base_graph import run_query
    
    print("DEBUG: Import successful")
    
    test_question = "查询每个客户的订单总金额"
    
    # 运行 M8 模式
    result = run_query(test_question, enable_rag=True, enable_dialog=False, enable_join=True)
    
    # 验证结果
    candidate_sql = result.get("candidate_sql", "")
    table_analysis = result.get("table_analysis", {})
    join_path = result.get("join_path", {})
    
    print(f"Generated SQL: {candidate_sql}")
    print(f"Table analysis: {len(table_analysis.get('tables', {}))} tables")
    print(f"Join path: {join_path.get('main_table')}")
    
    # 检查 SQL 是否包含 JOIN
    if "JOIN" in candidate_sql and "GROUP BY" in candidate_sql:
        print("✅ SQL 生成正确")
        return True
    else:
        print("❌ SQL 生成错误")
        return False


def main():
    """
    运行 M8 验收测试
    """
    print("="*70)
    print("M8 - 多表联结验收测试")
    print("="*70)
    
    tests = [
        ("数据库关系分析", test_analyze_relations),
        ("JOIN 路径生成", test_generate_join_path),
        ("智能 JOIN 优化", test_join_optimizer),
        ("增强 Few-shot 模板", test_fewshot_templates),
        ("端到端集成", test_integration)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"测试: {test_name}")
        print(f"{'='*50}")
        
        try:
            result = test_func()
            if result:
                print(f"✅ {test_name} 通过")
                passed += 1
            else:
                print(f"❌ {test_name} 失败")
        except Exception as e:
            print(f"❌ {test_name} 异常: {e}")
    
    print("\n" + "="*70)
    print("测试结果汇总")
    print("="*70)
    print(f"通过: {passed}/{total}")
    print(f"准确率: {(passed/total)*100:.1f}%")
    
    # 检查是否达到验收标准
    meets_acceptance = passed >= 4  # 至少通过 4 个测试
    print(f"\n是否达到验收标准: {'✅ 是' if meets_acceptance else '❌ 否'}")
    
    return meets_acceptance


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
