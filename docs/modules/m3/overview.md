# M3: Schema 感知

::: tip 学习目标
通过本模块，你将学会：
- ✅ 从数据库动态抽取 Schema（表结构 + 列定义）
- ✅ 将 Schema 注入 LangGraph 状态并在节点间传递
- ✅ 动态拼装 Prompt，让 LLM 只使用真实存在的表和列
- ✅ 检测 LLM 生成 SQL 中的"幻觉字段"
:::

## 模块概述

**M3 模块** 解决的核心问题是 **Schema 幻觉**——LLM 生成的 SQL 引用了不存在的表名或列名。

### 为什么需要 Schema 感知？

M1/M2 阶段，Schema 是**硬编码**在 prompt 中的：

❌ **硬编码 Schema**
```
prompt 中写死:
  customers 表有 name, email, country, city, age, status, total_spent

如果数据库加了新列（如 phone），prompt 不会自动更新
→ LLM 不知道 phone 列的存在
→ 用户问"查询客户手机号"时，LLM 可能幻觉出 mobile 列
```

✅ **动态 Schema**
```
运行时从数据库抽取:
  schema_loader_node → PRAGMA table_info → state["schema"]
  generate_sql_node → state["schema"] → prompt.format(schema=...)

数据库加了 phone 列后，下次查询自动感知
→ LLM 知道 phone 列存在
→ 生成正确的 SQL
```

### M3 要解决什么问题？

✅ **动态 Schema 抽取**
- 从 SQLite 的 `PRAGMA table_info` 读取真实表结构
- 过滤系统表（`sqlite_sequence` 等）
- 格式化为 Markdown 表格，便于 LLM 理解

✅ **Schema 注入 Prompt**
- prompt 模板使用 `{schema}` 占位符
- `generate_sql_node` 从 `state["schema"]` 读取并填入
- 数据库变更后无需修改 prompt 文件

✅ **幻觉检测**
- 提取 SQL 中的所有标识符（表名、列名）
- 与数据库真实标识符比对
- 统计幻觉次数，作为验收指标

## 核心概念

### Schema 幻觉

当 LLM 生成的 SQL 引用了数据库中不存在的表名或列名时，就产生了"幻觉"：

```sql
-- 真实列名是 total_spent，LLM 幻觉成了 sales
SELECT * FROM customers ORDER BY sales DESC;

-- 真实列名是 name，LLM 幻觉成了 username
SELECT username FROM users;
```

### 动态 vs 静态 Schema

| 维度 | M2（静态） | M3（动态） |
|------|-----------|-----------|
| Schema 来源 | prompt 文件中硬编码 | 运行时从数据库读取 |
| 数据库变更 | 需要手动更新 prompt | 自动感知 |
| 幻觉风险 | 高（Schema 可能过时） | 低（始终与数据库同步） |
| Prompt 维护 | 每次改库都要改 prompt | 只需维护 few-shot 示例 |

## 项目结构变化

### M2 → M3 新增文件

```
rookie-nl2sql/
├── graphs/
│   ├── state.py                    # ✏️ 修改：添加 schema 字段
│   ├── base_graph.py               # ✏️ 修改：添加 schema_loader 节点
│   └── nodes/
│       ├── __init__.py             # ✏️ 修改：导出 schema_loader_node
│       ├── generate_sql.py         # ✏️ 修改：从 state 读取 schema
│       ├── execute_sql.py
│       └── schema_loader.py        # 🆕 新增：Schema 加载节点
├── tools/
│   ├── __init__.py                 # ✏️ 修改：导出 get_full_schema
│   └── db.py                       # ✏️ 修改：添加 get_full_schema()
├── prompts/
│   └── nl2sql.txt                 # ✏️ 修改：{schema} 占位符替代硬编码
├── tests/
│   ├── test_m0_acceptance.py
│   ├── test_m1_acceptance.py
│   ├── test_m2_acceptance.py
│   └── test_m3_acceptance.py      # 🆕 新增：M3 验收测试
└── docs/
    └── modules/
        ├── m0/
        ├── m1/
        ├── m2/
        └── m3/                     # 🆕 新增：M3 模块文档
```

