# M1: 提示词工程实现 NL2SQL

## 模块目标
使用提示词工程让 LLM 将自然语言转换为 SQL 查询语句。

## 关键功能点
- ✅ 扩展 State 结构 (添加 candidate_sql 字段)
- ✅ 创建 LLM Client 封装 (支持 DeepSeek/Qwen/OpenAI)
- ✅ 设计 NL2SQL Prompt 模板 (包含 Few-shot 示例)
- ✅ 实现 SQL 生成节点 (generate_sql_node)
- ✅ 图结构: `parse_intent → generate_sql → echo → END`

## 新增内容 (相比 M0)
- `graphs/state.py`: 新增 `candidate_sql` 和 `sql_generated_at` 字段
- `graphs/nodes/generate_sql.py`: SQL 生成节点实现
- `tools/llm_client.py`: LLM 客户端封装,支持多提供商
- `prompts/nl2sql.txt`: NL2SQL Prompt 模板,包含 5 个 Few-shot 示例
- `tests/test_m1_acceptance.py`: M1 验收测试 (10 个测试用例)

## 快速开始

### 1. 切换到 M1 分支
```bash
git checkout 01-prompt-nl2sql
```

### 2. 配置 API Key (必需)
```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件,填入你的 API Key
# 推荐使用 DeepSeek (国内访问快,价格低)
```

**.env 配置示例**:
```bash
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**获取 API Key**:
- **DeepSeek** (推荐): https://platform.deepseek.com/ - ¥1/百万 tokens
- **Qwen**: https://dashscope.aliyun.com/ - ¥0.3-40/百万 tokens
- **OpenAI**: https://platform.openai.com/ - $30/百万 tokens (需科学上网)

详见: [docs/LLM_CONFIG_GUIDE.md](docs/LLM_CONFIG_GUIDE.md)

### 3. 运行测试

**测试 LLM Client**:
```bash
python tools/llm_client.py
```

**测试 SQL 生成节点**:
```bash
python graphs/nodes/generate_sql.py
```

**运行完整图**:
```bash
python graphs/base_graph.py
```

**运行 M1 验收测试**:
```bash
python tests/test_m1_acceptance.py
```

## 验收标准
10条单表查询的 Exact Match ≥ 70%

### 测试用例示例
1. 查询所有客户
2. 查询来自北京的客户
3. 统计每个城市的客户数量
4. 查询销售额最高的前10个客户
5. 统计总订单数
6. 查询订单金额大于1000的订单
7. 查询产品价格
8. 按价格降序排列产品
9. 统计每个分类的产品数量
10. 查询价格在100到500之间的产品

### 预期输出
```
==================================================
Starting NL2SQL Graph (M1 - Prompt Engineering)
==================================================

=== Parse Intent Node ===
Question: 查询所有客户
Intent: {...}

=== Generate SQL Node ===
Question: 查询所有客户

LLM Response:
SELECT * FROM customers;

Extracted SQL:
SELECT * FROM customers;

=== Echo Node ===
Session ID: xxx
Question: 查询所有客户
Generated SQL:
  SELECT * FROM customers;

==================================================

SQL Generated: ✓
```

## 核心实现

### 1. LLM Client (`tools/llm_client.py`)
```python
from tools.llm_client import llm_client

# 简单调用
response = llm_client.chat(
    prompt="将这句话翻译成SQL: 查询所有用户",
    system_message="你是一个SQL专家"
)
```

特点:
- 统一接口,支持 DeepSeek/Qwen/OpenAI
- 自动从配置读取 API Key 和模型
- 切换提供商只需修改 `.env` 文件

### 2. Prompt 模板 (`prompts/nl2sql.txt`)
包含:
- 任务描述
- Schema 占位符 (M3 会填入真实 Schema)
- 5 个 Few-shot 示例 (简单查询、条件查询、聚合查询、排序查询、JOIN查询)
- 明确的输出要求

### 3. SQL 生成节点 (`graphs/nodes/generate_sql.py`)
```python
def generate_sql_node(state: NL2SQLState) -> NL2SQLState:
    # 1. 加载 Prompt 模板
    # 2. 填充模板 (question + schema)
    # 3. 调用 LLM
    # 4. 提取 SQL
    # 5. 返回更新后的 State
```

特点:
- 自动处理多种响应格式 (with/without markdown)
- 确保 SQL 以分号结尾
- 完整的错误处理

## 技术亮点

### 1. Few-shot Learning
通过 5 个示例教会 LLM 如何生成不同类型的 SQL:
- SELECT *: 简单查询
- WHERE: 条件过滤
- GROUP BY + COUNT: 聚合统计
- ORDER BY + LIMIT: 排序和限制
- JOIN: 多表关联

### 2. 提示词工程最佳实践
- 明确任务描述
- 提供清晰的输入输出格式
- 使用 Few-shot 示例
- 给出具体要求和约束

### 3. 可扩展设计
- Prompt 模板独立文件,易于调优
- LLM Client 抽象,易于切换模型
- 节点独立实现,易于测试和替换

## 限制与改进方向

### 当前限制
- ❌ 没有真实数据库 Schema (M3 会解决)
- ❌ 没有 SQL 校验 (M4 会解决)
- ❌ 没有执行能力 (M2 会解决)
- ❌ 不支持复杂多表 JOIN (M8 会增强)
- ❌ 不理解行业黑话 (M6 会使用 RAG 解决)

### 改进方向
- M2: 添加数据库执行能力
- M3: 注入真实 Schema,减少幻觉
- M4: 添加 SQL 校验和修复
- M6: 使用 RAG 增强语义理解
- M8: 优化多表 JOIN 生成

## 常见问题

**Q: API Key 配置错误怎么办?**
A:
1. 检查 `.env` 文件中的 API Key 是否正确
2. 运行 `python configs/config.py` 检查配置加载
3. 确保 `LLM_PROVIDER` 与 API Key 匹配

**Q: 生成的 SQL 质量不高?**
A:
1. 尝试使用更强大的模型 (如 qwen-max, gpt-4)
2. 优化 `prompts/nl2sql.txt` 中的提示词
3. 添加更多 Few-shot 示例
4. M3 引入 Schema 后会显著提升

**Q: 测试失败率高?**
A:
M1 阶段没有真实 Schema,LLM 需要猜测表名和列名,因此可能与预期不完全一致。这是正常的,M3 引入 Schema 后会改善。

**Q: 如何切换到其他 LLM?**
A: 修改 `.env` 文件:
```bash
# 切换到 Qwen
LLM_PROVIDER=qwen
QWEN_API_KEY=sk-xxx

# 切换到 OpenAI
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-xxx
```

## 下一步
- **M2 (02-func-call-db)**: 添加数据库执行能力,让 SQL 真正运行起来
- **M3 (03-schema-ingestion)**: 引入 Schema,大幅提升 SQL 生成质量
- **M4 (04-sql-guardrail)**: 添加 SQL 校验和自动修复

## 许可证
MIT License
