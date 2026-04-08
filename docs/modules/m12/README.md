# M12 - Web API 与前端界面

## 模块概述

M12 模块为 NL2SQL 系统实现了完整的 Web API 和交互式前端界面，提供 RESTful API 后端服务和 Streamlit 构建的实时监控前端，并与 M11 可观测系统深度集成。

## 核心价值

- **标准化 API**: 完整的 RESTful API，支持同步/异步查询
- **交互式界面**: 现代化 Web 界面，实时查询监控
- **可观测集成**: 与 M11 深度集成，完整的 TraceID 支持
- **完整文档**: 自动生成的 OpenAPI/Swagger 文档

## 实现功能

### 1. FastAPI 后端服务

#### RESTful API 设计
完整的查询处理端点集：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/api/v1/query` | POST | 同步执行查询 |
| `/api/v1/query/async` | POST | 异步执行查询 |
| `/api/v1/query/status/{session_id}` | GET | 获取查询状态 |
| `/api/v1/query/result/{session_id}` | GET | 获取查询结果 |
| `/api/v1/sessions` | GET | 列出所有会话 |
| `/api/v1/sessions/{session_id}` | GET | 获取会话详情 |
| `/api/v1/sessions/{session_id}/history` | GET | 查询历史 |
| `/api/v1/sessions/{session_id}/traces` | GET | M11 追踪信息 |
| `/api/v1/sessions/{session_id}/analyze` | GET | 性能分析 |
| `/api/v1/observability/performance` | GET | 全局性能指标 |
| `/api/v1/observability/errors` | GET | 错误模式分析 |
| `/api/v1/observability/replay/{session_id}` | POST | 会话回放 |
| `/api/v1/observability/export/{session_id}` | GET | 导出会话数据 |
| `/api/v1/cache/stats` | GET | 缓存统计 |
| `/api/v1/cache` | DELETE | 清空缓存 |
| `/api/v1/cache/performance` | GET | 性能统计 |

#### 数据验证
使用 Pydantic 模型进行请求/响应验证：

```python
class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = None
    clarification_response: Optional[str] = None  # 多轮对话澄清响应
    enable_rag: bool = True
    enable_dialog: bool = True
    enable_join: bool = True

class QueryResponse(BaseModel):
    session_id: str
    trace_id: str
    question: str
    sql: Optional[str]
    validation: Optional[Dict[str, Any]]
    execution: Optional[Dict[str, Any]]
    answer: Optional[Dict[str, Any]]
    execution_time_ms: float
    tokens_used: int
    status: QueryStatusEnum
    needs_clarification: bool = False  # 是否需要澄清
    clarification_question: Optional[str] = None  # 澄清问题
    error: Optional[str]
```

#### 错误处理
全面的错误处理和用户反馈：

```python
class ErrorResponse(BaseModel):
    error: str
    message: str
    detail: Optional[str]
    trace_id: Optional[str]
    timestamp: str
```

### 2. Streamlit 前端界面

#### 页面结构

| 页面 | 功能 |
|------|------|
| 🔍 查询 | 自然语言输入、实时状态、结果可视化 |
| 📜 历史 | 查询历史管理、详细状态跟踪 |
| 📊 监控 | 实时性能监控、错误分析 |
| 🔬 分析 | 性能瓶颈分析、优化建议 |

#### 核心功能

- **现代设计**: 响应式、移动友好界面
- **实时更新**: 实时查询状态和结果显示
- **用户体验**: 直观的查询输入与结果可视化
- **历史管理**: 查询历史并提供详细状态跟踪
- **错误显示**: 清晰的错误信息和调试信息

### 3. M11 可观测性集成

#### TraceID 支持
```python
# 每个查询自动生成 TraceID
response = client.post("/api/v1/query", json={"question": "查询用户"})
trace_id = response.json()["trace_id"]

# 通过 TraceID 追踪完整执行链路
traces = client.get(f"/api/v1/sessions/{session_id}/traces")
```

#### 实时监控
- 查询执行状态实时更新
- 性能指标实时统计
- 错误信息实时展示

#### 性能指标
- 查询执行时间跟踪
- Token 使用量统计
- 成功率计算

### 4. API 文档

#### Swagger UI
访问 `/docs` 获取交互式 API 文档：
- 完整的端点列表
- 请求/响应模型
- 在线测试功能

#### ReDoc
访问 `/redoc` 获取替代文档：
- 更清晰的文档布局
- 更好的代码示例展示

## 核心组件

### 1. FastAPI 应用 (api/main.py)

主应用入口，包含：
- 应用生命周期管理
- 路由定义
- 中间件配置
- 异常处理

```python
# 启动 API 服务
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. 数据模型 (api/models.py)

