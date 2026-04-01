# M6: RAG 行业黑话理解

## 模块目标

M6 模块通过 RAG (Retrieval-Augmented Generation) 技术增强 NL2SQL 系统，使其能够理解行业黑话并利用历史 SQL 经验。主要目标是：

1. **构建行业术语映射表**：将电商、金融等行业的专业术语映射到标准数据库术语和 SQL 模式
2. **构建 QA 对应集**：收集历史问题和对应的 SQL 模板，形成知识库
3. **向量化存储**：使用 FAISS 构建向量索引，支持高效的相似度搜索
4. **检索增强生成**：在生成 SQL 前检索相关的术语和模板，注入到 LLM 提示词中
5. **提升准确率**：在黑话数据集上，生成正确率提升 ≥ 15%

## 核心概念

### 什么是 RAG？

RAG (Retrieval-Augmented Generation) 是一种结合检索和生成的技术：

1. **检索阶段**：根据用户问题，从知识库中检索相关的术语和 SQL 模板
2. **生成阶段**：将检索到的信息作为上下文，帮助 LLM 生成更准确的 SQL

### 为什么需要 RAG？

- **行业黑话理解**：LLM 可能不理解"铁粉"、"GMV"、"DAU"等行业术语
- **历史经验复用**：避免重复造轮子，利用已有的 SQL 模板
- **提升准确率**：通过提供相关示例，引导 LLM 生成正确的 SQL

## 架构设计

### 工作流程

```
用户问题
    ↓
RAG 检索节点
    ↓
检索相关术语 (Top 3)
检索相关 QA 对 (Top 3)
    ↓
格式化为 RAG 证据
    ↓
SQL 生成节点 (带 RAG 证据)
    ↓
生成 SQL
```

### 数据流

```
data/jargon_knowledge_base.py
    ↓
tools/init_vector_store.py (初始化)
    ↓
data/jargon_vectors_terms.index (FAISS 索引)
data/jargon_vectors_qa.index (FAISS 索引)
    ↓
graphs/nodes/rag_retrieval.py (检索)
    ↓
graphs/nodes/generate_sql.py (生成)
```

## 核心组件

### 1. 行业知识库 (`data/jargon_knowledge_base.py`)

#### 行业术语映射表 (INDUSTRY_TERMS)

包含 20 个行业术语，涵盖电商、金融、通用领域：

**电商行业黑话**：
- GMV (商品交易总额)
- DAU (日活跃用户数)
- MAU (月活跃用户数)
- ARPU (每用户平均收入)
- 转化率
- 复购率
- 客单价
- 留存率
- 流失率
- LTV (客户终身价值)
- 铁粉 (高价值忠诚客户)
- 核心用户

**金融行业黑话**：
- 坏账率
- 逾期率
- 杠杆率

**通用黑话**：
- Top N
- 同比
- 环比
- YoY
- MoM

每个术语包含：
- `standard_term`: 标准术语
- `sql_pattern`: SQL 模式
- `description`: 描述
- `related_tables`: 相关表
- `related_columns`: 相关列

#### QA 对应集 (QA_PAIRS)

包含 41 个历史问题和 SQL 模板，涵盖不同难度级别：

- **Easy**: 简单查询（单表、简单条件）
- **Medium**: 中等查询（聚合、排序、分组）
- **Hard**: 复杂查询（多表 JOIN、子查询、CASE WHEN）

每个 QA 对包含：
- `question`: 自然语言问题
- `sql`: 对应的 SQL 语句
- `domain`: 领域（ecommerce/finance）
- `key_terms`: 关键术语
- `difficulty`: 难度

#### 测试数据集 (JARGON_TEST_DATASET)

包含 32 个黑话测试用例，用于验收测试：

- 包含行业黑话的查询（如"查询 GMV"、"统计铁粉"）
- 涵盖不同难度级别
- 验证 RAG 的效果

### 2. 文本嵌入 (`tools/embedding.py`)

#### 支持的嵌入模型

**QwenEmbedding** (推荐)：
- 使用阿里云通义千问 API
- 性价比高，国内访问快
- 自动检测向量维度

**OpenAIEmbedding**：
- 使用 OpenAI text-embedding-ada-002 模型
- 需要 API Key
- 向量维度：1536

**BaseEmbedding**：
- 基类，可扩展支持本地模型

#### 使用方法

```python
from tools.embedding import get_embedding

# 获取嵌入实例
embedding_model = get_embedding()

# 生成向量
vector = embedding_model.embed("查询上个月的 GMV")
print(f"向量维度: {len(vector)}")
```

### 3. 向量存储 (`tools/vector_store.py`)

#### JargonVectorStore 类

基于 FAISS 的向量存储，支持：

