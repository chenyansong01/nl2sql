# M4 实践任务

完成这些实践任务，巩固 M4 模块的知识点。

## 任务 1: 增强语法校验规则

**目标**: 扩展 SQL 校验，检测更多常见错误模式

**任务描述**:
在 `validate_sql.py` 中添加以下校验规则：

```python
def validate_sql_semantics(sql: str) -> dict:
    """
    语义级校验，检测常见错误模式：
    1. SELECT * 搭配 GROUP BY 但缺少聚合函数
    2. GROUP BY 中的列不在 SELECT 中
    3. ORDER BY 引用了不存在的别名
    4. HAVING 没有 GROUP BY
    """
```

**验收标准**:
1. 能检测 SELECT * + GROUP BY 的错误组合
2. 能检测 HAVING 无 GROUP BY 的错误
3. 校验结果集成到 validate_sql_node 中

**提示**:
- 使用 sqlglot 的 AST 遍历功能
- 可以遍历 expression tree 检查节点类型

---

## 任务 2: 修复历史记录

**目标**: 在自修复循环中保留修复历史，便于调试和分析

**任务描述**:
扩展 State 和 critique_sql_node，记录每次修复的详细信息：

```python
# State 新增字段
repair_history: Optional[List[Dict[str, Any]]]
# 示例:
# [
#   {"attempt": 1, "original_sql": "...", "fixed_sql": "...", "errors": [...]},
#   {"attempt": 2, "original_sql": "...", "fixed_sql": "...", "errors": [...]},
# ]
```

**验收标准**:
1. 每次修复都记录到 repair_history
2. echo_node 能展示修复历史
3. 历史记录包含原始 SQL、修复后 SQL、错误信息

**提示**:
- 在 critique_sql_node 中追加记录到 repair_history
- 注意使用 list copy 避免引用问题

---

## 任务 3: 校验规则可配置化

**目标**: 将校验规则提取为配置，支持动态开关

**任务描述**:
在 `configs/dev.yaml` 中添加校验配置：

```yaml
validation:
  enabled: true
  max_retries: 3
  rules:
    syntax_check: true
    schema_check: true
    safety_check: true
    semantics_check: false  # 任务 1 的语义校验
  blocked_keywords:
    - DROP
    - DELETE
    - UPDATE
    - INSERT
    - ALTER
    - TRUNCATE
```

**验收标准**:
1. 校验规则从配置文件读取
2. 可以通过配置关闭某个校验层
3. blocked_keywords 可自定义

**提示**:
- 在 validate_sql_node 中读取 config.get("validation.rules")
- 使用 config.get("validation.blocked_keywords", []) 替代硬编码

---

## 提交要求

完成所有任务后，提交以下内容：

1. 增强版 `validate_sql_semantics()` 函数
2. `repair_history` 功能实现
3. 可配置化校验规则
4. 测试运行截图或日志

## 评分标准

- **任务 1** (35分): 语义校验的准确性和覆盖度
- **任务 2** (35分): 修复历史的完整性和可用性
- **任务 3** (30分): 配置化的灵活性和易用性
