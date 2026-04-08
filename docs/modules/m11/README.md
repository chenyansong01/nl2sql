# M11 - 系统可观测性

## 模块概述

M11 模块为 NL2SQL 系统提供了完整的可观测性能力，实现了结构化日志、链路追踪、失败回放等功能。通过 TraceID 机制和详细的性能分析，开发者可以快速定位问题、优化性能，并深入了解系统运行状况。

## 核心价值

- **问题快速定位**: 通过 TraceID 追踪请求在系统中的完整流转路径
- **性能优化**: 多维度性能统计，识别系统瓶颈
- **失败回放**: 支持任意错误查询的完整链路追溯和重放
- **可观测性**: 结构化日志，统一日志格式，便于日志分析

## 实现功能

### 1. 结构化日志

#### 标准化日志格式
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

#### 多级别日志
- **DEBUG**: 详细的调试信息
- **INFO**: 正常操作记录
- **WARNING**: 警告信息
- **ERROR**: 错误信息
- **CRITICAL**: 严重错误

### 2. 链路追踪

#### TraceID 机制
- 每个节点调用自动生成唯一 TraceID
- 同一请求的多个节点共享相同的 session_id
- 支持父子关系的 trace 层级
- 完整的调用链可视化

#### 自动追踪装饰器
```python
@trace_node("node_name", log_input=True, log_output=True)
def node_function(state, trace_manager=None, session_id=None):
    # 自动记录入口和出口
    # 自动计算执行时间
    # 自动捕获异常
    return updated_state
```

### 3. 失败回放

#### 会话回放功能
```python
# 回放完整会话执行过程
trace_manager.replay_session("session_001")

# 获取特定 trace 的完整信息
traces = trace_manager.get_trace_by_id("trace_123")
```

#### 错误诊断
- 自动识别失败原因
- 提供错误上下文信息
- 支持错误模式分析
- 生成改进建议

### 4. 性能分析

#### 多维度指标
- **执行时间**: 平均、最大、最小、中位数
- **Token 使用量**: 按节点统计 token 消耗
- **错误率**: 按节点和会话的错误率
- **吞吐量**: 系统处理能力统计

#### 瓶颈识别
- **时间瓶颈**: 执行时间超过阈值的节点
- **错误瓶颈**: 错误率超过阈值的节点
- **资源瓶颈**: Token 使用量过高的节点

## 核心组件

### 1. TraceManager (graphs/observability/trace_manager.py)

链路追踪管理器，负责：
- 生成和管理 TraceID
- 记录结构化日志事件
- 线程安全的日志写入
- 内存中的快速查询缓存

主要 API:
```python
# 初始化
trace_manager = TraceManager()

# 设置当前会话
trace_manager.set_current_session("session_001")

# 记录节点入口
trace_id = trace_manager.log_node_entry(node_name, session_id, input_data)

# 记录节点出口
trace_manager.log_node_exit(node_name, session_id, trace_id, output_data, execution_time)

# 查询追踪
traces = trace_manager.get_traces_by_session(session_id)

# 回放会话
trace_manager.replay_session(session_id)

# 获取摘要
summary = trace_manager.get_session_summary(session_id)
```

### 2. LogAnalyzer (graphs/observability/log_analyzer.py)

日志分析器，提供：
- 性能指标分析
- 错误模式识别
- 会话行为分析
- 瓶颈检测和建议

主要 API:
```python
# 初始化
analyzer = LogAnalyzer(trace_manager)

# 分析会话
analysis = analyzer.analyze_session(session_id)

# 错误模式分析
error_analysis = analyzer.analyze_error_patterns()

# 生成性能报告
report = analyzer.generate_performance_report(output_path="report.json")
```

### 3. Observability CLI (tools/observability_cli.py)

命令行工具，支持：
- 日志查询和过滤
- 会话回放
- 性能报告生成
- 错误分析和导出

命令列表:
```bash
# 查询日志
python tools/observability_cli.py query --session <session_id>

# 回放会话
python tools/observability_cli.py replay <session_id>

# 分析会话
python tools/observability_cli.py analyze <session_id>

# 生成报告
python tools/observability_cli.py report

# 列出所有会话
python tools/observability_cli.py list

# 分析错误
python tools/observability_cli.py errors
```

### 4. 数据结构 (graphs/observability/models.py)

```python
@dataclass
class TraceEvent:
    timestamp: str              # 事件时间戳
    trace_id: str              # 唯一追踪ID
    node_name: str             # 节点名称
    session_id: str            # 会话ID
    level: str                # 日志级别
    message: str              # 日志消息
    data: Dict[str, Any]     # 附加数据
    execution_time: float     # 执行时间(秒)
    tokens_used: int          # Token使用量
    error: Optional[str]      # 错误信息
    node_input: Dict          # 节点输入
    node_output: Dict         # 节点输出
    parent_trace_id: Optional[str]  # 父追踪ID
```