- **术语存储**：存储行业术语的向量
- **QA 对存储**：存储历史问题和 SQL 的向量
- **相似度搜索**：快速检索最相关的术语和 QA 对
- **持久化**：保存到磁盘，下次启动时加载

#### 核心方法

```python
# 初始化
store = JargonVectorStore(embedding_dim=1024)

# 添加术语
store.add_term("GMV", vector, metadata={
    "standard_term": "商品交易总额",
    "sql_pattern": "SUM(quantity * price)",
    "description": "Gross Merchandise Value",
    "related_tables": ["orders"],
    "related_columns": ["quantity", "price"]
})

# 添加 QA 对
store.add_qa_pair("查询上个月的 GMV", vector, sql="SELECT ...", metadata={
    "domain": "ecommerce",
    "key_terms": ["GMV", "上个月"],
    "difficulty": "medium"
})

# 搜索相关术语
terms = store.search_terms(query_vector, k=3)

# 搜索相关 QA 对
qa_pairs = store.search_qa_pairs(query_vector, k=3)

# 保存到磁盘
store.save("data/jargon_vectors")

# 从磁盘加载
store.load("data/jargon_vectors")
```

### 4. RAG 检索器 (`tools/rag_retriever.py`)

#### RAGRetriever 类

封装 RAG 检索逻辑：

- **retrieve()**: 检索相关术语和 QA 对
- **format_retrieval_for_prompt()**: 格式化为 LLM prompt
- **extract_key_terms()**: 提取关键术语
- **get_sql_hints()**: 获取 SQL 提示

#### 使用方法

```python
from tools.rag_retriever import RAGRetriever

# 创建检索器
retriever = RAGRetriever(store_path="data/jargon_vectors")

# 检索
result = retriever.retrieve(
    question="查询上个月的 GMV",
    top_k_terms=3,
    top_k_qa=3
)

# 格式化为 prompt
rag_section = retriever.format_retrieval_for_prompt(result)

# 提取关键术语
key_terms = retriever.extract_key_terms(question)

# 获取 SQL 提示
hints = retriever.get_sql_hints(question)
```

#### 检索结果格式

```python
{
    "question": "查询上个月的 GMV",
    "terms": [
        {
            "term": "GMV",
            "score": 0.85,
            "metadata": {
                "standard_term": "商品交易总额",
                "sql_pattern": "SUM(quantity * price)",
                "description": "Gross Merchandise Value",
                "related_tables": ["orders"],
                "related_columns": ["quantity", "price"]
            }
        },
        # ... 更多术语
    ],
    "qa_pairs": [
        {
            "question": "查询上个月的 GMV",
            "sql": "SELECT SUM(quantity * price) AS gmv FROM orders WHERE ...",
            "score": 0.92,
            "metadata": {
                "domain": "ecommerce",
                "key_terms": ["GMV", "上个月"],
                "difficulty": "medium"
            }
        },
        # ... 更多 QA 对
    ],
    "key_terms": ["GMV", "上个月"]
}
```

### 5. RAG 检索节点 (`graphs/nodes/rag_retrieval_node`)

#### 节点功能

在 LangGraph 工作流中，位于 `schema_loader` 和 `generate_sql` 之间：

```python
def rag_retrieval_node(state: NL2SQLState) -> NL2SQLState:
    # 1. 创建检索器
    retriever = RAGRetriever(store_path="data/jargon_vectors")
    
    # 2. 检索相关术语和 QA 对
    retrieval_result = retriever.retrieve(
        question,
        top_k_terms=3,
        top_k_qa=3
    )
    
    # 3. 提取关键术语
    key_terms = retriever.extract_key_terms(question)
    retrieval_result["key_terms"] = key_terms
    
    # 4. 将检索结果添加到状态
    return {
        **state,
        "rag_evidence": retrieval_result
    }
```

#### 输出示例

```
=== RAG Retrieval Node ===
Question: 查询上个月的 GMV

检索到 3 个相关术语
  - GMV (score: 0.8542)
  - DAU (score: 0.7231)
  - MAU (score: 0.6892)

检索到 3 个相关 SQL 模板
  - 查询上个月的 GMV (score: 0.9234)
  - 查询 2023 年上半年的 GMV (score: 0.8156)
  - 查询 2023 年全年的 GMV (score: 0.7802)

关键术语: GMV, 上个月, DAU, MAU
```

### 6. SQL 生成节点增强 (`graphs/nodes/generate_sql.py`)

#### 提示词模板更新

在 `prompts/nl2sql.txt` 中添加 RAG 证据占位符：

```python
# 原有占位符
{schema}
{question}

# 新增占位符
{rag_evidence}
```

#### 生成逻辑

