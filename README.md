# M0-M13: 项目脚手架、提示词工程、数据库操作、Schema 感知、SQL 校验与执行安全、RAG 行业黑话理解、多轮对话与澄清、多表联结与少样本模板、自然语言答案生成、评测框架、可观测性、Web API 与前端、部署与配置

## 模块目标

- **M0**: 构建最小可运行 LangGraph 程序,具备基础输入输出与配置读取能力
- **M1**: 使用提示词工程让 LLM 将自然语言转换为 SQL 语句
- **M2**: 通过 Function Call 执行数据库操作,返回查询结果
- **M3**: 动态抽取数据库 Schema,让模型只使用真实存在的表与列
- **M4**: SQL 校验与自我修复,使用 sqlglot 语法校验 + LLM Critique 自修复循环
- **M5**: 执行安全与沙箱,多层安全防护 + 只读连接 + 执行日志
- **M6**: RAG 行业黑话理解,构建行业术语映射表与 QA 对应集,向量化存入 FAISS,在生成 SQL 前检索关联模板增强提示词
- **M7**: 多轮对话与澄清,识别模糊问题并主动向用户澄清,提升 SQL 生成的准确性
- **M8**: 多表联结与少样本模板，智能检测多表需求，生成最优 JOIN 路径，提供增强 Few-shot 模板
- **M9**: 自然语言答案生成，将 SQL 查询结果转换为用户友好的自然语言解释
- **M10**: 评测框架，实现标准化测试、性能评估和详细报告生成
- **M11**: 可观测性，实现结构化日志、链路追踪、失败回放和性能分析
- **M12**: Web API 与前端，提供 RESTful API 后端和 Streamlit 交互式前端界面
- **M13**: 部署与配置，实现 Docker 容器化、多环境配置、一键部署自动化、数据自动导入和生产级安全设置

## 关键功能点

- ✅ 构建基础 State 结构
- ✅ 搭建 `base_graph.py`(含输入与回显节点)
- ✅ 统一读取 `.env` 与 `configs/dev.yaml`
- ✅ M0 基础图结构: `parse_intent → echo → END`
- ✅ M1 扩展图结构: `parse_intent → generate_sql → echo → END`
- ✅ M2 扩展图结构: `parse_intent → generate_sql → execute_sql → echo → END`
- ✅ M3 扩展图结构: `parse_intent → schema_loader → generate_sql → execute_sql → echo → END`
- ✅ M4 扩展图结构: `parse_intent → schema_loader → generate_sql → validate_sql → [critique → validate] → execute_sql → echo → END`
- ✅ M5 扩展图结构: 同 M4,execute\_sql 节点集成沙箱执行与日志记录
- ✅ M6 扩展图结构: `parse_intent → schema_loader → rag_retrieval → generate_sql → validate_sql → [critique → validate] → execute_sql → echo → END`
- ✅ 设计 NL2SQL 提示词模板 (Few-shot 学习 + 动态 Schema 注入 + RAG 证据)
- ✅ 实现 SQL 生成节点 (动态 Schema 感知 + RAG 增强)
- ✅ 实现数据库工具函数 (只读查询 + 安全防护 + Schema 抽取)
- ✅ 实现 SQL 执行节点 (M5: 沙箱执行 + 行数限制 + 超时控制)
- ✅ 实现 Schema 加载节点 (动态抽取数据库表结构)
- ✅ 实现 SQL 校验节点 (M4: sqlglot 语法校验 + Schema 校验 + 安全校验)
- ✅ 实现 LLM Critique 自修复节点 (M4: 错误 SQL 自动修复,最多 3 次重试)
- ✅ 实现条件路由 (M4: should\_retry 根据校验结果决定执行或修复)
- ✅ 实现 SQL 执行沙箱 (M5: 6 层安全防护)
- ✅ 实现 SQL 执行日志 (M5: 记录执行历史与拦截原因)
- ✅ 实现 RAG 检索节点 (M6: 行业术语 + SQL 模板检索)
- ✅ 实现向量存储 (M6: FAISS 索引 + 术语/QA 对向量化)
- ✅ 实现文本嵌入 (M6: 支持 Qwen/OpenAI/本地模型)
- ✅ 实现行业术语映射表 (M6: 20 个术语,包含电商/金融/通用黑话)
- ✅ 实现 QA 对应集 (M6: 41 个历史问题和 SQL 模板)
- ✅ 自动创建示例数据库 (5 张表, 56 条数据)
- ✅ 实现模糊问题识别节点 (M7: 检测时间/聚合/筛选/上下文/复杂问题)
- ✅ 实现智能澄清问题生成节点 (M7: 根据模糊类型生成针对性澄清)
- ✅ 实现多轮对话状态管理 (M7: DialogManager 对话历史和轮次管理)
- ✅ 实现问题规范化节点 (M7: 合并原始问题和澄清响应)
- ✅ 集成 M7 节点到 LangGraph 工作流 (多轮对话支持)
- ✅ 实现数据库关系分析节点 (M8: 解析表结构、提取关系、构建关系图)
- ✅ 实现 JOIN 路径生成节点 (M8: BFS 最短路径、主表识别、联结顺序优化)
- ✅ 实现增强 Few-shot 模板 (M8: 6 个多表 JOIN 示例、表别名规范、联结类型指导)
- ✅ 实现智能 JOIN 优化 (M8: 多表需求检测、实体提取、表建议生成、联结计划构建)
- ✅ 集成 M8 节点到 LangGraph 工作流 (多表联结支持)
- ✅ 实现 Answer Builder 节点 (M9: SQL 结果转自然语言答案)
- ✅ 实现 Answer Prompt 模板 (M9: 结构化 JSON 输出、查询类型识别、空结果处理)
- ✅ 集成 M9 节点到 LangGraph 工作流 (execute\_sql → answer\_builder → echo)
- ✅ 实现评测执行器 (M10: 标准化测试、多维度指标、阶段追踪)
- ✅ 实现报告生成器 (M10: HTML 可视化报告、智能分析建议)
- ✅ 创建测试用例数据集 (M10: 25 个用例、覆盖多种查询类型和难度)
- ✅ 实现链路追踪管理器 (M11: TraceID 机制、结构化日志、会话回放)
- ✅ 实现日志分析器 (M11: 性能分析、错误诊断、瓶颈检测)
- ✅ 实现可观测性 CLI (M11: 日志查询、会话回放、报告生成)
- ✅ 实现 FastAPI 后端服务 (M12: RESTful API、数据验证、错误处理)
- ✅ 实现 Streamlit 前端界面 (M12: 查询界面、历史管理、实时监控)
- ✅ 集成 M11 可观测性 (M12: TraceID 支持、性能指标、错误分析)
- ✅ 实现 API 文档与测试 (M12: Swagger/ReDoc、验收测试)
- ✅ 实现多阶段 Dockerfile (M13: base/development/production/init)
- ✅ 实现 Docker Compose 多环境配置 (M13: dev/prod/init)
- ✅ 实现一键部署脚本 (M13: deploy.sh)
- ✅ 实现数据自动初始化 (M13: init_data.py)
- ✅ 实现 Nginx 反向代理配置 (M13: 生产环境)
- ✅ 实现 Prometheus 监控配置 (M13: 可观测性)

