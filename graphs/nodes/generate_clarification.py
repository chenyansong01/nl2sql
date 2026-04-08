"""
智能澄清问题生成节点 - M7 多轮对话
"""
import sys
from pathlib import Path
from typing import Dict, Any, List
import re

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState

from configs.config import config


class ClarificationGenerator:
    """
    澄清问题生成器，根据模糊类型生成合适的澄清问题
    """
    
    @staticmethod
    def generate_time_clarification() -> str:
        """
        生成时间澄清问题
        
        Returns:
            时间澄清问题
        """
        return "为了提供准确的查询结果，请选择您想要的时间范围：\n" \
               "1. 最近7天\n" \
               "2. 最近30天\n" \
               "3. 本月\n" \
               "4. 本季度\n" \
               "5. 本年度\n" \
               "6. 所有时间\n\n" \
               "请回复数字 1-6 来选择，或者用更具体的描述来补充。"
    
    @staticmethod
    def generate_aggregation_clarification() -> str:
        """
        生成聚合方式澄清问题
        
        Returns:
            聚合方式澄清问题
        """
        return "请选择您想要的统计方式：\n" \
               "1. 总额（SUM）\n" \
               "2. 平均值（AVG）\n" \
               "3. 最大值（MAX）\n" \
               "4. 最小值（MIN）\n" \
               "5. 计数（COUNT）\n" \
               "请回复数字 1-5 来选择。"
    
    @staticmethod
    def generate_filter_clarification(schema: str) -> str:
        """
        生成筛选条件澄清问题
        
        Args:
            schema: 数据库 Schema
            
        Returns:
            筛选条件澄清问题
        """
        # 从 Schema 中提取表名和字段名
        tables = re.findall(r"###\s*(\w+)\s+表", schema)
        columns = re.findall(r"\|\s*(\w+)\s*\|", schema)
        
        if not tables:
            tables = ["customers", "users", "orders", "products", "employees"]
        
        question = "请选择您想要的筛选条件：\n"
        
        # 添加数值范围选项
        question += "1. 按数值范围（如：>10000, <5000）\n"
        
        # 添加排名选项
        question += "2. 按排名（如：Top 10, Top 5）\n"
        
        # 添加类别选项
        if tables:
            question += "3. 按类别（如："
            question += "、".join(tables[:3])
            question += "）\n"
        
        # 添加字段选项
        if columns:
            question += "4. 按字段（如："
            question += "、".join(columns[:3])
            question += "）\n"
        
        question += "请回复数字 1-4 来选择，或者用更具体的描述来补充。"
        
        return question
    
    @staticmethod
    def generate_complex_clarification() -> str:
        """
        生成复杂问题澄清
        
        Returns:
            复杂问题澄清
        """
        return "您的查询包含多个请求，请分别说明：\n" \
               "1. 您想要查询的主要内容是什么？\n" \
               "2. 您需要哪些筛选条件？\n" \
               "3. 您希望结果如何排序？\n" \
               "请逐一回答，或者用完整的描述来说明您的需求。"
    
    @staticmethod
    def generate_context_clarification(schema: str) -> str:
        """
        生成上下文澄清问题
        
        Args:
            schema: 数据库 Schema
            
        Returns:
            上下文澄清问题
        """
        # 从 Schema 中提取表名
        tables = re.findall(r"###\s*(\w+)\s+表", schema)
        
        if not tables:
            tables = ["customers", "users", "orders", "products", "employees"]
        
        question = "请选择您想要查询的表：\n"
        for i, table in enumerate(tables, 1):
            question += f"{i}. {table}\n"
        
        question += "\n请回复数字来选择，或者直接说明您想查询的表名。"
        
        return question