```python
def generate_sql_node(state: NL2SQLState) -> NL2SQLState:
    question = state.get("question", "")
    schema = state.get("schema", "")
    rag_evidence = state.get("rag_evidence", {})
    
    # 格式化 RAG 证据
    rag_section = ""
    if rag_evidence:
        retriever = RAGRetriever()
        rag_section = retriever.format_retrieval_for_prompt(rag_evidence)
    
    # 格式化提示词
    prompt = prompt_template.format(
        schema=schema,
        rag_evidence=rag_section,
        question=question
    )
    
    # 调用 LLM 生成 SQL
    # ...
```

#### RAG 证据格式

```
## 相关行业术语

1. **GMV** (商品交易总额)
   - 描述: Gross Merchandise Value - 商品交易总额
   - SQL 模式: SUM(quantity * price)
   - 相关表: orders

2. **DAU** (日活跃用户数)
   - 描述: Daily Active Users - 日活跃用户数
   - SQL 模式: COUNT(DISTINCT user_id)
   - 相关表: users, user_activity

## 相似 SQL 模板

1. **问题**: 查询上个月的 GMV
   **SQL**:
   ```sql
   SELECT SUM(quantity * price) AS gmv FROM orders WHERE order_date >= date('now', 'start of month', '-1 month') AND order_date < date('now', 'start of month')
   ```
   **难度**: medium
```

## 初始化流程

### 首次运行

1. **配置环境变量**：
```bash
cp .env.example .env
# 编辑 .env 文件，配置 LLM 提供商和 API Key
```

2. **初始化向量存储**：
```bash
python tools/init_vector_store.py
```

输出示例：
```
=== 初始化 RAG 向量存储 ===

加载嵌入模型: Qwen (text-embedding-v3)
向量维度: 1024

加载行业术语: 20 个
加载 QA 对应集: 41 个

向量化术语...
  - GMV: 向量化完成
  - DAU: 向量化完成
  - ...

向量化 QA 对...
  - 查询上个月的 GMV: 向量化完成
  - 统计每天的订单数量: 向量化完成
  - ...

构建 FAISS 索引...
  - 术语索引: 完成 (20 个向量)
  - QA 对索引: 完成 (41 个向量)

保存向量存储...
  - 保存到: data/jargon_vectors_terms.index
  - 保存到: data/jargon_vectors_terms.pkl
  - 保存到: data/jargon_vectors_qa.index
  - 保存到: data/jargon_vectors_qa.pkl

✅ 向量存储初始化完成！
```

### 更新知识库

当需要添加新的术语或 QA 对时：

1. **编辑 `data/jargon_knowledge_base.py`**：
   - 在 `INDUSTRY_TERMS` 中添加新术语
   - 在 `QA_PAIRS` 中添加新 QA 对

2. **重新初始化向量存储**：
```bash
python tools/init_vector_store.py
```

## 验收测试

### 测试文件

`tests/test_m6_acceptance.py`：完整的 M6 模块验收测试

### 测试覆盖

1. **Part 1**: 向量存储初始化
   - 测试术语向量化
   - 测试 QA 对向量化
   - 测试 FAISS 索引构建
   - 测试持久化保存和加载

2. **Part 2**: 文本嵌入
   - 测试 Qwen 嵌入
   - 测试向量维度匹配
   - 测试嵌入错误处理

3. **Part 3**: RAG 检索
   - 测试术语检索
   - 测试 QA 对检索
   - 测试相似度排序
   - 测试 k 参数边界情况

4. **Part 4**: RAG 节点集成
   - 测试节点在图中的执行
   - 测试状态传递
   - 测试 RAG 证据格式

5. **Part 5**: SQL 生成增强
   - 测试提示词格式化
   - 测试 RAG 证据注入
   - 测试 SQL 生成质量

6. **Part 6**: 端到端测试
   - 测试完整 RAG 流程
   - 测试黑话查询
   - 测试准确率提升

### 运行测试

```bash
python tests/test_m6_acceptance.py
```

### 验收标准

在黑话数据集上，生成正确率提升 ≥ 15%。

## 对比测试

### M5 vs M6 对比

`tests/compare_m5_m6_with_db.py`：对比 M5 (无 RAG) 和 M6 (有 RAG) 的效果

### 测试方法

1. **运行 M5 模式**（不使用 RAG）：
```python
from graphs.base_graph import run_query

result = run_query(question, enable_rag=False)
```

2. **运行 M6 模式**（使用 RAG）：
```python
from graphs.base_graph import run_query

result = run_query(question, enable_rag=True)
```

3. **评估 SQL 质量**：
   - SQL 是否生成
   - SQL 是否执行成功
   - 结果是否合理
   - 语义是否匹配

4. **计算提升率**：
   - M5 通过率 vs M6 通过率
   - M5 平均得分 vs M6 平均得分
   - 验证是否达到 ≥15% 的提升

### 运行对比测试

