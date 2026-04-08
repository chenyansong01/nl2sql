"""
问题规范化节点 - M7 多轮对话
"""
import sys
from pathlib import Path
from typing import Dict, Any, Optional
import re

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState


class QueryNormalizer:
    """
    查询规范化器，将原始问题与澄清响应合并为规范化的完整查询
    """
    
    @staticmethod
    def merge_clarification(original_question: str, clarification_response: str, clarification_type: str) -> str:
        """
        合并原始问题和澄清响应
        
        Args:
            original_question: 原始问题
            clarification_response: 澄清响应（用户选择的选项）
            clarification_type: 澄清类型
            
        Returns:
            规范化后的完整查询
        """
        # 提取用户的选择
        clarification_response = clarification_response.strip()
        
        # 根据澄清类型构建规范化查询
        if clarification_type == "time":
            # 时间澄清
            time_mapping = {
                "1": "最近7天",
                "2": "最近30天",
                "3": "本月",
                "4": "本季度",
                "5": "本年度",
                "6": "所有时间"
            }
            time_spec = time_mapping.get(clarification_response, "最近一段时间")
            # 替换原始问题中的模糊时间表达
            normalized_query = re.sub(r"最近[一段|几天|几周|阵子]?", time_spec, original_question)
        
        elif clarification_type == "aggregation":
            # 聚合方式澄清
            agg_mapping = {
                "1": "SUM",
                "2": "AVG",
                "3": "MAX",
                "4": "MIN",
                "5": "COUNT"
            }
            agg_spec = agg_mapping.get(clarification_response, "SUM")
            # 添加 SQL 函数
            normalized_query = f"{original_question}（{agg_spec}）"
        
        elif clarification_type == "filter":
            # 筛选条件澄清
            if clarification_response.isdigit():
                # 替换"一些高价值"为具体的数值范围
                normalized_query = re.sub(
                    r"一些高价值",
                    f"消费额>{clarification_response}",
                    original_question
                )
            else:
                normalized_query = f"{original_question}（{clarification_response}）"
        
        elif clarification_type == "context":
            # 上下文澄清
            normalized_query = f"{original_question}（表：{clarification_response}）"
        
        elif clarification_type == "complex":
            # 复杂问题澄清
            normalized_query = f"{original_question}（{clarification_response}）"
        
        else:
            # 通用澄清
            normalized_query = f"{original_question}（{clarification_response}）"
        
        return normalized_query
    
    @staticmethod
    def remove_ambiguity(question: str) -> str:
        """
        去除问题中的模糊表达
        
        Args:
            question: 原始问题
            
        Returns:
            去除模糊表达后的问题
        """
        # 替换模糊时间表达
        question = re.sub(r"最近[一段|几天|几周|阵子]?", "最近", question)
        question = re.sub(r"前阵子", "最近", question)
        
        # 替换模糊聚合表达
        question = re.sub(r"计算总额|统计总额", "总额", question)
        question = re.sub(r"求和", "总和", question)
        question = re.sub(r"平均金额|平均值", "平均值", question)
        
        # 替换模糊筛选表达
        question = re.sub(r"一些", "特定", question)
        question = re.sub(r"高价值", "消费额高", question)
        
        return question
    
    @staticmethod
    def extract_intent(question: str) -> Dict[str, Any]:
        """
        从规范化后的问题中提取明确的意图
        
        Args:
            question: 规范化后的问题
            
        Returns:
            意图字典
        """
        intent = {
            "type": "query",
            "has_time_constraint": False,
            "has_aggregation": False,
            "has_filter": False,
            "query_type": "simple"
        }
        
        # 检测时间约束
        time_keywords = ["最近7天", "最近30天", "本月", "本季度", "本年度"]
        for keyword in time_keywords:
            if keyword in question:
                intent["has_time_constraint"] = True
                intent["time_constraint"] = keyword
                break
        
        # 检测聚合方式
        agg_keywords = ["总额", "平均值", "最大值", "最小值", "计数", "总和", "SUM", "AVG", "MAX", "MIN", "COUNT"]
        for keyword in agg_keywords:
            if keyword in question:
                intent["has_aggregation"] = True
                intent["aggregation_type"] = keyword
                # 不要 break，继续检测其他关键词
        
        # 检测筛选条件
        filter_keywords = [">", "<", "排名", "Top", "类别"]
        for keyword in filter_keywords:
            if keyword in question:
                intent["has_filter"] = True
                break
        
        # 确定查询类型
        if intent["has_time_constraint"] or intent["has_aggregation"] or intent["has_filter"]:
            intent["query_type"] = "complex"
        
        return intent