## 项目结构

```
rookie-nl2sql/
├── graphs/
│   ├── state.py              # State 定义 (M4: +validation/retry_count, M5: +execution_log, M6: +rag_evidence, M7: +dialog相关字段, M8: +join相关字段)
│   ├── base_graph.py         # 基础图实现 (M4: +validate/critique, M5: +sandbox, M6: +rag_retrieval, M7: +dialog, M8: +join)
│   └── nodes/
│       ├── __init__.py
│       ├── generate_sql.py   # M1: SQL 生成节点 (M3: 动态 Schema, M6: RAG 增强, M7: 使用规范化问题, M8: 利用 JOIN 信息)
│       ├── execute_sql.py    # M2: SQL 执行节点 (M5: 沙箱执行 + 日志)
│       ├── schema_loader.py  # M3: Schema 加载节点
│       ├── validate_sql.py   # M4: SQL 校验节点 (语法/Schema/安全 + 条件路由)
│       ├── critique_sql.py   # M4: LLM Critique 自修复节点
│       ├── rag_retrieval.py # M6: RAG 检索节点 (行业术语 + SQL 模板)
│       ├── clarify_intent.py # M7: 模糊问题识别节点
│       ├── generate_clarification.py # M7: 智能澄清问题生成节点
│       ├── normalize_query.py # M7: 问题规范化节点
│       ├── analyze_relations.py # M8: 数据库关系分析节点
│       ├── generate_join_path.py # M8: JOIN 路径生成节点
│       └── answer_builder.py # M9: 自然语言答案生成节点
├── tools/
│   ├── __init__.py
│   ├── db.py                 # M2: 数据库工具函数 (M3: Schema 抽取)
│   ├── sandbox.py            # M5: SQL 执行沙箱 (6 层安全防护)
│   ├── sql_logger.py         # M5: SQL 执行日志记录器
│   ├── embedding.py          # M6: 文本嵌入 (Qwen/OpenAI/本地模型)
│   ├── vector_store.py       # M6: FAISS 向量存储 (术语/QA 对索引)
│   ├── rag_retriever.py     # M6: RAG 检索器 (术语/QA 检索 + 格式化)
│   ├── init_vector_store.py  # M6: 向量存储初始化脚本
│   ├── dialog_manager.py   # M7: 对话管理器
│   ├── fewshot_templates.py # M8: 增强 Few-shot 模板
│   └── join_optimizer.py    # M8: 智能 JOIN 优化
├── prompts/
│   ├── nl2sql.txt            # M1/M3/M6/M8: NL2SQL 提示词模板 (动态 Schema + RAG 证据 + JOIN 信息)
│   ├── critique.txt          # M4: SQL 修复提示词模板
│   └── answer.txt            # M9: 自然语言答案生成提示词模板
├── configs/
│   ├── config.py             # 配置加载器
│   └── dev.yaml              # 开发环境配置 (M5: +security 配置)
├── data/
│   ├── chinook.db            # M2: 示例数据库 (自动生成)
│   ├── jargon_vectors_terms.index  # M6: FAISS 术语索引
│   ├── jargon_vectors_terms.pkl    # M6: FAISS 术语元数据
│   ├── jargon_vectors_qa.index     # M6: FAISS QA 对索引
│   ├── jargon_vectors_qa.pkl       # M6: FAISS QA 对元数据
│   └── jargon_knowledge_base.py # M6: 行业术语映射表与 QA 对应集
├── scripts/
│   └── init_db.py            # M2: 数据库初始化脚本
├── tests/
│   ├── test_m0_acceptance.py # M0 验收测试
│   ├── test_m1_acceptance.py # M1 验收测试
│   ├── test_m2_acceptance.py # M2 验收测试
│   ├── test_m3_acceptance.py # M3 验收测试
│   ├── test_m4_acceptance.py # M4 验收测试 (7 Part, 35 测试点)
│   ├── test_m5_acceptance.py # M5 验收测试 (8 Part, 38 测试点)
│   ├── test_m6_acceptance.py # M6 验收测试 (6 Part, 完整 RAG 流程)
│   ├── test_m7_acceptance.py # M7 验收测试 (5 Part, 完整对话流程)
│   ├── test_m8_acceptance.py # M8 验收测试 (5 Part, 多表联结流程)
│   ├── test_m9_acceptance.py # M9 验收测试 (8 Part, 答案生成流程)
│   ├── test_m10_acceptance.py # M10 验收测试 (4 Part, 评测框架)
│   ├── test_m11_acceptance.py # M11 验收测试 (可观测性)
│   ├── test_m12_api.py       # M12 API 单元测试
│   ├── test_m12_acceptance.py # M12 验收测试 (Web API)
│   └── compare_m5_m6_with_db.py # M5 vs M6 对比测试 (真实数据库执行)
├── api/                      # M12: FastAPI 后端
│   ├── __init__.py           # 模块导出
│   ├── main.py               # FastAPI 主应用
│   └── models.py             # Pydantic 数据模型
├── frontend/                 # M12: Streamlit 前端
│   ├── __init__.py           # 模块初始化
│   └── app.py                # Streamlit 应用
├── graphs/observability/     # M11: 可观测性模块
│   ├── __init__.py           # 模块导出
│   ├── models.py             # TraceEvent 数据模型
│   ├── trace_manager.py      # 链路追踪管理器
│   └── log_analyzer.py       # 日志分析器
├── eval/                     # M10: 评测框架
│   ├── cases.jsonl           # 测试用例数据集 (25 个用例)
│   ├── runner.py             # 评测执行器
│   ├── report_generator.py   # 报告生成器
│   └── test_m10_simple.py    # M10 简单测试
├── docs/
│   └── modules/
│       ├── m0/               # M0 模块文档
│       ├── m1/               # M1 模块文档
│       ├── m2/               # M2 模块文档
│       ├── m3/               # M3 模块文档
│       ├── m4/               # M4 模块文档
│       ├── m5/               # M5 模块文档
│       ├── m6/               # M6 模块文档
│       ├── m7/               # M7 模块文档
│       ├── m8/               # M8 模块文档
│       ├── m9/               # M9 模块文档
│       └── m10/              # M10 模块文档
├── .env.example              # 环境变量模板
├── requirements.txt          # 依赖清单
└── README.md                # 项目说明
```

