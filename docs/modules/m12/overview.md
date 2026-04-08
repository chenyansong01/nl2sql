# M12 概述

## 模块目标

为 NL2SQL 系统实现完整的 Web API 和 UI 接口，提供：
- 带 RESTful API 的 FastAPI 后端服务
- Streamlit 快速构建带有实时查询监控的交互式网页前端
- 与 M11 可观测系统的集成
- 全面的 API 文档与测试

## 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                        用户界面层                            │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Streamlit Frontend                      │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐ │   │
│  │  │ 查询页面 │ │ 历史页面 │ │ 监控页面 │ │分析页面│ │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └────────┘ │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                        API 服务层                            │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              FastAPI Backend                         │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐ │   │
│  │  │ 查询端点 │ │ 会话端点 │ │ 追踪端点 │ │分析端点│ │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └────────┘ │   │
│  │  ┌──────────────────────────────────────────────┐  │   │
│  │  │         Pydantic 数据验证模型                 │  │   │
│  │  └──────────────────────────────────────────────┘  │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      NL2SQL 核心层                           │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              LangGraph Pipeline                      │   │
│  │  parse_intent → schema_loader → rag_retrieval →     │   │
│  │  generate_sql → validate_sql → execute_sql →        │   │
│  │  answer_builder → evaluate                          │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     可观测性层 (M11)                         │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              TraceManager + LogAnalyzer              │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐            │   │
│  │  │ 链路追踪 │ │ 性能分析 │ │ 错误诊断 │            │   │
│  │  └──────────┘ └──────────┘ └──────────┘            │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 核心组件

### 1. FastAPI 后端

| 组件 | 文件 | 说明 |
|------|------|------|
| 主应用 | `api/main.py` | FastAPI 应用、路由、中间件 |
| 数据模型 | `api/models.py` | Pydantic 请求/响应模型 |
| 模块导出 | `api/__init__.py` | 公共 API 导出 |

### 2. Streamlit 前端

| 组件 | 文件 | 说明 |
|------|------|------|
| 主应用 | `frontend/app.py` | Streamlit 多页面应用 |
| 模块导出 | `frontend/__init__.py` | 公共导出 |

### 3. 测试框架

| 组件 | 文件 | 说明 |
|------|------|------|
| 单元测试 | `tests/test_m12_api.py` | API 端点测试 |
| 验收测试 | `tests/test_m12_acceptance.py` | 完整功能验收 |

### 4. 辅助脚本

| 组件 | 文件 | 说明 |
|------|------|------|
| API 启动 | `scripts/start_api.sh` | 启动 FastAPI 服务 |
| 前端启动 | `scripts/start_frontend.sh` | 启动 Streamlit |

## API 端点设计

### 查询处理

```
POST /api/v1/query          # 同步执行查询
POST /api/v1/query/async    # 异步执行查询
GET  /api/v1/query/status/{session_id}   # 查询状态
GET  /api/v1/query/result/{session_id}   # 查询结果
```

### 会话管理

```
GET  /api/v1/sessions                    # 列出会话
GET  /api/v1/sessions/{session_id}       # 会话详情
GET  /api/v1/sessions/{session_id}/history  # 查询历史
```

### 可观测性

```
GET  /api/v1/sessions/{session_id}/traces    # 追踪信息
GET  /api/v1/sessions/{session_id}/analyze   # 性能分析
GET  /api/v1/observability/performance       # 性能指标
GET  /api/v1/observability/errors            # 错误分析
POST /api/v1/observability/replay/{session_id}  # 会话回放
GET  /api/v1/observability/export/{session_id}  # 导出数据
```

## 数据流

```
用户请求 → FastAPI → NL2SQL Pipeline → M11 追踪 → 响应
    │                    │                  │
    │                    │                  │
    ▼                    ▼                  ▼
  验证请求          执行查询           记录追踪
    │                    │                  │
    │                    │                  │
    ▼                    ▼                  ▼
  返回结果          生成答案           性能分析
```

## 关键特性

### 1. TraceID 集成

每个查询自动生成 TraceID，贯穿整个请求生命周期：

```python
# 请求
{
  "question": "查询用户",
  "session_id": "session_001"
}

# 响应
{
  "session_id": "session_001",
  "trace_id": "uuid-xxx-xxx",
  "tokens_used": 256,
  ...
}
```

### 2. Token 使用量追踪

自动从 LLM 响应中提取并累加 Token 使用量：

```python
# generate_sql_node
tokens_used = response.usage_metadata.get('total_tokens', 0)

# 累加到 state
state["tokens_used"] = current_tokens + tokens_used
```

### 3. 异步查询支持

支持后台执行长时间查询：

```python
# 异步查询
response = client.post("/api/v1/query/async", json={...})

# 轮询状态
status = client.get(f"/api/v1/query/status/{session_id}")

# 获取结果
result = client.get(f"/api/v1/query/result/{session_id}")
```

### 4. 实时监控

前端实时显示查询状态和进度：

```python
# 更新查询状态
await update_query_status(
    session_id, trace_id, 
    QueryStatusEnum.PROCESSING, 
    progress=30, 
    current_node="generate_sql"
)
```

## 依赖关系

```
M12 (Web API & UI)
    │
    ├── M11 (可观测性) - TraceID、性能分析
    │
    ├── M10 (评测) - 查询评估
    │
    ├── M9 (答案生成) - 自然语言回答
    │
    ├── M8 (多表联结) - JOIN 优化
    │
    ├── M7 (多轮对话) - 澄清机制
    │
    ├── M6 (RAG) - 行业术语增强
    │
    ├── M5 (沙箱) - 安全执行
    │
    ├── M4 (校验) - SQL 验证
    │
    ├── M3 (Schema) - 动态 Schema
    │
    ├── M2 (执行) - 数据库操作
    │
    ├── M1 (生成) - SQL 生成
    │
    └── M0 (基础) - 基础框架
```
