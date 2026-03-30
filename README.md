# M0-M3: 项目脚手架、提示词工程、数据库操作与 Schema 感知

## 模块目标
- **M0**: 构建最小可运行 LangGraph 程序,具备基础输入输出与配置读取能力
- **M1**: 使用提示词工程让 LLM 将自然语言转换为 SQL 语句
- **M2**: 通过 Function Call 执行数据库操作,返回查询结果
- **M3**: 动态抽取数据库 Schema,让模型只使用真实存在的表与列

## 关键功能点
- ✅ 构建基础 State 结构
- ✅ 搭建 `base_graph.py`(含输入与回显节点)
- ✅ 统一读取 `.env` 与 `configs/dev.yaml`
- ✅ M0 基础图结构: `parse_intent → echo → END`
- ✅ M1 扩展图结构: `parse_intent → generate_sql → echo → END`
- ✅ M2 扩展图结构: `parse_intent → generate_sql → execute_sql → echo → END`
- ✅ M3 扩展图结构: `parse_intent → schema_loader → generate_sql → execute_sql → echo → END`
- ✅ 设计 NL2SQL 提示词模板 (Few-shot 学习 + 动态 Schema 注入)
- ✅ 实现 SQL 生成节点 (动态 Schema 感知)
- ✅ 实现数据库工具函数 (只读查询 + 安全防护 + Schema 抽取)
- ✅ 实现 SQL 执行节点
- ✅ 实现 Schema 加载节点 (动态抽取数据库表结构)
- ✅ 实现幻觉检测机制 (验证 LLM 只使用真实表/列名)
- ✅ 自动创建示例数据库 (5 张表, 56 条数据)

## 项目结构
```
rookie-nl2sql/
├── graphs/
│   ├── state.py              # State 定义
│   ├── base_graph.py         # 基础图实现
│   └── nodes/
│       ├── __init__.py
│       ├── generate_sql.py   # M1: SQL 生成节点 (M3: 动态 Schema)
│       ├── execute_sql.py    # M2: SQL 执行节点
│       └── schema_loader.py  # M3: Schema 加载节点
├── tools/
│   ├── __init__.py
│   └── db.py                 # M2: 数据库工具函数 (M3: Schema 抽取)
├── prompts/
│   └── nl2sql.txt           # M1/M3: NL2SQL 提示词模板 (动态 Schema 占位符)
├── configs/
│   ├── config.py             # 配置加载器
│   └── dev.yaml              # 开发环境配置
├── data/
│   └── chinook.db            # M2: 示例数据库 (自动生成)
├── scripts/
│   └── init_db.py            # M2: 数据库初始化脚本
├── tests/
│   ├── test_m0_acceptance.py # M0 验收测试
│   ├── test_m1_acceptance.py # M1 验收测试
│   ├── test_m2_acceptance.py # M2 验收测试
│   └── test_m3_acceptance.py # M3 验收测试
├── docs/
│   └── modules/
│       ├── m0/               # M0 模块文档
│       ├── m1/               # M1 模块文档
│       ├── m2/               # M2 模块文档
│       └── m3/               # M3 模块文档
├── .env.example              # 环境变量模板
├── requirements.txt          # 依赖清单
└── README.md                # 项目说明
```

## 快速开始

### 1. 环境准备
```bash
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

详细配置说明请查看: [docs/LLM_CONFIG_GUIDE.md](docs/LLM_CONFIG_GUIDE.md)

### 3. 运行测试
```bash
# 测试配置加载
python configs/config.py

# 运行 M0 基础图测试
python graphs/base_graph.py

# 运行 M0 验收测试
python tests/test_m0_acceptance.py

# 运行 M1 验收测试 (需要配置 LLM API Key)
python tests/test_m1_acceptance.py

# 运行 M2 验收测试 (需要配置 LLM API Key)
python tests/test_m2_acceptance.py

# 运行 M3 验收测试 (需要配置 LLM API Key)
python tests/test_m3_acceptance.py
```

## 验收标准

### M0 验收标准
输入一句话,控制台能正确打印意图对象。

### M1 验收标准
在 10 条单表查询测试用例中,exact match（精确匹配）≥ 70%

### M2 验收标准
所有查询能正确返回结果表格。

### M3 验收标准
幻觉字段 ≤ 1 次 (10 条测试中最多 1 次引用不存在的表或列)。

### 预期输出示例 (M3)
```
==================================================
Starting NL2SQL Graph (M3 - Schema Ingestion)
==================================================

=== Parse Intent Node ===
Question: 查询所有用户的订单数量
Intent: {
  "type": "query",
  "question_length": 13,
  "has_keywords": true,
  "parsed_at": "2024-01-15T10:30:00"
}

