# M2 模块完整说明文档

## 目录

1. [模块概述](#模块概述)
2. [M1 到 M2 的更新](#m1-到-m2-的更新)
3. [核心功能](#核心功能)
4. [代码变更详解](#代码变更详解)
5. [使用指南](#使用指南)
6. [验收标准](#验收标准)
7. [常见问题](#常见问题)

---

## 模块概述

### 目标

M2 模块的目标是**通过 Function Call 完成真实数据库查询**，将 M1 生成的 SQL 在数据库上执行并返回结果。

### 核心思想

M1 只能生成 SQL 文本，但无法验证其正确性。M2 通过数据库执行层，让系统从"生成 SQL"进化到"生成并执行 SQL"，形成完整的 NL2SQL 闭环。

### 技术栈

- **SQLite**: 轻量级嵌入式数据库
- **LangGraph**: 图节点编排（新增 execute_sql 节点）
- **Function Call 模式**: 工具调用的结构化执行

---

## M1 到 M2 的更新

### 1. 项目结构变化

#### M1 结构
```
rookie-nl2sql/
├── graphs/
│   ├── state.py
│   ├── base_graph.py
│   └── nodes/
│       ├── __init__.py
│       └── generate_sql.py
├── prompts/
│   └── nl2sql.txt
├── configs/
│   ├── config.py
│   └── dev.yaml
├── tests/
│   ├── test_m0_acceptance.py
│   └── test_m1_acceptance.py
└── README.md
```

#### M2 结构（新增文件）
```
rookie-nl2sql/
├── graphs/
│   ├── state.py                    # ✏️ 修改：添加 execution 字段
│   ├── base_graph.py               # ✏️ 修改：集成 execute_sql 节点
│   └── nodes/
│       ├── __init__.py             # ✏️ 修改：导出 execute_sql_node
│       ├── generate_sql.py
│       └── execute_sql.py          # 🆕 新增：SQL 执行节点
├── tools/
│   ├── __init__.py                 # ✏️ 修改：导出 query 等函数
│   └── db.py                       # 🆕 新增：数据库工具函数
├── data/
│   └── chinook.db                  # 🆕 自动生成：示例数据库
├── scripts/
│   └── init_db.py                  # 🆕 新增：数据库初始化脚本
├── tests/
│   ├── test_m0_acceptance.py
│   ├── test_m1_acceptance.py
│   └── test_m2_acceptance.py      # 🆕 新增：M2 验收测试
├── docs/
│   └── modules/
│       ├── m0/
│       ├── m1/
│       └── m2/                     # 🆕 新增：M2 模块文档
└── README.md                       # ✏️ 修改：更新为 M0-M2 文档
```

### 2. State 结构变化

#### M1 State
```python
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]
```

#### M2 State（新增字段）
```python
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]
    execution: Optional[Dict[str, Any]]  # 🆕 新增
```

`execution` 字段结构：
```python
{
    "ok": True,                          # 是否执行成功
    "columns": ["name", "total_spent"],   # 列名列表
    "rows": [("赵六", 45000.0), ...],     # 数据行
    "row_count": 8,                       # 返回行数
    "error": None                         # 错误信息
}
```

### 3. 图结构变化

#### M1 图结构
```
parse_intent → generate_sql → echo → END
```

#### M2 图结构
```
parse_intent → generate_sql → execute_sql → echo → END
                                       ↑ 新增
```

### 4. 功能对比

| 功能 | M1 | M2 |
|------|-----|-----|
| 意图解析 | ✅ | ✅ |
| SQL 生成 | ✅ | ✅ |
| SQL 执行 | ❌ | ✅ |
| 数据库连接 | ❌ | ✅ |
| 结果返回 | ❌ | ✅ |
| 安全防护（基础） | ❌ | ✅ |

---

## 核心功能

### 1. 数据库工具 (`tools/db.py`)

#### 核心函数

| 函数 | 功能 |
|------|------|
| `query(sql, max_rows)` | 执行 SELECT 查询，返回结构化结果 |
| `get_table_names()` | 获取所有表名 |
| `get_table_schema(table)` | 获取指定表的结构信息 |
| `_ensure_db_exists(db_path)` | 首次运行时自动创建数据库 |

#### 安全设计

```python
def query(sql: str, max_rows: int = 1000) -> Dict[str, Any]:
    # 1. 只允许 SELECT
    sql = sql.strip().rstrip(";").strip()
    if not sql.upper().startswith("SELECT"):
        return {"ok": False, "error": "Only SELECT queries are allowed", ...}

    # 2. 行数限制
    rows = cursor.fetchmany(max_rows)

    # 3. 错误处理
    except sqlite3.Error as e:
        return {"ok": False, "error": str(e), ...}
```

#### 自动建库

首次调用 `query()` 时，`_ensure_db_exists()` 会自动创建 `data/chinook.db` 并填充示例数据：

| 表名 | 记录数 | 关键字段 |
|------|--------|----------|
| `customers` | 8 | name, country, age, status, total_spent |
| `orders` | 20 | customer_id, product_name, quantity, price, order_date |
| `products` | 8 | product_name, category, price, stock |
| `employees` | 10 | name, department, salary, age |
| `users` | 10 | name, email, age, status |

### 2. SQL 执行节点 (`graphs/nodes/execute_sql.py`)

```python
def execute_sql_node(state: NL2SQLState) -> NL2SQLState:
    candidate_sql = state.get("candidate_sql", "")

    if not candidate_sql:
        return {**state, "execution": {"ok": False, "error": "No SQL provided", ...}}

    result = query(candidate_sql, max_rows=1000)
    return {**state, "execution": result}
```

**设计要点**：
- 从 `state["candidate_sql"]` 取 SQL
- 调用 `tools.db.query()` 执行
- 将结果写入 `state["execution"]`
- 处理空 SQL 和执行错误

### 3. Echo 节点增强

```python
# M1 echo_node
candidate_sql = state.get('candidate_sql')
if candidate_sql:
    print(f"Candidate SQL: {candidate_sql}")

# M2 echo_node（新增）
execution = state.get('execution')
if execution:
    print(f"Execution OK: {execution.get('ok')}")
    if execution.get('ok'):
        print(f"Columns: {execution.get('columns')}")
        print(f"Row Count: {execution.get('row_count')}")
        for row in execution.get('rows', [])[:5]:
            print(f"  {row}")
```

---

## 代码变更详解

### 1. State 扩展

**文件**：`graphs/state.py`

```python
# M1
candidate_sql: Optional[str]

# M2（新增）
candidate_sql: Optional[str]
execution: Optional[Dict[str, Any]]  # 🆕
```

### 2. 图结构更新

**文件**：`graphs/base_graph.py`

```python
# 新增导入
from graphs.nodes import generate_sql_node, execute_sql_node

# 新增节点
workflow.add_node("execute_sql", execute_sql_node)

# 更新边
workflow.add_edge("generate_sql", "execute_sql")  # M1: generate_sql → echo
workflow.add_edge("execute_sql", "echo")          # M2 新增

# 初始化状态
initial_state = {
    ...
    "candidate_sql": None,
    "execution": None,  # 🆕
}
```

### 3. 新增文件

#### tools/db.py

| 函数 | 说明 |
|------|------|
| `query()` | 核心查询函数，只允许 SELECT |
| `get_table_names()` | 获取表列表 |
| `get_table_schema()` | 获取表结构 |
| `_ensure_db_exists()` | 自动建库 |
| `_get_db_path()` | 从配置获取数据库路径 |

#### graphs/nodes/execute_sql.py

| 函数 | 说明 |
|------|------|
| `execute_sql_node()` | 执行 SQL 并写入 state |

#### tests/test_m2_acceptance.py

| Part | 测试内容 | 用例数 | 需要 LLM |
|------|----------|--------|----------|
| Part 1 | 数据库工具函数 | 10 | ❌ |
| Part 2 | Execute SQL 节点 | 3 | ❌ |
| Part 3 | 完整图流程 | 3 | ✅ |

---

## 使用指南

### 1. 运行验收测试

```bash
# 完整 M2 验收测试（Part 1-3）
python tests/test_m2_acceptance.py
```

### 2. 独立测试组件

```bash
# 测试数据库工具
python tools/db.py

# 测试执行节点
python graphs/nodes/execute_sql.py

# 运行完整图
python graphs/base_graph.py
```

### 3. 手动初始化数据库

```bash
python scripts/init_db.py
```

> 通常不需要手动执行，`query()` 首次调用时会自动创建。

---

## 验收标准

### M2 验收标准

**目标**：所有查询能正确返回结果表格

### Part 1: 数据库工具测试（10 条）

| ID | 测试内容 | 验证点 |
|----|----------|--------|
| 1 | 表列表获取 | 返回 5+ 张表 |
| 2 | 表结构获取 | 返回列信息 |
| 3 | 简单聚合 | COUNT 结果为 20 |
| 4 | 条件查询 | age > 25 返回 5 条 |
| 5 | 排序+限制 | 第一名为赵六 |
| 6 | 分组聚合 | 每组 count > 0 |
| 7 | HAVING | avg_salary > 20000 |
| 8 | 日期条件 | 2023-06+ 返回 7 条 |
| 9 | 非 SELECT 拒绝 | 返回错误 |
| 10 | 无效 SQL | 返回错误信息 |

### Part 2: 执行节点测试（3 条）

| ID | 测试内容 | 验证点 |
|----|----------|--------|
| 1 | 聚合查询 | 行数=1, 首值=20 |
| 2 | 排序查询 | 行数=3, 首名=林十 |
| 3 | 空 SQL | ok=False |

### Part 3: 完整流程测试（3 条）

| ID | 问题 | 验证点 |
|----|------|--------|
| 1 | 查询所有用户的订单数量 | execution.ok=True, rows>0 |
| 2 | 查询销售额最高的前10个客户 | execution.ok=True, columns 存在 |
| 3 | 统计每个月的订单总数 | execution.ok=True, rows>0 |

---

## 常见问题

### Q1: 数据库文件在哪里？

**A**: 默认在 `data/chinook.db`。可通过 `.env` 中的 `DB_PATH` 修改，或在 `configs/dev.yaml` 中配置。

### Q2: 可以使用 MySQL/PostgreSQL 吗？

**A**: 当前使用 SQLite。`tools/db.py` 的接口设计为可扩展，后续可通过 SQLAlchemy 支持多种数据库。

### Q3: 非 SELECT 语句会被执行吗？

**A**: 不会。`query()` 函数会检查 SQL 是否以 `SELECT` 开头，非 SELECT 语句直接返回错误。

### Q4: 行数限制是多少？

**A**: 默认 1000 行，可通过 `query(sql, max_rows=500)` 调整。更严格的安全限制将在 M5 中实现。

### Q5: 数据库数据可以修改吗？

**A**: 当前数据库是只读的（代码层面只允许 SELECT）。如果需要重置数据，删除 `data/chinook.db` 后重新运行即可。

### Q6: M2 的安全防护够吗？

**A**: M2 只实现了基础防护（只读 + 行数限制）。更完善的安全机制（超时、权限隔离、SQL 注入防护）将在 M5（执行沙箱）中实现。

---

## 下一步

### M3: Schema 感知

M3 模块将实现：
- 自动抽取数据库 Schema
- 将 Schema 注入 Prompt
- 减少 LLM 的表名/列名幻觉

### M4: SQL 校验与自修复

M4 模块将实现：
- 使用 sqlglot 进行语法校验
- LLM 自修复循环
- 结构化错误分析

---

## 总结

M2 模块成功实现了从"SQL 生成"到"SQL 执行"的关键跨越：

- ✅ 实现了安全的数据库查询工具（只读 + 行数限制）
- ✅ 集成了 execute_sql 节点到 LangGraph 图中
- ✅ 自动创建示例数据库（5 张表，56 条数据）
- ✅ 建立了三层验收测试体系
- ✅ 为后续 Schema 感知（M3）和 SQL 校验（M4）奠定了基础

M2 的完成标志着 NL2SQL 系统从"能生成 SQL"进化到了"能执行 SQL 并返回结果"！
