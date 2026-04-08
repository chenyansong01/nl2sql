"""
Answer Builder node for NL2SQL system.
M9: Converts SQL execution results into natural language answers.

This module implements:
- Natural language answer generation from SQL results
- SQL provenance information and context
- Structured answer output with conclusions, key values, summaries
- Intelligent query type recognition (aggregation, grouping, join, etc.)
"""
import sys
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState

from configs.config import config


def get_llm_from_config():
    """
    Get LLM instance based on configuration.

    Returns:
        LangChain LLM instance
    """
    from langchain_openai import ChatOpenAI

    llm_config = config.get_llm_config()

    llm = ChatOpenAI(
        model=llm_config["model"],
        temperature=llm_config["temperature"],
        max_tokens=llm_config["max_tokens"],
        timeout=llm_config["timeout"],
        api_key=llm_config["api_key"],
        base_url=llm_config["base_url"],
    )

    return llm


def answer_builder_node(state: NL2SQLState) -> NL2SQLState:
    """
    Build a natural language answer from SQL execution results.
    
    M9: Takes candidate_sql, execution results, and question from state,
    generates a structured natural language answer with:
    - conclusion: Main finding in 1-2 sentences
    - key_values: Key metrics with labels, values, and units
    - summary: Detailed description (200-500 characters)
    - sql_explanation: What the SQL query does
    - query_type: Type of query (aggregation, grouping, join, etc.)
    - data_highlights: 3-5 most important data points
    - metadata: confidence, has_data, row_count, timestamp
    
    Args:
        state: Current state containing question, candidate_sql, execution results
        
    Returns:
        Updated state with answer and answered_at fields
    """
    question = state.get("question", "")
    candidate_sql = state.get("candidate_sql", "")
    execution = state.get("execution", {})
    
    print(f"\n=== Answer Builder Node ===")
    print(f"Question: {question}")
    print(f"SQL: {candidate_sql}")
    
    execution_ok = execution.get("ok", False)
    execution_blocked = execution.get("blocked", False)
    rows = execution.get("rows", [])
    columns = execution.get("columns", [])
    row_count = execution.get("row_count", 0)
    error = execution.get("error")
    error_code = execution.get("error_code")
    
    if not execution_ok or execution_blocked:
        print(f"Execution failed or blocked, using fallback answer")
        answer = build_answer_fallback(
            question=question,
            sql=candidate_sql,
            error=error,
            error_code=error_code,
            blocked=execution_blocked
        )
    elif not rows or row_count == 0:
        print(f"No data returned, using empty result answer")
        answer = build_answer_fallback(
            question=question,
            sql=candidate_sql,
            empty_result=True
        )
    else:
        print(f"Generating answer with LLM enhancement")
        answer = _generate_answer_with_llm(
            question=question,
            sql=candidate_sql,
            rows=rows,
            columns=columns,
            row_count=row_count
        )
    
    answered_at = datetime.now().isoformat()
    
    current_tokens = state.get("tokens_used", 0) or 0
    answer_tokens = answer.pop('_tokens_used', 0) if isinstance(answer, dict) else 0
    
    print(f"\nAnswer generated:")
    print(f"  Conclusion: {answer.get('conclusion', '')[:100]}...")
    print(f"  Query Type: {answer.get('query_type', 'unknown')}")
    print(f"  Has Data: {answer.get('has_data', False)}")
    print(f"  Row Count: {answer.get('row_count', 0)}")
    print(f"  Confidence: {answer.get('confidence', 0)}")
    
    return {
        **state,
        "answer": answer,
        "answered_at": answered_at,
        "tokens_used": current_tokens + answer_tokens,
    }


def extract_table_names(sql: str) -> List[str]:
    """
    Extract table names from SQL query.
    
    Args:
        sql: SQL query string
        
    Returns:
        List of table names
    """
    tables = []
    
    sql_upper = sql.upper()
    
    match_from = re.search(r'\bFROM\s+([a-zA-Z_][a-zA-Z0-9_]*)', sql, re.IGNORECASE)
    if match_from:
        tables.append(match_from.group(1))
    
    match_join = re.findall(r'\bJOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)', sql, re.IGNORECASE)
    tables.extend(match_join)
    
    return list(set(tables))


