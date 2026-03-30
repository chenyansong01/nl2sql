# M2 实践任务

完成这些实践任务，巩固 M2 模块的知识点。

## 任务 1: 扩展数据库工具函数

**目标**: 掌握数据库操作，为后续模块做准备

**任务描述**:
在 `tools/db.py` 中添加以下函数：

```python
def execute_query(sql: str, params: tuple = None, max_rows: int = 1000) -> Dict[str, Any]:
    """
    执行 SQL 查询（支持参数化查询，防止 SQL 注入）

    Args:
        sql: SQL 语句（可包含 ? 占位符）
        params: 查询参数
        max_rows: 最大返回行数

    Returns:
        执行结果字典
    """
    # 实现参数化查询
    # 示例: execute_query("SELECT * FROM users WHERE age > ?", (25,))
```

**验收标准**:
1. 支持参数化查询（使用 `?` 占位符）
2. 正确处理空结果集
3. 参数为 None 时退化为普通查询

**提示**:
- 使用 `cursor.execute(sql, params or [])`
- 参数化查询是防止 SQL 注入的最佳实践

---

## 任务 2: 添加查询结果格式化

**目标**: 掌握结果处理，为 M9 答案生成做准备

**任务描述**:
创建一个结果格式化工具，将数据库查询结果转为易读格式：

```python
def format_result(execution: Dict[str, Any]) -> str:
    """
    将执行结果格式化为可读字符串

    Args:
        execution: query() 返回的结果字典

    Returns:
        格式化的字符串（表格形式）
    """
    # 示例输出:
    # | name  | department | salary |
    # |-------|------------|--------|
    # | 林十  | 技术部     | 35000  |
    # | 周二  | 技术部     | 30000  |
```

**验收标准**:
1. 支持列名对齐
2. 正确处理空结果
3. 正确处理执行错误

**提示**:
- 先计算每列的最大宽度
- 使用 `str.ljust()` 或 f-string 对齐
- 错误时返回友好的错误信息

---

## 任务 3: 实现查询缓存

**目标**: 理解缓存机制，提升系统性能

**任务描述**:
为 `query()` 函数添加缓存层，相同 SQL 不重复查询：

```python
from functools import lru_cache
import hashlib

_query_cache: Dict[str, Dict[str, Any]] = {}

def cached_query(sql: str, max_rows: int = 1000) -> Dict[str, Any]:
    """
    带缓存的查询函数
    """
    cache_key = hashlib.md5(f"{sql}_{max_rows}".encode()).hexdigest()

    if cache_key in _query_cache:
        print(f"[CACHE HIT] {sql[:50]}...")
        return _query_cache[cache_key]

    result = query(sql, max_rows)
    _query_cache[cache_key] = result
    return result
```

**验收标准**:
1. 相同 SQL 第二次调用命中缓存
2. 不同 SQL 正常查询
3. 缓存可清空

**提示**:
- 使用 SQL + max_rows 作为缓存 key
- 考虑缓存的过期策略
- 在测试中验证缓存命中率

---

## 提交要求

完成所有任务后，提交以下内容：

1. 扩展后的 `tools/db.py`
2. 结果格式化函数
3. 缓存实现代码
4. 测试运行截图或日志

## 评分标准

- **任务 1** (40分): 参数化查询实现正确性
- **任务 2** (30分): 格式化输出质量
- **任务 3** (30分): 缓存机制实现正确性

## 常见问题

**Q: 参数化查询和字符串拼接有什么区别？**
A: 参数化查询使用 `?` 占位符，数据库驱动会自动转义参数，防止 SQL 注入。字符串拼接直接将用户输入嵌入 SQL，存在安全风险。

**Q: 缓存会不会导致数据不一致？**
A: 在当前只读场景下不会。如果后续支持写操作，需要在写操作时清空缓存。

**Q: LRU 缓存和字典缓存哪个好？**
A: LRU 缓存有大小限制，自动淘汰旧数据，适合长期运行。字典缓存简单但无限制，适合短期使用。
