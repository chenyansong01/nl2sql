# M2: Function Call 数据库操作

::: tip 学习目标
通过本模块，你将学会：
- ✅ 使用 SQLite 实现数据库查询工具
- ✅ 在 LangGraph 中集成数据库执行节点
- ✅ 设计安全的 SQL 执行层（只读、行数限制）
- ✅ 构建端到端的 NL2SQL 执行流程
:::

## 模块概述

**M2 模块** 是 NL2SQL 系统从"生成"到"执行"的关键一步。M1 只能生成 SQL 文本，M2 将生成的 SQL 真正执行在数据库上，返回查询结果。

### 为什么需要数据库执行？

M1 阶段，LLM 生成了 SQL 但我们无法验证它是否正确：

❌ **没有数据库**
```
用户: 查询所有用户的订单数量
LLM:  SELECT COUNT(*) FROM orders;
系统: SQL 已生成 ✓  (但真的对吗？)
```

✅ **有了数据库执行**
```
用户: 查询所有用户的订单数量
LLM:  SELECT COUNT(*) FROM orders;
系统: SQL 已生成 ✓
      执行结果: [(20,)]  ← 真正的答案！
```

### M2 要解决什么问题？

✅ **数据库连接**
- SQLite 轻量级数据库
- 自动建库建表（首次运行时）
- 配置化的数据库路径

✅ **安全执行**
- 只允许 SELECT 查询
- 行数限制（防止内存溢出）
- 错误处理（语法错误、表不存在等）

✅ **结果结构化**
- 列名、行数据、行数
- 统一的返回格式
- 便于下游节点使用

## 核心概念

### Function Call 模式

在 LangChain 生态中，Function Call 是让 LLM "调用工具" 的标准模式。M2 实现了一个简化版本：

```python
# 工具定义
def query(sql: str, max_rows: int = 1000) -> Dict[str, Any]:
    """执行 SQL 查询"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(sql)
    rows = cursor.fetchmany(max_rows)
    return {"ok": True, "rows": rows, "columns": [...]}

# 在图中使用
def execute_sql_node(state):
    sql = state["candidate_sql"]
    result = query(sql)
    return {**state, "execution": result}
```

### 安全第一

M2 实现了基础的安全防护：

```python
# 1. 只允许 SELECT
sql = sql.strip().rstrip(";").strip()
if not sql.upper().startswith("SELECT"):
    return {"ok": False, "error": "Only SELECT queries are allowed"}

# 2. 行数限制
rows = cursor.fetchmany(max_rows)  # 最多返回 1000 行

# 3. 错误处理
except sqlite3.Error as e:
    return {"ok": False, "error": str(e)}
```

> 更完善的安全防护将在 M5（执行沙箱）中实现。

## 项目结构变化

### M1 → M2 新增文件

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
└── docs/
    └── modules/
        ├── m0/
        ├── m1/
        └── m2/                     # 🆕 新增：M2 模块文档
```

### State 结构变化

```python
# M1 State
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]

# M2 State（新增字段）
class NL2SQLState(TypedDict):
    question: str
    timestamp: Optional[str]
    session_id: Optional[str]
    intent: Optional[Dict[str, Any]]
    candidate_sql: Optional[str]
    execution: Optional[Dict[str, Any]]  # 🆕 新增：SQL 执行结果
```

`execution` 字段的结构：
```python
{
    "ok": True,                          # 是否执行成功
    "columns": ["name", "total_spent"],   # 列名列表
    "rows": [("赵六", 45000.0), ...],     # 数据行（元组列表）
    "row_count": 8,                       # 返回行数
    "error": None                         # 错误信息（成功时为 None）
}
```

### 图结构变化

```
M1: parse_intent → generate_sql → echo → END
M2: parse_intent → generate_sql → execute_sql → echo → END
                                       ↑ 新增
```

## 核心实现

### 1. 数据库工具 (`tools/db.py`)

```python
def query(sql: str, max_rows: int = 1000) -> Dict[str, Any]:
    """
    执行 SELECT 查询。

    Returns:
        {
            "ok": bool,
            "columns": list[str] | None,
            "rows": list[tuple] | None,
            "row_count": int,
            "error": str | None
        }
    """
    # 安全检查：只允许 SELECT
    if not sql.strip().upper().startswith("SELECT"):
        return {"ok": False, "error": "Only SELECT queries are allowed", ...}

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(sql)
    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchmany(max_rows)
    conn.close()

    return {"ok": True, "columns": columns, "rows": rows, "row_count": len(rows), "error": None}
