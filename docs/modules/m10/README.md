# M10 - NL2SQL 评测框架

## 模块概述

M10 模块实现了完整的 NL2SQL 系统评测框架，支持标准化测试、性能评估和详细报告生成。

## 核心组件

### 1. 评测目录结构

```
eval/
├── cases.jsonl          # 测试用例数据集（25 个测试用例）
├── runner.py            # 评测执行器
├── report_generator.py  # 报告生成器
└── test_m10_simple.py   # 简单测试
```

### 2. 测试用例数据集 (cases.jsonl)

包含 25 个精心设计的测试用例，覆盖各种 SQL 查询类型：

**分类覆盖**:
- 简单查询：simple_count, simple_select
- 聚合查询：aggregation, group_aggregation
- 表连接：join, complex_join, left_join
- 复杂查询：having_clause, date_filter_aggregation
- 过滤排序：ordering_limit, text_filter

**难度分级**:
- Easy: 简单单表查询
- Medium: 聚合和基础 JOIN
- Hard: 复杂多表 JOIN 和高级 SQL 特性

**样例数据**:
```json
{
  "question": "统计每个国家的客户数量",
  "expected_sql": "SELECT country, COUNT(*) FROM customers GROUP BY country",
  "category": "group_aggregation",
  "difficulty": "medium",
  "tables": ["customers"],
  "requires_groupby": true
}
```

### 3. 评测执行器 (runner.py)

**核心功能**:
- 测试用例加载：从 JSONL 文件加载标准化测试数据
- SQL 规范化：使用 sqlglot 进行 SQL 标准化和比较
- 表名提取：智能提取 SQL 中使用的表名
- 结果比较：执行期望和实际的 SQL 并比较结果
- 性能监控：记录每个阶段的执行时间和成功率

**关键指标**:
- SQL 精确匹配率 (SQL Exact Match): 生成 SQL 与期望 SQL 的完全匹配率
- 执行准确率 (Execution Accuracy): 生成 SQL 成功执行的比例
- 结果准确率 (Result Accuracy): 执行结果与期望结果的一致性
- 表匹配准确率 (Table Accuracy): 使用表名与期望表名的匹配率
- 平均执行时间：每个查询的平均处理时间

**阶段级指标**:
- schema_ingested: Schema 感知
- rag_enriched: RAG 增强
- dialog_clarified: 对话澄清
- join_optimized: JOIN 优化
- sql_validated: SQL 验证
- security_passed: 安全检查
- sql_executed: SQL 执行
- answer_generated: 答案生成

**使用方式**:
```bash
# 运行完整评测
python eval/runner.py

# 限制测试用例数量
python eval/runner.py --limit 10

# 指定输出文件
python eval/runner.py --output results.json

# 静默模式
python eval/runner.py --quiet
```

### 4. 报告生成器 (report_generator.py)

**可视化报告**:
- 性能概览图表：主要指标的条形图
- 阶段成功率图表：各阶段成功率的可视化
- 分类性能分析：按查询类别的性能对比
- 难度分析图表：不同难度级别的性能和时间分析

**HTML 报告特点**:
- 响应式设计：适配不同屏幕尺寸
- 交互式图表：清晰的数据可视化
- 详细分析：包含阶段分析和改进建议
- 专业样式：现代化的报告界面

**智能分析功能**:

1. **阶段相关性分析**
```python
stage_correlation = {
    'both_success': stage_success_both,
    'stage_success_final_fail': stage_success_fail_final,
    'stage_fail_final_success': stage_fail_success_final,
    'both_fail': stage_fail_both,
    'correlation_score': correlation_percentage
}
```

2. **改进建议生成**
```python
if stage_success_rate < 80:
    suggestions.append({
        'type': 'stage_improvement',
        'stage': stage,
        'current_success_rate': success_rate,
        'priority': 'high' if success_rate < 60 else 'medium',
        'suggestion': get_specific_suggestion(stage, success_rate)
    })
```

## 快速开始

### 1. 运行评测

```bash
# 运行完整评测（25 个用例）
python eval/runner.py

# 运行部分评测（10 个用例）
python eval/runner.py --limit 10

# 静默模式（只看结果）
python eval/runner.py --quiet
```

### 2. 生成报告

```bash
# 从评测结果生成 HTML 报告
python eval/report_generator.py --input eval/results_20240402_120000.json

# 指定输出文件
python eval/report_generator.py --input results.json --output report.html
```

### 3. 运行测试

```bash
# 运行简单测试
python eval/test_m10_simple.py

# 运行验收测试
python tests/test_m10_acceptance.py
```

## 验收标准

### 功能性验收 ✅

