import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graphs.observability.trace_manager import trace_node, TraceManager
from graphs.observability.models import LogLevel
from typing import Dict, Any


class MockLLMResponse:
    def __init__(self, content: str, tokens: int):
        self.content = content
        self.usage = MockUsage(tokens)

class MockUsage:
    def __init__(self, total_tokens: int):
        self.total_tokens = total_tokens


@trace_node("query_parser", log_input=True, log_output=True)
def parse_query_node(
    state: Dict[str, Any],
    trace_manager: TraceManager = None,
    session_id: str = None,
    parent_trace_id: str = None,
    llm_response: Any = None,
) -> Dict[str, Any]:
    query = state.get("query", "")
    
    time.sleep(0.05)
    
    parsed_result = {
        "intent": "query",
        "entities": [],
        "query_type": "select",
    }
    
    state["parsed_query"] = parsed_result
    return state


@trace_node("schema_mapper", log_input=True, log_output=True)
def schema_mapping_node(
    state: Dict[str, Any],
    trace_manager: TraceManager = None,
    session_id: str = None,
    parent_trace_id: str = None,
    llm_response: Any = None,
) -> Dict[str, Any]:
    parsed_query = state.get("parsed_query", {})
    
    time.sleep(0.03)
    
    mapped_schema = {
        "tables": ["users"],
        "columns": ["id", "name", "email"],
        "relationships": [],
    }
    
    state["mapped_schema"] = mapped_schema
    return state


@trace_node("sql_generator", log_input=True, log_output=True)
def generate_sql_node(
    state: Dict[str, Any],
    trace_manager: TraceManager = None,
    session_id: str = None,
    parent_trace_id: str = None,
    llm_response: Any = None,
) -> Dict[str, Any]:
    mapped_schema = state.get("mapped_schema", {})
    
    time.sleep(0.1)
    
    generated_sql = "SELECT id, name, email FROM users WHERE status = 'active'"
    
    state["generated_sql"] = generated_sql
    state["sql_valid"] = True
    
    return state


@trace_node("sql_executor", log_input=True, log_output=True)
def execute_sql_node(
    state: Dict[str, Any],
    trace_manager: TraceManager = None,
    session_id: str = None,
    parent_trace_id: str = None,
    llm_response: Any = None,
) -> Dict[str, Any]:
    sql = state.get("generated_sql", "")
    
    time.sleep(0.08)
    
    mock_results = [
        {"id": 1, "name": "Alice", "email": "alice@example.com"},
        {"id": 2, "name": "Bob", "email": "bob@example.com"},
    ]
    
    state["query_results"] = mock_results
    state["execution_time"] = 0.05
    
    return state


@trace_node("answer_builder", log_input=True, log_output=True)
def build_answer_node(
    state: Dict[str, Any],
    trace_manager: TraceManager = None,
    session_id: str = None,
    parent_trace_id: str = None,
    llm_response: Any = None,
) -> Dict[str, Any]:
    results = state.get("query_results", [])
    
    time.sleep(0.02)
    
    answer = f"找到 {len(results)} 条记录"
    
    state["final_answer"] = answer
    state["response_type"] = "data_with_summary"
    
    return state


def run_observable_pipeline(query: str, session_id: str = "demo_session"):
    trace_manager = TraceManager()
    trace_manager.set_current_session(session_id)
    
    state = {
        "query": query,
        "session_id": session_id,
    }
    
    parent_trace_id = None
    
    try:
        llm_response = MockLLMResponse("parsed query", 150)
        
        state = parse_query_node(
            state,
            trace_manager=trace_manager,
            session_id=session_id,
            parent_trace_id=parent_trace_id,
            llm_response=llm_response,
        )
        parent_trace_id = trace_manager.get_current_trace()
        
        state = schema_mapping_node(
            state,
            trace_manager=trace_manager,
            session_id=session_id,
            parent_trace_id=parent_trace_id,
            llm_response=MockLLMResponse("schema mapping", 80),
        )
        
        state = generate_sql_node(
            state,
            trace_manager=trace_manager,
            session_id=session_id,
            parent_trace_id=parent_trace_id,
            llm_response=MockLLMResponse("SELECT ...", 256),
        )
        
        state = execute_sql_node(
            state,
            trace_manager=trace_manager,
            session_id=session_id,
            parent_trace_id=parent_trace_id,
            llm_response=MockLLMResponse("execution result", 50),
        )
        
        state = build_answer_node(
            state,
            trace_manager=trace_manager,
            session_id=session_id,
            parent_trace_id=parent_trace_id,
            llm_response=MockLLMResponse("final answer", 120),
        )
        
        print(f"\n✅ Pipeline completed successfully!")
        print(f"Query: {query}")
        print(f"Answer: {state.get('final_answer', 'N/A')}")
        print(f"Results: {len(state.get('query_results', []))} rows")
        
    except Exception as e:
        print(f"\n❌ Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
    
    return state, trace_manager


if __name__ == "__main__":
    print("="*80)
    print("M11 可观测性模块演示")
    print("="*80)
    
    session_id = f"session_{time.time()}"
    
    state, trace_manager = run_observable_pipeline(
        query="查询所有活跃用户",
        session_id=session_id,
    )
    
    print("\n" + "="*80)
    print("会话追踪摘要")
    print("="*80)
    
    summary = trace_manager.get_session_summary(session_id)
    print(f"会话 ID: {session_id}")
    print(f"总事件数：{summary['total_events']}")
    print(f"总执行时间：{summary['total_execution_time']:.3f}s")
    print(f"Token 使用量：{summary['total_tokens_used']}")
    print(f"错误数：{summary['error_count']}")
    print(f"成功率：{summary['success_rate']:.2f}%")
    print(f"涉及节点：{', '.join(summary['nodes_involved'])}")
    
    print("\n" + "="*80)
    print("完整会话回放 (显示真实执行时间和Token使用量)")
    print("="*80)
    
    trace_manager.replay_session(session_id, verbose=True)
    
    print("\n" + "="*80)
    print("M11 模块搭建完成!")
    print("="*80)
    print("\n使用示例:")
    print("1. CLI 查询日志：python tools/observability_cli.py query --session <session_id>")
    print("2. CLI 回放会话：python tools/observability_cli.py replay <session_id>")
    print("3. CLI 分析会话：python tools/observability_cli.py analyze <session_id>")
    print("4. CLI 生成报告：python tools/observability_cli.py report")
    print("5. CLI 列出会话：python tools/observability_cli.py list")
    print("6. CLI 分析错误：python tools/observability_cli.py errors")