def determine_query_type(sql: str, rows: List = None) -> str:
    """
    Determine the type/complexity of the SQL query.
    
    Args:
        sql: SQL query string
        rows: Query result rows (optional)
        
    Returns:
        Query type string
    """
    sql_upper = sql.upper()
    
    has_join = 'JOIN' in sql_upper
    has_group_by = 'GROUP BY' in sql_upper
    has_order_by = 'ORDER BY' in sql_upper
    has_where = 'WHERE' in sql_upper
    has_aggregation = any(agg in sql_upper for agg in ['COUNT(', 'SUM(', 'AVG(', 'MAX(', 'MIN('])
    
    if has_join and has_group_by:
        return "关联分组查询"
    elif has_join:
        return "关联查询"
    elif has_group_by and has_aggregation:
        return "聚合分组查询"
    elif has_aggregation:
        return "聚合查询"
    elif has_group_by:
        return "分组查询"
    elif has_order_by:
        return "排序查询"
    elif has_where:
        return "条件查询"
    else:
        return "简单查询"


def build_answer_fallback(
    question: str,
    sql: str = "",
    error: str = None,
    error_code: str = None,
    blocked: bool = False,
    empty_result: bool = False
) -> Dict[str, Any]:
    """
    Build a fallback answer when LLM is not available or execution failed.
    
    Args:
        question: User's question
        sql: SQL query (optional)
        error: Error message (optional)
        error_code: Error code (optional)
        blocked: Whether the query was blocked (default: False)
        empty_result: Whether the query returned no results (default: False)
        
    Returns:
        Structured answer dictionary
    """
    if blocked:
        return {
            "conclusion": "查询被安全系统拦截",
            "key_values": [],
            "summary": f"很抱歉，您的查询因安全原因被拦截。错误代码：{error_code}。系统只允许执行安全的 SELECT 查询，以确保数据安全。请检查您的查询语句或联系系统管理员。",
            "sql_explanation": sql if sql else "未提供 SQL 查询",
            "query_type": "blocked",
            "data_highlights": [],
            "confidence": 0.0,
            "has_data": False,
            "row_count": 0,
            "error": True,
            "error_code": error_code
        }
    
    if error and not empty_result:
        return {
            "conclusion": "查询执行失败",
            "key_values": [],
            "summary": f"很抱歉，SQL 查询执行过程中遇到错误：{error}。错误代码：{error_code}。这可能是由于 SQL 语法问题、数据库连接问题或权限不足等原因。请检查查询条件或联系系统管理员。",
            "sql_explanation": sql if sql else "未提供 SQL 查询",
            "query_type": "unknown",
            "data_highlights": [],
            "confidence": 0.0,
            "has_data": False,
            "row_count": 0,
            "error": True,
            "error_code": error_code
        }
    
    if empty_result:
        query_type = determine_query_type(sql) if sql else "unknown"
        return {
            "conclusion": "未查询到符合条件的数据",
            "key_values": [],
            "summary": "根据您提供的查询条件，当前数据库中没有匹配的记录。可能的原因包括：1）查询条件过于严格；2）数据尚未录入；3）时间范围设置不当等。建议调整查询条件后重新尝试。",
            "sql_explanation": sql if sql else "未提供 SQL 查询",
            "query_type": query_type,
            "data_highlights": [],
            "confidence": 0.90,
            "has_data": False,
            "row_count": 0
        }
    
    return {
        "conclusion": "无法生成答案",
        "key_values": [],
        "summary": "很抱歉，系统暂时无法生成答案。请稍后重试或联系系统管理员。",
        "sql_explanation": sql if sql else "未提供 SQL 查询",
        "query_type": "unknown",
        "data_highlights": [],
        "confidence": 0.0,
        "has_data": False,
        "row_count": 0,
        "error": True
    }


def _generate_answer_with_llm(
    question: str,
    sql: str,
    rows: List,
    columns: List,
    row_count: int
) -> Dict[str, Any]:
    """
    Generate answer using LLM enhancement.
    
    Args:
        question: User's question
        sql: SQL query
        rows: Query result rows
        columns: Column names
        row_count: Number of rows
        
    Returns:
        Structured answer dictionary
    """
    try:
        llm = get_llm_from_config()
    except Exception as e:
        print(f"Failed to get LLM: {e}, using fallback")
        return build_answer_fallback(question, sql, empty_result=False)
    
    prompt_template_path = Path(__file__).parent.parent.parent / "prompts" / "answer.txt"
    
    if not prompt_template_path.exists():
        print(f"Prompt template not found at {prompt_template_path}, using fallback")
        return build_answer_fallback(question, sql, empty_result=False)
    
    with open(prompt_template_path, 'r', encoding='utf-8') as f:
        prompt_template = f.read()
    
    result_str = json.dumps(rows, ensure_ascii=False, indent=2)
    columns_str = json.dumps(columns, ensure_ascii=False)
    
    # 使用安全的字符串替换，避免 JSON 中的大括号被误认为是占位符
    prompt = prompt_template.replace('{sql}', sql)
    prompt = prompt.replace('{result}', result_str)
    prompt = prompt.replace('{columns}', columns_str)
    prompt = prompt.replace('{question}', question)
    
    print(f"Calling LLM for answer generation...")
    
    try:
        response = llm.invoke(prompt)
        response_content = response.content if hasattr(response, 'content') else str(response)
        
        tokens_used = 0
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            tokens_used = response.usage_metadata.get('total_tokens', 0)
        elif hasattr(response, 'response_metadata'):
            token_usage = response.response_metadata.get('token_usage', {})
            tokens_used = token_usage.get('total_tokens', 0)
        
        if tokens_used > 0:
            print(f"Tokens Used: {tokens_used}")
        
        answer = _parse_llm_response(response_content, sql, rows, columns, row_count)
        
        if answer:
            print(f"LLM answer generation successful")
            answer['_tokens_used'] = tokens_used
            return answer
        else:
            print(f"LLM response parsing failed, using fallback")
            return build_answer_fallback(question, sql, empty_result=(row_count == 0))
            
    except Exception as e:
        print(f"LLM answer generation error: {e}, using fallback")
        return build_answer_fallback(question, sql, empty_result=(row_count == 0))


