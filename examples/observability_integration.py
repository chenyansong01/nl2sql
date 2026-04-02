"""
M11 可观测性模块集成示例

本文件展示如何将 M11 可观测性模块集成到现有的 NL2SQL Graph 中。
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graphs.observability import TraceManager, trace_node
from graphs.state import NL2SQLState
from typing import Dict, Any


trace_manager = TraceManager()


def get_trace_manager() -> TraceManager:
    """获取全局 TraceManager 实例"""
    return trace_manager


@trace_node("parse_intent", log_input=True, log_output=True)
def parse_intent_observable(state: NL2SQLState) -> NL2SQLState:
    """可观测的 parse_intent 节点"""
    question = state.get("question", "")
    
    from datetime import datetime
    import uuid
    
    intent = {
        "type": "query",
        "question_length": len(question),
        "has_keywords": any(kw in question.lower() for kw in ["查询", "多少", "什么", "哪些", "统计"]),
        "parsed_at": datetime.now().isoformat()
    }
    
    print(f"\n=== Parse Intent Node ===")
    print(f"Question: {question}")
    
    return {
        **state,
        "intent": intent,
        "timestamp": datetime.now().isoformat()
    }


@trace_node("schema_loader", log_input=True, log_output=True)
def schema_loader_observable(state: NL2SQLState) -> NL2SQLState:
    """可观测的 schema_loader 节点"""
    from tools.db import get_full_schema
    
    question = state.get("question", "")
    schema = get_full_schema()
    
    print(f"\n=== Schema Loader Node ===")
    print(f"Schema loaded: {len(schema)} chars")
    
    return {
        **state,
        "schema": schema
    }


@trace_node("generate_sql", log_input=True, log_output=True)
def generate_sql_observable(
    state: NL2SQLState,
    llm_response: Any = None,
) -> NL2SQLState:
    """可观测的 generate_sql 节点"""
    question = state.get("question", "")
    schema = state.get("schema", "")
    
    sql = f"SELECT * FROM table WHERE condition"
    
    print(f"\n=== Generate SQL Node ===")
    print(f"SQL: {sql}")
    
    return {
        **state,
        "candidate_sql": sql
    }


@trace_node("validate_sql", log_input=True, log_output=True)
def validate_sql_observable(state: NL2SQLState) -> NL2SQLState:
    """可观测的 validate_sql 节点"""
    sql = state.get("candidate_sql", "")
    
    validation = {
        "ok": True,
        "errors": []
    }
    
    print(f"\n=== Validate SQL Node ===")
    print(f"Valid: {validation['ok']}")
    
    return {
        **state,
        "validation": validation
    }


@trace_node("execute_sql", log_input=True, log_output=True)
def execute_sql_observable(state: NL2SQLState) -> NL2SQLState:
    """可观测的 execute_sql 节点"""
    sql = state.get("candidate_sql", "")
    
    execution = {
        "ok": True,
        "columns": ["id", "name", "value"],
        "rows": [{"id": 1, "name": "test", "value": 100}],
        "row_count": 1,
        "execution_time_ms": 50.0
    }
    
    print(f"\n=== Execute SQL Node ===")
    print(f"Rows: {execution['row_count']}")
    print(f"Time: {execution['execution_time_ms']}ms")
    
    return {
        **state,
        "execution": execution
    }


@trace_node("answer_builder", log_input=True, log_output=True)
def answer_builder_observable(state: NL2SQLState) -> NL2SQLState:
    """可观测的 answer_builder 节点"""
    execution = state.get("execution", {})
    rows = execution.get("rows", [])
    
    answer = {
        "conclusion": f"找到 {len(rows)} 条记录",
        "query_type": "select",
        "has_data": len(rows) > 0,
        "row_count": len(rows),
        "summary": f"查询返回 {len(rows)} 条数据"
    }
    
    print(f"\n=== Answer Builder Node ===")
    print(f"Answer: {answer['conclusion']}")
    
    return {
        **state,
        "answer": answer,
        "answered_at": "2024-01-01T00:00:00"
    }


from functools import wraps
from typing import Callable, TypeVar, ParamSpec

P = ParamSpec('P')
T = TypeVar('T')


def make_observable(node_func: Callable[P, T], node_name: str) -> Callable[P, T]:
    """
    将现有节点转换为可观测节点的装饰器工厂
    
    使用方式:
        generate_sql_observable = make_observable(generate_sql_node, "generate_sql")
    """
    @trace_node(node_name, log_input=True, log_output=True)
    @wraps(node_func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        return node_func(*args, **kwargs)
    return wrapper


class ObservableGraphMixin:
    """
    可混入到现有 Graph 类的 Mixin
    
    使用方式:
        class MyGraph(ObservableGraphMixin, BaseGraph):
            pass
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.trace_manager = TraceManager(
            log_dir="logs/observability",
            max_cache_size=10000,
            enable_file_logging=True
        )
    
    def invoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
        session_id = state.get("session_id")
        if session_id:
            self.trace_manager.set_current_session(session_id)
        
        result = super().invoke(state)
        
        return result
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """获取会话摘要"""
        return self.trace_manager.get_session_summary(session_id)
    
    def replay_session(self, session_id: str, verbose: bool = True):
        """回放会话"""
        return self.trace_manager.replay_session(session_id, verbose)
    
    def analyze_session(self, session_id: str) -> Dict[str, Any]:
        """分析会话"""
        from graphs.observability import LogAnalyzer
        analyzer = LogAnalyzer(self.trace_manager)
        return analyzer.analyze_session(session_id)


