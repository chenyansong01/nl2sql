# M1 提示词模板修复说明

## 问题描述

在运行 M1 验收测试时，遇到以下错误：

```
KeyError: '\n  "sql"'
```

## 根本原因

Python 的 `str.format()` 方法会将字符串中的 `{` 和 `}` 当作占位符来解析。当提示词模板中包含 JSON 示例时，例如：

```json
{
  "sql": "SELECT name FROM users;",
  "explanation": "从 users 表中查询所有用户的 name 字段",
  "confidence": 0.95
}
```

Python 会尝试解析 `"sql"`、`"explanation"`、`"confidence"` 等作为占位符，但我们在调用 `format()` 时只传入了 `question` 参数，因此会抛出 `KeyError`。

## 解决方案

将模板中所有的 `{` 和 `}`（除了真正的占位符 `{question}`）都转义为 `{{` 和 `}}`。

### 修复前

```python
# prompts/nl2sql.txt
{
  "sql": "SELECT name FROM users;",
  "explanation": "从 users 表中查询所有用户的 name 字段",
  "confidence": 0.95
}
```

### 修复后

```python
# prompts/nl2sql.txt
{{
  "sql": "SELECT name FROM users;",
  "explanation": "从 users 表中查询所有用户的 name 字段",
  "confidence": 0.95
}}
```

## 转义规则

- `{{` → `{`（转义后的左大括号）
- `}}` → `}`（转义后的右大括号）
- `{question}` → 保留为占位符（不转义）

## 验证

运行以下命令验证修复：

```bash
# 测试提示词模板加载和格式化
python test_prompt_fix.py

# 运行完整的验收测试
python tests/test_m1_acceptance.py
```

## 相关文件

- [prompts/nl2sql.txt](../prompts/nl2sql.txt) - 已修复的提示词模板
- [test_prompt_fix.py](../test_prompt_fix.py) - 模板修复验证脚本

## 技术细节

Python `str.format()` 的转义机制：

```python
# 示例 1: 转义大括号
template = "Hello {{name}}, your score is {score}"
result = template.format(score=95)
# 结果: "Hello {name}, your score is 95"

# 示例 2: 嵌套大括号
template = "{{\"key\": \"{{value}}\"}}"
result = template.format()
# 结果: "{\"key\": \"{value}\"}"
```

## 总结

这是一个常见的 Python 字符串格式化陷阱。在使用 `str.format()` 时，如果模板中包含 JSON、字典或其他包含大括号的内容，必须正确转义。

修复后，提示词模板可以正常工作，M1 验收测试应该能够正常运行。
