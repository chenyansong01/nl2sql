"""
Evaluation Node for NL2SQL LangGraph

M10: 评测节点，集成到工作流中进行实时评估
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    import sqlglot
except ImportError:
    sqlglot = None

from graphs.state import NL2SQLState


class EvaluationMetrics:
    """评估指标"""
    
    def __init__(self):
        self.sql_valid = False
        self.sql_executable = False
        self.has_results = False
        self.result_count = 0
        self.answer_generated = False
        self.answer_quality_score = 0.0
        
        # 阶段状态
        self.schema_loaded = False
        self.rag_enriched = False
        self.dialog_clarified = False
        self.join_optimized = False
        self.sql_validated = False
        self.security_passed = False
        self.sql_executed = False
        self.answer_generated = False


def evaluate_sql_syntax(sql: str) -> bool:
    """
    评估 SQL 语法是否正确
    
    Args:
        sql: SQL 语句
        
    Returns:
        语法是否正确
    """
    if not sql or not sql.strip():
        return False
    
    if not sqlglot:
        return True
    
    try:
        sqlglot.parse_one(sql, dialect='sqlite')
        return True
    except Exception:
        return False


def evaluate_sql_schema(sql: str, schema_info: Dict[str, Any]) -> bool:
    """
    评估 SQL 是否使用了正确的表和列
    
    Args:
        sql: SQL 语句
        schema_info: Schema 信息
        
    Returns:
        Schema 是否正确
    """
    if not sql or not schema_info:
        return False
    
    if not sqlglot:
        return True
    
    try:
        parsed = sqlglot.parse_one(sql, dialect='sqlite')
        
        # 提取 SQL 中的表名
        tables_in_sql = set()
        for table in parsed.find_all(sqlglot.exp.Table):
            if table.name:
                tables_in_sql.add(table.name.lower())
        
        # 获取 schema 中的表名
        schema_str = str(schema_info)
        available_tables = set()
        
        import re
        table_matches = re.findall(r'###\s+(\w+)\s+表', schema_str)
        available_tables = set(t.lower() for t in table_matches)
        
        # 检查是否所有 SQL 中的表都在 schema 中
        if tables_in_sql and available_tables:
            return tables_in_sql.issubset(available_tables)
        
        return True
        
    except Exception:
        return True


def evaluate_result_quality(result: Any, answer: Dict[str, Any]) -> float:
    """
    评估结果质量
    
    Args:
        result: 执行结果
        answer: 生成的答案
        
    Returns:
        质量分数 (0.0 - 1.0)
    """
    score = 0.0
    
    # 1. 检查是否有答案 (30%)
    if answer and answer.get('has_data'):
        score += 0.3
    
    # 2. 检查答案是否有结论 (20%)
    if answer and answer.get('conclusion'):
        score += 0.2
    
    # 3. 检查答案是否有关键值 (20%)
    if answer and answer.get('key_values'):
        score += 0.2
    
    # 4. 检查答案是否有摘要 (15%)
    if answer and answer.get('summary'):
        score += 0.15
    
    # 5. 检查置信度 (15%)
    if answer and answer.get('confidence'):
        confidence = answer.get('confidence', 0)
        score += confidence * 0.15
    
    return min(score, 1.0)


def evaluate_node(state: NL2SQLState) -> NL2SQLState:
    """
    评估节点 - 评估 NL2SQL 系统输出质量
    
    集成到工作流中，每次查询后自动进行评估
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态，包含评估结果
    """
    print(f"\n=== Evaluation Node ===")
    
    metrics = EvaluationMetrics()
    
    # 获取状态中的关键信息
    question = state.get('question', '')
    candidate_sql = state.get('candidate_sql', '')
    execution = state.get('execution', {})
    answer = state.get('answer')
    schema = state.get('schema')
    validation = state.get('validation', {})
    
    # 评估各阶段状态
    metrics.schema_loaded = bool(schema)
    metrics.rag_enriched = bool(state.get('rag_evidence'))
    metrics.dialog_clarified = not state.get('needs_clarification', True)
    metrics.join_optimized = bool(state.get('join_path'))
    metrics.sql_validated = validation.get('ok', False)
    metrics.security_passed = not execution.get('blocked', True) if execution else True
    metrics.sql_executed = execution.get('ok', False) if execution else False
    metrics.answer_generated = bool(answer)
    
    # 评估 SQL 质量
    if candidate_sql:
        metrics.sql_valid = evaluate_sql_syntax(candidate_sql)
        
        if schema:
            metrics.sql_valid = evaluate_sql_schema(candidate_sql, schema)
    
    # 评估执行结果
    if execution:
        metrics.sql_executable = execution.get('ok', False)
        metrics.result_count = execution.get('row_count', 0)
        metrics.has_results = metrics.result_count > 0
    
    # 评估答案质量
    if answer:
        metrics.answer_quality_score = evaluate_result_quality(execution, answer)
    
    # 计算总体评分
    overall_score = 0.0
    if metrics.sql_valid:
        overall_score += 0.2
    if metrics.sql_executed:
        overall_score += 0.2
    if metrics.has_results:
        overall_score += 0.2
    if metrics.answer_generated:
        overall_score += 0.2
    if metrics.answer_quality_score > 0.5:
        overall_score += 0.2
    
    # 构建评估结果
    evaluation_result = {
        'overall_score': overall_score,
        'sql_valid': metrics.sql_valid,
        'sql_executable': metrics.sql_executable,
        'has_results': metrics.has_results,
        'result_count': metrics.result_count,
        'answer_generated': metrics.answer_generated,
        'answer_quality_score': metrics.answer_quality_score,
        'stage_success': {
            'schema_loaded': metrics.schema_loaded,
            'rag_enriched': metrics.rag_enriched,
            'dialog_clarified': metrics.dialog_clarified,
            'join_optimized': metrics.join_optimized,
            'sql_validated': metrics.sql_validated,
            'security_passed': metrics.security_passed,
            'sql_executed': metrics.sql_executed,
            'answer_generated': metrics.answer_generated
        },
        'question': question,
        'generated_sql': candidate_sql
    }
    
    # 打印评估结果
    print(f"\n📊 Evaluation Results:")
    print(f"  Overall Score: {overall_score:.1%}")
    print(f"  SQL Valid: {metrics.sql_valid} {'✅' if metrics.sql_valid else '❌'}")
    print(f"  SQL Executable: {metrics.sql_executable} {'✅' if metrics.sql_executable else '❌'}")
    print(f"  Has Results: {metrics.has_results} {'✅' if metrics.has_results else '❌'}")
    print(f"  Answer Generated: {metrics.answer_generated} {'✅' if metrics.answer_generated else '❌'}")
    print(f"  Answer Quality: {metrics.answer_quality_score:.1%}")
    
    print(f"\n  Stage Success:")
    for stage, success in evaluation_result['stage_success'].items():
        status = '✅' if success else '❌'
        print(f"    {stage}: {status}")
    
    return {
        **state,
        'evaluation': evaluation_result
    }


def simple_evaluate(state: NL2SQLState) -> NL2SQLState:
    """
    简化评估节点 - 只做基本评估
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态
    """
    print(f"\n=== Simple Evaluation ===")
    
    candidate_sql = state.get('candidate_sql', '')
    execution = state.get('execution', {})
    answer = state.get('answer')
    
    # 基本评分
    sql_ok = bool(candidate_sql) and evaluate_sql_syntax(candidate_sql)
    exec_ok = execution.get('ok', False) if execution else False
    has_answer = bool(answer)
    
    score = 0.0
    if sql_ok:
        score += 0.33
    if exec_ok:
        score += 0.33
    if has_answer:
        score += 0.34
    
    evaluation = {
        'score': score,
        'sql_ok': sql_ok,
        'exec_ok': exec_ok,
        'has_answer': has_answer,
        'result_count': execution.get('row_count', 0) if execution else 0
    }
    
    print(f"  Score: {score:.1%} (SQL: {'✅' if sql_ok else '❌'}, Exec: {'✅' if exec_ok else '❌'}, Answer: {'✅' if has_answer else '❌'})")
    
    return {
        **state,
        'evaluation': evaluation
    }


if __name__ == "__main__":
    print("Evaluation Node Test")
    
    # 测试评估节点
    test_state: NL2SQLState = {
        'question': '查询所有用户的姓名',
        'candidate_sql': 'SELECT name FROM users;',
        'execution': {
            'ok': True,
            'rows': [('张三',), ('李四',)],
            'row_count': 2,
            'columns': ['name']
        },
        'answer': {
            'conclusion': '查询到 2 个用户',
            'key_values': [{'label': '用户数', 'value': '2', 'unit': '个'}],
            'has_data': True,
            'confidence': 0.95
        },
        'schema': {'tables': ['users']},
        'validation': {'ok': True},
        'rag_evidence': {'terms': [], 'qa_pairs': []},
        'needs_clarification': False,
        'join_path': None,
        'timestamp': '',
        'session_id': ''
    }
    
    result = evaluate_node(test_state)
    print(f"\nEvaluation result: {result.get('evaluation')}")