### State 结构变化

```python
# M2 State
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]
    execution: Optional[Dict[str, Any]]

# M3 State（新增字段）
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]
    execution: Optional[Dict[str, Any]]
    schema: Optional[str]  # 🆕 新增：动态 Schema 文本
```

### 图结构变化

```
M2: parse_intent → generate_sql → execute_sql → echo → END
M3: parse_intent → schema_loader → generate_sql → execute_sql → echo → END
                       ↑ 新增
```

## 核心实现

### 1. Schema 抽取 (`tools/db.py`)

```python
def get_full_schema() -> str:
    """从数据库动态抽取完整 Schema，格式化为 Markdown 表格"""
    tables = get_table_names()
    tables = [t for t in tables if not t.startswith("sqlite_")]

    lines = []
    for table in tables:
        schema = get_table_schema(table)
        lines.append(f"### {table} 表")
        lines.append("| 列名 | 类型 | 说明 |")
        lines.append("|------|------|------|")
        for col in schema["columns"]:
            pk = " (主键)" if col["primary_key"] else ""
            lines.append(f"| {col['name']} | {col['type']}{pk} | |")

    return "\n".join(lines)
```

### 2. Schema 加载节点 (`graphs/nodes/schema_loader.py`)

```python
def schema_loader_node(state: NL2SQLState) -> NL2SQLState:
    """从数据库抽取 Schema 并写入 state"""
    schema_text = get_full_schema()
    return {**state, "schema": schema_text}
```

### 3. Prompt 动态注入 (`graphs/nodes/generate_sql.py`)

```python
def generate_sql_node(state: NL2SQLState) -> NL2SQLState:
    schema = state.get("schema", "")
    prompt_template = load_prompt("nl2sql.txt")
    prompt = prompt_template.format(schema=schema, question=question)
    # ...
```

### 4. 幻觉检测 (`tests/test_m3_acceptance.py`)

```python
def check_hallucination(sql: str, valid_names: set) -> dict:
    """提取 SQL 中的标识符，与真实表/列名比对"""
    identifiers = extract_sql_identifiers(sql)
    hallucinated = identifiers - valid_names
    return {"has_hallucination": len(hallucinated) > 0, ...}
```

## 验收标准

M3 验收标准：**幻觉字段 ≤ 1 次**（10 条测试中最多 1 次引用不存在的表或列）

### 运行测试

```bash
python tests/test_m3_acceptance.py
```

### 测试结构

| Part | 内容 | 是否需要 LLM |
|------|------|-------------|
| Part 1 | Schema 加载测试（9 项检查） | ❌ 不需要 |
| Part 2 | 幻觉检测机制测试（6 条） | ❌ 不需要 |
| Part 3 | 完整图流程幻觉测试（10 条） | ✅ 需要 API Key |

## 快速开始

```bash
# 独立测试 Schema 加载
python graphs/nodes/schema_loader.py

# 独立测试数据库 Schema 抽取
python tools/db.py

# 运行完整 M3 验收测试
python tests/test_m3_acceptance.py

# 运行完整图
python graphs/base_graph.py
```

## 功能对比

| 功能 | M2 | M3 |
|------|-----|-----|
| Schema 来源 | 硬编码在 prompt | 动态从数据库抽取 |
| 数据库变更感知 | ❌ 需手动更新 | ✅ 自动感知 |
| 幻觉检测 | ❌ 无 | ✅ 自动检测 |
| Prompt 维护成本 | 高 | 低 |

## 下一步

- 👉 [M3 实践任务](./tasks.md)
- 👉 [M4: SQL 校验与自修复](/modules/m4/overview.md)
