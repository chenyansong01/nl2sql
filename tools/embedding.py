"""
Embedding 模块 - 文本向量化
M6: RAG 增强 - 文本向量化
"""
import sys
from pathlib import Path
from typing import List, Union
import numpy as np

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from configs.config import config


class BaseEmbedding:
    """Embedding 基类"""
    
    def __init__(self, model_name: str = None):
        """
        初始化 embedding 模型
        
        Args:
            model_name: 模型名称
        """
        self.model_name = model_name or self.get_default_model()
        # 先设置一个默认的 embedding_dim，避免循环依赖
        self.embedding_dim = 768  # 默认值，子类可以覆盖
        
    def get_default_model(self) -> str:
        """获取默认模型名称"""
        raise NotImplementedError
        
    def get_embedding_dim(self) -> int:
        """获取向量维度"""
        raise NotImplementedError
        
    def embed(self, text: Union[str, List[str]]) -> np.ndarray:
        """
        将文本转换为向量
        
        Args:
            text: 文本或文本列表
            
        Returns:
            向量或向量数组
        """
        raise NotImplementedError
        
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """
        批量将文本转换为向量
        
        Args:
            texts: 文本列表
            
        Returns:
            向量数组，形状为 (n_texts, embedding_dim)
        """
        raise NotImplementedError


class MockEmbedding(BaseEmbedding):
    """
    Mock Embedding，用于测试
    使用随机向量代替真实的 embedding
    """
    
    def get_default_model(self) -> str:
        return "mock"
        
    def get_embedding_dim(self) -> int:
        return 768
        
    def embed(self, text: Union[str, List[str]]) -> np.ndarray:
        """
        生成随机向量
        
        Args:
            text: 文本或文本列表
            
        Returns:
            向量或向量数组
        """
        if isinstance(text, str):
            # 使用文本的哈希值作为随机种子，确保相同文本得到相同向量
            seed = hash(text) % (2 ** 32)
            np.random.seed(seed)
            return np.random.randn(self.embedding_dim)
        else:
            return self.embed_batch(text)
            
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """
        批量生成随机向量
        
        Args:
            texts: 文本列表
            
        Returns:
            向量数组
        """
        embeddings = []
        for text in texts:
            embeddings.append(self.embed(text))
        return np.array(embeddings)


class OpenAIEmbedding(BaseEmbedding):
    """
    OpenAI Embedding
    使用 OpenAI 的 embedding API
    """
    
    def __init__(self, model_name: str = None):
        super().__init__(model_name)
        self._init_client()
        # 生成一个测试 embedding 来获取实际维度
        self.embedding_dim = self._get_actual_embedding_dim()
        
    def _get_actual_embedding_dim(self) -> int:
        """通过实际调用 API 获取 embedding 的真实维度"""
        try:
            test_embedding = self.client.embeddings.create(
                model=self.model_name,
                input="test"
            )
            return len(test_embedding.data[0].embedding)
        except Exception as e:
            print(f"Warning: Failed to get actual embedding dimension, using default: {e}")
            # 使用默认维度
            model = self.model_name
            if "v1" in model or "v2" in model:
                return 1024
            elif "v3" in model:
                return 1536
            else:
                return 1024
        
    def _init_client(self):
        """初始化 OpenAI 客户端"""
        try:
            from openai import OpenAI
            llm_config = config.get_llm_config()
            self.client = OpenAI(
                api_key=llm_config["api_key"],
                base_url=llm_config["base_url"]
            )
        except ImportError:
            raise RuntimeError("openai package not installed. Install with: pip install openai")
            
    def get_default_model(self) -> str:
        return "text-embedding-3-small"
        
    def get_embedding_dim(self) -> int:
        model = self.model_name
        if "small" in model:
            return 1536
        elif "large" in model:
            return 3072
        else:
            return 1536
            
    def embed(self, text: Union[str, List[str]]) -> np.ndarray:
        """
        使用 OpenAI API 将文本转换为向量
        
        Args:
            text: 文本或文本列表
            
        Returns:
            向量或向量数组
        """
        if isinstance(text, str):
            response = self.client.embeddings.create(
                model=self.model_name,
                input=text
            )
            return np.array(response.data[0].embedding)
        else:
            return self.embed_batch(text)
            
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """
        批量使用 OpenAI API 将文本转换为向量
        
        Args:
            texts: 文本列表
            
        Returns:
            向量数组
        """
        response = self.client.embeddings.create(
            model=self.model_name,
            input=texts
        )
        embeddings = [item.embedding for item in response.data]
        return np.array(embeddings)