def normalize_query_node(state: NL2SQLState) -> NL2SQLState:
    """
    问题规范化节点 - 将原始问题与澄清响应合并为规范化的完整查询
    
    M7: 在多轮对话中，将用户的原始问题和澄清响应合并，
    去除模糊表达，生成规范化的完整查询。
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态，包含规范化的问题
    """
    print(f"\n=== Normalize Query Node ===")
    print(f"Original Question: {state.get('question', '')}")
    
    original_question = state.get("question", "")
    clarification_response = state.get("clarification_response", "")
    clarification_type = state.get("clarification_type", "")
    
    # 检查是否有澄清响应
    if not clarification_response:
        print("No clarification response, keeping original question")
        normalized_question = QueryNormalizer.remove_ambiguity(original_question)
    else:
        # 合并原始问题和澄清响应
        normalized_question = QueryNormalizer.merge_clarification(
            original_question,
            clarification_response,
            clarification_type
        )
        print(f"Clarification Response: {clarification_response}")
        print(f"Clarification Type: {clarification_type}")
    
    print(f"Normalized Question: {normalized_question}")
    
    # 提取意图
    intent = QueryNormalizer.extract_intent(normalized_question)
    print(f"Extracted Intent: {intent}")
    
    return {
        **state,
        "normalized_question": normalized_question,
        "extracted_intent": intent
    }


if __name__ == "__main__":
    """测试问题规范化节点"""
    from datetime import datetime
    
    test_cases = [
        {
            "question": "查询最近的销售数据",
            "clarification_response": "2",
            "clarification_type": "time"
        },
        {
            "question": "计算总额",
            "clarification_response": "1",
            "clarification_type": "aggregation"
        },
        {
            "question": "查询一些高价值客户",
            "clarification_response": "消费额>10000",
            "clarification_type": "filter"
        },
        {
            "question": "查询用户数量",
            "clarification_response": "",
            "clarification_type": ""
        }
    ]
    
    print("="*70)
    print("M7 - Normalize Query Node Test")
    print("="*70)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n### Test Case {i} ###")
        print(f"Question: {test_case['question']}")
        print(f"Clarification Response: {test_case['clarification_response']}")
        print(f"Clarification Type: {test_case['clarification_type']}")
        
        state: NL2SQLState = {
            "question": test_case["question"],
            "clarification_response": test_case["clarification_response"],
            "clarification_type": test_case["clarification_type"],
            "session_id": f"test-{i}",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": None,
            "execution": None,
            "schema": None,
            "validation": None,
            "retry_count": 0,
            "execution_log": None,
            "rag_evidence": None,
        }
        
        result = normalize_query_node(state)
        
        print(f"\nResult:")
        print(f"  Normalized Question: {result.get('normalized_question', 'N/A')}")
        intent = result.get('extracted_intent', {})
        print(f"  Has Time Constraint: {intent.get('has_time_constraint', False)}")
        print(f"  Has Aggregation: {intent.get('has_aggregation', False)}")
        print(f"  Has Filter: {intent.get('has_filter', False)}")
        print(f"  Query Type: {intent.get('query_type', 'simple')}")
    
    print("\n" + "="*70)
    print("Test Complete!")
    print("="*70)