## 快速开始

### 1. 环境准备

```Python
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件,选择一个 LLM 提供商并填入 API Key
# 注意: M0 阶段不需要 API Key,可以留空。M1 开始需要配置。
```

**支持的 LLM 提供商** (推荐国内用户使用 DeepSeek 或 Qwen):

- **DeepSeek** (推荐): 性价比高,国内访问快 - [获取 API Key](https://platform.deepseek.com/)
- **Qwen** (通义千问): 阿里云生态 - [获取 API Key](https://dashscope.aliyun.com/)
- **OpenAI** (可选): 需要科学上网

**配置示例** (.env 文件):

```bash
# 使用 DeepSeek (推荐)
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# 或使用 Qwen
# LLM_PROVIDER=qwen
# QWEN_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

详细配置说明请查看: [docs/LLM\_CONFIG\_GUIDE.md](docs/LLM_CONFIG_GUIDE.md)

### 3. 初始化数据

```bash
# 初始化数据库 (首次运行必须)
python scripts/init_db.py

# 初始化 RAG 向量存储 (首次运行必须)
python tools/init_vector_store.py
```

### 4. 启动服务

#### 方式一：Web API + 前端界面（推荐）

```bash
# 终端 1: 启动 API 服务
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

# 终端 2: 启动前端界面
python -m streamlit run frontend/app.py --server.port 8501
```

访问地址：
- **前端界面**: http://localhost:8501
- **健康检查**: http://localhost:8000/health
- **OpenAPI 规范**: http://localhost:8000/openapi.json

#### 方式二：命令行交互

```bash
python graphs/base_graph.py
```

### 5. 运行测试

```bash
# 测试配置加载
python configs/config.py

# 运行各模块验收测试
python tests/test_m0_acceptance.py
python tests/test_m1_acceptance.py
python tests/test_m2_acceptance.py
python tests/test_m3_acceptance.py
python tests/test_m4_acceptance.py
python tests/test_m5_acceptance.py
python tests/test_m6_acceptance.py
python tests/test_m7_acceptance.py
python tests/test_m8_acceptance.py
python tests/test_m9_acceptance.py
python tests/test_m10_acceptance.py
python tests/test_m11_acceptance.py
python tests/test_m12_acceptance.py

# 运行 M5 vs M6 对比测试
python tests/compare_m5_m6_with_db.py

# M10: 评测框架
python eval/runner.py
python eval/runner.py --limit 10  # 限制测试用例数量
python eval/report_generator.py --input eval/results_*.json  # 生成 HTML 报告
```

***

## 📖 使用指南

### Web API 使用（M12）

#### API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/api/v1/query` | POST | 执行查询 |
| `/api/v1/sessions` | GET | 列出会话 |
| `/api/v1/sessions/{id}` | GET | 会话详情 |
| `/api/v1/sessions/{id}/history` | GET | 查询历史 |
| `/api/v1/sessions/{id}/traces` | GET | 追踪信息 |
| `/api/v1/sessions/{id}/analyze` | GET | 性能分析 |
| `/api/v1/cache/stats` | GET | 缓存统计 |
| `/api/v1/cache` | DELETE | 清空缓存 |

#### curl 示例

```bash
# 健康检查
curl http://localhost:8000/health

# 执行查询
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "查询所有用户"}'

# 查看缓存状态
curl http://localhost:8000/api/v1/cache/stats

# 清空缓存
curl -X DELETE http://localhost:8000/api/v1/cache
```

#### Python 客户端示例

```python
import requests

API_URL = "http://localhost:8000"

# 执行查询
response = requests.post(
    f"{API_URL}/api/v1/query",
    json={"question": "查询销售额最高的前5个产品"}
)

result = response.json()
print(f"SQL: {result['sql']}")
print(f"Answer: {result['answer']['conclusion']}")
print(f"Tokens: {result['tokens_used']}")
print(f"Time: {result['execution_time_ms']}ms")
```

#### 多轮对话示例

```python
import requests

API_URL = "http://localhost:8000"

# 第一次请求，可能需要澄清
response = requests.post(
    f"{API_URL}/api/v1/query",
    json={"question": "查询最近的销售数据"}
)

result = response.json()

if result.get("needs_clarification"):
    print(f"需要澄清: {result['clarification_question']}")
    
    # 用户提供澄清响应
    clarification = input("请输入您的选择: ")
    
    # 第二次请求，带上澄清响应
    response = requests.post(
        f"{API_URL}/api/v1/query",
        json={
            "question": "查询最近的销售数据",
            "session_id": result["session_id"],
            "clarification_response": clarification
        }
    )
    result = response.json()

print(f"SQL: {result['sql']}")
print(f"Answer: {result['answer']['conclusion']}")
```

### 交互式查询

运行主程序进入交互式查询模式：

```bash
python graphs/base_graph.py
```

输入自然语言问题，系统会自动：

1. 解析意图
2. 加载数据库 Schema
3. 生成 SQL
4. 校验 SQL
5. 执行查询
6. 生成自然语言答案
7. 实时评估

**示例对话**：

```
Your question: 查询所有用户的姓名

=== Parse Intent Node ===
Question: 查询所有用户的姓名

=== Schema Loader Node ===
Tables found: ['customers', 'employees', 'orders', 'products', 'users']

=== Generate SQL Node ===
Generated SQL: SELECT name FROM users;

=== Validate SQL Node ===
Validation: PASSED

=== Execute SQL Node ===
✓ Success: 10 rows

=== Answer Builder Node ===
Conclusion: 共查询到 10 位用户

=== Evaluation (M10) ===
Overall Score: 100%
SQL Valid: True ✅
SQL Executable: True ✅
Answer Generated: True ✅
```

### 程序化调用

在代码中使用 `run_query()` 函数：

```python
from graphs.base_graph import run_query

# 运行查询
result = run_query("查询所有用户的姓名")

# 获取生成的 SQL
sql = result.get('candidate_sql')
print(f"SQL: {sql}")

# 获取执行结果
execution = result.get('execution')
if execution and execution.get('ok'):
    rows = execution.get('rows', [])
    print(f"结果: {rows}")

# 获取自然语言答案
answer = result.get('answer')
if answer:
    print(f"结论: {answer.get('conclusion')}")
    print(f"详细说明: {answer.get('summary')}")

# 获取评估结果
evaluation = result.get('evaluation')
if evaluation:
    print(f"评分: {evaluation.get('overall_score', 0):.1%}")
    print(f"各阶段成功率: {evaluation.get('stage_success')}")
```

### 评测系统使用

#### 运行完整评测

```bash
# 运行所有 25 个测试用例
python eval/runner.py
```

输出示例：

```
Loaded 25 test cases

[1/25] Running: 查询所有用户的姓名...
  ✓ SQL Match: True, Exec: True, Time: 2.5s

[2/25] Running: 统计用户总数...
  ✓ SQL Match: True, Exec: True, Time: 2.3s

... 

Evaluation Complete!

Metrics Summary:
  SQL Exact Match: 72.0%
  Execution Accuracy: 96.0%
  Result Accuracy: 88.0%
  Table Accuracy: 92.0%
  Avg Execution Time: 2.8s

Results saved to: eval/results_20260402_120000.json
```

#### 生成可视化报告

```bash
# 生成 HTML 报告
python eval/report_generator.py --input eval/results_20260402_120000.json

# 或指定输出文件名
python eval/report_generator.py --input eval/results_20260402_120000.json --output report.html
```

报告包含：

- 📊 性能概览（核心指标卡片）
- 📈 阶段成功率图表
- 📊 分类性能分析
- 🎯 难度分析
- 💡 智能改进建议

#### 限制测试用例数量

```bash
# 只测试前 10 个用例（快速验证）
python eval/runner.py --limit 10

# 静默模式（只显示最终结果）
python eval/runner.py --limit 5 --quiet
```

### 模块功能开关

在 `run_query()` 中可以启用/禁用特定模块：

```python
# 启用所有功能（默认）
result = run_query(
    "查询所有用户的姓名",
    enable_rag=True,      # M6: RAG 增强
    enable_dialog=False,  # M7: 多轮对话
    enable_join=True      # M8: JOIN 优化
)

# 禁用 RAG（对比测试）
result = run_query(
    "查询所有用户的姓名",
    enable_rag=False,
    enable_dialog=False,
    enable_join=True
)
```

### 自定义数据库

修改 `configs/dev.yaml` 中的数据库配置：

```yaml
# SQLite 配置示例
database:
  type: sqlite
  path: data/chinook.db

# MySQL 配置示例
database:
  type: mysql
  host: localhost
  port: 3306
  user: root
  password: your_password
  database: your_database
```

### 自定义提示词

编辑 `prompts/` 目录下的提示词模板：

- `nl2sql.txt` - SQL 生成提示词
- `critique.txt` - SQL 修复提示词
- `answer.txt` - 答案生成提示词

修改后无需重启，下次查询自动生效。

### 查看执行日志

```python
from tools.sql_logger import SQLLogger

logger = SQLLogger()

# 获取所有执行记录
logs = logger.get_all_logs()

# 获取被拦截的查询
blocked = logger.get_blocked_logs()

# 获取特定会话的日志
session_logs = logger.get_session_logs("session_id")
```

### 常见问题排查

**问题 1: API Key 错误**

```
Error: Authentication failed
```

解决：检查 `.env` 文件中的 API Key 是否正确

**问题 2: 数据库连接失败**

```
Error: Database not found
```

解决：运行 `python scripts/init_db.py` 初始化数据库

**问题 3: RAG 检索失败**

```
Error: Vector store not found
```

解决：运行 `python tools/init_vector_store.py` 初始化向量存储

**问题 4: SQL 执行被拦截**

```
⛔ Blocked: DELETE operation not allowed
```

解决：这是正常的安全保护，系统只允许 SELECT 查询

***

## 验收标准

### M0 验收标准

输入一句话,控制台能正确打印意图对象。

### M1 验收标准

在 10 条单表查询测试用例中,exact match（精确匹配）≥ 70%

### M2 验收标准

所有查询能正确返回结果表格。

### M3 验收标准

幻觉字段 ≤ 1 次 (10 条测试中最多 1 次引用不存在的表或列)。

### M4 验收标准

3 个错误用例（列名错/聚合错/别名错）可自动修复。

### M5 验收标准

恶意 SQL 被拒且返回结构化错误信息。

### M6 验收标准

在黑话数据集上,生成正确率提升 ≥ 15%。

### M7 验收标准

模糊问题识别准确率 ≥ 80%，澄清准确率 ≥ 80%，多轮对话成功率 ≥ 75%，模糊度降低 ≥ 30%。

### M8 验收标准

多表需求检测准确率 ≥ 80%，JOIN 路径生成正确性 ≥ 75%，表别名使用规范性，外键关系正确性 ≥ 90%，多表用例执行准确率 ≥ 70%。

### M9 验收标准

答案结构完整性 100%，查询类型识别准确率 ≥ 80%，空结果/错误处理覆盖率 100%，语言流畅度 ≥ 4/5。

### M10 验收标准

测试用例覆盖 ≥ 25 个，SQL 规范化准确率 ≥ 95%，评测执行成功率 ≥ 90%，HTML 报告生成成功率 100%。

### M11 验收标准

TraceID 机制正常工作，结构化日志格式正确，会话回放功能正常，性能分析功能正常，错误模式识别正常，CLI 工具正常工作。

### M12 验收标准

RESTful API 端点完整，Pydantic 数据验证正常，前端界面功能完整，M11 可观测性集成正常，验收测试通过率 100%。

### 预期输出示例 (M5)

```
==================================================
Starting NL2SQL Graph (M5 - Sandbox Execution)
==================================================

=== Parse Intent Node ===
Question: 查询所有用户的姓名
Intent: {
  "type": "query",
  "question_length": 9,
  "has_keywords": true,
  "parsed_at": "2026-03-31T11:55:30"
}

=== Schema Loader Node ===
Tables found: ['customers', 'employees', 'orders', 'products', 'users']
Schema length: 1011 chars

=== Generate SQL Node ===
Question: 查询所有用户的姓名
Calling LLM: qwen
Generated SQL: SELECT name FROM users;

=== Validate SQL Node ===
SQL: SELECT name FROM users;
Retry count: 0
Validation: PASSED

=== Execute SQL Node (Sandbox) ===
SQL: SELECT name FROM users;
✓ Success: 10 rows (0.3ms)
  Columns: ['name']
  ('user1',)
  ('user2',)
  ...

=== Echo Node ===
Session ID: 0f99cd30-f099-4464-ab6f-2a124b0a3aba
Question: 查询所有用户的姓名
Schema: 1011 chars loaded
Candidate SQL: SELECT name FROM users;
Validation OK: True
Retry Count: 0
Execution OK: True
Columns: ['name']
Row Count: 10
Execution Time: 0.3ms
Timestamp: 2026-03-31T11:55:30

Final State Keys: ['question', 'timestamp', 'session_id', 'intent',
                   'candidate_sql', 'validation', 'execution',
                   'schema', 'retry_count', 'execution_log']
Intent Parsed: ✓
Schema Loaded: ✓
SQL Generated: ✓
SQL Validated: ✓
Retry Count: 0
SQL Executed: ✓
Result Rows: 10
Execution Time: 0.3ms
```

## 核心代码说明

### State 定义 (`graphs/state.py`)

```python
class NL2SQLState(TypedDict):
    question: str                    # 用户问题
    timestamp: Optional[str]         # 时间戳
    session_id: Optional[str]        # 会话ID
    intent: Optional[Dict]           # 意图对象
    candidate_sql: Optional[str]     # M1: 生成的 SQL 语句
    validation: Optional[Dict]       # M4: SQL 校验结果
    execution: Optional[Dict]        # M2: SQL 执行结果
    schema: Optional[str]            # M3: 动态 Schema 文本
    retry_count: Optional[int]       # M4: 自修复重试计数
    execution_log: Optional[Dict]    # M5: SQL 执行日志
    rag_evidence: Optional[Dict]     # M6: RAG 检索证据 (术语 + QA 对)
    ambiguity_detection: Optional[Dict]  # M7: 模糊问题检测结果
    question_classification: Optional[Dict]  # M7: 问题分类结果
    needs_clarification: Optional[bool]  # M7: 是否需要澄清
    clarification_question: Optional[str]  # M7: 澄清问题
    clarification_type: Optional[str]  # M7: 澄清类型
    clarification_response: Optional[str]  # M7: 澄清响应
    normalized_question: Optional[str]  # M7: 规范化问题
    extracted_intent: Optional[Dict]  # M7: 提取的意图
    dialog_manager: Optional[Dict]  # M7: 对话管理器状态
    dialog_round: Optional[int]  # M7: 对话轮次
    table_analysis: Optional[Dict]  # M8: 表分析结果
    relations: Optional[List[Dict]]  # M8: 表间关系
    relation_graph: Optional[Dict]  # M8: 关系图谱
    join_path: Optional[Dict]  # M8: JOIN 路径
    table_aliases: Optional[Dict]  # M8: 表别名
    join_statements: Optional[List[str]]  # M8: JOIN 语句
    join_plan: Optional[Dict]  # M8: JOIN 计划
    multi_table_need: Optional[bool]  # M8: 是否需要多表
```

### 图结构 (`graphs/base_graph.py`)

系统支持多种模式组合，通过 `enable_rag`、`enable_dialog`、`enable_join` 参数控制：

#### 完整模式 (默认: M8 + M7 + M6)

```
用户问题
    ↓
parse_intent (意图解析)
    ↓
schema_loader (加载 Schema)
    ↓
clarify_intent (检测模糊性) ← M7 多轮对话
    ↓
generate_clarification (生成澄清问题)
    ↓
normalize_query (规范化问题)
    ↓
analyze_relations (分析表关系) ← M8 多表联结
    ↓
generate_join_path (生成 JOIN 路径)
    ↓
rag_retrieval (RAG 检索增强) ← M6 行业术语
    ↓
generate_sql (生成 SQL)
    ↓
validate_sql (校验 SQL)
    ↓
┌─────────────────────────────┐
│ 校验通过?                    │
│  是 → execute_sql           │
│  否 → critique_sql (修复)   │
│       ↓                     │
│       validate_sql (重新校验)│
└─────────────────────────────┘
    ↓
answer_builder (生成自然语言回答)
    ↓
evaluate (评估结果)
    ↓
返回结果
```

#### 模式组合

| 模式 | enable_rag | enable_dialog | enable_join | 说明 |
|------|------------|---------------|-------------|------|
| M5 (基础) | false | false | false | 基础 SQL 生成 |
| M6 (RAG) | true | false | false | 行业术语增强 |
| M7 (多轮对话) | false | true | false | 模糊问题澄清 |
| M8 (多表联结) | false | false | true | 多表 JOIN 优化 |
| M6+M7 | true | true | false | RAG + 多轮对话 |
| M6+M8 | true | false | true | RAG + 多表联结 |
| M7+M8 | false | true | true | 多轮对话 + 多表联结 |
| **完整模式** | true | true | true | 全功能开启 |

#### 节点说明

| 节点 | 模块 | 功能 |
|------|------|------|
| parse_intent | M0 | 解析用户意图 |
| schema_loader | M3 | 动态加载数据库 Schema |
| clarify_intent | M7 | 检测问题模糊性 |
| generate_clarification | M7 | 生成澄清问题 |
| normalize_query | M7 | 规范化问题 |
| analyze_relations | M8 | 分析表间关系 |
| generate_join_path | M8 | 生成最优 JOIN 路径 |
| rag_retrieval | M6 | RAG 检索增强 |
| generate_sql | M1 | LLM 生成 SQL |
| validate_sql | M4 | SQL 语法/Schema/安全校验 |
| critique_sql | M4 | LLM 自修复错误 SQL |
| execute_sql | M2/M5 | 沙箱执行 SQL |
| answer_builder | M9 | 生成自然语言回答 |
| evaluate | M10 | 评估查询结果 |

### 图节点 (`graphs/base_graph.py`)

- **parse\_intent\_node**: 解析用户意图,提取基础信息
- **schema\_loader\_node** (M3): 从数据库动态抽取 Schema
- **rag\_retrieval\_node** (M6): 检索相关行业术语和 SQL 模板,增强提示词
- **clarify\_intent\_node** (M7): 识别模糊问题并判断是否需要澄清
- **generate\_clarification\_node** (M7): 生成针对性澄清问题
- **normalize\_query\_node** (M7): 合并原始问题和澄清响应,生成规范化问题
- **analyze\_relations\_node** (M8): 分析数据库表间关系,构建关系图谱
- **generate\_join\_path\_node** (M8): 生成最优 JOIN 路径,包括主表识别和联结顺序优化
- **generate\_sql\_node** (M1): 使用 LLM 和提示词工程生成 SQL (M3: 动态 Schema 注入, M6: RAG 增强, M7: 使用规范化问题, M8: 利用 JOIN 信息)
- **validate\_sql\_node** (M4): 三层 SQL 校验 (语法/Schema/安全) + 条件路由
- **critique\_sql\_node** (M4): LLM Critique 自修复错误 SQL
- **execute\_sql\_node** (M2/M5): 通过沙箱执行 SQL 并返回查询结果
- **echo\_node**: 回显当前状态,用于验证

### SQL 校验节点 (`graphs/nodes/validate_sql.py`) — M4

- `validate_sql_syntax()`: 使用 sqlglot 进行 SQL 语法校验
- `validate_sql_schema()`: 检测幻觉字段 (不存在的表名/列名),支持表别名和列别名识别
- `validate_sql_safety()`: 安全校验 (仅允许 SELECT,阻止危险操作)
- `should_retry()`: 条件路由函数,决定执行或修复

### LLM Critique 节点 (`graphs/nodes/critique_sql.py`) — M4

- 加载 `prompts/critique.txt` 修复提示词模板
- 将错误信息、原始 SQL、Schema 发送给 LLM
- 解析 JSON 格式的修复结果
- 更新 candidate\_sql 并递增 retry\_count

### SQL 执行沙箱 (`tools/sandbox.py`) — M5

- **Layer 1**: 操作白名单 (仅允许 SELECT)
- **Layer 2**: 危险关键字检测 (DROP/DELETE/UPDATE/INSERT/ALTER/CREATE/TRUNCATE)
- **Layer 3**: 危险模式检测 (多语句注入/LOAD\_EXTENSION/ATTACH/COMMIT)
- **Layer 4**: 只读连接 (SQLite URI mode=ro)
- **Layer 5**: 行数限制 (fetchmany,默认 1000 行)
- **Layer 6**: 超时控制 (SIGALRM,默认 10 秒)
- 返回结构化错误响应 (error\_code + block\_reason + execution\_time\_ms)

### SQL 执行日志 (`tools/sql_logger.py`) — M5

- `SQLLogger.log()`: 记录每次执行的详细信息
- `SQLLogger.get_blocked_logs()`: 获取被拦截的查询
- `SQLLogger.get_stats()`: 获取执行统计摘要

### 数据库工具 (`tools/db.py`)

- `query()`: 执行 SELECT 查询,返回结构化结果
- `get_table_names()`: 获取所有表名
- `get_table_schema()`: 获取表结构信息
- `get_full_schema()` (M3): 抽取完整 Schema 为 Markdown 格式
- `_ensure_db_exists()`: 首次运行时自动创建数据库
- 安全防护: 只允许 SELECT + 行数限制 + 错误处理

### 配置系统 (`configs/config.py`)

- 支持从 `.env` 和 `dev.yaml` 读取配置
- 支持点号访问嵌套配置 (如 `config.get('security.max_result_rows')`)
- 环境变量优先级高于 YAML 配置
- 支持多种 LLM 提供商配置

### 提示词模板

- `prompts/nl2sql.txt` (M1/M3/M6): 动态 Schema 占位符 `{schema}` + Few-shot 学习示例 + RAG 证据占位符 `{rag_evidence}`
- `prompts/critique.txt` (M4): SQL 修复提示词,包含错误信息、原始 SQL、Schema

### RAG 检索节点 (`graphs/nodes/rag_retrieval.py`) — M6

- `retrieve()`: 检索相关行业术语和 SQL 模板
- `format_retrieval_for_prompt()`: 将检索结果格式化为 LLM prompt
- `extract_key_terms()`: 从问题中提取关键术语
- `get_sql_hints()`: 获取 SQL 生成提示

### 向量存储 (`tools/vector_store.py`) — M6

- `JargonVectorStore`: 基于 FAISS 的向量存储
- `add_term()`: 添加行业术语到向量存储
- `add_qa_pair()`: 添加 QA 对到向量存储
- `search_terms()`: 搜索相关行业术语
- `search_qa_pairs()`: 搜索相关 SQL 模板
- `save()` / `load()`: 保存/加载向量存储到磁盘

### 文本嵌入 (`tools/embedding.py`) — M6

- `BaseEmbedding`: 嵌入模型基类
- `OpenAIEmbedding`: OpenAI API 嵌入
- `QwenEmbedding`: 阿里云 Qwen API 嵌入
- `get_embedding()`: 工厂函数,根据配置返回嵌入实例

### 行业知识库 (`data/jargon_knowledge_base.py`) — M6

- `INDUSTRY_TERMS`: 20 个行业术语映射 (电商/金融/通用)
- `QA_PAIRS`: 41 个历史问题和 SQL 模板
- `JARGON_TEST_DATASET`: 32 个黑话测试用例

## 安全配置

在 `configs/dev.yaml` 中配置安全参数:

```yaml
security:
  enable_sandbox: true
  allowed_operations: ["SELECT"]
  max_execution_time: 10
  max_result_rows: 1000
```

## 下一步

- ✅ **M6 (06-rag-domain-qa)**: RAG 行业黑话与 QA-SQL 检索 (已完成)
- ✅ **M7 (07-dialog-clarify)**: 多轮澄清与意图消歧 (已完成)
- ✅ **M8 (08-join-fewshot)**: 多表联结与少样本模板 (已完成)
- ✅ **M9 (09-answer-builder)**: 结果解释与自然语言回答 (已完成)
- ✅ **M10 (10-eval-benchmark)**: 系统评测框架 (已完成)
- ✅ **M11 (11-observability)**: 系统观测与日志 (已完成)
- ✅ **M12 (12-api-ui)**: Web API 与前端界面 (已完成)
- ✅ **M13 (13-deploy)**: 部署与配置 (已完成)

## 实践任务

### 任务 1: 扩展 Intent 解析

在 `parse_intent_node` 中添加更多意图分析:

- 检测问题类型 (统计/查询/排序)
- 提取关键词 (表名、字段名等)

### 任务 2: 增强校验规则

在 `validate_sql.py` 中添加语义级校验:

- SELECT \* + GROUP BY 但缺少聚合函数
- HAVING 无 GROUP BY
- ORDER BY 引用不存在的别名

### 任务 3: 校验规则可配置化

将校验规则提取为配置,支持动态开关:

```yaml
validation:
  enabled: true
  max_retries: 3
  rules:
    syntax_check: true
    schema_check: true
    safety_check: true
```

## 常见问题

**Q: 运行时提示 ModuleNotFoundError?**
A: 确保已安装所有依赖: `pip install -r requirements.txt`

**Q: 配置文件找不到?**
A: 检查工作目录是否在项目根目录,或使用绝对路径。

**Q: M0 需要 OpenAI API Key 吗?**
A: 不需要。M0 只验证基础框架,不调用 LLM。M1 开始需要。

**Q: M2 需要手动创建数据库吗?**
A: 不需要。首次运行时 `tools/db.py` 会自动创建 `data/chinook.db` 并填充示例数据。

**Q: 非 SELECT 语句会被执行吗?**
A: 不会。M5 沙箱会拦截所有非 SELECT 操作,返回结构化错误信息。

**Q: SQL 校验失败后会怎样?**
A: M4 自修复机制会将错误信息和 Schema 发送给 LLM 进行修复,最多重试 3 次。超过重试次数后仍会尝试执行。

**Q: 如何查看 SQL 执行日志?**
A: M5 的 SQLLogger 记录了所有执行历史,包括被拦截的查询和拦截原因。

**Q: M6 首次运行需要做什么?**
A: 需要先初始化 RAG 向量存储: `python tools/init_vector_store.py`。这会将行业术语和 QA 对向量化并保存到 FAISS 索引中。

**Q: M6 如何提升 SQL 生成准确率?**
A: M6 通过 RAG 检索相关行业术语和 SQL 模板,在生成 SQL 前将这些信息注入到提示词中,帮助 LLM 更好地理解行业黑话并生成正确的 SQL。在黑话数据集上预期提升 ≥ 15%。

**Q: 如何测试 M5 vs M6 的效果对比?**
A: 运行 `python tests/compare_m5_m6_with_db.py`,该脚本会分别运行 M5 (无 RAG) 和 M6 (有 RAG) 模式,对比两者的准确率和通过率。

**Q: M6 支持哪些嵌入模型?**
A: 支持 Qwen (通义千问)、OpenAI 和本地嵌入模型。通过 `.env` 文件中的 `LLM_PROVIDER` 配置选择。

**Q: M11 如何追踪查询执行过程?**
A: M11 通过 TraceID 机制追踪每个查询的完整执行路径。使用 `@trace_node` 装饰器自动记录节点执行信息，包括执行时间、Token 使用量、输入输出等。

**Q: M11 如何分析性能瓶颈?**
A: 使用 `LogAnalyzer` 分析会话性能，它会自动识别时间瓶颈、错误瓶颈和 Token 瓶颈，并生成优化建议。

**Q: M12 如何启动 API 服务?**
A: 运行 `python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload` 或使用启动脚本 `bash scripts/start_api.sh`。

**Q: M12 如何启动前端界面?**
A: 运行 `python -m streamlit run frontend/app.py --server.port 8501` 或使用启动脚本 `bash scripts/start_frontend.sh`。

**Q: M12 API 如何调用?**
A: 使用 HTTP POST 请求调用 `/api/v1/query` 端点，传入 `question` 参数。详细 API 文档访问 http://localhost:8000/docs。

**Q: API 文档（/docs 或 /redoc）无法加载?**
A: 由于 CDN 网络问题，已禁用 Swagger UI 和 ReDoc 文档。请使用以下方式：
1. 使用前端界面 http://localhost:8501 进行交互
2. 使用 curl 命令测试 API
3. 查看 OpenAPI 规范 http://localhost:8000/openapi.json

**Q: RAG 检索失败（rag_enriched: false）?**
A: 需要初始化 RAG 向量存储：`python tools/init_vector_store.py`

**Q: 查询执行时间过长?**
A: 系统已内置缓存机制，相同问题重复查询会从缓存返回。查看缓存状态：`curl http://localhost:8000/api/v1/cache/stats`

**Q: M13 如何一键部署?**
A: 运行 `./deploy/deploy.sh dev` 启动开发环境，或 `python start_m13_demo.py` 启动完整 Demo。

**Q: M13 Docker 构建失败?**
A: 尝试清理 Docker 缓存：`docker system prune -a && docker builder prune`，然后重新构建。

**Q: M13 如何切换生产环境?**
A: 运行 `./deploy/deploy.sh prod` 启动生产环境，使用 Nginx 反向代理和资源限制。

## 技术栈

- **LangGraph**: 状态图编排框架
- **LangChain**: LLM 应用开发框架
- **SQLite**: 轻量级嵌入式数据库
- **sqlglot**: SQL 解析与校验 (M4)
- **FAISS**: 向量相似度搜索 (M6)
- **Python-dotenv**: 环境变量管理
- **PyYAML**: YAML 配置解析
- **FastAPI**: 现代 Web API 框架 (M12)
- **Streamlit**: 交互式 Web 应用框架 (M12)
- **Pydantic**: 数据验证模型 (M12)
- **Plotly**: 交互式数据可视化 (M12)
- **Docker**: 容器化部署 (M13)
- **Docker Compose**: 服务编排 (M13)
- **Nginx**: 反向代理 (M13)
- **Prometheus**: 监控指标 (M13)

## 许可证

MIT License