```bash
python tests/compare_m5_m6_with_db.py
```

### 预期结果

```
==================================================
M5 vs M6 对比测试（使用真实数据库执行验证）
==================================================

测试用例数量: 32

运行 M5 模式测试（不使用 RAG）
...

运行 M6 模式测试（使用 RAG）
...

==================================================
结果对比分析
==================================================

平均得分:
  M5 (无 RAG): 0.650
  M6 (有 RAG): 0.780
  提升: +20.00%

通过率:
  M5 (无 RAG): 20/32 (62.5%)
  M6 (有 RAG): 26/32 (81.3%)
  提升: +30.08%

==================================================
验收标准检查
==================================================

要求: 在黑话数据集上，生成正确率提升 ≥ 15%
实际: 通过率提升 30.08%

✅ 验收通过! 提升了 30.08% (≥15%)
```

## 常见问题

### Q1: 为什么需要初始化向量存储？

A: 向量存储需要将行业术语和 QA 对向量化并构建 FAISS 索引。这个过程只需要执行一次，之后可以重复使用。如果修改了 `jargon_knowledge_base.py`，需要重新初始化。

### Q2: RAG 检索会影响性能吗？

A: 影响很小。FAISS 是高效的向量搜索引擎，检索时间通常在毫秒级别。主要的性能瓶颈仍然是 LLM 调用。

### Q3: 如何选择合适的 k 值？

A: k 值表示检索的术语和 QA 对数量。建议：
- `top_k_terms=3`: 检索最相关的 3 个术语
- `top_k_qa=3`: 检索最相关的 3 个 QA 对

值过大会引入噪声，值过小可能遗漏相关信息。

### Q4: RAG 证据如何影响 SQL 生成？

A: RAG 证据作为上下文信息注入到提示词中，帮助 LLM：
- 理解行业黑话的含义
- 参考 SQL 模板的写法
- 避免生成错误的 SQL

### Q5: 如何评估 RAG 的效果？

A: 通过对比测试：
1. 在黑话数据集上运行 M5（无 RAG）
2. 在相同数据集上运行 M6（有 RAG）
3. 对比两者的准确率和通过率
4. 验证是否达到 ≥15% 的提升

### Q6: 支持哪些嵌入模型？

A: 支持 Qwen (通义千问)、OpenAI 和本地嵌入模型。通过 `.env` 文件中的 `LLM_PROVIDER` 配置选择。

### Q7: 如何添加新的行业术语？

A: 编辑 `data/jargon_knowledge_base.py`，在 `INDUSTRY_TERMS` 中添加新术语，然后运行 `python tools/init_vector_store.py` 重新初始化向量存储。

### Q8: 向量存储文件可以删除吗？

A: 可以。删除后需要重新运行 `python tools/init_vector_store.py` 来重建向量存储。

## 最佳实践

### 1. 术语选择

- 选择高频使用的行业黑话
- 提供清晰的 SQL 模式
- 标注相关的表和列

### 2. QA 对构建

- 覆盖不同难度级别
- 包含常见查询模式
- 提供准确的 SQL 示例

### 3. 向量维度匹配

- 确保嵌入模型的向量维度与 FAISS 索引维度一致
- 使用 `embedding_model.embedding_dim` 获取实际维度

### 4. RAG 证据格式化

- 使用清晰的标题和结构
- 提供足够的上下文信息
- 避免信息过载

### 5. 测试覆盖

- 测试各种黑话查询
- 验证检索质量
- 评估 SQL 生成提升

## 技术细节

### FAISS 索引

- **术语索引**：`data/jargon_vectors_terms.index`
- **QA 对索引**：`data/jargon_vectors_qa.index`
- **元数据**：`.pkl` 文件存储元数据（术语描述、SQL 模板等）

### 向量相似度

- 使用余弦相似度（Cosine Similarity）
- 返回最相关的 k 个结果
- 每个结果包含相似度分数

### 错误处理

- 向量存储加载失败时使用空存储
- 嵌入 API 调用失败时返回默认维度
- 检索 k=0 时返回空列表

## 总结

M6 模块通过 RAG 技术显著提升了 NL2SQL 系统对行业黑话的理解能力，在黑话数据集上实现了 ≥15% 的准确率提升。核心优势包括：

1. ✅ 行业术语映射：20 个术语，涵盖电商/金融/通用领域
2. ✅ QA 对应集：41 个历史问题和 SQL 模板
3. ✅ 向量存储：基于 FAISS 的高效检索
4. ✅ 多模型支持：Qwen/OpenAI/本地嵌入模型
5. ✅ 无缝集成：通过 LangGraph 节点集成到工作流
6. ✅ 效果验证：完整的验收测试和对比测试

通过 M6 模块，系统能够更好地理解行业黑话，生成更准确的 SQL，提升用户体验。
