# M8 - 多表联结与少样本模板

## 模块目标

M8 模块旨在实现多表联结查询的智能处理，通过数据库关系分析、JOIN 路径生成、增强 Few-shot 模板和智能 JOIN 优化，提高多表查询的准确性和效率。

## 核心功能

### 1. 数据库关系分析
- **表结构分析**: 解析每个表的字段、主键、外键信息
- **关系提取**: 基于外键自动检测表间关系
- **关系类型判断**: 识别一对一、一对多、多对多关系
- **连接性分析**: 构建表间的关系图谱

### 2. JOIN 路径生成算法
- **最短路径算法**: 使用 BFS 算法找到表间最短连接路径
- **主表识别**: 基于问题内容智能确定查询的主表
- **联结顺序优化**: 按照逻辑关系优化表的联结顺序
- **完整路径验证**: 确保所有需要的表都能被连接

### 3. 增强 Few-shot 模板
- **多表联结示例**: 提供 6 个典型的多表 JOIN 查询示例
- **表别名规范**: 为多表查询生成一致的表别名
- **联结类型指导**: 说明 INNER、LEFT、RIGHT JOIN 的使用场景
- **复杂查询模式**: 涵盖聚合、分组、排序等复杂模式

### 4. 智能 JOIN 优化
- **多表需求检测**: 识别需要多表联接的查询关键词和模式
- **实体提取**: 从问题中提取相关的业务实体
- **表建议生成**: 基于 RAG 和 schema 信息推荐相关表
- **联结计划构建**: 生成详细的 JOIN 执行计划

## 技术实现

### 核心文件

- **`graphs/nodes/analyze_relations.py`**: 数据库关系分析节点
- **`graphs/nodes/generate_join_path.py`**: JOIN 路径生成节点
- **`tools/fewshot_templates.py`**: 增强 Few-shot 模板
- **`tools/join_optimizer.py`**: 智能 JOIN 优化
- **`graphs/state.py`**: 状态管理（添加 M8 相关字段）
- **`graphs/base_graph.py`**: LangGraph 工作流集成
- **`graphs/nodes/generate_sql.py`**: 利用 JOIN 信息生成 SQL
- **`prompts/nl2sql.txt`**: 提示词模板（添加 JOIN 信息占位符）
- **`tests/test_m8_acceptance.py`**: 验收测试

### 工作流程

1. **解析意图**: 解析用户问题，提取基础信息
2. **加载 Schema**: 从数据库动态抽取表结构
3. **分析关系**: 分析表间关系，构建关系图谱
4. **生成 JOIN 路径**: 生成最优 JOIN 路径，包括主表识别和联结顺序优化
5. **RAG 检索**: 检索相关行业术语和 SQL 模板
6. **生成 SQL**: 利用 JOIN 信息和 RAG 证据生成 SQL
7. **校验 SQL**: 语法、Schema、安全校验
8. **执行 SQL**: 通过沙箱执行 SQL 并返回结果

## LangGraph 工作流结构

### M8 模式（多表联结）

```
┌─────────────────┐
│  parse_intent   │ 解析用户意图
└────────┬────────┘
         │
         v
┌─────────────────┐
│  schema_loader  │ 加载数据库 Schema
└────────┬────────┘
         │
         v
┌──────────────────┐
│ analyze_relations│ 分析表间关系，构建关系图谱
└────────┬─────────┘
         │
         v
┌──────────────────┐
│generate_join_path│ 生成最优 JOIN 路径
└────────┬─────────┘
         │
         v
┌─────────────────┐
│  generate_sql   │ 利用 JOIN 信息生成 SQL
└────────┬────────┘
         │
         v
┌─────────────────┐
│  validate_sql   │ 校验 SQL（语法、Schema、安全）
└────────┬────────┘
         │
         ├─[通过]─> ┌─────────────────┐
         │          │  execute_sql    │ 执行 SQL
         │          └────────┬────────┘
         │                   │
         │                   v
         │          ┌─────────────────┐
         │          │      echo       │ 输出结果
         │          └────────┬────────┘
         │                   │
         │                   v
         │               [END]
         │
         └─[失败]─> ┌─────────────────┐
                    │  critique_sql   │ 批评 SQL
                    └────────┬────────┘
                             │
                             v
                    ┌─────────────────┐
                    │  validate_sql   │ 重新校验（最多 3 次）
                    └─────────────────┘
```