def _parse_llm_response(
    response_content: str,
    sql: str,
    rows: List,
    columns: List,
    row_count: int
) -> Optional[Dict[str, Any]]:
    """
    Parse LLM response into structured answer.
    
    Args:
        response_content: Raw LLM response content
        sql: SQL query
        rows: Query result rows
        columns: Column names
        row_count: Number of rows
        
    Returns:
        Structured answer dictionary or None if parsing fails
    """
    try:
        json_match = re.search(r'```json\s*(.*?)\s*```', response_content, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            json_str = response_content
        
        answer = json.loads(json_str)
        
        required_fields = ['conclusion', 'key_values', 'summary', 'sql_explanation', 
                          'query_type', 'data_highlights', 'confidence', 'has_data', 'row_count']
        
        for field in required_fields:
            if field not in answer:
                print(f"Missing required field: {field}")
                return None
        
        answer['row_count'] = row_count
        
        if 'error' not in answer:
            answer['error'] = False
        
        return answer
        
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        return None
    except Exception as e:
        print(f"Response parsing error: {e}")
        return None


if __name__ == "__main__":
    print("=" * 70)
    print("M9 - Answer Builder Node Test")
    print("=" * 70)
    
    test_cases = [
        {
            "name": "Successful query with data",
            "state": {
                "question": "查询所有用户的姓名",
                "candidate_sql": "SELECT name FROM users;",
                "execution": {
                    "ok": True,
                    "rows": [("张三",), ("李四",), ("王五",)],
                    "columns": ["name"],
                    "row_count": 3,
                    "blocked": False
                }
            }
        },
        {
            "name": "Empty result",
            "state": {
                "question": "查询不存在的记录",
                "candidate_sql": "SELECT * FROM users WHERE id = 999999;",
                "execution": {
                    "ok": True,
                    "rows": [],
                    "columns": ["id", "name"],
                    "row_count": 0,
                    "blocked": False
                }
            }
        },
        {
            "name": "Execution error",
            "state": {
                "question": "查询用户",
                "candidate_sql": "SELECT * FROM invalid_table;",
                "execution": {
                    "ok": False,
                    "rows": None,
                    "columns": None,
                    "row_count": 0,
                    "blocked": False,
                    "error": "table invalid_table does not exist",
                    "error_code": "SQL_ERROR"
                }
            }
        },
        {
            "name": "Blocked query",
            "state": {
                "question": "删除所有用户",
                "candidate_sql": "DELETE FROM users;",
                "execution": {
                    "ok": False,
                    "rows": None,
                    "columns": None,
                    "row_count": 0,
                    "blocked": True,
                    "error": "DELETE operation not allowed",
                    "error_code": "BLOCKED_OPERATION"
                }
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n### Test Case {i}: {test_case['name']} ###")
        
        state: NL2SQLState = {
            "question": test_case["state"]["question"],
            "session_id": f"test-{i}",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": test_case["state"]["candidate_sql"],
            "execution": test_case["state"]["execution"],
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
            "answered_at": None
        }
        
        result = answer_builder_node(state)
        
        answer = result.get("answer", {})
        print(f"\nAnswer:")
        print(f"  Conclusion: {answer.get('conclusion', 'N/A')}")
        print(f"  Query Type: {answer.get('query_type', 'N/A')}")
        print(f"  Has Data: {answer.get('has_data', False)}")
        print(f"  Confidence: {answer.get('confidence', 0)}")
        print(f"  Answered At: {result.get('answered_at', 'N/A')}")
    
    print("\n" + "=" * 70)
    print("Test Complete!")
    print("=" * 70)