class QwenEmbedding(BaseEmbedding):
    """
    Qwen Embedding
    使用阿里云通义千问的 embedding API
    """
    
    def __init__(self, model_name: str = None):
        super().__init__(model_name)
        self._init_client()
        # 生成一个测试 embedding 来获取实际维度
        self.embedding_dim = self._get_actual_embedding_dim()
        
    def _init_client(self):
        """初始化 Qwen 客户端"""
        try:
            from openai import OpenAI
            self.client = OpenAI(
                api_key=config.get("qwen_api_key"),
                base_url=config.get("qwen_base_url")
            )
        except ImportError:
            raise RuntimeError("openai package not installed. Install with: pip install openai")
            
    def _get_actual_embedding_dim(self) -> int:
        """通过实际调用 API 获取 embedding 的真实维度"""
        try:
            test_embedding = self.client.embeddings.create(
                model=self.model_name,
                input="test"
            )
            return len(test_embedding.data[0].embedding)
        except Exception as e:
            print(f"Warning: Failed to get actual embedding dimension, using default: {e}")
            # 使用默认维度
            model = self.model_name
            if "v1" in model or "v2" in model:
                return 1024
            elif "v3" in model:
                return 1536
            else:
                return 1024
            
    def get_default_model(self) -> str:
        return "text-embedding-v1"
        
    def get_embedding_dim(self) -> int:
        return self.embedding_dim
            
    def embed(self, text: Union[str, List[str]]) -> np.ndarray:
        """
        使用 Qwen API 将文本转换为向量
        
        Args:
            text: 文本或文本列表
            
        Returns:
            向量或向量数组
        """
        if isinstance(text, str):
            response = self.client.embeddings.create(
                model=self.model_name,
                input=text
            )
            return np.array(response.data[0].embedding)
        else:
            return self.embed_batch(text)
            
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """
        批量使用 Qwen API 将文本转换为向量
        
        Args:
            texts: 文本列表
            
        Returns:
            向量数组
        """
        response = self.client.embeddings.create(
            model=self.model_name,
            input=texts
        )
        embeddings = [item.embedding for item in response.data]
        return np.array(embeddings)

class SentenceTransformerEmbedding(BaseEmbedding):
    """
    Sentence Transformer Embedding
    使用本地 sentence-transformers 模型
    """
    
    def __init__(self, model_name: str = None):
        super().__init__(model_name)
        self._init_model()
        
    def _init_model(self):
        """初始化模型"""
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(self.model_name)
            self.embedding_dim = self.model.get_sentence_embedding_dimension()
        except ImportError:
            raise RuntimeError("sentence-transformers package not installed. Install with: pip install sentence-transformers")
            
    def get_default_model(self) -> str:
        return config.get("embedding_model", "BAAI/bge-small-zh-v1.5")
        
    def get_embedding_dim(self) -> int:
        if hasattr(self, 'model'):
            return self.model.get_sentence_embedding_dimension()
        return 768
        
    def embed(self, text: Union[str, List[str]]) -> np.ndarray:
        """
        使用 sentence-transformers 将文本转换为向量
        
        Args:
            text: 文本或文本列表
            
        Returns:
            向量或向量数组
        """
        if isinstance(text, str):
            return self.model.encode(text, convert_to_numpy=True)
        else:
            return self.embed_batch(text)
            
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """
        批量使用 sentence-transformers 将文本转换为向量
        
        Args:
            texts: 文本列表
            
        Returns:
            向量数组
        """
        return self.model.encode(texts, convert_to_numpy=True)


def get_embedding() -> BaseEmbedding:
    """
    根据配置获取 embedding 实例
    
    Returns:
        Embedding 实例
    """
    provider = config.get("embedding_provider", "local").lower()
    
    if provider == "openai":
        return OpenAIEmbedding()
    elif provider == "qwen":
        return QwenEmbedding()
    elif provider == "local":
        try:
            return SentenceTransformerEmbedding()
        except RuntimeError:
            print("Warning: sentence-transformers not available, falling back to mock embedding")
            return MockEmbedding()
    else:
        print(f"Warning: Unknown embedding provider '{provider}', using mock embedding")
        return MockEmbedding()


if __name__ == "__main__":
    """测试 embedding"""
    print("=== Embedding 测试 ===\n")
    
    # 测试 Mock Embedding
    print("1. 测试 Mock Embedding")
    mock_emb = MockEmbedding()
    vec1 = mock_emb.embed("测试文本1")
    vec2 = mock_emb.embed("测试文本1")
    vec3 = mock_emb.embed("测试文本2")
    
    print(f"   向量维度: {vec1.shape}")
    print(f"   相同文本的向量是否相同: {np.allclose(vec1, vec2)}")
    print(f"   不同文本的向量是否不同: {not np.allclose(vec1, vec3)}")
    
    # 测试批量 embedding
    texts = ["文本1", "文本2", "文本3"]
    vecs = mock_emb.embed_batch(texts)
    print(f"   批量 embedding 结果形状: {vecs.shape}")
    
    # 测试配置的 embedding
    print("\n2. 测试配置的 Embedding")
    try:
        emb = get_embedding()
        print(f"   Embedding 类型: {type(emb).__name__}")
        print(f"   模型名称: {emb.model_name}")
        print(f"   向量维度: {emb.embedding_dim}")
        
        # 测试 embedding
        test_text = "测试文本"
        vec = emb.embed(test_text)
        print(f"   向量形状: {vec.shape}")
        
    except Exception as e:
        print(f"   错误: {str(e)}")
    
    print("\n=== 测试完成 ===")