Pydantic 模型定义：
- QueryRequest / QueryResponse
- QueryStatus / SessionInfo
- TraceInfo / HealthResponse
- ErrorResponse / PerformanceMetrics

### 3. Streamlit 应用 (frontend/app.py)

前端界面实现：
- 页面路由
- API 集成
- 数据可视化
- 状态管理

```python
# 启动前端
python -m streamlit run frontend/app.py --server.port 8501
```

## 快速开始

### 1. 启动 API 服务

```bash
# 方式 1: 使用 uvicorn
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

# 方式 2: 使用启动脚本
bash scripts/start_api.sh
```

### 2. 启动前端

```bash
# 方式 1: 直接运行
python -m streamlit run frontend/app.py --server.port 8501

# 方式 2: 使用启动脚本
bash scripts/start_frontend.sh
```

### 3. 访问服务

| 服务 | 地址 |
|------|------|
| API 文档 (Swagger) | http://localhost:8000/docs |
| API 文档 (ReDoc) | http://localhost:8000/redoc |
| 前端界面 | http://localhost:8501 |

## API 使用示例

### 健康检查

```bash
curl http://localhost:8000/health
```

响应：
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2024-01-01T12:00:00",
  "components": {
    "api": "ok",
    "trace_manager": "ok",
    "database": "ok"
  }
}
```

### 执行查询

```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "查询所有用户的姓名",
    "enable_rag": true,
    "enable_join": true
  }'
```

响应：
```json
{
  "session_id": "abc123",
  "trace_id": "uuid-xxx",
  "question": "查询所有用户的姓名",
  "sql": "SELECT name FROM users",
  "validation": {"ok": true, "errors": []},
  "execution": {"ok": true, "row_count": 10, "rows": [...]},
  "answer": {"conclusion": "共查询到 10 位用户"},
  "execution_time_ms": 1234.5,
  "tokens_used": 256,
  "status": "completed"
}
```

### 获取会话追踪

```bash
curl http://localhost:8000/api/v1/sessions/abc123/traces
```

### 分析会话性能

```bash
curl http://localhost:8000/api/v1/sessions/abc123/analyze
```

## Python 客户端示例

```python
import requests

API_URL = "http://localhost:8000"

# 执行查询
response = requests.post(
    f"{API_URL}/api/v1/query",
    json={
        "question": "查询销售额最高的前5个产品",
        "enable_rag": True,
        "enable_join": True
    }
)

result = response.json()
print(f"SQL: {result['sql']}")
print(f"Answer: {result['answer']['conclusion']}")
print(f"Tokens: {result['tokens_used']}")
print(f"Time: {result['execution_time_ms']}ms")

# 获取追踪信息
traces = requests.get(
    f"{API_URL}/api/v1/sessions/{result['session_id']}/traces"
).json()

for trace in traces:
    print(f"[{trace['node_name']}] {trace['message']}")
```

## 项目结构

```
workspace/
├── api/                      # M12: FastAPI 后端
│   ├── __init__.py
│   ├── main.py              # FastAPI 主应用
│   └── models.py            # Pydantic 数据模型
├── frontend/                 # M12: Streamlit 前端
│   ├── __init__.py
│   └── app.py               # Streamlit 应用
├── scripts/                  # 启动脚本
│   ├── start_api.sh         # API 启动脚本
│   └── start_frontend.sh    # 前端启动脚本
├── tests/
│   ├── test_m12_api.py      # API 单元测试
│   └── test_m12_acceptance.py # 验收测试
└── examples/
    └── m12_api_demo.py      # API 使用示例
