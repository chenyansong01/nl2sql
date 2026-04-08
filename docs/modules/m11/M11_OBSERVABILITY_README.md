# M11 可观测性模块使用指南

## 📋 概述

M11 模块为 NL2SQL 系统提供了完整的可观测性能力，实现了结构化日志、链路追踪、失败回放等功能。通过 TraceID 机制和详细的性能分析，开发者可以快速定位问题、优化性能，并深入了解系统运行状况。

## 🏗️ 模块结构

```
workspace/
├── graphs/observability/
│   ├── __init__.py              # 模块导出
│   ├── models.py                # 数据模型 (TraceEvent, LogLevel)
│   ├── trace_manager.py         # 链路追踪管理器
│   └── log_analyzer.py          # 日志分析器
├── tools/
│   └── observability_cli.py     # 命令行工具
├── examples/
│   └── observability_demo.py    # 使用示例
└── test_observability.py        # 测试脚本
```

## 🚀 核心功能

### 1. TraceManager - 链路追踪管理器

**位置**: `graphs/observability/trace_manager.py`

**主要功能**:
- 生成和管理 TraceID
- 记录结构化日志事件
- 线程安全的日志写入
- 内存中的快速查询缓存
- 会话回放支持

**使用示例**:

```python
from graphs.observability import TraceManager

# 初始化
trace_manager = TraceManager(
    log_dir="logs/observability",
    max_cache_size=10000,
    enable_file_logging=True
)

# 设置当前会话
trace_manager.set_current_session("session_001")

# 记录节点入口
trace_id = trace_manager.log_node_entry(
    node_name="generate_sql",
    session_id="session_001",
    input_data={"query": "SELECT * FROM users"},
)

# 记录节点出口
trace_manager.log_node_exit(
    node_name="generate_sql",
    session_id="session_001",
    trace_id=trace_id,
    output_data={"sql": "SELECT * FROM users WHERE ..."},
    execution_time=1.234,
    tokens_used=256,
    error=None,
)

# 获取会话追踪
traces = trace_manager.get_traces_by_session("session_001")

# 回放会话
trace_manager.replay_session("session_001")

# 获取会话摘要
summary = trace_manager.get_session_summary("session_001")
```

### 2. @trace_node 装饰器

**自动追踪装饰器** - 自动记录节点执行的完整信息

```python
from graphs.observability import trace_node, TraceManager

@trace_node(
    node_name="query_parser",
    log_input=True,
    log_output=True,
    capture_exceptions=True
)
def parse_query(state, trace_manager, session_id, parent_trace_id=None):
    # 自动记录入口日志
    # 自动计算执行时间
    # 自动捕获异常
    # 自动记录出口日志
    
    query = state.get("query", "")
    state["parsed_query"] = {"intent": "query"}
    return state

# 使用
trace_manager = TraceManager()
trace_manager.set_current_session("my_session")

state = {"query": "查询用户"}
state = parse_query(
    state,
    trace_manager=trace_manager,
    session_id="my_session"
)
```

### 3. LogAnalyzer - 日志分析器

**位置**: `graphs/observability/log_analyzer.py`

**主要功能**:
- 性能指标分析
- 错误模式识别
- 会话行为分析
- 瓶颈检测和建议

**使用示例**:

```python
from graphs.observability import LogAnalyzer, TraceManager

trace_manager = TraceManager()
analyzer = LogAnalyzer(trace_manager)

# 分析会话
analysis = analyzer.analyze_session("session_001")

# 查看性能指标
perf = analysis["performance_metrics"]
for node_name, metrics in perf["by_node"].items():
    print(f"{node_name}:")
    print(f"  平均时间：{metrics['avg_time']:.3f}s")
    print(f"  最大时间：{metrics['max_time']:.3f}s")
    print(f"  调用次数：{metrics['call_count']}")

# 识别瓶颈
bottlenecks = analysis["bottlenecks"]
for bn in bottlenecks["time_bottlenecks"]:
    print(f"时间瓶颈：{bn['node_name']} ({bn['avg_execution_time']:.3f}s)")

# 生成建议
for rec in analysis["recommendations"]:
    print(f"[{rec['priority']}] {rec['recommendation']}")

# 分析错误模式
error_analysis = analyzer.analyze_error_patterns()

# 生成性能报告
report = analyzer.generate_performance_report(
    output_path="logs/observability/report.json"
)
```

