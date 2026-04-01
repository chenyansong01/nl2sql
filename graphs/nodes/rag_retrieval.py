"""
RAG 检索节点 - 在生成 SQL 前检索相关的行业术语和 SQL 模板
M6: RAG 增强 - 检索增强生成节点
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState

from tools.rag_retriever import RAGRetriever


def rag_retrieval_node(state: NL2SQLState) -> NL2SQLState:
    """
    RAG 检索节点 - 检索与问题相关的行业术语和 SQL 模板
    
    M6: 在生成 SQL 之前，使用 RAG 技术检索相关的行业术语和 SQL 模板，
    增强提示词，帮助 LLM 更好地理解行业黑话并生成正确的 SQL。
    
    Args:
        state: 当前状态，包含用户问题
        
    Returns:
        更新后的状态，包含 rag_evidence 字段
    """
    print(f"\n=== RAG Retrieval Node ===")
    
    question = state.get("question", "")
    print(f"Question: {question}")
    
    # 创建检索器
    retriever = RAGRetriever(store_path="data/jargon_vectors")
    
    # 检索相关的术语和 QA 对
    retrieval_result = retriever.retrieve(
        question,
        top_k_terms=3,
        top_k_qa=3
    )
    
    # 提取关键术语
    key_terms = retriever.extract_key_terms(question)
    retrieval_result["key_terms"] = key_terms
    
    # 格式化为 prompt
    formatted_evidence = retriever.format_retrieval_for_prompt(retrieval_result)
    
    print(f"\n检索到 {len(retrieval_result['terms'])} 个相关术语")
    for term in retrieval_result['terms']:
        print(f"  - {term['term']} (score: {term['score']:.4f})")
    
    print(f"\n检索到 {len(retrieval_result['qa_pairs'])} 个相关 SQL 模板")
    for qa in retrieval_result['qa_pairs']:
        print(f"  - {qa['question']} (score: {qa['score']:.4f})")
    
    print(f"\n关键术语: {', '.join(key_terms) if key_terms else '无'}")
    
    # 将检索结果添加到状态
    return {
        **state,
        "rag_evidence": retrieval_result
    }


if __name__ == "__main__":
    """测试 RAG 检索节点"""
    from datetime import datetime
    
    print("="*70)
    print("M6 - RAG Retrieval Node Test")
    print("="*70)
    
    test_questions = [
        "查询上个月的 GMV",
        "统计每天的 DAU",
        "计算转化率",
        "查询复购率",
        "查询 ARPU 最高的用户群体"
    ]
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n### Test Case {i} ###")
        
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
        
        result = rag_retrieval_node(state)
        
        rag_evidence = result.get("rag_evidence", {})
        print(f"\nRAG Evidence Keys: {list(rag_evidence.keys())}")
        print(f"Key Terms: {rag_evidence.get('key_terms', [])}")
        print(f"Terms Count: {len(rag_evidence.get('terms', []))}")
        print(f"QA Pairs Count: {len(rag_evidence.get('qa_pairs', []))}")
    
    print("\n" + "="*70)
    print("Test Complete!")
    print("="*70)
