"""
Base LangGraph for NL2SQL system.
M0: Minimal runnable implementation with input/output nodes.
M1: Extended with generate_sql node.
M2: Extended with execute_sql node.
M3: Extended with schema_loader node.
M4: Extended with validate_sql and critique_sql nodes (self-repair loop).
M5: Extended with sandbox execution and SQL logging.
M6: Extended with RAG retrieval for industry jargon understanding.
M7: Extended with multi-turn dialog and clarification for ambiguous queries.
"""
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from langgraph.graph import StateGraph, END
from datetime import datetime
import uuid
import json

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

try:
    # 首先尝试从相对路径导入（当 base_graph.py 在 graphs 目录中时）
    from state import NL2SQLState
    from nodes.generate_sql import generate_sql_node
    from nodes.execute_sql import execute_sql_node
    from nodes.schema_loader import schema_loader_node
    from nodes.validate_sql import validate_sql_node, should_retry
    from nodes.critique_sql import critique_sql_node
    from nodes.rag_retrieval import rag_retrieval_node
    from nodes.clarify_intent import clarify_intent_node
    from nodes.generate_clarification import generate_clarification_node
    from nodes.normalize_query import normalize_query_node
    from nodes.analyze_relations import analyze_relations_node
    from nodes.generate_join_path import generate_join_path_node
    from nodes.answer_builder import answer_builder_node
    from nodes.evaluate_node import evaluate_node
except ImportError:
    # 尝试从绝对路径导入（当 base_graph.py 不在 graphs 目录中时）
    import sys
    from pathlib import Path
    
    # 添加项目根目录到 Python 路径
    project_root = Path(__file__).parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    
    # 再次尝试导入
    from graphs.state import NL2SQLState
    from graphs.nodes.generate_sql import generate_sql_node
    from graphs.nodes.execute_sql import execute_sql_node
    from graphs.nodes.schema_loader import schema_loader_node
    from graphs.nodes.validate_sql import validate_sql_node, should_retry
    from graphs.nodes.critique_sql import critique_sql_node
    from graphs.nodes.rag_retrieval import rag_retrieval_node
    from graphs.nodes.clarify_intent import clarify_intent_node
    from graphs.nodes.generate_clarification import generate_clarification_node
    from graphs.nodes.normalize_query import normalize_query_node
    from graphs.nodes.analyze_relations import analyze_relations_node
    from graphs.nodes.generate_join_path import generate_join_path_node
    from graphs.nodes.answer_builder import answer_builder_node
    from graphs.nodes.evaluate_node import evaluate_node


def parse_intent_node(state: NL2SQLState) -> NL2SQLState:
    """
    Parse user intent from the question.
    M0: Simple intent extraction with metadata.
    """
    question = state.get("question", "")

    intent = {
        "type": "query",
        "question_length": len(question),
        "has_keywords": any(kw in question.lower() for kw in ["查询", "多少", "什么", "哪些", "统计", "show", "what", "how many"]),
        "parsed_at": datetime.now().isoformat()
    }

    print(f"\n=== Parse Intent Node ===")
    print(f"Question: {question}")
    print(f"Intent: {json.dumps(intent, indent=2, ensure_ascii=False)}")

    return {
        **state,
        "intent": intent,
        "timestamp": datetime.now().isoformat()
    }