## 集成方式

### 方式 1: 使用 @trace_node 装饰器

```python
from graphs.observability import trace_node

@trace_node("generate_sql", log_input=True, log_output=True)
def generate_sql_node(state, trace_manager=None, session_id=None):
    return state
```

### 方式 2: 使用全局 TraceManager

```python
from graphs.observability import TraceManager, set_global_trace_manager

trace_manager = TraceManager()
set_global_trace_manager(trace_manager)

# 现在所有 @trace_node 装饰器会自动使用全局实例
```

### 方式 3: 手动记录日志

```python
from graphs.observability import TraceManager

trace_manager = TraceManager()
trace_manager.set_current_session(session_id)

trace_id = trace_manager.log_node_entry(
    node_name="generate_sql",
    session_id=session_id,
    input_data={"query": "..."}
)

# ... 执行逻辑 ...

trace_manager.log_node_exit(
    node_name="generate_sql",
    session_id=session_id,
    trace_id=trace_id,
    output_data={"sql": "..."},
    execution_time=1.234,
    tokens_used=256
)
```

## 验收标准

### 1. 功能性验收 ✅

- ✅ TraceID 机制正常工作
- ✅ 结构化日志格式正确
- ✅ 会话回放功能正常
- ✅ 性能分析功能正常
- ✅ 错误模式识别正常
- ✅ CLI 工具正常工作

### 2. 性能验收 ✅

- ✅ 日志记录开销 < 1ms/条
- ✅ 支持高并发写入
- ✅ 缓存机制正常工作
- ✅ 文件持久化正常

### 3. 集成验收 ✅

- ✅ 可集成到现有 Graph
- ✅ 可通过装饰器自动追踪
- ✅ 支持全局和局部 TraceManager
- ✅ 支持上下文变量（线程安全）

## 代码示例

### 基本使用

```python
from graphs.observability import TraceManager, trace_node, LogAnalyzer

# 初始化
trace_manager = TraceManager()
trace_manager.set_current_session("my_session")

# 使用装饰器
@trace_node("my_node")
def process(state, trace_manager=None, session_id=None):
    return state

# 执行
result = process(state, session_id="my_session")

# 分析
analyzer = LogAnalyzer(trace_manager)
analysis = analyzer.analyze_session("my_session")

print(analysis)
```

### 集成到现有 Graph

```python
from graphs.observability import set_global_trace_manager

# 在 Graph 初始化时设置全局 TraceManager
graph = build_graph()
trace_manager = TraceManager()
set_global_trace_manager(trace_manager)

# 所有 @trace_node 装饰的节点会自动记录日志
```

### CLI 使用

```bash
# 查看所有会话
python tools/observability_cli.py list

# 查询特定会话的日志
python tools/observability_cli.py query --session session_001

# 回放会话
python tools/observability_cli.py replay session_001

# 分析性能
python tools/observability_cli.py analyze session_001

# 生成性能报告
python tools/observability_cli.py report --output report.json
```

## 运行测试

### 运行 M11 测试

```bash
# 运行基础测试
python test_observability.py

# 运行集成示例
python examples/observability_demo.py
python examples/observability_integration.py
```

### 测试覆盖

- TraceManager 基本功能
- @trace_node 装饰器
- LogAnalyzer 分析功能
- CLI 工具功能

## 配置说明

### TraceManager 配置

```python
trace_manager = TraceManager(
    log_dir="logs/observability",     # 日志目录
    max_cache_size=10000,             # 最大缓存数
    enable_file_logging=True          # 是否启用文件日志
)
```

### 日志级别

可以通过环境变量或配置设置日志级别：
```bash
export OBSERVABILITY_LOG_LEVEL=DEBUG
```

## 最佳实践

### 1. 日志规范

- 节点名称使用有意义的名称
- 在适当级别记录日志
- 避免记录敏感信息

### 2. 性能优化

- 生产环境禁用 DEBUG 级别日志
- 合理设置缓存大小
- 定期清理过期日志

### 3. 错误处理

- 使用 capture_exceptions=True 自动捕获异常
- 在关键节点添加详细日志
- 记录足够的上下文信息

## 下一步

- **M12**: Web API 与最小前端
- **M13**: 部署与配置

## 相关文件

- `graphs/observability/trace_manager.py` - TraceManager 实现
- `graphs/observability/log_analyzer.py` - LogAnalyzer 实现
- `graphs/observability/models.py` - 数据模型定义
- `tools/observability_cli.py` - CLI 工具
- `examples/observability_demo.py` - 使用示例
- `examples/observability_integration.py` - 集成示例
- `test_observability.py` - 测试脚本