```

## 验收标准

### 1. FastAPI 后端服务 ✅

- ✅ RESTful API 设计：完整的查询处理端点集
- ✅ 数据验证：用于请求/响应验证的 Pydantic 模型
- ✅ 错误处理：全面的错误处理和用户反馈
- ✅ 性能：支持异步并优化响应时间
- ✅ 文档：自动生成的 OpenAPI/Swagger 文档

### 2. 网页界面 ✅

- ✅ 现代设计：响应式、移动友好界面
- ✅ 实时更新：实时查询状态和结果显示
- ✅ 用户体验：直观的查询输入与结果可视化
- ✅ 历史管理：查询历史并提供详细状态跟踪
- ✅ 错误显示：清晰的错误信息和调试信息

### 3. M11 整合 ✅

- ✅ TraceID 支持：完整的跟踪 ID 集成以实现查询跟踪
- ✅ 实时监控：使用 M11 日志系统实时更新状态
- ✅ 错误分析：与 M11 错误分析工具集成
- ✅ 性能指标：查询执行时间和成功率跟踪

### 4. API 文档与测试 ✅

- ✅ 互动文档：Swagger UI `/docs`
- ✅ ReDoc 文档：替代文档 `/redoc`
- ✅ 测试客户端：全面的 API 测试框架
- ✅ 验收测试：全面测试覆盖并进行模拟测试

## 运行测试

```bash
# 运行 M12 验收测试
python tests/test_m12_acceptance.py

# 运行 API 单元测试
python tests/test_m12_api.py

# 运行 API 使用示例
python examples/m12_api_demo.py
```

## 配置说明

### 环境变量

```bash
# API 服务地址（前端使用）
export NL2SQL_API_URL=http://localhost:8000

# 服务端口
export API_PORT=8000
export FRONTEND_PORT=8501
```

### CORS 配置

API 默认允许所有来源的跨域请求。生产环境建议配置具体域名：

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-domain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## 最佳实践

### 1. API 使用

- 使用 `session_id` 追踪多个相关查询
- 检查 `status` 字段判断查询状态
- 使用 `trace_id` 进行问题诊断

### 2. 性能优化

- 使用异步查询处理长时间操作
- 合理设置查询超时时间
- 监控 Token 使用量

### 3. 错误处理

- 检查响应中的 `error` 字段
- 使用 `trace_id` 追踪错误详情
- 查看 `/api/v1/observability/errors` 分析错误模式

## 下一步

- **M13**: 部署与配置

## 常见问题

### 1. API 文档无法加载

**问题**: 访问 `/docs` 或 `/redoc` 时页面空白或加载失败。

**原因**: CDN 资源（cdn.jsdelivr.net）网络连接超时。

**解决方案**: 已禁用 Swagger UI 和 ReDoc 文档，请使用以下替代方式：
1. 使用前端界面 http://localhost:8501 进行交互
2. 使用 curl 命令测试 API
3. 查看 OpenAPI 规范 http://localhost:8000/openapi.json

### 2. RAG 检索失败

**问题**: `rag_enriched: false`

**原因**: RAG 向量存储未初始化。

**解决方案**:
```bash
python tools/init_vector_store.py
```

### 3. 查询执行时间过长

**问题**: 首次查询需要 10-15 秒。

**原因**: LLM 调用需要时间。

**解决方案**:
- 系统已内置缓存机制，相同问题重复查询会从缓存返回（约 50ms）
- 查看缓存状态：`curl http://localhost:8000/api/v1/cache/stats`
- 清空缓存：`curl -X DELETE http://localhost:8000/api/v1/cache`

### 4. 多轮对话不工作

**问题**: 澄清问题没有显示。

**原因**: 需要检查 `needs_clarification` 字段。

**解决方案**:
```python
result = response.json()
if result.get("needs_clarification"):
    print(result["clarification_question"])
    # 用户提供澄清响应后，再次请求
```

### 5. Token 使用量为 0

**问题**: `tokens_used: 0`

**原因**: 之前版本的代码没有从 LLM 响应中提取 token 信息。

**解决方案**: 已在最新版本中修复，确保使用最新代码。

## 相关文件

- `api/main.py` - FastAPI 主应用
- `api/models.py` - 数据模型定义
- `frontend/app.py` - Streamlit 前端
- `tests/test_m12_api.py` - API 测试
- `tests/test_m12_acceptance.py` - 验收测试
- `examples/m12_api_demo.py` - 使用示例
- `scripts/start_api.sh` - API 启动脚本
- `scripts/start_frontend.sh` - 前端启动脚本
