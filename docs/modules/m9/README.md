# M9 - 自然语言答案生成

## 模块概述

M9 模块实现了将 SQL 查询结果转换为自然语言答案的功能，是 NL2SQL 系统用户体验的重要组成部分。

### 核心价值

- **提升用户体验**: 将冷冰冰的数据表格转换为自然流畅的自然语言解释
- **降低理解门槛**: 非技术用户也能轻松理解查询结果
- **提供上下文**: 包含 SQL 溯源信息，增强答案可信度
- **结构化输出**: 包含结论、关键值、汇总信息等多层次内容

## 实现功能

### 1. 核心功能

#### 自然语言答案生成
- 将 SQL 执行结果转换为用户友好的自然语言解释
- 支持多种查询类型的智能识别和针对性回答
- 自动提取关键数据点和趋势分析

#### SQL 溯源信息
- 提供查询执行的背景信息和操作说明
- 解释 SQL 查询的作用和执行逻辑
- 增强答案的可信度和透明度

#### 结构化答案输出
- **conclusion**: 用 1-2 句话总结查询的核心结论
- **key_values**: 关键指标列表（包含标签、数值、单位）
- **summary**: 详细描述（200-500 字）
- **sql_explanation**: SQL 查询逻辑说明
- **query_type**: 查询类型识别
- **data_highlights**: 3-5 个最重要的数据点

#### 智能查询类型识别
- 聚合查询（COUNT/SUM/AVG/MAX/MIN）
- 分组查询（GROUP BY）
- 关联查询（JOIN）
- 排序查询（ORDER BY）
- 条件查询（WHERE）
- 简单查询（SELECT * 或简单字段）

### 2. 关键组件

#### 2.1 Answer Prompt 模板 (prompts/answer.txt)

详细的 LLM 提示词模板，包含：
- 输出格式要求和 JSON 结构定义
- 字段说明和使用指南
- 常见查询类型的答案模板
- 空结果和执行失败的处理方案
- 数据处理原则和注意事项
- 语言要求和格式规范

#### 2.2 Answer Builder 节点 (graphs/nodes/answer_builder.py)

主要函数:
- `answer_builder_node()`: 主要节点函数，协调答案生成流程
- `extract_table_names()`: 从 SQL 提取表名
- `determine_query_type()`: 识别查询复杂度
- `build_answer_fallback()`: 备用答案生成器（LLM 不可用时）
- `_generate_answer_with_llm()`: LLM 增强答案生成
- `_parse_llm_response()`: 解析 LLM 返回的 JSON 响应

功能特性:
- 支持 LLM 增强和备用实现两种模式
- 智能表格名称提取
- 查询复杂度分析
- 多种结果格式处理（有数据/空结果/执行失败/被拦截）

#### 2.3 状态管理更新

在 `NL2SQLState` 中新增字段：

```python
# Answer Generation (M9)
answer: Optional[Dict[str, Any]]  # 生成的自然语言答案
answered_at: Optional[str]         # 答案生成时间戳
```

answer 字典包含的字段：
```python
{
    "conclusion": str,           # 核心结论
    "key_values": List[Dict],    # 关键指标列表
    "summary": str,              # 详细描述
    "sql_explanation": str,      # SQL 说明
    "query_type": str,           # 查询类型
    "data_highlights": List[str],# 数据亮点
    "confidence": float,         # 置信度
    "has_data": bool,            # 是否有数据
    "row_count": int,            # 行数
    "error": bool                # 是否有错误（可选）
}
```

#### 2.4 工作流集成

更新了 `base_graph.py` 的工作流：

**M9 之前的工作流**:
```
execute_sql → echo → END
```

**M9 之后的工作流**:
```
execute_sql → answer_builder → echo → END
```

完整工作流（包含 M6/M7/M8）:
```
parse_intent → schema_loader → [clarify_intent → generate_clarification → normalize_query] 
→ [analyze_relations → generate_join_path] → [rag_retrieval] → generate_sql 
→ validate_sql → [critique_sql ↔ validate_sql] → execute_sql 
→ answer_builder → echo → END
```

## 验收标准

### 1. 功能性验收 ✅

#### 答案内容完整性
- ✅ 答案包含结论、关键值和 SQL 说明
- ✅ 无编造字段，严格基于查询结果
- ✅ 支持空结果和执行失败的处理
- ✅ 支持多种查询类型的智能识别

#### 测试用例覆盖
- ✅ 有数据时的答案生成
- ✅ 空结果时的答案生成
- ✅ 执行错误时的答案生成
- ✅ 被拦截查询的答案生成

### 2. 结构性验收 ✅

#### JSON 输出格式
- ✅ 结构化 JSON 输出格式
- ✅ 完整的元数据信息
- ✅ 时间戳记录（answered_at）
- ✅ 错误状态标识（error 字段）

