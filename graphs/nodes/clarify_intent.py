"""
模糊问题识别节点 - M7 多轮对话
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
import re

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState


class AmbiguityDetector:
    """
    模糊度检测器，识别问题中的模糊表达
    """
    
    # 时间模糊表达
    TIME_AMBIGUITY_PATTERNS = [
        r"最近",
        r"之前",
        r"前段时间",
        r"前阵子",
        r"最近一段时间",
        r"最近几天",
        r"最近几周"
    ]
    
    # 聚合方式模糊表达
    AGGREGATION_AMBIGUITY_PATTERNS = [
        r"计算总额",
        r"统计总额",
        r"求和",
        r"平均金额",
        r"平均值",
        r"最大",
        r"最小",
        r"排名",
        r"前几名",
        r"Top\s*\d+"
    ]
    
    # 筛选条件模糊表达
    FILTER_AMBIGUITY_PATTERNS = [
        r"一些",
        r"高价值",
        r"便宜",
        r"贵的",
        r"质量好的",
        r"特定的",
        r"相关的"
    ]
    
    # 复杂问题标记
    COMPLEX_INDICATORS = [
        r"并且",
        r"同时",
        r"另外",
        r"还有",
        r"以及",
        r"分别"
    ]
    
    @classmethod
    def detect_ambiguity(cls, question: str) -> Dict[str, Any]:
        """
        检测问题中的模糊表达
        
        Args:
            question: 用户问题
            
        Returns:
            模糊度检测结果
        """
        ambiguity_types = []
        confidence = 0.0
        
        # 检测时间模糊
        for pattern in cls.TIME_AMBIGUITY_PATTERNS:
            if re.search(pattern, question, re.IGNORECASE):
                ambiguity_types.append("time")
                confidence += 0.2
                break
        
        # 检测聚合方式模糊
        for pattern in cls.AGGREGATION_AMBIGUITY_PATTERNS:
            if re.search(pattern, question, re.IGNORECASE):
                ambiguity_types.append("aggregation")
                confidence += 0.15
                break
        
        # 检测筛选条件模糊
        for pattern in cls.FILTER_AMBIGUITY_PATTERNS:
            if re.search(pattern, question, re.IGNORECASE):
                ambiguity_types.append("filter")
                confidence += 0.15
                break
        
        # 检测复杂问题
        complex_count = sum(1 for pattern in cls.COMPLEX_INDICATORS if re.search(pattern, question, re.IGNORECASE))
        if complex_count >= 2:
            ambiguity_types.append("complex")
            confidence += 0.25
        
        # 检测上下文缺失
        # 检查是否缺少具体的表名或字段名
        # 只有在问题完全没有表名和字段名引用时才标记为上下文缺失
        has_table_reference = bool(re.search(r"(customers|users|orders|products|employees)", question, re.IGNORECASE))
        has_field_reference = bool(re.search(r"(name|age|price|quantity|salary|status|sales|order|customer|用户|数量)", question, re.IGNORECASE))
        
        # 只有当既没有表名也没有字段名时，才标记为上下文缺失
        if not has_table_reference and not has_field_reference:
            ambiguity_types.append("context_missing")
            confidence += 0.2
        
        # 归一化置信度
        confidence = min(confidence, 1.0)
        
        return {
            "is_ambiguous": len(ambiguity_types) > 0,
            "ambiguity_types": ambiguity_types,
            "confidence": confidence,
            "requires_clarification": confidence >= 0.4
        }
    
    @classmethod
    def classify_question_type(cls, question: str) -> str:
        """
        分类问题类型
        
        Args:
            question: 用户问题
            
        Returns:
            问题类型（simple/ambiguous/complex）
        """
        ambiguity_result = cls.detect_ambiguity(question)
        
        if ambiguity_result["is_ambiguous"]:
            if "complex" in ambiguity_result["ambiguity_types"]:
                return "complex"
            return "ambiguous"
        
        return "simple"


def clarify_intent_node(state: NL2SQLState) -> NL2SQLState:
    """
    模糊问题识别节点 - 识别用户问题中的模糊表达
    
    M7: 检测时间模糊、聚合方式模糊、上下文缺失等问题，
    决定是否需要向用户澄清。
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态，包含模糊度检测结果
    """
    print(f"\n=== Clarify Intent Node ===")
    print(f"Question: {state.get('question', '')}")
    
    question = state.get("question", "")
    
    # 检测模糊度
    ambiguity_result = AmbiguityDetector.detect_ambiguity(question)
    classification = AmbiguityDetector.classify_question_type(question)
    
    print(f"Ambiguity Detection:")
    print(f"  Is Ambiguous: {ambiguity_result['is_ambiguous']}")
    print(f"  Ambiguity Types: {ambiguity_result['ambiguity_types']}")
    print(f"  Confidence: {ambiguity_result['confidence']:.2f}")
    print(f"  Classification: {classification}")
    
    # 检查是否需要澄清
    needs_clarification = ambiguity_result["requires_clarification"]
    
    return {
        **state,
        "ambiguity_detection": ambiguity_result,
        "question_classification": classification,
        "needs_clarification": needs_clarification
    }


if __name__ == "__main__":
    """测试模糊问题识别节点"""
    from datetime import datetime
    
    test_questions = [
        "查询最近的销售数据",
        "计算总额",
        "查询一些高价值客户",
        "查询用户数量",
        "查询最近30天的订单并且统计平均值",
        "查询销售额最高的前10个客户"
    ]
    
    print("="*70)
    print("M7 - Clarify Intent Node Test")
    print("="*70)
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n### Test Case {i} ###")
        print(f"Question: {question}")
        
        state: NL2SQLState = {
            "question": question,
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
        
        result = clarify_intent_node(state)
        
        ambiguity = result.get("ambiguity_detection", {})
        print(f"\nResult:")
        print(f"  Ambiguous: {ambiguity.get('is_ambiguous', False)}")
        print(f"  Types: {ambiguity.get('ambiguity_types', [])}")
        print(f"  Needs Clarification: {result.get('needs_clarification', False)}")
    
    print("\n" + "="*70)
    print("Test Complete!")
    print("="*70)
