# M12 实践任务

## 任务 1: 扩展 API 端点

### 目标
添加批量查询端点，支持一次提交多个问题。

### 要求

1. 创建批量查询请求模型：
```python
class BatchQueryRequest(BaseModel):
    questions: List[str] = Field(..., min_items=1, max_items=10)
    session_id: Optional[str] = None
    enable_rag: bool = True
```

2. 实现批量查询端点：
```python
@app.post("/api/v1/query/batch", response_model=List[QueryResponse])
async def batch_query(request: BatchQueryRequest):
    # 实现批量查询逻辑
    pass
```

3. 添加批量查询测试

### 验收标准
- 批量查询端点正常工作
- 返回每个问题的独立结果
- 正确处理部分失败情况

---

## 任务 2: 添加查询缓存

### 目标
实现查询结果缓存，提升重复查询的响应速度。

### 要求

1. 创建缓存管理器：
```python
class QueryCache:
    def __init__(self, max_size: int = 100, ttl: int = 3600):
        self.cache = {}
        self.max_size = max_size
        self.ttl = ttl
    
    def get(self, key: str) -> Optional[Dict]:
        pass
    
    def set(self, key: str, value: Dict):
        pass
    
    def clear(self):
        pass
```

2. 在查询端点集成缓存：
```python
@app.post("/api/v1/query")
async def create_query(request: QueryRequest):
    # 检查缓存
    cache_key = generate_cache_key(request)
    cached = cache.get(cache_key)
    if cached:
        return cached
    
    # 执行查询
    result = await run_query(request)
    
    # 存入缓存
    cache.set(cache_key, result)
    return result
```

3. 添加缓存管理端点：
```python
@app.delete("/api/v1/cache")
async def clear_cache():
    pass

@app.get("/api/v1/cache/stats")
async def cache_stats():
    pass
```

### 验收标准
- 缓存命中率统计正确
- TTL 过期自动清理
- 缓存大小限制正常

---

## 任务 3: WebSocket 实时推送

### 目标
使用 WebSocket 实现查询状态的实时推送。

### 要求

1. 添加 WebSocket 端点：
```python
from fastapi import WebSocket, WebSocketDisconnect

@app.websocket("/ws/query/{session_id}")
async def websocket_query(websocket: WebSocket, session_id: str):
    await websocket.accept()
    try:
        while True:
            # 推送查询状态
            status = get_query_status(session_id)
            await websocket.send_json(status)
            await asyncio.sleep(0.5)
    except WebSocketDisconnect:
        pass
```

2. 前端集成 WebSocket：
```python
# frontend/app.py
import streamlit.components.v1 as components

def render_realtime_status(session_id):
    ws_url = f"ws://localhost:8000/ws/query/{session_id}"
    # 实现 WebSocket 连接
```

### 验收标准
- WebSocket 连接正常建立
- 状态实时更新
- 断线自动重连

---

## 任务 4: 用户认证

### 目标
添加 API Key 认证机制。

### 要求

1. 创建认证中间件：
```python
from fastapi import Security, HTTPAuthorizationCredentials
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key")

async def verify_api_key(
    api_key: str = Security(api_key_header)
) -> str:
    # 验证 API Key
    pass
```

2. 保护端点：
```python
@app.post("/api/v1/query")
async def create_query(
    request: QueryRequest,
    user_id: str = Depends(verify_api_key)
):
    pass
```

3. 添加用户管理端点：
```python
@app.post("/api/v1/users")
async def create_user(request: UserCreateRequest):
    pass

@app.get("/api/v1/users/me")
async def get_current_user(user_id: str = Depends(verify_api_key)):
    pass
```

### 验收标准
- 无效 API Key 返回 401
- 有效 API Key 正常访问
- 用户配额限制正常

---

## 任务 5: 导出功能增强

### 目标
支持多种格式导出查询结果。

### 要求

1. 添加导出端点：
```python
from fastapi.responses import StreamingResponse
import io

@app.get("/api/v1/export/{session_id}/{format}")
async def export_result(
    session_id: str,
    format: str = Query(..., regex="^(csv|excel|json)$")
):
    if format == "csv":
        return export_csv(session_id)
    elif format == "excel":
        return export_excel(session_id)
    elif format == "json":
        return export_json(session_id)
```

2. 实现各格式导出：
```python
def export_csv(session_id: str) -> StreamingResponse:
    # 生成 CSV 文件
    pass

def export_excel(session_id: str) -> StreamingResponse:
    # 生成 Excel 文件
    pass
```

### 验收标准
- CSV 导出正确
- Excel 导出正确
- 大数据量导出不超时

---

## 任务 6: 前端优化

### 目标
优化前端用户体验。

### 要求

