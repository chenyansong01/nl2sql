"""
RAG 检索模块 - 检索相关的行业术语和 SQL 模板
M6: RAG 增强 - 检索增强生成
"""
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from tools.vector_store import JargonVectorStore
from tools.embedding import get_embedding


class RAGRetriever:
    """
    RAG 检索器，用于检索相关的行业术语和 SQL 模板
    """
    
    def __init__(self, vector_store: JargonVectorStore = None, store_path: str = "data/jargon_vectors"):
        """
        初始化 RAG 检索器
        
        Args:
            vector_store: 向量存储实例，如果为 None 则从文件加载
            store_path: 向量存储文件路径
        """
        self.embedding_model = get_embedding()
        
        if vector_store is None:
            print(f"加载向量存储: {store_path}")
            self.vector_store = JargonVectorStore()
            try:
                self.vector_store.load(store_path)
                print(f"向量存储加载成功: {len(self.vector_store.term_store)} 个术语, {len(self.vector_store.qa_store)} 个 QA 对")
            except Exception as e:
                print(f"警告: 无法加载向量存储 ({e})，将使用空存储")
                self.vector_store = JargonVectorStore(embedding_dim=self.embedding_model.embedding_dim)
        else:
            self.vector_store = vector_store
            
    def retrieve(self, question: str, top_k_terms: int = 3, top_k_qa: int = 3) -> Dict[str, Any]:
        """
        检索与问题相关的行业术语和 SQL 模板
        
        Args:
            question: 用户问题
            top_k_terms: 返回前 k 个相关术语
            top_k_qa: 返回前 k 个相关 QA 对
            
        Returns:
            检索结果字典，包含 terms 和 qa_pairs
        """
        # 生成查询向量
        query_embedding = self.embedding_model.embed(question)
        
        # 搜索相关术语
        terms = self.vector_store.search_terms(query_embedding, k=top_k_terms)
        
        # 搜索相关 QA 对
        qa_pairs = self.vector_store.search_qa_pairs(query_embedding, k=top_k_qa)
        
        return {
            "question": question,
            "terms": terms,
            "qa_pairs": qa_pairs
        }
        
    def format_retrieval_for_prompt(self, retrieval_result: Dict[str, Any]) -> str:
        """
        将检索结果格式化为适合 LLM prompt 的文本
        
        Args:
            retrieval_result: 检索结果
            
        Returns:
            格式化的文本
        """
        prompt_parts = []
        
        # 添加行业术语部分
        if retrieval_result.get("terms"):
            prompt_parts.append("## 相关行业术语\n")
            for i, term in enumerate(retrieval_result["terms"], 1):
                prompt_parts.append(f"{i}. **{term['term']}** ({term['metadata']['standard_term']})")
                prompt_parts.append(f"   - 描述: {term['metadata']['description']}")
                prompt_parts.append(f"   - SQL 模式: {term['metadata']['sql_pattern']}")
                if term['metadata']['related_tables']:
                    prompt_parts.append(f"   - 相关表: {', '.join(term['metadata']['related_tables'])}")
                prompt_parts.append("")
        
        # 添加 SQL 模板部分
        if retrieval_result.get("qa_pairs"):
            prompt_parts.append("\n## 相似 SQL 模板\n")
            for i, qa in enumerate(retrieval_result["qa_pairs"], 1):
                prompt_parts.append(f"{i}. **问题**: {qa['question']}")
                prompt_parts.append(f"   **SQL**:")
                prompt_parts.append(f"   ```sql")
                prompt_parts.append(f"   {qa['sql']}")
                prompt_parts.append(f"   ```")
                prompt_parts.append(f"   **难度**: {qa['metadata']['difficulty']}")
                prompt_parts.append("")
        
        return "\n".join(prompt_parts)
        
    def extract_key_terms(self, question: str) -> List[str]:
        """
        从问题中提取关键术语
        
        Args:
            question: 用户问题
            
        Returns:
            关键术语列表
        """
        retrieval_result = self.retrieve(question, top_k_terms=5, top_k_qa=0)
        
        # 提取术语名称
        key_terms = [term['term'] for term in retrieval_result['terms']]
        
        return key_terms
        
    def get_sql_hints(self, question: str) -> List[Dict[str, Any]]:
        """
        获取 SQL 生成提示
        
        Args:
            question: 用户问题
            
        Returns:
            SQL 提示列表
        """
        retrieval_result = self.retrieve(question, top_k_terms=3, top_k_qa=3)
        
        hints = []
        
        # 从术语中提取 SQL 模式
        for term in retrieval_result['terms']:
            hints.append({
                "type": "term",
                "term": term['term'],
                "sql_pattern": term['metadata']['sql_pattern'],
                "description": term['metadata']['description']
            })
        
        # 从 QA 对中提取 SQL 模板
        for qa in retrieval_result['qa_pairs']:
            hints.append({
                "type": "qa",
                "question": qa['question'],
                "sql": qa['sql'],
                "difficulty": qa['metadata']['difficulty']
            })
        
        return hints


if __name__ == "__main__":
    """测试 RAG 检索器"""
    print("=== RAG 检索器测试 ===\n")
    
    # 创建检索器
    retriever = RAGRetriever(store_path="data/jargon_vectors")
    
    # 测试查询
    test_questions = [
        "查询上个月的 GMV",
        "统计每天的 DAU",
        "计算转化率",
        "查询复购率",
        "查询 ARPU 最高的用户群体"
    ]
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n{'='*70}")
        print(f"测试查询 {i}: {question}")
        print(f"{'='*70}\n")
        
        # 检索
        result = retriever.retrieve(question, top_k_terms=3, top_k_qa=2)
        
        # 显示检索结果
        print("相关术语:")
        for term in result['terms']:
            print(f"  - {term['term']} (score: {term['score']:.4f})")
            print(f"    {term['metadata']['description']}")
        
        print("\n相关 SQL 模板:")
        for qa in result['qa_pairs']:
            print(f"  - {qa['question']} (score: {qa['score']:.4f})")
            print(f"    SQL: {qa['sql'][:60]}...")
        
        # 格式化为 prompt
        print(f"\n{'-'*70}")
        print("格式化的 Prompt:")
        print(f"{'-'*70}\n")
        formatted = retriever.format_retrieval_for_prompt(result)
        print(formatted)
        
        # 提取关键术语
        key_terms = retriever.extract_key_terms(question)
        print(f"\n关键术语: {', '.join(key_terms)}")
        
        # 获取 SQL 提示
        hints = retriever.get_sql_hints(question)
        print(f"\nSQL 提示数量: {len(hints)}")
        for hint in hints:
            if hint['type'] == 'term':
                print(f"  - 术语: {hint['term']}, 模式: {hint['sql_pattern']}")
            else:
                print(f"  - QA: {hint['question'][:50]}...")
    
    print(f"\n{'='*70}")
    print("测试完成")
    print(f"{'='*70}")
