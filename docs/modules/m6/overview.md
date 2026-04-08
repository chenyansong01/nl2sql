# M6: RAG 行业黑话增强

::: tip 学习目标
通过本模块，你将学会：
- ✅ 构建行业术语映射表与 QA 对应集
- ✅ 使用 FAISS 进行向量化存储
- ✅ 实现文本向量化（Embedding）
- ✅ 实现 RAG 检索模块
- ✅ 在生成 SQL 前检索关联模板增强提示词
- ✅ 验证黑话数据集上正确率提升 ≥ 15%
:::

## 模块概述

**M6 模块** 解决的核心问题是 **行业黑话理解**——让系统能够理解行业特定的术语和黑话，并利用历史 SQL 经验来提高生成准确率。

### 为什么需要 RAG 增强？

M5 虽然实现了安全的 SQL 执行，但在处理行业黑话时仍然存在问题：
- LLM 可能不理解行业特定的术语（如 GMV、DAU、ARPU 等）
- 缺乏历史 SQL 经验的参考
- 对于复杂的业务指标计算，生成的 SQL 可能不准确

### M6 RAG 架构

```
┌──────────────────────────────────────────────────────┐
│                   M6 RAG 层                       │
│  ┌────────────────────────────────────────────────┐  │
│  │  行业术语映射表                              │  │
│  │  GMV → SUM(quantity * unit_price)            │  │
│  │  DAU → COUNT(DISTINCT user_id)              │  │
│  │  ARPU → SUM(revenue) / COUNT(DISTINCT user_id)│  │
│  └────────────────────────────────────────────────┘  │
│                      ↓                            │
│  ┌────────────────────────────────────────────────┐  │
│  │  QA 对应集                                   │  │
│  │  问题 → SQL 模板                            │  │
│  │  "查询上个月的 GMV" → SELECT ...             │  │
│  └────────────────────────────────────────────────┘  │
│                      ↓                            │
│  ┌────────────────────────────────────────────────┐  │
│  │  向量化存储 (FAISS)                          │  │
│  │  术语向量 + QA 向量                          │  │
│  └────────────────────────────────────────────────┘  │
│                      ↓                            │
│  ┌────────────────────────────────────────────────┐  │
│  │  RAG 检索                                    │  │
│  │  查询 → 相关术语 + SQL 模板                  │  │
│  └────────────────────────────────────────────────┘  │
│                      ↓                            │
│  ┌────────────────────────────────────────────────┐  │
│  │  增强提示词                                  │  │
│  │  原始问题 + RAG 证据 → LLM                  │  │
│  └────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────┘
```

## 项目结构变化

### M5 → M6 新增/修改文件

```
rookie-nl2sql/
├── data/
│   └── jargon_knowledge_base.py    # 🆕 新增：行业术语映射表与 QA 对应集
├── tools/
│   ├── vector_store.py             # 🆕 新增：FAISS 向量存储
│   ├── embedding.py               # 🆕 新增：文本向量化
│   ├── rag_retriever.py           # 🆕 新增：RAG 检索器
│   ├── init_vector_store.py        # 🆕 新增：向量存储初始化
│   └── __init__.py               # ✏️ 修改：导出新模块
├── graphs/
│   ├── state.py                  # ✏️ 修改：添加 rag_evidence 字段
│   ├── base_graph.py             # ✏️ 修改：集成 rag_retrieval 节点
│   ├── nodes/
│   │   ├── rag_retrieval.py      # 🆕 新增：RAG 检索节点
│   │   ├── generate_sql.py        # ✏️ 修改：使用 RAG 证据增强提示词
│   │   └── __init__.py          # ✏️ 修改：导出 rag_retrieval_node
│   └── ...
├── tests/
│   ├── test_m6_acceptance.py      # 🆕 新增：M6 验收测试
│   └── compare_m5_m6.py          # 🆕 新增：M5 vs M6 对比测试
├── prompts/
│   └── nl2sql.txt                # ✏️ 修改：支持 RAG evidence
└── docs/modules/m6/              # 🆕 新增：M6 模块文档
```

## 核心实现

### 1. 行业术语映射表 (`data/jargon_knowledge_base.py`)

```python
INDUSTRY_TERMS = {
    "GMV": {
        "standard_term": "商品交易总额",
        "sql_pattern": "SUM(quantity * unit_price)",
        "description": "Gross Merchandise Value - 商品交易总额",
        "related_tables": ["orders", "order_items"],
        "related_columns": ["quantity", "unit_price"]
    },
    # ... 更多术语
}

QA_PAIRS = [
    {
        "question": "查询上个月的 GMV",
        "sql": "SELECT SUM(quantity * unit_price) AS gmv FROM orders WHERE ...",
        "domain": "ecommerce",
        "key_terms": ["GMV", "上个月"],
        "difficulty": "medium"
    },
    # ... 更多 QA 对
]
```

### 2. 向量存储 (`tools/vector_store.py`)

```python
class VectorStore:
    """使用 FAISS 存储和检索向量化的文本"""
    
    def add_documents(self, embeddings, documents, metadata):
        """添加文档到向量存储"""
        
    def search(self, query_embedding, k=5):
        """搜索最相似的文档"""

class JargonVectorStore:
    """行业黑话向量存储"""
    
    def add_term(self, term, definition, embedding, metadata):
        """添加行业术语"""
        
    def add_qa_pair(self, question, sql, embedding, metadata):
        """添加 QA 对"""
        
    def search_terms(self, query_embedding, k=3):
        """搜索相关的行业术语"""
        
    def search_qa_pairs(self, query_embedding, k=3):
        """搜索相关的 QA 对"""
```