1. 添加查询模板：
```python
# frontend/app.py
QUERY_TEMPLATES = {
    "用户查询": "查询所有用户的姓名和邮箱",
    "销售统计": "统计每个月的销售额",
    "产品排行": "找出销售额最高的前5个产品",
}

def render_template_selector():
    template = st.selectbox("选择模板", list(QUERY_TEMPLATES.keys()))
    if st.button("使用模板"):
        return QUERY_TEMPLATES[template]
```

2. 添加查询历史侧边栏：
```python
def render_history_sidebar():
    st.sidebar.markdown("### 最近查询")
    history = get_recent_queries()
    for item in history:
        if st.sidebar.button(item["question"][:30]):
            st.session_state["question"] = item["question"]
```

3. 添加结果可视化：
```python
def render_visualization(result):
    if result.get("execution", {}).get("ok"):
        df = pd.DataFrame(result["execution"]["rows"])
        
        chart_type = st.selectbox("图表类型", ["表格", "柱状图", "折线图", "饼图"])
        
        if chart_type == "柱状图":
            st.bar_chart(df)
        elif chart_type == "折线图":
            st.line_chart(df)
```

### 验收标准
- 模板功能正常
- 历史记录可点击复用
- 图表正确渲染

---

## 任务 7: 性能监控仪表板

### 目标
创建实时性能监控仪表板。

### 要求

1. 添加系统指标端点：
```python
@app.get("/api/v1/metrics")
async def get_system_metrics():
    return {
        "total_queries": total_queries,
        "active_sessions": active_sessions,
        "avg_response_time": avg_response_time,
        "error_rate": error_rate,
        "tokens_used_today": tokens_used_today,
    }
```

2. 前端监控页面：
```python
def render_monitor_dashboard():
    # 实时刷新指标
    metrics = get_metrics()
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("总查询数", metrics["total_queries"])
    col2.metric("活跃会话", metrics["active_sessions"])
    col3.metric("平均响应时间", f"{metrics['avg_response_time']:.1f}ms")
    col4.metric("错误率", f"{metrics['error_rate']:.1f}%")
    
    # 性能趋势图
    render_performance_chart()
    
    # 错误分布图
    render_error_distribution()
```

### 验收标准
- 指标实时更新
- 图表正确显示
- 支持时间范围筛选

---

## 任务 8: API 限流

### 目标
实现 API 请求限流，防止滥用。

### 要求

1. 创建限流中间件：
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/query")
@limiter.limit("10/minute")
async def create_query(request: Request, query_request: QueryRequest):
    pass
```

2. 添加限流状态端点：
```python
@app.get("/api/v1/rate-limit/status")
async def rate_limit_status(request: Request):
    return {
        "remaining": get_remaining_requests(request),
        "reset_at": get_reset_time(request),
    }
```

### 验收标准
- 超过限制返回 429
- 限流状态正确返回
- 不同用户独立限流

---

## 任务 9: 日志查询 API

### 目标
添加日志查询和搜索功能。

### 要求

1. 实现日志搜索：
```python
@app.get("/api/v1/logs")
async def search_logs(
    session_id: Optional[str] = None,
    level: Optional[str] = None,
    node_name: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    limit: int = Query(100, le=1000)
):
    return trace_manager.search_logs(
        session_id=session_id,
        level=level,
        node_name=node_name,
        start_time=start_time,
        end_time=end_time,
        limit=limit
    )
```

2. 添加日志聚合：
```python
@app.get("/api/v1/logs/aggregate")
async def aggregate_logs(
    group_by: str = Query(..., regex="^(node_name|level|session_id)$"),
    interval: str = Query("1h")
):
    return trace_manager.aggregate_logs(group_by, interval)
```

### 验收标准
- 搜索功能正常
- 时间范围过滤正确
- 聚合结果准确

---

## 任务 10: 部署配置

### 目标
创建生产环境部署配置。

### 要求

1. 创建 Dockerfile：
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

2. 创建 docker-compose.yml：
```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - LLM_PROVIDER=deepseek
      - DEEPSEEK_API_KEY=${DEEPSEEK_API_KEY}
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
  
  frontend:
    build:
      context: .
      dockerfile: Dockerfile.frontend
    ports:
      - "8501:8501"
    environment:
      - NL2SQL_API_URL=http://api:8000
    depends_on:
      - api
```

3. 创建 nginx 配置：
```nginx
upstream api {
    server api:8000;
}

upstream frontend {
    server frontend:8501;
}

server {
    listen 80;
    
    location /api/ {
        proxy_pass http://api/;
    }
    
    location / {
        proxy_pass http://frontend/;
    }
}
```

### 验收标准
- Docker 构建成功
- 服务正常启动
- Nginx 代理正常
