# M1 实践任务

## 任务 1: 优化提示词模板

**目标**: 改进 `prompts/nl2sql.txt`，提升 SQL 生成质量

**要求**:
1. 添加至少 3 个新的 Few-shot 示例，覆盖以下场景：
   - GROUP BY 聚合查询
   - ORDER BY 排序查询
   - LIMIT 限制结果数量

2. 优化指令描述，使其更清晰

3. 添加错误处理提示（如：如果无法生成 SQL，返回特定错误信息）

**验收标准**:
- 提示词模板包含至少 6 个示例
- 在测试集上准确率提升 ≥ 5%

**提示**:
- 参考课程文档中的示例格式
- 使用真实数据库表结构
- 示例应该覆盖常见查询模式

---

## 任务 2: 添加 SQL 语法验证

**目标**: 在生成 SQL 后，使用 `sqlglot` 进行语法验证

**要求**:
1. 在 `graphs/nodes/generate_sql.py` 中添加 `validate_sql` 函数
2. 使用 `sqlglot` 验证生成的 SQL 语法
3. 如果 SQL 语法错误，记录到 state 中

**代码框架**:
```python
import sqlglot

def validate_sql(sql: str) -> dict:
    """
    验证 SQL 语法

    Args:
        sql: SQL 语句

    Returns:
        {
            "valid": bool,
            "error": str or None
        }
    """
    try:
        sqlglot.parse(sql)
        return {"valid": True, "error": None}
    except Exception as e:
        return {"valid": False, "error": str(e)}
```

**验收标准**:
- 所有生成的 SQL 都经过语法验证
- 错误信息被正确记录

---

## 任务 3: 对比不同 LLM 提供商

**目标**: 测试不同 LLM 的 SQL 生成质量

**要求**:
1. 测试至少 2 个 LLM 提供商（DeepSeek、Qwen、OpenAI）
2. 在相同的测试集上运行
3. 记录以下指标：
   - Exact Match 准确率
   - 平均响应时间
   - Token 消耗
   - 成本估算

**测试用例**:
```python
test_cases = [
    "查询所有用户的订单数量",
    "查询销售额最高的前 10 个客户",
    "统计每个月的订单总数",
    "查询年龄大于 25 的用户",
    "查询购买了 'iPhone' 的客户"
]
```

**输出格式**:
```markdown
| LLM | 准确率 | 响应时间 | Token 消耗 | 成本 |
|-----|--------|----------|------------|------|
| DeepSeek | 80% | 1.2s | 500 | ¥0.01 |
| Qwen | 75% | 1.5s | 600 | ¥0.02 |
| OpenAI | 85% | 2.0s | 800 | $0.05 |
```

**验收标准**:
- 完成至少 2 个 LLM 的对比测试
- 生成对比报告

---

## 提交要求

完成所有任务后，提交以下内容：

1. 优化后的 `prompts/nl2sql.txt`
2. 添加了 SQL 验证的 `graphs/nodes/generate_sql.py`
3. LLM 对比测试报告（Markdown 格式）
4. 测试运行截图或日志

## 评分标准

- **任务 1** (40分): 提示词优化质量、准确率提升
- **任务 2** (30分): SQL 验证实现正确性
- **任务 3** (30分): 测试完整性、报告质量

## 常见问题

**Q: 如何获取 LLM 的 Token 消耗？**
A: 可以通过 LangChain 的回调函数或 LLM 响应对象获取。

**Q: sqlglot 支持哪些 SQL 方言？**
A: sqlglot 支持 MySQL、PostgreSQL、SQLite 等多种方言。

**Q: 如何估算成本？**
A: 查看各 LLM 提供商的定价页面，根据 Token 消耗计算。
