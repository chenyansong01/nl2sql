# M5: 执行安全与沙箱

::: tip 学习目标
通过本模块，你将学会：
- ✅ 构建只读数据库连接（SQLite URI mode=ro）
- ✅ 实现行数限制与超时控制
- ✅ 检测并拦截危险 SQL 操作
- ✅ 记录 SQL 执行日志与拦截原因
- ✅ 返回结构化错误信息
:::

## 模块概述

**M5 模块** 解决的核心问题是 **执行安全**——确保 LLM 生成的 SQL 在受控的沙箱环境中执行，防止恶意或错误 SQL 对数据库造成破坏。

### 为什么需要执行沙箱？

M4 的校验层虽然能在执行前拦截大部分错误 SQL，但仍然存在安全风险：
- M4 校验是 Python 层面的，如果校验逻辑有漏洞，恶意 SQL 可能绕过
- 缺乏执行层面的防护（超时、行数限制）
- 没有执行日志，出问题时难以追溯

### M5 安全架构

```
┌──────────────────────────────────────────────────────┐
│                   M4 校验层 (Python)                  │
│  语法校验 → Schema 校验 → 安全校验 → LLM 自修复      │
└──────────────────────┬───────────────────────────────┘
                       │ 通过校验
                       ▼
┌──────────────────────────────────────────────────────┐
│                   M5 沙箱层 (执行)                    │
│  ┌────────────────────────────────────────────────┐  │
│  │  Layer 1: 操作白名单 (仅允许 SELECT)           │  │
│  ├────────────────────────────────────────────────┤  │
│  │  Layer 2: 危险关键字检测 (DROP/DELETE/...)     │  │
│  ├────────────────────────────────────────────────┤  │
│  │  Layer 3: 危险模式检测 (多语句/LOAD_EXT...)    │  │
│  ├────────────────────────────────────────────────┤  │
│  │  Layer 4: 只读连接 (SQLite mode=ro)            │  │
│  ├────────────────────────────────────────────────┤  │
│  │  Layer 5: 行数限制 (fetchmany)                 │  │
│  ├────────────────────────────────────────────────┤  │
│  │  Layer 6: 超时控制 (SIGALRM)                   │  │
│  └────────────────────────────────────────────────┘  │
│                       + 执行日志                      │
└──────────────────────────────────────────────────────┘
```

## 项目结构变化

### M4 → M5 新增/修改文件

```
rookie-nl2sql/
├── tools/
│   ├── sandbox.py          # 🆕 新增：SQL 执行沙箱
│   ├── sql_logger.py       # 🆕 新增：SQL 执行日志
│   └── __init__.py         # ✏️ 修改：导出新模块
├── graphs/
│   ├── state.py            # ✏️ 修改：添加 execution_log 字段
│   ├── base_graph.py       # ✏️ 修改：更新 echo_node 显示沙箱信息
│   └── nodes/
│       └── execute_sql.py  # ✏️ 修改：集成沙箱和日志
├── tests/
│   └── test_m5_acceptance.py  # 🆕 新增：M5 验收测试
└── docs/modules/m5/        # 🆕 新增：M5 模块文档
```

## 核心实现

### 1. 沙箱执行器 (`tools/sandbox.py`)

```python
def sandbox_query(sql, max_rows=1000, timeout=10):
    # 1. 操作白名单检查
    # 2. 危险关键字检测
    # 3. 危险模式检测
    # 4. 只读连接 (file:path?mode=ro)
    # 5. 行数限制 (fetchmany)
    # 6. 超时控制 (SIGALRM)
    # 7. 返回结构化结果
```

### 2. SQL 执行日志 (`tools/sql_logger.py`)

```python
class SQLLogger:
    def log(sql, result, question, session_id):
        # 记录每次执行的详细信息

    def get_blocked_logs(session_id=None):
        # 获取被拦截的查询

    def get_stats():
        # 获取执行统计
```

### 3. 结构化错误响应

```python
{
    "ok": False,
    "columns": None,
    "rows": None,
    "row_count": 0,
    "error": "Operation 'DELETE' is not allowed",
    "error_code": "OPERATION_NOT_ALLOWED",
    "blocked": True,
    "block_reason": "Operation 'DELETE' is not allowed",
    "execution_time_ms": 0.003,
}
```

## 验收标准

M5 验收标准：**恶意 SQL 被拒且返回结构化错误信息**

### 运行测试

```bash
python tests/test_m5_acceptance.py
```

### 测试结构

| Part | 内容 | 是否需要 LLM |
|------|------|-------------|
| Part 1 | 危险关键字拦截（8 条） | ❌ 不需要 |
| Part 2 | 危险模式拦截（5 条） | ❌ 不需要 |
| Part 3 | 行数限制（1 条） | ❌ 不需要 |
| Part 4 | 只读连接（2 条） | ❌ 不需要 |
| Part 5 | 结构化错误信息（9 条） | ❌ 不需要 |
| Part 6 | SQL 执行日志（7 条） | ❌ 不需要 |
| Part 7 | 节点集成（3 条） | ❌ 不需要 |
| Part 8 | 完整图流程（3 条） | ✅ 需要 API Key |

## 安全配置

在 `configs/dev.yaml` 中配置安全参数：

```yaml
security:
  enable_sandbox: true
  allowed_operations: ["SELECT"]
  max_execution_time: 10
  max_result_rows: 1000
```

## 功能对比

| 功能 | M4 | M5 |
|------|-----|-----|
| SQL 安全校验 | ✅ Python 层面 | ✅ Python + 执行层面双重防护 |
| 只读连接 | ❌ 无 | ✅ SQLite mode=ro |
| 行数限制 | ❌ 无 | ✅ fetchmany(max_rows) |
| 超时控制 | ❌ 无 | ✅ SIGALRM |
| 危险模式检测 | ⚠️ 基础 | ✅ 多语句/LOAD_EXT/ATTACH 等 |
| 执行日志 | ❌ 无 | ✅ SQLLogger |
| 结构化错误 | ⚠️ 基础 | ✅ error_code + block_reason |

## 下一步

- 👉 [M6: RAG 增强](/modules/m6/overview.md)
