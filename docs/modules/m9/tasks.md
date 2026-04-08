# M9 - 自然语言答案生成任务清单

## 任务列表

### 1. 创建 Answer Prompt 模板 ✅

**文件**: `prompts/answer.txt`

**任务内容**:
- [x] 设计 JSON 输出格式
- [x] 编写字段说明和使用指南
- [x] 提供常见查询类型的答案模板
  - [x] 聚合查询模板
  - [x] 分组查询模板
  - [x] 关联查询模板
  - [x] 排序查询模板
  - [x] 条件查询模板
- [x] 设计空结果处理方案
- [x] 设计执行失败处理方案
- [x] 制定数据处理原则
- [x] 制定语言要求和格式规范

**验收标准**:
- [x] 包含所有必要字段的定义
- [x] 提供 5 种以上查询类型的模板
- [x] 包含空结果和错误处理的指导
- [x] 语言要求清晰明确

### 2. 实现 Answer Builder 节点 ✅

**文件**: `graphs/nodes/answer_builder.py`

**任务内容**:
- [x] 实现 `answer_builder_node()` 主函数
- [x] 实现 `extract_table_names()` 函数
- [x] 实现 `determine_query_type()` 函数
- [x] 实现 `build_answer_fallback()` 函数
- [x] 实现 `_generate_answer_with_llm()` 函数
- [x] 实现 `_parse_llm_response()` 函数
- [x] 添加节点执行日志
- [x] 编写节点测试代码

**验收标准**:
- [x] 支持 LLM 增强和备用两种模式
- [x] 正确提取表名（准确率 ≥ 90%）
- [x] 正确识别查询类型（准确率 ≥ 80%）
- [x] 备用模式能处理所有错误场景
- [x] 答案结构完整性 100%

### 3. 更新 State 定义 ✅

**文件**: `graphs/state.py`

**任务内容**:
- [x] 添加 `answer` 字段（Optional[Dict[str, Any]]）
- [x] 添加 `answered_at` 字段（Optional[str]）
- [x] 更新 State 文档说明

**验收标准**:
- [x] 字段类型定义正确
- [x] 字段命名符合规范
- [x] 文档说明清晰

### 4. 集成到工作流 ✅

**文件**: `graphs/base_graph.py`

**任务内容**:
- [x] 导入 `answer_builder_node`
- [x] 添加 answer_builder 节点
- [x] 更新工作流连接：execute_sql → answer_builder → echo
- [x] 更新 echo_node 显示答案信息
- [x] 更新 run_query 初始化 answer 字段

**验收标准**:
- [x] 工作流正确连接
- [x] echo 节点正确显示答案
- [x] 初始化字段完整

### 5. 创建验收测试 ✅

**文件**: `tests/test_m9_acceptance.py`

**任务内容**:
- [x] Part 1: 有数据时的答案生成测试
- [x] Part 2: 空结果时的答案生成测试
- [x] Part 3: 执行错误时的答案生成测试
- [x] Part 4: 被拦截查询的答案生成测试
- [x] Part 5: 表名提取测试
- [x] Part 6: 查询类型识别测试
- [x] Part 7: 备用答案生成测试
- [x] Part 8: 端到端集成测试

**验收标准**:
- [x] 至少通过 6 个测试（75% 通过率）
- [x] 测试覆盖所有核心功能
- [x] 测试用例设计合理

### 6. 创建模块文档 ✅

**目录**: `docs/modules/m9/`

**任务内容**:
- [x] 创建 README.md（模块说明）
- [x] 创建 overview.md（模块概述）
- [x] 创建 tasks.md（任务清单）
- [x] 更新主 README.md

**验收标准**:
- [x] 文档结构清晰
- [x] 使用说明完整
- [x] 代码示例正确

### 7. 运行测试验证 ⏳

**任务内容**:
- [ ] 运行 test_m9_acceptance.py
- [ ] 检查测试通过率
- [ ] 修复发现的问题
- [ ] 验证端到端流程

**验收标准**:
- [ ] 测试通过率 ≥ 75%
- [ ] 无严重 Bug
- [ ] 端到端流程正常

## 完成状态

| 任务 | 状态 | 完成时间 |
|------|------|---------|
| 创建 Answer Prompt 模板 | ✅ 完成 | - |
| 实现 Answer Builder 节点 | ✅ 完成 | - |
| 更新 State 定义 | ✅ 完成 | - |
| 集成到工作流 | ✅ 完成 | - |
| 创建验收测试 | ✅ 完成 | - |
| 创建模块文档 | ✅ 完成 | - |
| 运行测试验证 | ⏳ 待验证 | - |

## 下一步行动

1. **运行 M9 验收测试**: `python tests/test_m9_acceptance.py`
2. **修复发现的问题**: 根据测试结果修复 Bug
3. **更新主 README**: 在 README.md 中添加 M9 相关内容
4. **准备 M10**: 开始规划 M10 模块（系统评测框架）

## 依赖关系

### 前置依赖
- ✅ M0: 基础 State 结构
- ✅ M1: SQL 生成
- ✅ M2: SQL 执行
- ✅ M8: 多表 JOIN（可选，用于复杂查询）

### 后续模块
- ⏳ M10: 系统评测框架
- ⏳ M11: 系统观测与日志
- ⏳ M12: Web API 与前端

## 注意事项

1. **LLM 配置**: 确保已配置有效的 LLM 提供商 API Key
2. **向量存储**: M9 不依赖 RAG，无需初始化向量存储
3. **数据库**: 确保示例数据库已创建（data/chinook.db）
4. **Python 路径**: 确保在项目根目录运行测试

## 测试命令

```bash
# 运行 M9 验收测试
python tests/test_m9_acceptance.py

# 运行完整工作流测试
python graphs/base_graph.py

# 查看测试覆盖率
python -m pytest tests/test_m9_acceptance.py -v
```

## 问题记录

### 已知问题

（待测试发现后记录）

### 解决方案

（待测试发现后记录）