```

**设计要点**：
- `_ensure_db_exists()` — 首次连接时自动创建数据库和示例数据
- `get_table_names()` — 获取所有表名（M3 Schema 感知会用到）
- `get_table_schema()` — 获取表结构信息（M3 会用到）

### 2. SQL 执行节点 (`graphs/nodes/execute_sql.py`)

```python
def execute_sql_node(state: NL2SQLState) -> NL2SQLState:
    """
    执行 candidate_sql 并将结果写入 state['execution']。
    """
    candidate_sql = state.get("candidate_sql", "")

    if not candidate_sql:
        return {**state, "execution": {"ok": False, "error": "No SQL provided", ...}}

    result = query(candidate_sql, max_rows=1000)
    return {**state, "execution": result}
```

### 3. 示例数据库

首次运行时自动创建 `data/chinook.db`，包含 5 张表：

| 表名 | 记录数 | 说明 |
|------|--------|------|
| `customers` | 8 | 客户信息（姓名、国家、消费总额） |
| `orders` | 20 | 订单记录（产品、数量、价格、日期） |
| `products` | 8 | 产品目录（名称、分类、价格、库存） |
| `employees` | 10 | 员工信息（部门、薪资、年龄） |
| `users` | 10 | 用户信息（年龄、状态、注册时间） |

## 验收标准

M2 验收标准：**所有查询能正确返回结果表格**

### 运行测试

```bash
# 运行 M2 验收测试
python tests/test_m2_acceptance.py
```

### 测试结构

M2 验收测试分三部分：

| Part | 内容 | 是否需要 LLM |
|------|------|-------------|
| Part 1 | 数据库工具函数测试（10 条） | ❌ 不需要 |
| Part 2 | Execute SQL 节点测试（3 条） | ❌ 不需要 |
| Part 3 | 完整图流程测试（3 条） | ✅ 需要 API Key |

### 预期输出

```
======================================================================
M2 验收测试 - Function Call 数据库操作
======================================================================

Part 1: 数据库工具函数测试
  ✓ 表列表获取
  ✓ 表结构获取
  ✓ 简单聚合查询
  ✓ 条件查询
  ✓ 排序+限制查询
  ✓ 分组聚合查询
  ✓ HAVING 子句查询
  ✓ 日期条件查询
  ✓ 非 SELECT 查询拒绝
  ✓ 无效 SQL 错误处理

Part 2: Execute SQL 节点测试
  ✓ 节点执行聚合查询
  ✓ 节点执行排序+限制查询
  ✓ 节点处理空 SQL

🎉 M2 验收测试通过!
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

> SQLite 是 Python 内置模块，无需额外安装。

### 2. 配置环境变量

M2 需要配置 LLM API Key（用于生成 SQL）：

```bash
cp .env.example .env
# 编辑 .env，填入 API Key
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 3. 运行测试

```bash
# Part 1 + Part 2（不需要 API Key）
python tests/test_m2_acceptance.py

# 独立测试数据库工具
python tools/db.py

# 独立测试执行节点
python graphs/nodes/execute_sql.py

# 运行完整图
python graphs/base_graph.py
```

## 功能对比

| 功能 | M0 | M1 | M2 |
|------|-----|-----|-----|
| 意图解析 | ✅ | ✅ | ✅ |
| SQL 生成 | ❌ | ✅ | ✅ |
| SQL 执行 | ❌ | ❌ | ✅ |
| 数据库连接 | ❌ | ❌ | ✅ |
| 结果返回 | ❌ | ❌ | ✅ |
| 安全防护（基础） | ❌ | ❌ | ✅ |

## 常见问题

**Q: 数据库文件在哪里？**
A: 默认在 `data/chinook.db`，首次运行时自动创建。可通过 `.env` 中的 `DB_PATH` 修改。

**Q: 可以使用 MySQL/PostgreSQL 吗？**
A: 当前使用 SQLite。M2 的 `query()` 函数设计为可扩展，后续可替换为 SQLAlchemy 支持多种数据库。

**Q: 非 SELECT 语句会被执行吗？**
A: 不会。`query()` 函数会检查 SQL 是否以 `SELECT` 开头，非 SELECT 语句会被拒绝。

**Q: M2 的安全防护够吗？**
A: M2 只实现了基础防护（只读 + 行数限制）。更完善的安全机制（超时、权限隔离、SQL 注入防护）将在 M5 中实现。

## 下一步

- 👉 [M2 实践任务](./tasks.md)
- 👉 [M3: Schema 感知](/modules/m3/overview.md)