def echo_node(state: NL2SQLState) -> NL2SQLState:
    """
    Echo node - prints current state for verification.
    M0: Simple output verification.
    M1: Also displays generated SQL.
    M2: Also displays execution results.
    M3: Also displays schema info.
    M4: Also displays validation results and retry count.
    M5: Also displays execution log and sandbox info.
    M6: Also displays RAG evidence.
    """
    print(f"\n=== Echo Node ===")
    print(f"Session ID: {state.get('session_id')}")
    print(f"Question: {state.get('question')}")
    print(f"Intent: {json.dumps(state.get('intent', {}), indent=2, ensure_ascii=False)}")

    schema = state.get('schema')
    if schema:
        print(f"Schema: {len(schema)} chars loaded")

    rag_evidence = state.get('rag_evidence')
    if rag_evidence:
        print(f"RAG Evidence:")
        print(f"  Key Terms: {rag_evidence.get('key_terms', [])}")
        print(f"  Terms Retrieved: {len(rag_evidence.get('terms', []))}")
        print(f"  QA Pairs Retrieved: {len(rag_evidence.get('qa_pairs', []))}")

    candidate_sql = state.get('candidate_sql')
    if candidate_sql:
        print(f"Candidate SQL: {candidate_sql}")

    validation = state.get('validation')
    if validation:
        print(f"Validation OK: {validation.get('ok')}")
        if not validation.get('ok'):
            for err in validation.get('errors', []):
                print(f"  Error: {err}")
        print(f"Retry Count: {state.get('retry_count', 0)}")

    execution = state.get('execution')
    if execution:
        print(f"Execution OK: {execution.get('ok')}")
        if execution.get('blocked'):
            print(f"⛔ BLOCKED: {execution.get('error')}")
            print(f"   Error Code: {execution.get('error_code')}")
        elif execution.get('ok'):
            print(f"Columns: {execution.get('columns')}")
            print(f"Row Count: {execution.get('row_count')}")
            rows = execution.get('rows', [])
            for row in rows[:5]:
                print(f"  {row}")
            if len(rows) > 5:
                print(f"  ... ({len(rows) - 5} more rows)")
        else:
            print(f"Execution Error: {execution.get('error')}")
            print(f"   Error Code: {execution.get('error_code')}")

        exec_time = execution.get('execution_time_ms')
        if exec_time is not None:
            print(f"Execution Time: {exec_time:.1f}ms")

    answer = state.get('answer')
    if answer:
        print(f"\n=== Answer (M9) ===")
        print(f"Conclusion: {answer.get('conclusion', 'N/A')}")
        print(f"Query Type: {answer.get('query_type', 'unknown')}")
        print(f"Has Data: {answer.get('has_data', False)}")
        print(f"Row Count: {answer.get('row_count', 0)}")
        print(f"Confidence: {answer.get('confidence', 0)}")
        
        key_values = answer.get('key_values', [])
        if key_values:
            print(f"\nKey Values:")
            for kv in key_values[:5]:
                label = kv.get('label', '')
                value = kv.get('value', '')
                unit = kv.get('unit', '')
                print(f"  - {label}: {value} {unit}")
            if len(key_values) > 5:
                print(f"  ... ({len(key_values) - 5} more)")
        
        data_highlights = answer.get('data_highlights', [])
        if data_highlights:
            print(f"\nData Highlights:")
            for highlight in data_highlights[:3]:
                print(f"  • {highlight}")
        
        print(f"\nSummary: {answer.get('summary', 'N/A')[:200]}...")
        print(f"Answered At: {state.get('answered_at', 'N/A')}")
    
    evaluation = state.get('evaluation')
    if evaluation:
        print(f"\n=== Evaluation (M10) ===")
        if 'overall_score' in evaluation:
            print(f"Overall Score: {evaluation.get('overall_score', 0):.1%}")
        else:
            print(f"Score: {evaluation.get('score', 0):.1%}")
        print(f"SQL Valid: {evaluation.get('sql_ok', evaluation.get('sql_valid', 'N/A'))}")
        print(f"SQL Executable: {evaluation.get('exec_ok', evaluation.get('sql_executable', 'N/A'))}")
        print(f"Has Results: {evaluation.get('has_results', 'N/A')}")
        print(f"Answer Generated: {evaluation.get('has_answer', evaluation.get('answer_generated', 'N/A'))}")
        
        if 'stage_success' in evaluation:
            print(f"\nStage Success:")
            for stage, success in evaluation.get('stage_success', {}).items():
                status = '✅' if success else '❌'
                print(f"  {stage}: {status}")

    print(f"Timestamp: {state.get('timestamp')}")
    print(f"\n{'='*50}\n")

    return state