def generate_clarification_node(state: NL2SQLState) -> NL2SQLState:
    """
    智能澄清问题生成节点 - 根据模糊类型生成澄清问题
    
    M7: 根据模糊度检测结果，生成针对性的澄清问题，
    帮助用户明确查询需求。
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态，包含生成的澄清问题
    """
    print(f"\n=== Generate Clarification Node ===")
    print(f"Question: {state.get('question', '')}")
    
    question = state.get("question", "")
    schema = state.get("schema", "")
    ambiguity_detection = state.get("ambiguity_detection", {})
    needs_clarification = state.get("needs_clarification", False)
    
    # 检查是否需要澄清
    if not needs_clarification:
        print("No clarification needed")
        return {
            **state,
            "clarification_question": None,
            "clarification_type": None
        }
    
    # 获取模糊类型
    ambiguity_types = ambiguity_detection.get("ambiguity_types", [])
    classification = state.get("question_classification", "simple")
    
    # 根据模糊类型生成澄清问题
    clarification_question = ""
    clarification_type = ""
    
    if "time" in ambiguity_types:
        clarification_question = ClarificationGenerator.generate_time_clarification()
        clarification_type = "time"
    elif "aggregation" in ambiguity_types:
        clarification_question = ClarificationGenerator.generate_aggregation_clarification()
        clarification_type = "aggregation"
    elif "filter" in ambiguity_types:
        clarification_question = ClarificationGenerator.generate_filter_clarification(schema)
        clarification_type = "filter"
    elif "context_missing" in ambiguity_types:
        clarification_question = ClarificationGenerator.generate_context_clarification(schema)
        clarification_type = "context"
    elif "complex" in ambiguity_types:
        clarification_question = ClarificationGenerator.generate_complex_clarification()
        clarification_type = "complex"
    else:
        # 默认澄清问题
        clarification_question = "为了更好地理解您的需求，请提供更多细节：\n" \
                            "1. 您想查询的具体内容是什么？\n" \
                            "2. 有什么特定的筛选条件吗？\n" \
                            "请补充说明。"
        clarification_type = "general"
    
    print(f"Clarification Type: {clarification_type}")
    print(f"Clarification Question:\n{clarification_question}")
    
    return {
        **state,
        "clarification_question": clarification_question,
        "clarification_type": clarification_type
    }


if __name__ == "__main__":
    """测试智能澄清问题生成节点"""
    from datetime import datetime
    
    test_cases = [
        {
            "question": "查询最近的销售数据",
            "ambiguity_types": ["time"],
            "classification": "ambiguous",
            "needs_clarification": True
        },
        {
            "question": "计算总额",
            "ambiguity_types": ["aggregation"],
            "classification": "ambiguous",
            "needs_clarification": True
        },
        {
            "question": "查询一些高价值客户",
            "ambiguity_types": ["filter"],
            "classification": "ambiguous",
            "needs_clarification": True
        },
        {
            "question": "查询用户数量",
            "ambiguity_types": [],
            "classification": "simple",
            "needs_clarification": False
        }
    ]
    
    print("="*70)
    print("M7 - Generate Clarification Node Test")
    print("="*70)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n### Test Case {i} ###")
        print(f"Question: {test_case['question']}")
        
        state: NL2SQLState = {
            "question": test_case["question"],
            "session_id": f"test-{i}",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": None,
            "execution": None,
            "schema": "### customers 表\n| 列名 | 说明 |\n|------|------|\n| customer_id | INTEGER | 主键 |\n| name | TEXT | 客户姓名 |\n| total_spent | REAL | 消费总额 |",
            "validation": None,
            "retry_count": 0,
            "execution_log": None,
            "rag_evidence": None,
            "ambiguity_detection": test_case,
            "question_classification": test_case["classification"],
            "needs_clarification": test_case["needs_clarification"],
        }
        
        result = generate_clarification_node(state)
        
        print(f"\nResult:")
        print(f"  Clarification Type: {result.get('clarification_type', 'None')}")
        if result.get('clarification_question'):
            print(f"  Question Generated: Yes")
            print(f"  Question Preview: {result['clarification_question'][:100]}...")
        else:
            print(f"  Question Generated: No")
    
    print("\n" + "="*70)
    print("Test Complete!")
    print("="*70)
