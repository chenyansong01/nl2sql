"""
向量存储初始化模块
M6: RAG 增强 - 初始化向量存储
"""
import sys
from pathlib import Path
import numpy as np
from typing import List

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from tools.vector_store import JargonVectorStore
from tools.embedding import get_embedding
from data.jargon_knowledge_base import INDUSTRY_TERMS, QA_PAIRS


def init_jargon_vector_store(store_path: str = "data/jargon_vectors") -> JargonVectorStore:
    """
    初始化行业黑话向量存储
    
    Args:
        store_path: 向量存储保存路径
        
    Returns:
        初始化好的 JargonVectorStore 实例
    """
    print("=== 初始化行业黑话向量存储 ===\n")
    
    # 获取 embedding 模型
    print("1. 加载 embedding 模型...")
    embedding_model = get_embedding()
    print(f"   模型类型: {type(embedding_model).__name__}")
    print(f"   模型名称: {embedding_model.model_name}")
    print(f"   向量维度: {embedding_model.embedding_dim}")
    
    # 创建向量存储
    print(f"\n2. 创建向量存储 (维度: {embedding_model.embedding_dim})...")
    store = JargonVectorStore(embedding_dim=embedding_model.embedding_dim)
    
    # 添加行业术语
    print(f"\n3. 添加行业术语...")
    term_count = 0
    for term, info in INDUSTRY_TERMS.items():
        # 构建术语文档
        definition = f"{info['description']}. SQL模式: {info['sql_pattern']}"
        
        # 生成 embedding
        doc = f"{term}: {definition}"
        embedding = embedding_model.embed(doc)
        
        # 添加到存储
        store.add_term(
            term=term,
            definition=definition,
            embedding=embedding,
            metadata={
                "standard_term": info["standard_term"],
                "sql_pattern": info["sql_pattern"],
                "description": info["description"],
                "related_tables": info["related_tables"],
                "related_columns": info["related_columns"]
            }
        )
        term_count += 1
        
        if term_count % 5 == 0:
            print(f"   已添加 {term_count}/{len(INDUSTRY_TERMS)} 个术语")
    
    print(f"   术语添加完成: {term_count} 个")
    
    # 添加 QA 对
    print(f"\n4. 添加 QA 对...")
    qa_count = 0
    for qa in QA_PAIRS:
        # 生成 embedding
        embedding = embedding_model.embed(qa["question"])
        
        # 添加到存储
        store.add_qa_pair(
            question=qa["question"],
            sql=qa["sql"],
            embedding=embedding,
            metadata={
                "domain": qa["domain"],
                "key_terms": qa["key_terms"],
                "difficulty": qa["difficulty"]
            }
        )
        qa_count += 1
        
        if qa_count % 5 == 0:
            print(f"   已添加 {qa_count}/{len(QA_PAIRS)} 个 QA 对")
    
    print(f"   QA 对添加完成: {qa_count} 个")
    
    # 保存向量存储
    print(f"\n5. 保存向量存储到: {store_path}")
    store.save(store_path)
    
    print(f"\n=== 初始化完成 ===")
    print(f"术语数量: {len(store.term_store)}")
    print(f"QA 对数量: {len(store.qa_store)}")
    
    return store


def load_jargon_vector_store(store_path: str = "data/jargon_vectors") -> JargonVectorStore:
    """
    加载已保存的行业黑话向量存储
    
    Args:
        store_path: 向量存储路径
        
    Returns:
        加载的 JargonVectorStore 实例
    """
    print(f"=== 加载行业黑话向量存储 ===")
    print(f"路径: {store_path}\n")
    
    store = JargonVectorStore()
    store.load(store_path)
    
    print(f"术语数量: {len(store.term_store)}")
    print(f"QA 对数量: {len(store.qa_store)}")
    
    return store


def test_vector_retrieval(store: JargonVectorStore, embedding_model, test_queries: List[str]):
    """
    测试向量检索
    
    Args:
        store: 向量存储
        embedding_model: embedding 模型
        test_queries: 测试查询列表
    """
    print("\n=== 测试向量检索 ===\n")
    
    for i, query in enumerate(test_queries, 1):
        print(f"查询 {i}: {query}")
        
        # 生成查询向量
        query_embedding = embedding_model.embed(query)
        
        # 搜索相关术语
        terms = store.search_terms(query_embedding, k=3)
        print(f"\n  相关术语:")
        for term in terms:
            print(f"    - {term['term']} (score: {term['score']:.4f})")
            print(f"      {term['metadata']['description']}")
        
        # 搜索相关 QA 对
        qa_pairs = store.search_qa_pairs(query_embedding, k=3)
        print(f"\n  相关 QA 对:")
        for qa in qa_pairs:
            print(f"    - {qa['question']} (score: {qa['score']:.4f})")
            print(f"      SQL: {qa['sql'][:80]}...")
        
        print("\n" + "-" * 70 + "\n")


if __name__ == "__main__":
    """测试向量存储初始化"""
    
    # 初始化向量存储
    store = init_jargon_vector_store("data/jargon_vectors")
    
    # 测试检索
    embedding_model = get_embedding()
    test_queries = [
        "查询上个月的 GMV",
        "统计每天的 DAU",
        "计算转化率",
        "查询复购率",
        "查询 ARPU"
    ]
    
    test_vector_retrieval(store, embedding_model, test_queries)
    
    # 测试加载
    print("\n=== 测试加载已保存的向量存储 ===\n")
    loaded_store = load_jargon_vector_store("data/jargon_vectors")
    
    # 验证加载的数据
    print(f"\n验证:")
    print(f"  术语数量一致: {len(loaded_store.term_store) == len(store.term_store)}")
    print(f"  QA 对数量一致: {len(loaded_store.qa_store) == len(store.qa_store)}")
    
    print("\n=== 测试完成 ===")
