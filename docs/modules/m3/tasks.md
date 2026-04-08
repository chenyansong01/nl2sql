# M3 实践任务

完成这些实践任务，巩固 M3 模块的知识点。

## 任务 1: 增强 Schema 信息

**目标**: 让 LLM 获得更丰富的上下文信息

**任务描述**:
扩展 `get_full_schema()` 函数，为每列添加示例值和统计信息：

```python
def get_full_schema() -> str:
    """
    增强版 Schema，包含：
    - 列名、类型
    - 示例值（前 3 个不同值）
    - 统计信息（数值列的 min/max，文本列的 distinct count）
    """
    # 示例输出:
    # ### customers 表
    # | 列名 | 类型 | 主键 | 示例值 | 统计 |
    # |------|------|------|--------|------|
    # | customer_id | INTEGER | ✓ | 1, 2, 3 | min=1, max=8 |
    # | name | TEXT | | 张三, 李四, 王五 | distinct=8 |
    # | total_spent | REAL | | 15000, 28000.5, 3200 | min=3200, max=45000 |
```

**验收标准**:
1. 每列包含 2-3 个示例值
2. 数值列显示 min/max
3. 文本列显示 distinct count
4. 性能可接受（< 1 秒）

**提示**:
- 使用 `SELECT DISTINCT col FROM table LIMIT 3` 获取示例值
- 使用 `SELECT MIN(col), MAX(col) FROM table` 获取统计
- 可以缓存结果避免重复查询

---

## 任务 2: 幻觉自动修复

**目标**: 检测到幻觉后自动修复 SQL

**任务描述**:
创建一个 `fix_hallucinated_sql()` 函数，将幻觉字段替换为最相似的真实字段：

```python
def fix_hallucinated_sql(sql: str, valid_names: set) -> str:
    """
    检测并修复 SQL 中的幻觉字段。

    策略：
    1. 提取 SQL 中的所有标识符
    2. 找出幻觉字段
    3. 用编辑距离找到最相似的真实字段
    4. 替换幻觉字段
    """
    # 示例:
    # 输入: "SELECT username FROM users"
    # 输出: "SELECT name FROM users"  (username → name, 编辑距离最小)
```

**验收标准**:
1. 能检测幻觉字段
2. 使用编辑距离或模糊匹配找到替代
3. 替换后 SQL 语法正确
4. 无法找到替代时返回错误

**提示**:
- 使用 `difflib.get_close_matches()` 做模糊匹配
- 替换时注意保留原始大小写
- 先修复表名，再修复列名

---

## 任务 3: 多数据库 Schema 支持

**目标**: 支持从不同类型的数据库抽取 Schema

**任务描述**:
扩展 `tools/db.py`，支持从 SQLAlchemy 连接的数据库抽取 Schema：

```python
def get_full_schema_from_engine(engine) -> str:
    """
    从 SQLAlchemy Engine 抽取 Schema。

    支持: SQLite, MySQL, PostgreSQL
    """
    from sqlalchemy import inspect
    inspector = inspect(engine)

    for table_name in inspector.get_table_names():
        for column in inspector.get_columns(table_name):
            # column["name"], column["type"], ...
```

**验收标准**:
1. 支持 SQLite（已有）
2. 支持 MySQL（通过 SQLAlchemy）
3. 支持 PostgreSQL（通过 SQLAlchemy）
4. 统一的输出格式

**提示**:
- 使用 `sqlalchemy.create_engine()` 创建连接
- `inspect(engine).get_table_names()` 获取表名
- `inspect(engine).get_columns(table)` 获取列信息
- `inspect(engine).get_foreign_keys(table)` 获取外键

---

## 提交要求

完成所有任务后，提交以下内容：

1. 增强版 `get_full_schema()` 函数
2. `fix_hallucinated_sql()` 函数
3. `get_full_schema_from_engine()` 函数
4. 测试运行截图或日志

## 评分标准

- **任务 1** (40分): Schema 信息丰富度和准确性
- **任务 2** (35分): 幻觉修复的准确率
- **任务 3** (25分): 多数据库支持的完整性
