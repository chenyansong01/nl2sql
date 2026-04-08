"""
向量存储模块 - 使用 FAISS 存储行业术语和 QA 对
M6: RAG 增强 - 向量化存储与检索
"""
import sys
from pathlib import Path
import pickle
import numpy as np
from typing import List, Dict, Any, Optional, Tuple

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    import faiss
except ImportError:
    print("Warning: faiss not installed. Install with: pip install faiss-cpu")
    faiss = None


class VectorStore:
    """
    向量存储类，使用 FAISS 存储和检索向量化的文本
    """
    
    def __init__(self, embedding_dim: int = 768):
        """
        初始化向量存储
        
        Args:
            embedding_dim: 向量维度，默认 768（BGE-small-zh 模型）
        """
        self.embedding_dim = embedding_dim
        self.index = None
        self.documents = []
        self.metadata = []
        
    def add_documents(self, embeddings: np.ndarray, documents: List[str], metadata: List[Dict[str, Any]] = None):
        """
        添加文档到向量存储
        
        Args:
            embeddings: 文档的向量表示，形状为 (n_docs, embedding_dim)
            documents: 文本列表
            metadata: 元数据列表
        """
        if faiss is None:
            raise RuntimeError("FAISS not installed")
            
        if len(embeddings) != len(documents):
            raise ValueError("Number of embeddings and documents must match")
            
        if metadata is None:
            metadata = [{} for _ in documents]
            
        if len(metadata) != len(documents):
            raise ValueError("Number of metadata and documents must match")
            
        # 如果索引不存在，创建新的
        if self.index is None:
            self.index = faiss.IndexFlatL2(self.embedding_dim)
            
        # 添加向量到索引
        self.index.add(embeddings.astype('float32'))
        
        # 存储文档和元数据
        self.documents.extend(documents)
        self.metadata.extend(metadata)
        
    def search(self, query_embedding: np.ndarray, k: int = 5) -> List[Tuple[str, float, Dict[str, Any]]]:
        """
        搜索最相似的文档
        
        Args:
            query_embedding: 查询向量，形状为 (embedding_dim,)
            k: 返回前 k 个结果
            
        Returns:
            列表，每个元素为 (document, score, metadata)
        """
        if faiss is None:
            raise RuntimeError("FAISS not installed")
            
        if self.index is None:
            return []
        
        # 如果 k <= 0，返回空列表
        if k <= 0:
            return []
            
        # 确保查询向量是 2D 的
        if len(query_embedding.shape) == 1:
            query_embedding = query_embedding.reshape(1, -1)
            
        # 搜索
        distances, indices = self.index.search(query_embedding.astype('float32'), k)
        
        # 返回结果
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.documents):
                results.append((
                    self.documents[idx],
                    float(distances[0][i]),
                    self.metadata[idx]
                ))
                
        return results
    
    def save(self, filepath: str):
        """
        保存向量存储到文件
        
        Args:
            filepath: 保存路径
        """
        if faiss is None:
            raise RuntimeError("FAISS not installed")
            
        if self.index is None:
            raise RuntimeError("No index to save")
            
        # 保存 FAISS 索引
        faiss.write_index(self.index, f"{filepath}.index")
        
        # 保存文档和元数据
        with open(f"{filepath}.pkl", "wb") as f:
            pickle.dump({
                "documents": self.documents,
                "metadata": self.metadata,
                "embedding_dim": self.embedding_dim
            }, f)
            
    def load(self, filepath: str):
        """
        从文件加载向量存储
        
        Args:
            filepath: 文件路径
        """
        if faiss is None:
            raise RuntimeError("FAISS not installed")
            
        # 加载 FAISS 索引
        self.index = faiss.read_index(f"{filepath}.index")
        
        # 加载文档和元数据
        with open(f"{filepath}.pkl", "rb") as f:
            data = pickle.load(f)
            self.documents = data["documents"]
            self.metadata = data["metadata"]
            self.embedding_dim = data["embedding_dim"]
            
    def __len__(self) -> int:
        """返回文档数量"""
        return len(self.documents)