### M8 + M6 模式（多表联结 + RAG）

```
┌─────────────────┐
│  parse_intent   │ 解析用户意图
└────────┬────────┘
         │
         v
┌─────────────────┐
│  schema_loader  │ 加载数据库 Schema
└────────┬────────┘
         │
         v
┌──────────────────┐
│ analyze_relations│ 分析表间关系，构建关系图谱
└────────┬─────────┘
         │
         v
┌──────────────────┐
│generate_join_path│ 生成最优 JOIN 路径
└────────┬─────────┘
         │
         v
┌─────────────────┐
│  rag_retrieval  │ RAG 检索相关术语和 SQL 模板
└────────┬────────┘
         │
         v
┌─────────────────┐
│  generate_sql   │ 利用 JOIN 信息和 RAG 证据生成 SQL
└────────┬────────┘
         │
         v
┌─────────────────┐
│  validate_sql   │ 校验 SQL（语法、Schema、安全）
└────────┬────────┘
         │
         ├─[通过]─> ┌─────────────────┐
         │          │  execute_sql    │ 执行 SQL
         │          └────────┬────────┘
         │                   │
         │                   v
         │          ┌─────────────────┐
         │          │      echo       │ 输出结果
         │          └────────┬────────┘
         │                   │
         │                   v
         │               [END]
         │
         └─[失败]─> ┌─────────────────┐
                    │  critique_sql   │ 批评 SQL
                    └────────┬────────┘
                             │
                             v
                    ┌─────────────────┐
                    │  validate_sql   │ 重新校验（最多 3 次）
                    └─────────────────┘
```

### M8 + M7 模式（多表联结 + 多轮对话）

```
┌─────────────────┐
│  parse_intent   │ 解析用户意图
└────────┬────────┘
         │
         v
┌─────────────────┐
│  schema_loader  │ 加载数据库 Schema
└────────┬────────┘
         │
         v
┌─────────────────┐
│  clarify_intent │ 澄清用户意图
└────────┬────────┘
         │
         v
┌──────────────────────┐
│generate_clarification│ 生成澄清问题
└────────┬─────────────┘
         │
         v
┌─────────────────┐
│ normalize_query │ 规范化用户查询
└────────┬────────┘
         │
         v
┌──────────────────┐
│ analyze_relations│ 分析表间关系，构建关系图谱
└────────┬─────────┘
         │
         v
┌──────────────────┐
│generate_join_path│ 生成最优 JOIN 路径
└────────┬─────────┘
         │
         v
┌─────────────────┐
│  generate_sql   │ 利用 JOIN 信息生成 SQL
└────────┬────────┘
         │
         v
┌─────────────────┐
│  validate_sql   │ 校验 SQL（语法、Schema、安全）
└────────┬────────┘
         │
         ├─[通过]─> ┌─────────────────┐
         │          │  execute_sql    │ 执行 SQL
         │          └────────┬────────┘
         │                   │
         │                   v
         │          ┌─────────────────┐
         │          │      echo       │ 输出结果
         │          └────────┬────────┘
         │                   │
         │                   v
         │               [END]
         │
         └─[失败]─> ┌─────────────────┐
                    │  critique_sql   │ 批评 SQL
                    └────────┬────────┘
                             │
                             v
                    ┌─────────────────┐
                    │  validate_sql   │ 重新校验（最多 3 次）
                    └─────────────────┘
```

### 节点说明

