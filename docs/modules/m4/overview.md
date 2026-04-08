# M4: SQL 校验与自修复

::: tip 学习目标
通过本模块，你将学会：
- ✅ 使用 sqlglot 对 LLM 生成的 SQL 进行语法校验
- ✅ 实现 Schema 感知的校验（检测幻觉字段）
- ✅ 实现 SQL 安全校验（阻止危险操作）
- ✅ 构建 LLM Critique 自修复循环
- ✅ 在 LangGraph 中实现条件路由和重试机制
:::

## 模块概述

**M4 模块** 解决的核心问题是 **SQL 质量保障**——在执行 SQL 之前，先通过结构化校验和 LLM 自修复机制确保 SQL 的正确性和安全性。

### 为什么需要 SQL 校验与自修复？

M3 阶段虽然通过动态 Schema 注入大幅降低了幻觉率，但 LLM 仍然可能生成：
- 语法错误的 SQL
- 引用不存在列名的 SQL
- 包含危险操作的 SQL

❌ **无校验直接执行**
```
generate_sql → execute_sql
如果 SQL 有错误 → 直接报错，用户看到的是数据库错误信息
无法自动修复，需要用户重新提问
```

✅ **校验 + 自修复**
```
generate_sql → validate_sql → [pass] → execute_sql
                          → [fail] → critique_sql → validate_sql (循环)
最多重试 3 次，大部分错误可以自动修复
```

### M4 要解决什么问题？

✅ **语法校验**
- 使用 `sqlglot` 解析 SQL 语法
- 捕获拼写错误、不完整的语句等

✅ **Schema 校验**
- 检查 SQL 中的表名和列名是否真实存在
- 检测幻觉字段并报告

✅ **安全校验**
- 确保只执行 SELECT 查询
- 阻止 DROP、DELETE、UPDATE 等危险操作

✅ **LLM 自修复**
- 将错误信息和 Schema 发送给 LLM
- LLM 生成修复后的 SQL
- 重新校验，最多重试 3 次

## 核心概念

### 三层校验架构

```
┌─────────────────────────────────────┐
│  Layer 1: 语法校验 (sqlglot)        │
│  - SQL 是否可以正确解析？            │
├─────────────────────────────────────┤
│  Layer 2: Schema 校验               │
│  - 表名和列名是否真实存在？          │
├─────────────────────────────────────┤
│  Layer 3: 安全校验                  │
│  - 是否只包含 SELECT 操作？         │
└─────────────────────────────────────┘
```

### 自修复循环

```
generate_sql → validate_sql
                  │
                  ├── [通过] → execute_sql → echo → END
                  │
                  └── [失败] → critique_sql → validate_sql (循环)
                                  │
                                  ├── retry_count < 3 → 继续修复
                                  └── retry_count >= 3 → 放弃，执行原 SQL
```

## 项目结构变化

### M3 → M4 新增/修改文件

```
rookie-nl2sql/
├── graphs/
│   ├── state.py                    # ✏️ 修改：添加 validation, retry_count 字段
│   ├── base_graph.py               # ✏️ 修改：添加 validate_sql, critique_sql 节点和条件路由
│   └── nodes/
│       ├── __init__.py             # ✏️ 修改：导出新节点
│       ├── validate_sql.py         # 🆕 新增：SQL 校验节点
│       └── critique_sql.py         # 🆕 新增：LLM 修复节点
├── prompts/
│   └── critique.txt                # 🆕 新增：修复提示词模板
├── tests/
│   └── test_m4_acceptance.py       # 🆕 新增：M4 验收测试
└── docs/
    └── modules/
        └── m4/                     # 🆕 新增：M4 模块文档
```

### State 结构变化

```python
# M3 State
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]
    execution: Optional[Dict[str, Any]]
    schema: Optional[str]

# M4 State（新增字段）
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]
    validation: Optional[Dict[str, Any]]  # 🆕 校验结果
    execution: Optional[Dict[str, Any]]
    schema: Optional[str]
    retry_count: Optional[int]           # 🆕 重试计数器
```

### 图结构变化

```
M3: parse_intent → schema_loader → generate_sql → execute_sql → echo → END
M4: parse_intent → schema_loader → generate_sql → validate_sql
     → [pass] execute_sql → echo → END
     → [fail] critique_sql → validate_sql (loop, max 3 retries)
```

## 核心实现

### 1. SQL 语法校验 (`graphs/nodes/validate_sql.py`)

```python
import sqlglot
from sqlglot.errors import ParseError

def validate_sql_syntax(sql: str) -> dict:
    """使用 sqlglot 进行 SQL 语法校验"""
    try:
        sqlglot.parse_one(sql, dialect="sqlite")
        return {"ok": True, "error": None}
    except ParseError as e:
        return {"ok": False, "error": f"Syntax error: {str(e)}"}
```

### 2. Schema 校验

```python
def validate_sql_schema(sql: str) -> dict:
    """检查 SQL 中的表名和列名是否真实存在"""
    # 提取 SQL 中的标识符
    # 与数据库真实标识符比对
    # 返回幻觉字段列表
```

### 3. 条件路由

```python
def should_retry(state: NL2SQLState) -> str:
    """条件路由：决定是执行还是修复"""
    if validation_passed:
        return "execute_sql"
    if retry_count < MAX_RETRIES:
        return "critique_sql"
    return "execute_sql"  # 放弃修复
```

### 4. LLM 修复节点

```python
def critique_sql_node(state: NL2SQLState) -> NL2SQLState:
    """使用 LLM 修复错误的 SQL"""
    # 1. 加载 critique.txt 模板
    # 2. 填入错误信息、原始 SQL、Schema
    # 3. 调用 LLM 生成修复后的 SQL
    # 4. 更新 candidate_sql，增加 retry_count
```

## 验收标准

M4 验收标准：**3 个错误用例（列名错/聚合错/别名错）可自动修复**

### 运行测试

```bash
python tests/test_m4_acceptance.py
```

### 测试结构

| Part | 内容 | 是否需要 LLM |
|------|------|-------------|
| Part 1 | SQL 语法校验测试（6 条） | ❌ 不需要 |
| Part 2 | Schema 校验测试（6 条） | ❌ 不需要 |
| Part 3 | 安全校验测试（5 条） | ❌ 不需要 |
| Part 4 | 校验节点集成测试（4 条） | ❌ 不需要 |
| Part 5 | 路由逻辑测试（5 条） | ❌ 不需要 |
| Part 6 | 自修复测试（3 条） | ✅ 需要 API Key |
| Part 7 | 完整图流程测试（5 条） | ✅ 需要 API Key |

## 快速开始

```bash
# 独立测试 SQL 语法校验
python graphs/nodes/validate_sql.py

# 独立测试 LLM 修复
python graphs/nodes/critique_sql.py

# 运行完整 M4 验收测试
python tests/test_m4_acceptance.py

# 运行完整图
python graphs/base_graph.py
```

## 功能对比

| 功能 | M3 | M4 |
|------|-----|-----|
| SQL 语法校验 | ❌ 无 | ✅ sqlglot |
| Schema 校验 | ⚠️ 仅检测 | ✅ 检测 + 报告 |
| 安全校验 | ⚠️ 仅在执行时 | ✅ 执行前拦截 |
| 自修复 | ❌ 无 | ✅ LLM Critique |
| 最大重试次数 | N/A | 3 次 |
| 条件路由 | ❌ 无 | ✅ validate → critique 循环 |

## 下一步

- 👉 [M4 实践任务](./tasks.md)
- 👉 [M5: 执行安全与沙箱](/modules/m5/overview.md)