### 4. Observability CLI - 命令行工具

**位置**: `tools/observability_cli.py`

**支持的命令**:

#### 查询日志
```bash
# 查询特定会话
python tools/observability_cli.py query --session <session_id>

# 按节点过滤
python tools/observability_cli.py query --session <session_id> --node generate_sql

# 按级别过滤
python tools/observability_cli.py query --level ERROR

# 时间范围查询
python tools/observability_cli.py query --start "2024-01-01T00:00:00" --end "2024-01-01T23:59:59"

# JSON 格式输出
python tools/observability_cli.py query --format json
```

#### 回放会话
```bash
# 完整回放
python tools/observability_cli.py replay <session_id>

# 静默模式 (只显示摘要)
python tools/observability_cli.py replay <session_id> --quiet
```

#### 分析会话
```bash
# 分析单个会话
python tools/observability_cli.py analyze <session_id>

# 保存分析结果
python tools/observability_cli.py analyze <session_id> --output analysis.json
```

#### 生成性能报告
```bash
# 生成所有会话的报告
python tools/observability_cli.py report

# 生成指定会话的报告
python tools/observability_cli.py report --sessions session_001 session_002

# 自定义输出路径
python tools/observability_cli.py report --output custom_report.json
```

#### 导出会话
```bash
python tools/observability_cli.py export <session_id> --output exported_session.json
```

#### 列出所有会话
```bash
python tools/observability_cli.py list
```

#### 分析错误模式
```bash
# 分析所有错误
python tools/observability_cli.py errors

# 分析特定会话的错误
python tools/observability_cli.py errors --session <session_id>
```

## 📊 数据结构

### TraceEvent

```python
@dataclass
class TraceEvent:
    timestamp: str              # 事件时间戳 (ISO 格式)
    trace_id: str              # 唯一追踪 ID (UUID)
    node_name: str             # 节点名称
    session_id: str            # 会话 ID
    level: str                 # 日志级别 (DEBUG/INFO/WARNING/ERROR/CRITICAL)
    message: str               # 日志消息
    data: Dict[str, Any]       # 附加数据
    execution_time: float      # 执行时间 (秒)
    tokens_used: int           # Token 使用量
    error: Optional[str]       # 错误信息
    node_input: Dict           # 节点输入
    node_output: Dict          # 节点输出
    parent_trace_id: Optional[str]  # 父追踪 ID
```

### 标准化日志格式

```json
{
  "timestamp": "2024-01-01T12:00:00.000000",
  "trace_id": "123e4567-e89b-12d3-a456-426614174000",
  "node_name": "generate_sql",
  "session_id": "session_001",
  "level": "INFO",
  "message": "SQL generation completed successfully",
  "data": {"sql_length": 45, "sql_valid": true},
  "execution_time": 1.234,
  "tokens_used": 256,
  "error": null,
  "node_input": {"query": "查询用户"},
  "node_output": {"sql": "SELECT * FROM users"}
}
```

## 🔧 集成到现有系统

### 1. 在 Graph 中使用

```python
from graphs.observability import TraceManager, trace_node

class ObservableGraph:
    def __init__(self):
        self.trace_manager = TraceManager()
    
    async def process_query(self, query: str, session_id: str):
        self.trace_manager.set_current_session(session_id)
        
        state = {
            "query": query,
            "session_id": session_id,
        }
        
        try:
            # 执行各个节点
            state = await self.parse_query_node(state)
            state = await self.generate_sql_node(state)
            state = await self.execute_sql_node(state)
            
            return state
        except Exception as e:
            # 错误会自动记录
            raise
```

### 2. 扩展现有节点

```python
from graphs.observability import trace_node

@trace_node("answer_builder", log_input=True, log_output=True)
async def answer_builder_node(
    state: NL2SQLState,
    trace_manager: TraceManager = None,
    session_id: str = None,
    parent_trace_id: str = None,
) -> NL2SQLState:
    # 原有逻辑保持不变
    # 装饰器会自动记录日志
    
    results = state.query_results
    answer = build_natural_language_answer(results)
    state.final_answer = answer
    
    return state
```

## 📈 性能分析示例

