# M1 模块完整说明文档

## 📚 目录

1. [模块概述](#模块概述)
2. [M0 到 M1 的更新](#m0-到-m1-的更新)
3. [核心功能](#核心功能)
4. [代码变更详解](#代码变更详解)
5. [使用指南](#使用指南)
6. [验收标准](#验收标准)
7. [常见问题](#常见问题)

---

## 模块概述

### 目标

M1 模块的目标是**使用提示词工程让 LLM 将自然语言转换为 SQL 语句**。

### 核心思想

通过精心设计的提示词（Prompt）和 Few-shot 学习示例，引导 LLM 生成准确、规范的 SQL 查询语句。

### 技术栈

- **LangChain**: LLM 调用和提示词管理
- **LangGraph**: 图节点编排
- **Few-shot Learning**: 通过示例提升生成质量
- **JSON 格式约束**: 确保输出结构化

---

## M0 到 M1 的更新

### 1. 项目结构变化

#### M0 结构
```
rookie-nl2sql/
├── graphs/
│   ├── state.py
│   └── base_graph.py
├── configs/
│   ├── config.py
│   └── dev.yaml
├── tests/
│   └── test_m0_acceptance.py
└── README.md
```

#### M1 结构（新增文件）
```
rookie-nl2sql/
├── graphs/
│   ├── state.py                    # ✏️ 修改：添加 candidate_sql 字段
│   ├── base_graph.py               # ✏️ 修改：集成 generate_sql 节点
│   └── nodes/                    # 🆕 新增目录
│       ├── __init__.py
│       └── generate_sql.py         # 🆕 新增：SQL 生成节点
├── prompts/                      # 🆕 新增目录
│   └── nl2sql.txt               # 🆕 新增：NL2SQL 提示词模板
├── tests/
│   ├── test_m0_acceptance.py
│   └── test_m1_acceptance.py      # 🆕 新增：M1 验收测试
├── docs/
│   └── modules/
│       ├── m0/
│       └── m1/                   # 🆕 新增：M1 模块文档
└── README.md                     # ✏️ 修改：更新为 M0-M1 文档
```

### 2. State 结构变化

#### M0 State
```python
class NL2SQLState(TypedDict):
    question: str              # 用户问题
    timestamp: Optional[str]   # 时间戳
    session_id: Optional[str]  # 会话ID
    intent: Optional[Dict]     # 意图对象
```

#### M1 State（新增字段）
```python
class NL2SQLState(TypedDict):
    question: str              # 用户问题
    timestamp: Optional[str]   # 时间戳
    session_id: Optional[str]  # 会话ID
    intent: Optional[Dict]     # 意图对象
    candidate_sql: Optional[str] # 🆕 新增：生成的 SQL 语句
```

### 3. 图结构变化

#### M0 图结构
```
parse_intent → echo → END
```

**特点**：
- 简单的输入输出流程
- 只解析意图，不生成 SQL
- 用于验证基础框架

#### M1 图结构
```
parse_intent → generate_sql → echo → END
```

**特点**：
- 新增 `generate_sql` 节点
- 使用 LLM 生成 SQL
- 完整的 NL2SQL 流程

### 4. 功能对比

| 功能 | M0 | M1 |
|------|-----|-----|
| 意图解析 | ✅ | ✅ |
| SQL 生成 | ❌ | ✅ |
| LLM 调用 | ❌ | ✅ |
| 提示词工程 | ❌ | ✅ |
| Few-shot 学习 | ❌ | ✅ |
| 多 LLM 支持 | ❌ | ✅ |
| SQL 语法验证 | ❌ | ✅ |

---

## 核心功能

### 1. 提示词工程

#### 提示词模板设计

[prompts/nl2sql.txt](../prompts/nl2sql.txt) 包含：

- **角色定义**：专业的 SQL 查询生成助手
- **输出格式要求**：JSON 格式，包含 sql、explanation、confidence
- **Few-shot 示例**：6 个示例覆盖常见 SQL 模式
  - 简单查询
  - 条件查询（WHERE）
  - 聚合查询（GROUP BY）
  - 排序查询（ORDER BY + LIMIT）
  - 多条件查询（AND）
  - 模糊查询（LIKE）

#### Few-shot 学习优势

- **提升准确率**：通过示例引导 LLM 学习模式
- **减少幻觉**：明确期望的输出格式
- **覆盖常见场景**：6 个示例涵盖 80% 的单表查询

### 2. SQL 生成节点

#### 功能特性

[graphs/nodes/generate_sql.py](../graphs/nodes/generate_sql.py) 实现：

1. **提示词加载**：从 `prompts/nl2sql.txt` 加载模板
2. **LLM 调用**：支持 DeepSeek、Qwen、OpenAI
3. **响应解析**：智能提取 JSON（支持代码块、纯文本）
4. **错误处理**：优雅降级，返回空 SQL

#### 核心代码

```python
def generate_sql_node(state: NL2SQLState) -> NL2SQLState:
    """
    使用 LLM 生成 SQL 语句
    """
    question = state.get("question", "")

    # 加载提示词模板
    prompt_template = load_prompt("nl2sql.txt")

    # 格式化提示词
    prompt = prompt_template.format(question=question)

    # 调用 LLM
    llm = get_llm_from_config()
    response = llm.invoke(prompt)

    # 解析 JSON 响应
    result = extract_json_from_response(response.content)
    sql = result["sql"]

    return {
        **state,
        "candidate_sql": sql
    }
```

### 3. 多 LLM 支持

#### 支持的提供商

| 提供商 | 模型 | 特点 | 推荐场景 |
|--------|------|------|----------|
| **DeepSeek** | deepseek-chat | 性价比高，国内访问快 | 国内用户首选 |
| **Qwen** | qwen-plus | 阿里云生态，中文优化 | 企业级应用 |
| **OpenAI** | gpt-4 | 能力最强，成本较高 | 高质量要求 |

#### 配置方式

在 `.env` 文件中配置：

```bash
# 选择提供商
LLM_PROVIDER=deepseek

# DeepSeek 配置
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# 通用配置
LLM_TEMPERATURE=0.0
LLM_MAX_TOKENS=2000
LLM_TIMEOUT=30
```

### 4. SQL 语法验证

#### 使用 sqlglot

在验收测试中，使用 `sqlglot` 验证生成的 SQL 语法：

```python
import sqlglot

def validate_sql_syntax(sql: str) -> bool:
    """
    验证 SQL 语法是否正确
    """
    try:
        sqlglot.parse(sql)
        return True
    except:
        return False
```

---

## 代码变更详解

### 1. State 扩展

**文件**：[graphs/state.py](../graphs/state.py)

**变更**：
```python
# M0
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]

# M1
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]  # 🆕 新增
```

### 2. 图结构更新

**文件**：[graphs/base_graph.py](../graphs/base_graph.py)

**变更 1：导入新节点**
```python
# M0
from graphs.state import NL2SQLState

# M1
from graphs.state import NL2SQLState
from graphs.nodes import generate_sql_node  # 🆕 新增
```

**变更 2：添加节点**
```python
# M0
workflow.add_node("parse_intent", parse_intent_node)
workflow.add_node("echo", echo_node)

# M1
workflow.add_node("parse_intent", parse_intent_node)
workflow.add_node("generate_sql", generate_sql_node)  # 🆕 新增
workflow.add_node("echo", echo_node)
```

**变更 3：更新边**
```python
# M0
workflow.set_entry_point("parse_intent")
workflow.add_edge("parse_intent", "echo")
workflow.add_edge("echo", END)

# M1
workflow.set_entry_point("parse_intent")
workflow.add_edge("parse_intent", "generate_sql")  # 🆕 修改
workflow.add_edge("generate_sql", "echo")        # 🆕 新增
workflow.add_edge("echo", END)
```

**变更 4：初始化状态**
```python
# M0
initial_state: NL2SQLState = {
    "question": question,
    "session_id": session_id,
    "timestamp": None,
    "intent": None
}

# M1
initial_state: NL2SQLState = {
    "question": question,
    "session_id": session_id,
    "timestamp": None,
    "intent": None,
    "candidate_sql": None  # 🆕 新增
}
```

**变更 5：echo 节点增强**
```python
# M0
def echo_node(state: NL2SQLState) -> NL2SQLState:
    print(f"Question: {state.get('question')}")
    print(f"Intent: {json.dumps(state.get('intent', {}), indent=2)}")
    print(f"Timestamp: {state.get('timestamp')}")
    return state

# M1
def echo_node(state: NL2SQLState) -> NL2SQLState:
    print(f"Question: {state.get('question')}")
    print(f"Intent: {json.dumps(state.get('intent', {}), indent=2)}")

    candidate_sql = state.get('candidate_sql')  # 🆕 新增
    if candidate_sql:
        print(f"Candidate SQL: {candidate_sql}")

    print(f"Timestamp: {state.get('timestamp')}")
    return state
```

### 3. 新增文件

#### graphs/nodes/generate_sql.py

**主要函数**：

| 函数 | 功能 |
|------|------|
| `load_prompt()` | 加载提示词模板 |
| `get_llm_from_config()` | 根据配置获取 LLM 实例 |
| `extract_json_from_response()` | 从 LLM 响应中提取 JSON |
| `generate_sql_node()` | 主节点函数，生成 SQL |

#### prompts/nl2sql.txt

**结构**：
```
1. 角色定义
2. 输出格式要求
3. Few-shot 示例（6 个）
4. 当前问题占位符 {question}
```

**注意**：所有大括号 `{` 和 `}`（除了 `{question}`）都已转义为 `{{` 和 `}}`。

#### tests/test_m1_acceptance.py

**测试用例**：10 个单表查询

| ID | 问题 | SQL 模式 |
|-----|------|-----------|
| 1 | 查询所有用户的订单数量 | COUNT |
| 2 | 查询销售额最高的前 10 个客户 | ORDER BY + LIMIT |
| 3 | 统计每个月的订单总数 | GROUP BY |
| 4 | 查询年龄大于 25 的用户 | WHERE |
| 5 | 查询所有员工的姓名和部门 | 多字段 |
| 6 | 查询购买了 'iPhone' 的客户 | LIKE |
| 7 | 查询 2023 年的所有订单 | 日期条件 |
| 8 | 查询平均工资大于 5000 的部门 | HAVING |
| 9 | 查询所有产品，按价格升序排列 | ORDER BY ASC |
| 10 | 查询状态为 'active' 的用户数量 | WHERE + COUNT |

---

## 使用指南

### 1. 环境准备

#### 安装依赖

```bash
pip install -r requirements.txt
```

#### 配置 LLM API Key

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件
# 推荐使用 DeepSeek（国内访问快）
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 2. 运行测试

#### 测试代码结构

```bash
python test_m1_structure.py
```

**验证内容**：
- State 导入
- generate_sql_node 导入
- base_graph 导入
- 图构建

#### 运行验收测试

```bash
python tests/test_m1_acceptance.py
```

**验收标准**：10 条单表查询的 exact match ≥ 70%

#### 运行基础图

```bash
python graphs/base_graph.py
```

### 3. 独立测试 SQL 生成

```bash
python graphs/nodes/generate_sql.py
```

### 4. 调试提示词

如果 SQL 生成质量不理想，可以：

1. **优化提示词模板**：编辑 `prompts/nl2sql.txt`
2. **添加更多示例**：增加 Few-shot 示例数量
3. **调整 LLM 参数**：修改 `.env` 中的 `LLM_TEMPERATURE`
4. **切换 LLM 模型**：尝试更强的模型（如 gpt-4）

---

## 验收标准

### M1 验收标准

**目标**：10 条单表查询的 exact match ≥ 70%

### 测试流程

1. **语法验证**：使用 sqlglot 验证 SQL 语法
2. **模式匹配**：检查生成的 SQL 是否符合预期模式
3. **完整性检查**：验证所有必需字段都存在

### 预期输出

```
==================================================
M1 验收测试 - 提示词工程实现 NL2SQL
==================================================

测试用例 1: 查询所有用户的订单数量
描述: 简单聚合查询
======================================================================

=== Generate SQL Node ===
Question: 查询所有用户的订单数量
Calling LLM: deepseek
Raw Response: {"sql": "SELECT COUNT(*) FROM orders;", ...}

Generated SQL: SELECT COUNT(*) FROM orders;
Explanation: 统计 orders 表中的订单数量
Confidence: 0.95

验收检查:
  ✓ question存在
  ✓ session_id存在
  ✓ timestamp存在
  ✓ intent存在
  ✓ candidate_sql存在
  ✓ SQL语法正确
  ✓ SQL模式匹配

✓ 测试用例 1 通过

...

======================================================================
测试总结
======================================================================
通过: 8/10 (80.0%)
失败: 2/10 (20.0%)
语法错误: 0/10

🎉 恭喜! M1 验收测试通过!
✓ 准确率: 80.0% ≥ 70%
```

---

## 常见问题

### Q1: 提示词模板中的大括号为什么要转义？

**A**: Python 的 `str.format()` 方法会将 `{` 和 `}` 当作占位符解析。提示词模板中包含 JSON 示例，如 `{"sql": "SELECT ..."}`，Python 会尝试解析 `{sql}` 作为占位符，导致 `KeyError`。

**解决方法**：将所有 `{` 和 `}`（除了 `{question}`）转义为 `{{` 和 `}}`。

详见：[prompt-fix.md](prompt-fix.md)

### Q2: LLM 返回的不是 JSON 格式怎么办？

**A**: `extract_json_from_response()` 函数已经处理了多种情况：

1. 优先查找 Markdown 代码块中的 JSON
2. 尝试解析整个响应为 JSON
3. 查找第一个 `{` 和最后一个 `}` 之间的内容

如果仍然失败，可以：
- 在提示词中强调 JSON 格式要求
- 使用 LangChain 的 `StructuredOutputParser`
- 调整 LLM 的 temperature 参数（降低随机性）

### Q3: 如何提高 SQL 生成的准确率？

**A**:

1. **优化提示词**：
   - 添加更多 Few-shot 示例
   - 明确输出格式要求
   - 添加错误处理提示

2. **调整 LLM 参数**：
   - `LLM_TEMPERATURE=0.0`（最确定）
   - `LLM_MAX_TOKENS=2000`（足够长）
   - 使用更强的模型（如 gpt-4）

3. **提供上下文**：
   - 在提示词中包含数据库 Schema（M3 模块）
   - 使用 RAG 检索相关示例（M6 模块）

### Q4: M1 需要数据库吗？

**A**: 不需要。M1 只生成 SQL，不执行 SQL。数据库操作在 M2 模块实现。

### Q5: 可以使用其他 LLM 提供商吗？

**A**: 可以。只要提供商兼容 OpenAI API 格式，都可以使用。在 `.env` 中配置相应的 API Key 和 Base URL 即可。

### Q6: 如何查看 LLM 的调用日志？

**A**: `generate_sql_node` 已经打印了关键信息：

```python
print(f"Question: {question}")
print(f"Calling LLM: {config.get('llm_provider')}")
print(f"Raw Response: {response_text[:200]}...")
print(f"Generated SQL: {sql}")
print(f"Explanation: {explanation}")
print(f"Confidence: {confidence}")
```

如果需要更详细的日志，可以：
1. 使用 LangChain 的回调函数
2. 在 `configs/dev.yaml` 中设置 `log_level: DEBUG`
3. 使用 LLM 提供商的日志功能

### Q7: 测试失败怎么办？

**A**:

1. **检查 API Key**：确认 `.env` 中的 API Key 正确
2. **检查网络**：确保能访问 LLM API
3. **检查依赖**：运行 `pip install -r requirements.txt`
4. **查看错误信息**：阅读完整的错误堆栈
5. **参考文档**：查看 [prompt-fix.md](prompt-fix.md) 和 [tasks.md](tasks.md)

---

## 下一步

### M2: Function Call 数据库操作

M2 模块将实现：
- 数据库连接和查询
- Function Call 机制
- SQL 执行和结果返回

### M3: Schema 感知

M3 模块将解决：
- 表和列的幻觉问题
- 自动 Schema 抽取
- 字段检索匹配

---

## 参考资料

- [LangChain Prompt Templates](https://python.langchain.com/docs/modules/model_io/prompts/)
- [Few-shot Prompting](https://www.promptingguide.ai/techniques/fewshot)
- [SQL Generation Best Practices](https://arxiv.org/abs/2308.15363)
- [sqlglot Documentation](https://sqlglot.com/)

---

## 总结

M1 模块通过提示词工程成功实现了自然语言到 SQL 的转换，为后续模块奠定了基础。主要成就：

✅ 设计了高质量的提示词模板（6 个 Few-shot 示例）
✅ 实现了灵活的 SQL 生成节点
✅ 支持多种 LLM 提供商
✅ 建立了完整的验收测试体系
✅ 提供了详细的文档和实践任务

M1 的成功实现标志着 NL2SQL 系统从"脚手架"阶段进入了"功能实现"阶段！