#### 必要字段检查
- ✅ conclusion（结论）
- ✅ key_values（关键指标）
- ✅ summary（详细描述）
- ✅ sql_explanation（SQL 说明）
- ✅ query_type（查询类型）
- ✅ data_highlights（数据亮点）
- ✅ confidence（置信度）
- ✅ has_data（是否有数据）
- ✅ row_count（行数）

### 3. 用户体验验收 ✅

#### 语言质量
- ✅ 自然流畅的语言表达
- ✅ 适中的答案长度（summary 200-500 字）
- ✅ 关键信息突出显示（conclusion 和 key_values）
- ✅ 数据格式化处理（千分位、单位标注）

#### 交互体验
- ✅ 空结果时提供友好提示
- ✅ 错误时提供清晰的错误信息
- ✅ 被拦截时说明安全原因

## 代码示例

### 使用 Answer Builder 节点

```python
from graphs.base_graph import run_query

# 运行查询并生成自然语言答案
result = run_query("查询所有用户的姓名")

# 获取生成的答案
answer = result.get("answer")
print(f"结论：{answer['conclusion']}")
print(f"查询类型：{answer['query_type']}")
print(f"关键指标：{answer['key_values']}")
print(f"详细说明：{answer['summary']}")
```

### 答案输出示例

**用户问题**: 查询所有用户的姓名

**生成的答案**:
```json
{
  "conclusion": "共查询到 3 位用户的姓名信息",
  "key_values": [
    {"label": "用户数量", "value": "3", "unit": "位"}
  ],
  "summary": "根据查询结果，数据库中共有 3 位用户，分别是张三、李四和王五。这些用户信息包含了基本的姓名数据...",
  "sql_explanation": "从 users 表中查询所有用户的 name 字段",
  "query_type": "简单查询",
  "data_highlights": [
    "共查询到 3 位用户",
    "用户姓名包括：张三、李四、王五"
  ],
  "confidence": 0.95,
  "has_data": true,
  "row_count": 3
}
```

## 运行测试

### 运行 M9 验收测试

```bash
python tests/test_m9_acceptance.py
```

### 测试覆盖

测试包含 8 个部分：
1. 有数据时的答案生成
2. 空结果时的答案生成
3. 执行错误时的答案生成
4. 被拦截查询的答案生成
5. 表名提取
6. 查询类型识别
7. 备用答案生成
8. 端到端集成测试

验收标准：至少通过 6 个测试（75% 通过率）

## 配置说明

### LLM 配置

M9 模块依赖 LLM 进行答案生成，需要配置有效的 LLM 提供商：

```bash
# .env 文件
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxxxxxxx
```

支持的 LLM 提供商：
- DeepSeek（推荐）
- Qwen（通义千问）
- OpenAI

### 备用模式

当 LLM 不可用或 API 调用失败时，系统会自动切换到备用模式（fallback），生成基础答案。

## 最佳实践

### 1. 答案质量优化

- **提供清晰的列名**: 确保数据库列名有意义，便于 LLM 理解
- **使用表别名**: 在复杂查询中使用表别名提高可读性
- **限制结果行数**: 对于大数据集，使用 LIMIT 限制返回行数

### 2. 性能优化

- **缓存答案**: 对于重复查询，可以缓存已生成的答案
- **异步生成**: 对于大数据集，可以异步生成答案
- **降级策略**: LLM 超时时快速切换到备用模式

### 3. 国际化支持

当前版本主要支持中文，如需支持其他语言：
- 修改 `prompts/answer.txt` 中的语言要求
- 调整答案模板的语法和表达方式
- 考虑文化差异和表达习惯

## 故障排查

### 常见问题

**Q: 答案生成失败？**
A: 检查 LLM 配置是否正确，API Key 是否有效。系统会自动切换到备用模式。

**Q: 答案质量不佳？**
A: 优化 `prompts/answer.txt` 模板，提供更详细的指导。检查 SQL 查询是否清晰。

**Q: 答案生成速度慢？**
A: LLM 调用可能需要几秒钟。考虑使用更快的 LLM 提供商或启用缓存。

### 日志调试

查看详细的日志输出：
```bash
# 运行测试时查看详细输出
python tests/test_m9_acceptance.py -v
```

## 下一步

- **M10**: 系统评测框架，建立自动化测试和性能基准
- **M11**: 系统观测与日志，增强可观测性和调试能力
- **M12**: Web API 与最小前端，提供用户友好的交互界面

## 相关文件

- `prompts/answer.txt` - Answer Prompt 模板
- `graphs/nodes/answer_builder.py` - Answer Builder 节点实现
- `graphs/state.py` - State 定义（包含 answer 字段）
- `graphs/base_graph.py` - 工作流集成
- `tests/test_m9_acceptance.py` - M9 验收测试