def create_observable_graph(enable_rag: bool = True, enable_dialog: bool = False):
    """
    创建带有可观测性的 NL2SQL Graph
    
    参数:
        enable_rag: 是否启用 RAG
        enable_dialog: 是否启用多轮对话
    
    返回:
        可观测的 StateGraph
    """
    from langgraph.graph import StateGraph, END
    from graphs.state import NL2SQLState
    
    workflow = StateGraph(NL2SQLState)
    
    workflow.add_node("parse_intent", parse_intent_observable)
    workflow.add_node("schema_loader", schema_loader_observable)
    workflow.add_node("generate_sql", generate_sql_observable)
    workflow.add_node("validate_sql", validate_sql_observable)
    workflow.add_node("execute_sql", execute_sql_observable)
    workflow.add_node("answer_builder", answer_builder_observable)
    
    workflow.set_entry_point("parse_intent")
    workflow.add_edge("parse_intent", "schema_loader")
    workflow.add_edge("schema_loader", "generate_sql")
    workflow.add_edge("generate_sql", "validate_sql")
    workflow.add_edge("validate_sql", "execute_sql")
    workflow.add_edge("execute_sql", "answer_builder")
    workflow.add_edge("answer_builder", END)
    
    return workflow.compile()


def run_observable_query(question: str, session_id: str = None) -> Dict[str, Any]:
    """
    运行可观测的查询
    
    示例:
        result = run_observable_query("查询销售数据")
        
        # 获取性能分析
        from graphs.observability import LogAnalyzer
        analyzer = LogAnalyzer(trace_manager)
        analysis = analyzer.analyze_session(session_id)
        print(analysis)
    """
    import uuid
    from graphs.observability import set_global_trace_manager
    
    if session_id is None:
        session_id = str(uuid.uuid4())
    
    trace_manager.set_current_session(session_id)
    set_global_trace_manager(trace_manager)
    
    graph = create_observable_graph()
    
    initial_state: NL2SQLState = {
        "question": question,
        "session_id": session_id,
        "timestamp": None,
        "intent": None,
        "candidate_sql": None,
        "execution": None,
        "schema": None,
        "validation": None,
        "retry_count": 0,
    }
    
    print(f"\n{'='*50}")
    print(f"Running Observable NL2SQL Graph")
    print(f"Session ID: {session_id}")
    print(f"{'='*50}")
    
    result = graph.invoke(initial_state)
    
    print(f"\n{'='*50}")
    print("Performance Summary")
    print(f"{'='*50}")
    
    summary = trace_manager.get_session_summary(session_id)
    print(f"Total Events: {summary['total_events']}")
    print(f"Total Time: {summary['total_execution_time']:.3f}s")
    print(f"Success Rate: {summary['success_rate']:.1f}%")
    print(f"Nodes: {', '.join(summary['nodes_involved'])}")
    
    print(f"\n{'='*50}")
    print("Session Replay")
    print(f"{'='*50}")
    trace_manager.replay_session(session_id)
    
    return result


if __name__ == "__main__":
    result = run_observable_query(
        question="查询最近的销售数据",
        session_id="demo_session_001"
    )
    
    print(f"\n✅ Query completed!")
    print(f"Answer: {result.get('answer', {}).get('conclusion', 'N/A')}")
