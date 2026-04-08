"""
SQL generation node using LLM with prompt engineering.
M1: Generate SQL from natural language using few-shot prompting.
"""
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import json
import re
from typing import Dict, Any

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState

from configs.config import config


def load_prompt(template_name: str) -> str:
    """
    Load prompt template from prompts directory.

    Args:
        template_name: Name of the template file (e.g., "nl2sql.txt")

    Returns:
        Prompt template as string
    """
    prompt_path = Path(__file__).parent.parent.parent / "prompts" / template_name

    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt template not found: {prompt_path}")

    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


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


def extract_json_from_response(response_text: str) -> Dict[str, Any]:
    """
    Extract JSON from LLM response.

    Args:
        response_text: Raw response from LLM

    Returns:
        Parsed JSON dictionary

    Raises:
        ValueError: If no valid JSON found
    """
    # Try to find JSON in markdown code blocks
    json_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
    matches = re.findall(json_pattern, response_text, re.DOTALL)

    if matches:
        return json.loads(matches[0])

    # Try to parse the entire response as JSON
    try:
        return json.loads(response_text.strip())
    except json.JSONDecodeError:
        # Try to find first { and last }
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}')

        if start_idx != -1 and end_idx != -1:
            return json.loads(response_text[start_idx:end_idx + 1])

    raise ValueError(f"Could not extract valid JSON from response: {response_text[:200]}")


def generate_sql_node(state: NL2SQLState) -> NL2SQLState:
    """
    Generate SQL from natural language question using LLM.
    M1: Uses prompt engineering with few-shot examples to generate SQL.
    M3: Dynamically injects database schema from state into the prompt.
    M6: Uses RAG retrieval to enhance prompt with industry terms and SQL templates.
    M7: Uses normalized question from multi-turn dialog to generate SQL.
    M8: Uses multi-table join information to enhance SQL generation.

    Args:
        state: Current state containing question, schema, rag_evidence, normalized_question, and join_path

    Returns:
        Updated state with candidate_sql field
    """
    question = state.get("question", "")
    normalized_question = state.get("normalized_question", "")
    schema = state.get("schema", "")
    rag_evidence = state.get("rag_evidence", {})
    join_path = state.get("join_path", {})
    join_statements = state.get("join_statements", [])
    table_aliases = state.get("table_aliases", {})
    
    # M7: 使用规范化的问题（如果存在）
    question_to_use = normalized_question if normalized_question else question
    
    # Load prompt template
    prompt_template = load_prompt("nl2sql.txt")

    # Build RAG evidence section
    rag_section = ""
    if rag_evidence:
        try:
            from tools.rag_retriever import RAGRetriever
            retriever = RAGRetriever()
            rag_section = retriever.format_retrieval_for_prompt(rag_evidence)
        except Exception as e:
            print(f"Warning: Failed to format RAG evidence: {e}")

    # Build M8 join information section
    join_section = ""
    if join_path:
        join_section = "\n## JOIN 信息\n"
        if join_statements:
            join_section += "### 推荐的 JOIN 语句:\n"
            for stmt in join_statements:
                join_section += f"- {stmt}\n"
        if table_aliases:
            join_section += "\n### 表别名:\n"
            for table, alias in table_aliases.items():
                join_section += f"- {table}: {alias}\n"
        if join_path.get('main_table'):
            join_section += f"\n### 主表: {join_path.get('main_table')}\n"
        if join_path.get('optimized_order'):
            join_section += f"\n### 推荐的表顺序: {', '.join(join_path.get('optimized_order', []))}\n"

    # Format prompt with schema, RAG evidence, join information, and question
    prompt = prompt_template.format(
        schema=schema,
        rag_evidence=rag_section,
        join_info=join_section,
        question=question_to_use
    )

    # Get LLM instance
    llm = get_llm_from_config()

    # Invoke LLM
    print(f"\n=== Generate SQL Node ===")
    print(f"Original Question: {question}")
    if normalized_question:
        print(f"Normalized Question: {normalized_question}")
    print(f"Calling LLM: {config.get('llm_provider')}")
    
    if rag_evidence:
        print(f"RAG Evidence: {len(rag_evidence.get('terms', []))} terms, {len(rag_evidence.get('qa_pairs', []))} QA pairs")
    
    if join_path:
        print(f"JOIN Information: {len(join_statements)} join statements, {len(table_aliases)} table aliases")

    try:
        response = llm.invoke(prompt)
        response_text = response.content

        tokens_used = 0
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            tokens_used = response.usage_metadata.get('total_tokens', 0)
        elif hasattr(response, 'response_metadata'):
            token_usage = response.response_metadata.get('token_usage', {})
            tokens_used = token_usage.get('total_tokens', 0)
        
        print(f"Raw Response: {response_text[:200]}...")
        if tokens_used > 0:
            print(f"Tokens Used: {tokens_used}")

        result = extract_json_from_response(response_text)

        sql = result.get("sql", "")
        explanation = result.get("explanation", "")
        confidence = result.get("confidence", 0.0)

        print(f"\nGenerated SQL: {sql}")
        print(f"Explanation: {explanation}")
        print(f"Confidence: {confidence}")

        return {
            **state,
            "candidate_sql": sql,
            "tokens_used": tokens_used,
        }

    except Exception as e:
        print(f"\nError generating SQL: {str(e)}")
        print("Returning empty SQL")

        return {
            **state,
            "candidate_sql": ""
        }


if __name__ == "__main__":
    """
    Test generate_sql_node independently.
    """
    import sys
    from datetime import datetime

    test_questions = [
        "查询所有用户的订单数量",
        "查询销售额最高的前 10 个客户",
        "统计每个月的订单总数"
    ]

    print("="*70)
    print("M1 - SQL Generation Node Test")
    print("="*70)

    for i, question in enumerate(test_questions, 1):
        print(f"\n### Test Case {i} ###")

        state: NL2SQLState = {
            "question": question,
            "session_id": f"test-{i}",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": None
        }

        result = generate_sql_node(state)

        print(f"\nFinal SQL: {result.get('candidate_sql', 'N/A')}")

    print("\n" + "="*70)
    print("Test Complete!")
    print("="*70)