| 节点名称 | 功能描述 | 输入 | 输出 |
|---------|---------|------|------|
| parse_intent | 解析用户意图 | question | intent |
| schema_loader | 加载数据库 Schema | - | schema |
| analyze_relations | 分析表间关系 | schema, question | table_analysis, relations, relation_graph |
| generate_join_path | 生成 JOIN 路径 | table_analysis, relations | join_path, table_aliases, join_statements |
| rag_retrieval | RAG 检索 | question | rag_evidence |
| generate_sql | 生成 SQL | question, schema, join_path, rag_evidence | candidate_sql |
| validate_sql | 校验 SQL | candidate_sql | validation |
| critique_sql | 批评 SQL | candidate_sql, validation | candidate_sql (修正后) |
| execute_sql | 执行 SQL | candidate_sql | execution |
| echo | 输出结果 | state | - |

### 状态字段

M8 模块添加了以下状态字段：

```python
# M8: 多表联结
table_analysis: Optional[Dict[str, Any]]  # 表结构分析结果
relations: Optional[List[Dict[str, Any]]]  # 表间关系列表
relation_graph: Optional[Dict[str, List[str]]]  # 关系图谱
join_path: Optional[Dict[str, Any]]  # JOIN 路径信息
table_aliases: Optional[Dict[str, str]]  # 表别名映射
join_statements: Optional[List[str]]  # JOIN 语句列表
join_plan: Optional[Dict[str, Any]]  # JOIN 执行计划
multi_table_need: Optional[bool]  # 是否需要多表查询
```

## 验收标准

### 功能要求
- ✅ 多表需求检测准确率 ≥ 80%
- ✅ JOIN 路径生成正确性 ≥ 75%
- ✅ 表别名使用规范性
- ✅ 外键关系正确性 ≥ 90%
- ✅ 多表用例执行准确率 ≥ 70%

### 性能要求
- ✅ JOIN 路径准确性 ≥ 80%
- ✅ 多表执行准确率 ≥ 70%
- ✅ 复杂 JOIN 处理能力
- ✅ 表联结顺序优化

## 快速开始

### 运行 M8 模式

```bash
# 运行 M8 多表联结测试
python graphs/base_graph.py --enable-join

# 运行 M8 验收测试
python tests/test_m8_acceptance.py
```

### 示例查询

**示例 1: 多表查询**
```
问题: 查询每个客户的订单总金额

# 生成的 SQL 可能如下:
SELECT c.name, SUM(o.total_amount) AS total_order_amount
FROM customers AS c
INNER JOIN orders AS o ON c.customer_id = o.customer_id
GROUP BY c.name
ORDER BY total_order_amount DESC;
```

**示例 2: 复杂多表查询**
```
问题: 查询每个产品的销售数量和总金额

# 生成的 SQL 可能如下:
SELECT p.product_name, SUM(oi.quantity) AS total_quantity, SUM(oi.quantity * oi.price) AS total_amount
FROM products AS p
INNER JOIN order_items AS oi ON p.product_id = oi.product_id
GROUP BY p.product_name
ORDER BY total_quantity DESC;
```

## 技术栈

- **LangGraph**: 状态图编排框架
- **Python**: 核心编程语言
- **SQL**: 结构化查询语言
- **正则表达式**: 用于解析 Schema 和外键关系
- **BFS 算法**: 用于生成最短 JOIN 路径
- **RAG**: 增强语言模型对行业黑话的理解

## 故障排除

### 常见问题

**问题 1: 关系提取失败**
- **原因**: 外键描述格式不匹配
- **解决方案**: 确保外键描述使用标准格式，如 "外键，关联 表名.列名"

**问题 2: 多表需求检测错误**
- **原因**: 检测逻辑过于宽松
- **解决方案**: 检查问题是否包含明确的多表关键词，如 "每个"、"统计" 等

**问题 3: JOIN 路径生成错误**
- **原因**: 表间关系图谱构建失败
- **解决方案**: 确保表间存在有效的外键关系

## 下一步

- **M9 (09-answer-builder)**: 结果解释与自然语言回答
- **M10 (10-eval-benchmark)**: 系统评测框架
- **M11 (11-observability)**: 系统观测与日志
- **M12 (12-api-ui)**: Web API 与最小前端
- **M13 (13-deploy)**: 部署与配置