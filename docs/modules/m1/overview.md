# M1: 提示词工程实现 NL2SQL

## 模块目标

让 LLM 通过精心设计的提示词（Prompt）将自然语言转换为 SQL 语句。

## 为什么需要提示词工程？

直接让 LLM 生成 SQL 存在以下问题：
- **格式不一致**：有时返回代码块，有时是纯文本
- **缺少上下文**：不知道数据库结构，容易产生幻觉
- **错误率高**：没有 Few-shot 示例，模型容易犯错

通过提示词工程，我们可以：
- 明确输入输出格式（JSON）
- 提供少样本示例（Few-shot）
- 引导模型遵循最佳实践

## 关键功能点

- ✅ 设计 `nl2sql.txt` 提示词模板
- ✅ 添加 Few-shot 示例（SELECT、WHERE、GROUP BY、ORDER BY）
- ✅ 实现 `generate_sql_node` 节点
- ✅ 扩展 State 结构，添加 `candidate_sql` 字段

## 验收标准

在 10 条单表查询测试用例中，exact match（精确匹配）≥ 70%

## 快速开始

### 1. 配置 LLM API Key

M1 阶段需要配置 LLM API Key：

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，选择一个 LLM 提供商
# 推荐使用 DeepSeek（国内访问快）
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

详细配置说明：[LLM_CONFIG_GUIDE.md](../../LLM_CONFIG_GUIDE.md)

### 2. 运行测试

```bash
# 运行 M1 验收测试
python tests/test_m1_acceptance.py
```

### 3. 预期输出

```
==================================================
M1 - NL2SQL Prompt Engineering Test
==================================================

测试用例 1: 查询所有用户的订单数量
=== Generate SQL Node ===
Question: 查询所有用户的订单数量
Generated SQL: SELECT COUNT(*) FROM orders;

Final State Keys: ['question', 'session_id', 'timestamp', 'intent', 'candidate_sql']
SQL Generated: ✓
SQL Valid: ✓
```

## 核心代码说明

### 1. 提示词模板 (`prompts/nl2sql.txt`)

```
你是一个专业的 SQL 查询生成助手。根据用户的自然语言问题，生成对应的 SQL 语句。

## 数据库表结构
{schema}

## 输出格式要求
请以 JSON 格式返回，包含以下字段：
```json
{
  "sql": "SELECT ...",
  "explanation": "简要说明 SQL 的作用",
  "confidence": 0.95
}
```

## 示例

### 示例 1: 简单查询
问题: 查询所有用户的姓名
```json
{
  "sql": "SELECT name FROM users",
  "explanation": "从 users 表中查询所有用户的 name 字段",
  "confidence": 0.95
}
```

### 示例 2: 条件查询
问题: 查询年龄大于 18 的用户
```json
{
  "sql": "SELECT * FROM users WHERE age > 18",
  "explanation": "查询 users 表中 age 大于 18 的所有记录",
  "confidence": 0.90
}
```

## 当前问题
{question}
```

### 2. State 扩展 (`graphs/state.py`)

```python
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]  # M1 新增：生成的 SQL 语句
```

### 3. SQL 生成节点 (`graphs/nodes/generate_sql.py`)

```python
def generate_sql_node(state: NL2SQLState) -> NL2SQLState:
    """
    使用 LLM 生成 SQL 语句
    """
    question = state.get("question", "")

    # 加载提示词模板
    prompt_template = load_prompt("nl2sql.txt")

    # 调用 LLM
    llm = get_llm_from_config()
    response = llm.invoke(prompt_template.format(question=question))

    # 解析 JSON 响应
    result = json.loads(response.content)
    sql = result["sql"]

    print(f"\n=== Generate SQL Node ===")
    print(f"Question: {question}")
    print(f"Generated SQL: {sql}")
    print(f"Explanation: {result['explanation']}")
    print(f"Confidence: {result['confidence']}")

    return {
        **state,
        "candidate_sql": sql
    }
```

### 4. 图结构更新 (`graphs/base_graph.py`)

```python
def build_graph() -> StateGraph:
    workflow = StateGraph(NL2SQLState)

    workflow.add_node("parse_intent", parse_intent_node)
    workflow.add_node("generate_sql", generate_sql_node)  # M1 新增
    workflow.add_node("echo", echo_node)

    workflow.set_entry_point("parse_intent")
    workflow.add_edge("parse_intent", "generate_sql")  # M1 更新
    workflow.add_edge("generate_sql", "echo")
    workflow.add_edge("echo", END)

    return workflow.compile()
```

## 图结构变化

### M0 结构
```
parse_intent → echo → END
```

### M1 结构
```
parse_intent → generate_sql → echo → END
```

## 实践任务

### 任务 1: 优化提示词模板

尝试改进 `prompts/nl2sql.txt`，提升 SQL 生成质量：
- 添加更多 Few-shot 示例
- 优化指令描述
- 添加错误处理提示

### 任务 2: 添加 SQL 验证

在生成 SQL 后，使用 `sqlglot` 进行语法验证：
```python
import sqlglot

def validate_sql(sql: str) -> bool:
    try:
        sqlglot.parse(sql)
        return True
    except:
        return False
```

### 任务 3: 对比不同 LLM

测试不同 LLM 提供商的 SQL 生成质量：
- DeepSeek
- Qwen
- OpenAI

记录准确率、响应时间、成本等指标。

## 常见问题

**Q: LLM 返回的不是 JSON 格式怎么办？**
A: 可以在提示词中强调格式要求，或使用 LangChain 的 `StructuredOutputParser`。

**Q: 生成的 SQL 包含不存在的表或列怎么办？**
A: M3 模块会引入 Schema 感知，解决这个问题。目前可以通过在提示词中提供表结构来缓解。

**Q: 如何提高 SQL 生成的准确率？**
A:
1. 添加更多 Few-shot 示例
2. 在提示词中提供数据库 Schema
3. 使用更强的 LLM 模型
4. 调整 temperature 参数（建议 0.0-0.3）

## 技术要点

### Few-shot Learning

通过提供示例，让 LLM 学习模式：

```
### 示例 1
输入: 查询所有用户
输出: SELECT * FROM users

### 示例 2
输入: 查询年龄大于 18 的用户
输出: SELECT * FROM users WHERE age > 18

### 当前问题
输入: {question}
输出:
```

### JSON 格式约束

要求 LLM 返回结构化 JSON，便于程序解析：

```python
from langchain.output_parsers import JsonOutputParser

parser = JsonOutputParser()
prompt = PromptTemplate(
    template="...\n\n{format_instructions}",
    input_variables=["question"],
    partial_variables={"format_instructions": parser.get_format_instructions()}
)
```

### Temperature 设置

- **0.0**: 最确定，适合 SQL 生成
- **0.3**: 有一定创造性，适合复杂查询
- **0.7+:** 太随机，不适合 SQL

## 下一步

- **M2 (02-func-call-db)**: 通过 Function Call 执行数据库查询
- **M3 (03-schema-ingestion)**: 引入数据库 Schema 感知

## 参考资料

- [LangChain Prompt Templates](https://python.langchain.com/docs/modules/model_io/prompts/)
- [Few-shot Prompting](https://www.promptingguide.ai/techniques/fewshot)
- [SQL Generation Best Practices](https://arxiv.org/abs/2308.15363)