### 识别性能瓶颈

```python
from graphs.observability import TraceManager, LogAnalyzer

trace_manager = TraceManager()
# ... 运行一些查询 ...

analyzer = LogAnalyzer(trace_manager)
analysis = analyzer.analyze_session("session_001")

# 时间瓶颈
for bn in analysis["bottlenecks"]["time_bottlenecks"]:
    if bn["severity"] == "high":
        print(f"⚠️ 严重时间瓶颈：{bn['node_name']}")
        print(f"   平均执行时间：{bn['avg_execution_time']:.3f}s")
        print(f"   建议：{bn.get('recommendation', '需要优化')}")

# Token 使用瓶颈
for bn in analysis["bottlenecks"]["token_bottlenecks"]:
    print(f"💰 Token 使用过高：{bn['node_name']}")
    print(f"   平均 Token: {bn['avg_tokens']}")
```

### 错误分析

```python
# 分析错误模式
error_analysis = analyzer.analyze_error_patterns()

if error_analysis["has_errors"]:
    print(f"发现 {error_analysis['total_errors']} 个错误")
    
    for pattern in error_analysis["error_patterns"]:
        print(f"\n错误模式：{pattern['node_name']}")
        print(f"  错误次数：{pattern['error_count']}")
        print(f"  影响会话：{pattern['affected_sessions']}")
```

## 🎯 最佳实践

### 1. 日志级别使用

- **DEBUG**: 详细的调试信息，仅在开发环境启用
- **INFO**: 正常操作记录，生产环境默认级别
- **WARNING**: 警告信息，不影响流程但需要注意
- **ERROR**: 错误信息，需要处理但系统可继续运行
- **CRITICAL**: 严重错误，系统无法继续运行

### 2. TraceID 传播

```python
# 在调用链中传递 trace_id
parent_trace_id = trace_manager.log_node_entry(...)

# 子节点使用父节点的 trace_id
child_trace_id = trace_manager.log_node_entry(
    node_name="child_node",
    parent_trace_id=parent_trace_id,  # 建立父子关系
)
```

### 3. 性能考虑

```python
# 生产环境配置
trace_manager = TraceManager(
    log_dir="logs/observability",
    max_cache_size=50000,      # 增加缓存大小
    enable_file_logging=True,  # 启用文件日志
)

# 开发环境配置 (更详细的日志)
trace_manager = TraceManager(
    log_dir="logs/observability",
    max_cache_size=10000,
    enable_file_logging=True,
)
```

### 4. 错误处理

```python
@trace_node("critical_node", capture_exceptions=True)
def critical_operation(state, trace_manager, session_id):
    try:
        # 关键操作
        result = perform_critical_task()
        return result
    except Exception as e:
        # 异常会被装饰器自动捕获和记录
        raise
```

## 🔍 故障排查

### 1. 查询失败请求

```bash
# 查找所有错误
python tools/observability_cli.py query --level ERROR

# 分析特定会话的错误
python tools/observability_cli.py analyze <session_id>
```

### 2. 性能问题诊断

```bash
# 生成性能报告
python tools/observability_cli.py report

# 查看慢节点
python tools/observability_cli.py query --session <session_id> | grep -E "Time.*[0-9]{3,}"
```

### 3. 回放问题会话

```bash
# 完整回放问题会话
python tools/observability_cli.py replay <session_id>

# 导出用于离线分析
python tools/observability_cli.py export <session_id> --output debug_session.json
```

## 📝 示例代码

完整示例请参考:
- `examples/observability_demo.py` - 完整演示
- `test_observability.py` - 单元测试

## 🎓 学习路径

1. **入门**: 运行 `test_observability.py` 了解基本功能
2. **实践**: 修改 `examples/observability_demo.py` 添加自己的节点
3. **集成**: 将 `@trace_node` 装饰器应用到现有节点
4. **分析**: 使用 CLI 工具分析性能和问题
5. **优化**: 根据分析结果优化系统性能

## 📚 相关文档

- M01-M10 模块文档
- NL2SQL 系统架构文档
- 日志格式规范

---

**M11 模块完成!** 🎉

现在你的 NL2SQL 系统具备了完整的可观测性能力，可以快速定位问题、优化性能，并深入了解系统运行状况。