class JargonVectorStore:
    """
    行业黑话向量存储，专门用于存储和检索行业术语和 QA 对
    """
    
    def __init__(self, embedding_dim: int = 768):
        """
        初始化黑话向量存储
        
        Args:
            embedding_dim: 向量维度
        """
        self.term_store = VectorStore(embedding_dim)
        self.qa_store = VectorStore(embedding_dim)
        
    def add_term(self, term: str, definition: str, embedding: np.ndarray, metadata: Dict[str, Any]):
        """
        添加行业术语
        
        Args:
            term: 术语名称
            definition: 术语定义
            embedding: 向量表示
            metadata: 元数据
        """
        # 合并术语名称和定义作为文档
        document = f"{term}: {definition}"
        metadata["term"] = term
        metadata["type"] = "term"
        
        self.term_store.add_documents(
            embedding.reshape(1, -1),
            [document],
            [metadata]
        )
        
    def add_qa_pair(self, question: str, sql: str, embedding: np.ndarray, metadata: Dict[str, Any]):
        """
        添加 QA 对
        
        Args:
            question: 问题
            sql: SQL 语句
            embedding: 向量表示
            metadata: 元数据
        """
        # 使用问题作为文档
        document = question
        metadata["question"] = question
        metadata["sql"] = sql
        metadata["type"] = "qa"
        
        self.qa_store.add_documents(
            embedding.reshape(1, -1),
            [document],
            [metadata]
        )
        
    def search_terms(self, query_embedding: np.ndarray, k: int = 3) -> List[Dict[str, Any]]:
        """
        搜索相关的行业术语
        
        Args:
            query_embedding: 查询向量
            k: 返回前 k 个结果
            
        Returns:
            相关术语列表
        """
        results = self.term_store.search(query_embedding, k)
        
        return [
            {
                "term": metadata.get("term"),
                "definition": doc.split(": ", 1)[1] if ": " in doc else "",
                "score": score,
                "metadata": metadata
            }
            for doc, score, metadata in results
        ]
        
    def search_qa_pairs(self, query_embedding: np.ndarray, k: int = 3) -> List[Dict[str, Any]]:
        """
        搜索相关的 QA 对
        
        Args:
            query_embedding: 查询向量
            k: 返回前 k 个结果
            
        Returns:
            相关 QA 对列表
        """
        results = self.qa_store.search(query_embedding, k)
        
        return [
            {
                "question": metadata.get("question"),
                "sql": metadata.get("sql"),
                "score": score,
                "metadata": metadata
            }
            for doc, score, metadata in results
        ]
        
    def save(self, filepath: str):
        """
        保存向量存储
        
        Args:
            filepath: 保存路径
        """
        self.term_store.save(f"{filepath}_terms")
        self.qa_store.save(f"{filepath}_qa")
        
    def load(self, filepath: str):
        """
        加载向量存储
        
        Args:
            filepath: 文件路径
        """
        self.term_store.load(f"{filepath}_terms")
        self.qa_store.load(f"{filepath}_qa")
        
    def __len__(self) -> Tuple[int, int]:
        """返回 (术语数量, QA 对数量)"""
        return len(self.term_store), len(self.qa_store)


if __name__ == "__main__":
    """测试向量存储"""
    print("=== 向量存储测试 ===\n")
    
    # 创建向量存储
    store = JargonVectorStore(embedding_dim=768)
    
    # 模拟添加一些数据
    print("添加测试数据...")
    for i in range(5):
        # 创建随机向量
        embedding = np.random.randn(768)
        
        # 添加术语
        store.add_term(
            term=f"术语{i}",
            definition=f"这是术语{i}的定义",
            embedding=embedding,
            metadata={"domain": "test", "difficulty": "easy"}
        )
        
        # 添加 QA 对
        store.add_qa_pair(
            question=f"测试问题{i}",
            sql=f"SELECT * FROM table{i}",
            embedding=embedding,
            metadata={"domain": "test", "difficulty": "easy"}
        )
    
    print(f"术语数量: {len(store.term_store)}")
    print(f"QA 对数量: {len(store.qa_store)}")
    
    # 测试搜索
    print("\n测试搜索...")
    query_embedding = np.random.randn(768)
    
    terms = store.search_terms(query_embedding, k=3)
    print(f"\n找到 {len(terms)} 个相关术语:")
    for term in terms:
        print(f"  - {term['term']}: {term['score']:.4f}")
    
    qa_pairs = store.search_qa_pairs(query_embedding, k=3)
    print(f"\n找到 {len(qa_pairs)} 个相关 QA 对:")
    for qa in qa_pairs:
        print(f"  - {qa['question']}: {qa['score']:.4f}")
    
    # 测试保存和加载
    print("\n测试保存和加载...")
    store.save("/tmp/test_store")
    print("保存成功")
    
    new_store = JargonVectorStore(embedding_dim=768)
    new_store.load("/tmp/test_store")
    print(f"加载成功: 术语数量={len(new_store.term_store)}, QA 对数量={len(new_store.qa_store)}")
    
    print("\n=== 测试完成 ===")