def build_graph(enable_rag: bool = True, enable_dialog: bool = False, enable_join: bool = True) -> StateGraph:
    """
    Build the base NL2SQL graph.
    M0: parse_intent -> echo
    M1: parse_intent -> generate_sql -> echo
    M2: parse_intent -> generate_sql -> execute_sql -> echo
    M3: parse_intent -> schema_loader -> generate_sql -> execute_sql -> echo
    M4: parse_intent -> schema_loader -> generate_sql -> validate_sql
        -> [pass] execute_sql -> echo -> END
        -> [fail] critique_sql -> validate_sql (loop, max 3 retries)
    M5: Same as M4, but with sandbox execution and SQL logging
    M6 (enable_rag=True): parse_intent -> schema_loader -> rag_retrieval -> generate_sql -> validate_sql
        -> [pass] execute_sql -> echo -> END
        -> [fail] critique_sql -> validate_sql (loop, max 3 retries)
    M5 (enable_rag=False): parse_intent -> schema_loader -> generate_sql -> validate_sql
        -> [pass] execute_sql -> echo -> END
        -> [fail] critique_sql -> validate_sql (loop, max 3 retries)
    M7 (enable_dialog=True): parse_intent -> clarify_intent -> generate_clarification -> normalize_query -> generate_sql -> validate_sql
        -> [pass] execute_sql -> echo -> END
        -> [fail] critique_sql -> validate_sql (loop, max 3 retries)
        -> [needs_clarification] generate_clarification -> normalize_query -> generate_sql (dialog loop)
    M8 (enable_join=True): parse_intent -> schema_loader -> analyze_relations -> generate_join_path -> generate_sql -> validate_sql
        -> [pass] execute_sql -> echo -> END
        -> [fail] critique_sql -> validate_sql (loop, max 3 retries)
    
    Args:
        enable_rag: Whether to enable RAG retrieval node (default: True)
        enable_dialog: Whether to enable multi-turn dialog (default: False)
        enable_join: Whether to enable multi-table join (default: True)
    """
    workflow = StateGraph(NL2SQLState)

    workflow.add_node("parse_intent", parse_intent_node)
    workflow.add_node("schema_loader", schema_loader_node)
    workflow.add_node("clarify_intent", clarify_intent_node)
    workflow.add_node("generate_clarification", generate_clarification_node)
    workflow.add_node("normalize_query", normalize_query_node)
    workflow.add_node("analyze_relations", analyze_relations_node)
    workflow.add_node("generate_join_path", generate_join_path_node)
    workflow.add_node("rag_retrieval", rag_retrieval_node)
    workflow.add_node("generate_sql", generate_sql_node)
    workflow.add_node("validate_sql", validate_sql_node)
    workflow.add_node("critique_sql", critique_sql_node)
    workflow.add_node("execute_sql", execute_sql_node)
    workflow.add_node("answer_builder", answer_builder_node)
    workflow.add_node("evaluate", evaluate_node)
    workflow.add_node("echo", echo_node)

    workflow.set_entry_point("parse_intent")
    workflow.add_edge("parse_intent", "schema_loader")
    
    if enable_dialog:
        # M7 模式：多轮对话
        workflow.add_edge("schema_loader", "clarify_intent")
        workflow.add_edge("clarify_intent", "generate_clarification")
        workflow.add_edge("generate_clarification", "normalize_query")
        if enable_join:
            # M8 + M7 模式：多轮对话 + 多表联结
            workflow.add_edge("normalize_query", "analyze_relations")
            workflow.add_edge("analyze_relations", "generate_join_path")
            if enable_rag:
                # M8 + M7 + M6 模式：多轮对话 + 多表联结 + RAG
                workflow.add_edge("generate_join_path", "rag_retrieval")
                workflow.add_edge("rag_retrieval", "generate_sql")
            else:
                workflow.add_edge("generate_join_path", "generate_sql")
        else:
            # M7 模式：多轮对话
            if enable_rag:
                # M7 + M6 模式：多轮对话 + RAG
                workflow.add_edge("normalize_query", "rag_retrieval")
                workflow.add_edge("rag_retrieval", "generate_sql")
            else:
                workflow.add_edge("normalize_query", "generate_sql")
    else:
        # M5/M6/M8 模式：单轮对话
        if enable_join:
            # M8 模式：多表联结
            workflow.add_edge("schema_loader", "analyze_relations")
            workflow.add_edge("analyze_relations", "generate_join_path")
            if enable_rag:
                # M8 + M6 模式：多表联结 + RAG
                workflow.add_edge("generate_join_path", "rag_retrieval")
                workflow.add_edge("rag_retrieval", "generate_sql")
            else:
                # M8 模式：多表联结
                workflow.add_edge("generate_join_path", "generate_sql")
        else:
            # M5/M6 模式：单轮对话
            if enable_rag:
                workflow.add_edge("schema_loader", "rag_retrieval")
                workflow.add_edge("rag_retrieval", "generate_sql")
            else:
                workflow.add_edge("schema_loader", "generate_sql")
    
    workflow.add_edge("generate_sql", "validate_sql")
    workflow.add_conditional_edges("validate_sql", should_retry, {
        "execute_sql": "execute_sql",
        "critique_sql": "critique_sql",
    })
    workflow.add_edge("critique_sql", "validate_sql")
    workflow.add_edge("execute_sql", "answer_builder")
    workflow.add_edge("answer_builder", "evaluate")
    workflow.add_edge("evaluate", "echo")
    workflow.add_edge("echo", END)

    graph = workflow.compile()

    return graph