### 3. 文本向量化 (`tools/embedding.py`)

```python
class BaseEmbedding:
    """Embedding 基类"""
    
    def embed(self, text):
        """将文本转换为向量"""
        
    def embed_batch(self, texts):
        """批量将文本转换为向量"""

class OpenAIEmbedding(BaseEmbedding):
    """OpenAI Embedding"""
    
class SentenceTransformerEmbedding(BaseEmbedding):
    """Sentence Transformer Embedding (本地模型)"""

class MockEmbedding(BaseEmbedding):
    """Mock Embedding（用于测试）"""
```

### 4. RAG 检索器 (`tools/rag_retriever.py`)

```python
class RAGRetriever:
    """RAG 检索器"""
    
    def retrieve(self, question, top_k_terms=3, top_k_qa=3):
        """检索与问题相关的行业术语和 SQL 模板"""
        
    def format_retrieval_for_prompt(self, retrieval_result):
        """将检索结果格式化为适合 LLM prompt 的文本"""
        
    def extract_key_terms(self, question):
        """从问题中提取关键术语"""
        
    def get_sql_hints(self, question):
        """获取 SQL 生成提示"""
```

### 5. RAG 检索节点 (`graphs/nodes/rag_retrieval.py`)

```python
def rag_retrieval_node(state: NL2SQLState) -> NL2SQLState:
    """
    RAG 检索节点 - 检索与问题相关的行业术语和 SQL 模板
    
    在生成 SQL 之前，使用 RAG 技术检索相关的行业术语和 SQL 模板，
    增强提示词，帮助 LLM 更好地理解行业黑话并生成正确的 SQL。
    """
    # 创建检索器
    retriever = RAGRetriever(store_path="data/jargon_vectors")
    
    # 检索相关的术语和 QA 对
    retrieval_result = retriever.retrieve(
        question,
        top_k_terms=3,
        top_k_qa=3
    )
    
    # 将检索结果添加到状态
    return {
        **state,
        "rag_evidence": retrieval_result
    }
```

### 6. 增强的 SQL 生成 (`graphs/nodes/generate_sql.py`)

```python
def generate_sql_node(state: NL2SQLState) -> NL2SQLState:
    """
    Generate SQL from natural language question using LLM.
    M6: Uses RAG retrieval to enhance prompt with industry terms and SQL templates.
    """
    question = state.get("question", "")
    schema = state.get("schema", "")
    rag_evidence = state.get("rag_evidence", {})
    
    # Build RAG evidence section
    rag_section = ""
    if rag_evidence:
        retriever = RAGRetriever()
        rag_section = retriever.format_retrieval_for_prompt(rag_evidence)
    
    # Format prompt with schema, RAG evidence, and question
    prompt = prompt_template.format(
        schema=schema,
        rag_evidence=rag_section,
        question=question
    )
    
    # Invoke LLM and generate SQL
    ...
```

## 验收标准

M6 验收标准：**在黑话数据集上，生成正确率提升 ≥ 15%**

### 运行测试

```bash
# 初始化向量存储
python tools/init_vector_store.py

# 运行 M6 验收测试
python tests/test_m6_acceptance.py

# 运行 M5 vs M6 对比测试
python tests/compare_m5_m6.py
```

### 测试结构

| Part | 内容 | 是否需要 LLM |
|------|------|-------------|
| Part 1 | 向量存储初始化 | ❌ 不需要 |
| Part 2 | Embedding 生成 | ❌ 不需要 |
| Part 3 | RAG 检索 | ❌ 不需要 |
| Part 4 | RAG 节点 | ❌ 不需要 |
| Part 5 | 黑话 SQL 生成 | ✅ 需要 API Key |
| Part 6 | 完整图流程 | ✅ 需要 API Key |

### 对比测试

对比测试会：
1. 使用 M5 模式（不使用 RAG）运行黑话数据集
2. 使用 M6 模式（使用 RAG）运行黑话数据集
3. 比较两种模式的 SQL 生成正确率
4. 验证提升是否 ≥ 15%

## 功能对比

| 功能 | M5 | M6 |
|------|-----|-----|
| SQL 安全校验 | ✅ | ✅ |
| 只读连接 | ✅ | ✅ |
| 行数限制 | ✅ | ✅ |
| 超时控制 | ✅ | ✅ |
| 执行日志 | ✅ | ✅ |
| 行业术语理解 | ❌ | ✅ |
| 历史经验利用 | ❌ | ✅ |
| RAG 检索 | ❌ | ✅ |
| 向量存储 | ❌ | ✅ |

## 使用示例

### 初始化向量存储

```python
from tools.init_vector_store import init_jargon_vector_store

# 初始化向量存储
store = init_jargon_vector_store("data/jargon_vectors")
```

### 使用 RAG 检索

```python
from tools.rag_retriever import RAGRetriever

# 创建检索器
retriever = RAGRetriever(store_path="data/jargon_vectors")

# 检索相关术语和 SQL 模板
result = retriever.retrieve("查询上个月的 GMV")

# 格式化为 prompt
formatted = retriever.format_retrieval_for_prompt(result)
print(formatted)
```

### 运行完整流程

```python
from graphs.base_graph import run_query

# 运行查询（自动使用 RAG）
result = run_query("查询上个月的 GMV")

# 查看检索结果
rag_evidence = result.get("rag_evidence", {})
print(f"关键术语: {rag_evidence.get('key_terms', [])}")
print(f"检索到的术语: {len(rag_evidence.get('terms', []))}")
print(f"检索到的 QA 对: {len(rag_evidence.get('qa_pairs', []))}")
```

## 下一步

- 👉 [M7: 问题规范化](/modules/m7/overview.md)
