# M3 模块完整说明文档

## 目录

1. [模块概述](#模块概述)
2. [M2 到 M3 的更新](#m2-到-m3-的更新)
3. [核心功能](#核心功能)
4. [代码变更详解](#代码变更详解)
5. [使用指南](#使用指南)
6. [验收标准](#验收标准)
7. [常见问题](#常见问题)

---

## 模块概述

### 目标

M3 模块的目标是**让模型只使用真实存在的表与列**，消除 Schema 幻觉。

### 核心思想

M2 阶段，数据库 Schema 硬编码在 prompt 文件中。如果数据库结构变更（加表、加列），必须手动更新 prompt，否则 LLM 会基于过时的 Schema 生成引用不存在字段的 SQL。

M3 通过在图中新增 `schema_loader` 节点，在运行时从数据库动态抽取 Schema，注入到 state 中，再由 `generate_sql` 节点动态拼入 prompt。这样数据库任何变更都会自动反映在 LLM 的上下文中。

### 技术栈

- **SQLite PRAGMA**: 读取表结构信息
- **LangGraph**: 新增 schema_loader 节点
- **Python format string**: prompt 模板的 `{schema}` 占位符

---

## M2 到 M3 的更新

### 1. 项目结构变化

#### M3 新增/修改文件

```
rookie-nl2sql/
├── graphs/
│   ├── state.py                    # ✏️ 新增 schema 字段
│   ├── base_graph.py               # ✏️ 新增 schema_loader 节点
│   └── nodes/
│       ├── __init__.py             # ✏️ 导出 schema_loader_node
│       ├── generate_sql.py         # ✏️ 从 state 读取 schema
│       ├── execute_sql.py
│       └── schema_loader.py        # 🆕 Schema 加载节点
├── tools/
│   ├── __init__.py                 # ✏️ 导出 get_full_schema
│   └── db.py                       # ✏️ 新增 get_full_schema()
├── prompts/
│   └── nl2sql.txt                 # ✏️ {schema} 占位符
├── tests/
│   └── test_m3_acceptance.py      # 🆕 M3 验收测试
└── docs/
    └── modules/
        └── m3/                     # 🆕 M3 文档
```

### 2. State 结构变化

```python
# M3 新增字段
schema: Optional[str]  # 动态 Schema 文本（Markdown 格式）
```

### 3. 图结构变化

```
M2: parse_intent → generate_sql → execute_sql → echo → END
M3: parse_intent → schema_loader → generate_sql → execute_sql → echo → END
                       ↑ 新增
```

### 4. Prompt 模板变化

```
M2: 硬编码 Schema（5 张表的完整列定义写在 prompt 文件中）
M3: {schema} 占位符（运行时从数据库动态填充）
```

---

## 核心功能

### 1. Schema 抽取 (`tools/db.py`)

`get_full_schema()` 函数：
- 调用 `get_table_names()` 获取所有表名
- 过滤 `sqlite_` 开头的系统表
- 对每张表调用 `get_table_schema()` 获取列信息
- 格式化为 Markdown 表格

### 2. Schema 加载节点 (`graphs/nodes/schema_loader.py`)

```python
def schema_loader_node(state):
    schema_text = get_full_schema()
    return {**state, "schema": schema_text}
```

### 3. 动态 Prompt 注入 (`graphs/nodes/generate_sql.py`)

```python
schema = state.get("schema", "")
prompt = prompt_template.format(schema=schema, question=question)
```

### 4. 幻觉检测 (`tests/test_m3_acceptance.py`)

- `extract_sql_identifiers()`: 提取 SQL 中的标识符
- `check_hallucination()`: 与真实表/列名比对
- 验收标准：10 条测试中幻觉 ≤ 1 次

---

## 代码变更详解

### 1. tools/db.py

新增 `get_full_schema()` 函数（约 25 行），从数据库动态抽取完整 Schema。

### 2. graphs/nodes/schema_loader.py

新建文件（约 45 行），实现 `schema_loader_node`。

### 3. graphs/nodes/generate_sql.py

修改 `generate_sql_node`：
- 新增 `schema = state.get("schema", "")`
- `prompt_template.format(schema=schema, question=question)`

### 4. prompts/nl2sql.txt

将硬编码的 5 张表 Schema 替换为 `{schema}` 占位符。

### 5. graphs/base_graph.py

- 新增 `schema_loader` 节点
- 边：`parse_intent → schema_loader → generate_sql`
- `initial_state` 新增 `schema: None`

---

## 使用指南

```bash
# 独立测试 Schema 加载
python graphs/nodes/schema_loader.py

# 运行 M3 验收测试
python tests/test_m3_acceptance.py

# 运行完整图
python graphs/base_graph.py
```

---

## 验收标准

**M3 验收标准：幻觉字段 ≤ 1 次**

| Part | 内容 | 用例数 | 需要 LLM |
|------|------|--------|----------|
| Part 1 | Schema 加载 | 9 项检查 | ❌ |
| Part 2 | 幻觉检测 | 6 条 | ❌ |
| Part 3 | 完整流程 | 10 条 | ✅ |

---

## 常见问题

**Q: Schema 每次查询都要重新抽取吗？**
A: 当前实现每次查询都会重新抽取。对于频繁查询场景，可以在 `schema_loader_node` 中添加缓存。

**Q: 如果数据库很大，Schema 会不会太长？**
A: 当前 5 张表约 500 字符。如果表很多，可以只加载与问题相关的表（通过关键词匹配）。

**Q: 幻觉检测的准确率如何？**
A: 当前使用简单的标识符提取 + 集合差集。对于别名（`AS`）、函数调用等场景可能有误判，后续可优化。

---

## 下一步

- **M4**: SQL 校验与自修复（sqlglot 语法校验 + LLM 自修复循环）
- **M5**: 执行安全与沙箱（只读 + 行数限制 + 超时）
- **M6**: RAG 行业黑话理解（术语映射 + QA 对应集 + 向量检索）
- **M7**: 多轮对话与澄清（模糊问题识别 + 智能澄清 + 问题规范化）