=== Schema Loader Node ===
Tables found: ['customers', 'employees', 'orders', 'products', 'users']
Schema length: 523 chars

=== Generate SQL Node ===
Question: 查询所有用户的订单数量
Calling LLM: deepseek
Generated SQL: SELECT COUNT(*) FROM orders;

=== Execute SQL Node ===
SQL: SELECT COUNT(*) FROM orders;
Success: True
Row Count: 1
  (20,)

=== Echo Node ===
Session ID: 550e8400-e29b-41d4-a716-446655440000
Question: 查询所有用户的订单数量
Schema: 523 chars loaded
Candidate SQL: SELECT COUNT(*) FROM orders;
Execution OK: True
Columns: ['COUNT(*)']
Row Count: 1
  (20,)
Timestamp: 2024-01-15T10:30:00.123456

Final State Keys: ['question', 'session_id', 'timestamp', 'intent', 'schema', 'candidate_sql', 'execution']
Intent Parsed: ✓
Schema Loaded: ✓
SQL Generated: ✓
SQL Executed: ✓
Result Rows: 1
```

## 核心代码说明

### State 定义 (`graphs/state.py`)
```python
class NL2SQLState(TypedDict):
    question: str              # 用户问题
    timestamp: Optional[str]   # 时间戳
    session_id: Optional[str]  # 会话ID
    intent: Optional[Dict]     # 意图对象
    candidate_sql: Optional[str] # M1: 生成的 SQL 语句
    execution: Optional[Dict]    # M2: SQL 执行结果
    schema: Optional[str]         # M3: 动态 Schema 文本
```

### 图节点 (`graphs/base_graph.py`)
- **parse_intent_node**: 解析用户意图,提取基础信息
- **schema_loader_node** (M3): 从数据库动态抽取 Schema
- **generate_sql_node** (M1): 使用 LLM 和提示词工程生成 SQL (M3: 动态 Schema 注入)
- **execute_sql_node** (M2): 执行 SQL 并返回查询结果
- **echo_node**: 回显当前状态,用于验证

### SQL 生成节点 (`graphs/nodes/generate_sql.py`)
- 加载提示词模板 (`prompts/nl2sql.txt`)
- 使用 Few-shot 学习引导 LLM
- 解析 JSON 格式的响应
- 支持多种 LLM 提供商 (DeepSeek, Qwen, OpenAI)

### SQL 执行节点 (`graphs/nodes/execute_sql.py`)
- 从 state 中获取 candidate_sql
- 调用 `tools/db.query()` 执行 SQL
- 将执行结果写入 state['execution']
- 处理空 SQL 和执行错误

### 数据库工具 (`tools/db.py`)
- `query()`: 执行 SELECT 查询,返回结构化结果
- `get_table_names()`: 获取所有表名
- `get_table_schema()`: 获取表结构信息
- `get_full_schema()` (M3): 抽取完整 Schema 为 Markdown 格式
- `_ensure_db_exists()`: 首次运行时自动创建数据库
- 安全防护: 只允许 SELECT + 行数限制 + 错误处理

### 配置系统 (`configs/config.py`)
- 支持从 `.env` 和 `dev.yaml` 读取配置
- 支持点号访问嵌套配置 (如 `config.get('llm.model')`)
- 环境变量优先级高于 YAML 配置
- 支持多种 LLM 提供商配置

### 提示词模板 (`prompts/nl2sql.txt`)
- 动态 Schema 占位符 `{schema}` (M3: 运行时从数据库填充)
- Few-shot 学习示例 (8 个示例)
- 明确的 JSON 输出格式要求
- 覆盖常见 SQL 查询模式 (SELECT, WHERE, GROUP BY, ORDER BY, LIMIT)
- 约束 LLM 只使用已知的表名和列名

## 下一步
- **M4 (04-sql-guardrail)**: SQL 校验与自我修复
- **M5 (05-exec-sandbox)**: 执行安全与沙箱

## 实践任务

### 任务 1: 扩展 Intent 解析
在 `parse_intent_node` 中添加更多意图分析:
- 检测问题类型 (统计/查询/排序)
- 提取关键词 (表名、字段名等)

### 任务 2: 添加日志节点
创建一个新的 `log_node`,记录每次查询的基础信息到文件。

### 任务 3: 配置测试
修改 `dev.yaml`,添加自定义配置项,并在代码中读取验证。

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
A: 不会。`query()` 函数会检查 SQL 是否以 SELECT 开头,非 SELECT 语句直接返回错误。

## 技术栈
- **LangGraph**: 状态图编排框架
- **LangChain**: LLM 应用开发框架
- **SQLite**: 轻量级嵌入式数据库
- **Python-dotenv**: 环境变量管理
- **PyYAML**: YAML 配置解析

## 许可证
MIT License