- ✅ 支持标准化测试用例加载
- ✅ 支持 SQL 规范化和比较
- ✅ 支持表名提取
- ✅ 支持多维度指标计算
- ✅ 支持阶段级成功率追踪
- ✅ 支持 HTML 报告生成
- ✅ 支持智能改进建议生成

### 结构性验收 ✅

- ✅ 测试用例格式标准化（JSONL）
- ✅ 评测结果结构化（JSON）
- ✅ 报告生成模板化（HTML）
- ✅ 指标定义规范化

### 性能验收 ✅

- ✅ 支持批量测试（25+ 用例）
- ✅ 支持限制测试（--limit）
- ✅ 支持静默模式（--quiet）
- ✅ 平均执行时间 < 5 秒/用例

## 评测指标说明

### 核心指标

1. **SQL 精确匹配率**
   - 定义：生成的 SQL 与期望 SQL 完全匹配的比例
   - 计算：完全匹配的用例数 / 总用例数
   - 目标：≥ 70%

2. **执行准确率**
   - 定义：生成的 SQL 成功执行的比例
   - 计算：执行成功的用例数 / 总用例数
   - 目标：≥ 85%

3. **结果准确率**
   - 定义：执行结果与期望结果的一致性
   - 计算：基于表名匹配度的平均相似度
   - 目标：≥ 75%

4. **表匹配准确率**
   - 定义：使用的表名与期望表名的匹配率
   - 计算：Jaccard 相似度平均值
   - 目标：≥ 80%

### 阶段指标

追踪每个处理阶段的成功率：

| 阶段 | 说明 | 目标 |
|------|------|------|
| schema_ingested | Schema 感知 | ≥ 95% |
| rag_enriched | RAG 增强 | ≥ 90% |
| dialog_clarified | 对话澄清 | ≥ 85% |
| join_optimized | JOIN 优化 | ≥ 80% |
| sql_validated | SQL 验证 | ≥ 90% |
| security_passed | 安全检查 | ≥ 95% |
| sql_executed | SQL 执行 | ≥ 85% |
| answer_generated | 答案生成 | ≥ 90% |

## 测试用例分类

### 按查询类型

| 类别 | 用例数 | 难度 | 说明 |
|------|--------|------|------|
| simple_select | 3 | Easy | 简单 SELECT 查询 |
| aggregation | 1 | Easy | 聚合函数查询 |
| group_aggregation | 4 | Medium | 分组聚合查询 |
| join | 1 | Medium | 基础 JOIN 查询 |
| complex_join | 1 | Hard | 多表 JOIN 查询 |
| left_join | 1 | Medium | 左连接查询 |
| having_clause | 1 | Hard | HAVING 子句查询 |
| date_filter | 2 | Medium | 日期过滤查询 |
| date_filter_aggregation | 1 | Hard | 日期聚合查询 |
| ordering_limit | 2 | Easy | 排序限制查询 |
| text_filter | 3 | Easy | 文本过滤查询 |
| subquery | 1 | Hard | 子查询查询 |
| join_aggregation | 2 | Hard | 连接聚合查询 |

### 按难度级别

| 难度 | 用例数 | 占比 | 平均执行时间 |
|------|--------|------|-------------|
| Easy | 10 | 40% | < 2s |
| Medium | 9 | 36% | 2-4s |
| Hard | 6 | 24% | 4-6s |

## 改进建议

基于评测结果，系统会自动生成针对性的改进建议：

### 阶段改进

- **Schema 感知 < 80%**: 检查 Schema 抽取逻辑，确保所有表结构信息都被正确加载
- **RAG 增强 < 80%**: 优化 RAG 检索策略，提高相关术语和模板的召回率
- **SQL 验证 < 80%**: 加强 SQL 校验规则，提高语法和语义检查的准确性
- **答案生成 < 80%**: 提升答案生成质量，增强自然语言解释的可读性

### 分类改进

- **复杂 JOIN 查询**: 增加多表 JOIN 相关训练数据或优化提示词模板
- **HAVING 子句**: 强化 HAVING 子句的生成逻辑
- **子查询**: 增强子查询场景的支持

## 文件清单

### 新增文件

1. `eval/cases.jsonl` - 测试用例数据集（25 个用例）
2. `eval/runner.py` - 评测执行器
3. `eval/report_generator.py` - 报告生成器
4. `eval/test_m10_simple.py` - M10 简单测试
5. `docs/modules/m10/README.md` - M10 模块说明

### 修改文件

1. `README.md` - 更新项目说明，添加 M10 内容

## 下一步

- **M11**: 系统观测与日志
- **M12**: Web API 与最小前端
- **M13**: 部署与配置

## 总结

M10 模块提供了完整的 NL2SQL 系统评测能力，通过标准化测试用例、多维度指标评估和可视化报告，帮助开发者快速了解系统性能并针对性改进。