def run_query(question: str, session_id: str = None, enable_rag: bool = True, enable_dialog: bool = False, enable_join: bool = True) -> NL2SQLState:
    """
    Run a single query through the graph.

    Args:
        question: Natural language question
        session_id: Optional session identifier
        enable_rag: Whether to enable RAG retrieval (default: True)
        enable_dialog: Whether to enable multi-turn dialog (default: False)
        enable_join: Whether to enable multi-table join (default: True)

    Returns:
        Final state after graph execution
    """
    if session_id is None:
        session_id = str(uuid.uuid4())

    graph = build_graph(enable_rag=enable_rag, enable_dialog=enable_dialog, enable_join=enable_join)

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
        "execution_log": None,
        "rag_evidence": None,
        "ambiguity_detection": None,
        "question_classification": None,
        "needs_clarification": False,
        "clarification_question": None,
        "clarification_type": None,
        "clarification_response": None,
        "normalized_question": None,
        "extracted_intent": None,
        "dialog_manager": None,
        "dialog_round": 0,
        "table_analysis": None,
        "relations": None,
        "relation_graph": None,
        "join_path": None,
        "table_aliases": None,
        "join_statements": None,
        "join_plan": None,
        "multi_table_need": None,
        "answer": None,
        "answered_at": None,
        "evaluation": None
    }
    
    if enable_dialog:
        if enable_join:
            mode_name = "M8 + M7 (Multi-table + Dialog)"
        else:
            mode_name = "M7 (Multi-turn Dialog)"
    elif enable_join:
        if enable_rag:
            mode_name = "M8 + M6 (Multi-table + RAG)"
        else:
            mode_name = "M8 (Multi-table Join)"
    elif enable_rag:
        mode_name = "M6 (RAG Enhancement)"
    else:
        mode_name = "M5 (No RAG)"
    
    print(f"\n{'='*50}")
    print(f"Starting NL2SQL Graph ({mode_name})")
    print(f"{'='*50}")

    result = graph.invoke(initial_state)

    return result


if __name__ == "__main__":
    test_questions = [
        "查询最近的销售数据",
        "What are the top 10 customers by revenue?",
        "统计每个月的销售额"
    ]
    
    print("\n" + "="*70)
    print("M7 - NL2SQL Base Graph Test (Multi-turn Dialog)")
    print("="*70)

    for i, question in enumerate(test_questions, 1):
        print(f"\n### Test Case {i} ###")
        result = run_query(question)
        print(f"\nFinal State Keys: {list(result.keys())}")
        print(f"Intent Parsed: {'✓' if result.get('intent') else '✗'}")
        print(f"Schema Loaded: {'✓' if result.get('schema') else '✗'}")
        rag_evidence = result.get('rag_evidence', {})
        print(f"RAG Evidence: {'✓' if rag_evidence else '✗'}")
        if rag_evidence:
            print(f"  Key Terms: {rag_evidence.get('key_terms', [])}")
            print(f"  Terms: {len(rag_evidence.get('terms', []))}")
            print(f"  QA Pairs: {len(rag_evidence.get('qa_pairs', []))}")
        print(f"SQL Generated: {'✓' if result.get('candidate_sql') else '✗'}")
        validation = result.get('validation', {})
        print(f"SQL Validated: {'✓' if validation.get('ok') else '✗'}")
        print(f"Retry Count: {result.get('retry_count', 0)}")
        exec_result = result.get('execution', {})
        exec_log = result.get('execution_log', {})
        print(f"SQL Executed: {'✓' if exec_result.get('ok') else '✗'}")
        if exec_log.get('blocked'):
            print(f"⛔ Blocked: {exec_log.get('block_reason')}")
        if exec_result.get('ok'):
            print(f"Result Rows: {exec_result.get('row_count', 0)}")
        exec_time = exec_result.get('execution_time_ms')
        if exec_time is not None:
            print(f"Execution Time: {exec_time:.1f}ms")

    print("\n" + "="*70)
    print("M9 Test Complete!")
    print("="*70)