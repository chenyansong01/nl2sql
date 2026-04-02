"""
SQL critique and self-repair node for NL2SQL system.
M4: Uses LLM to fix invalid SQL based on validation errors.
"""
import sys
from pathlib import Path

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
        template_name: Name of the template file (e.g., "critique.txt")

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
    json_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
    matches = re.findall(json_pattern, response_text, re.DOTALL)

    if matches:
        return json.loads(matches[0])

    try:
        return json.loads(response_text.strip())
    except json.JSONDecodeError:
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}')

        if start_idx != -1 and end_idx != -1:
            return json.loads(response_text[start_idx:end_idx + 1])

    raise ValueError(f"Could not extract valid JSON from response: {response_text[:200]}")


def critique_sql_node(state: NL2SQLState) -> NL2SQLState:
    """
    Critique and repair the invalid SQL using LLM.

    M4: When validation fails, this node sends the SQL along with error messages
    and schema information to the LLM, asking it to fix the SQL. The repaired
    SQL replaces candidate_sql in state, and retry_count is incremented.

    The graph will then route back to validate_sql_node to check the repaired SQL.

    Args:
        state: Current state containing candidate_sql, validation errors, and schema

    Returns:
        Updated state with repaired candidate_sql and incremented retry_count
    """
    candidate_sql = state.get("candidate_sql", "")
    validation = state.get("validation", {})
    schema = state.get("schema", "")
    question = state.get("question", "")
    retry_count = state.get("retry_count", 0)

    errors = validation.get("errors", [])
    error_text = "\n".join(f"- {e}" for e in errors)

    print(f"\n=== Critique SQL Node ===")
    print(f"Original SQL: {candidate_sql}")
    print(f"Errors: {error_text}")
    print(f"Retry: {retry_count + 1}")

    prompt_template = load_prompt("critique.txt")
    prompt = prompt_template.format(
        errors=error_text,
        question=question,
        sql=candidate_sql,
        schema=schema,
    )

    llm = get_llm_from_config()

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

        fixed_sql = result.get("fixed_sql", candidate_sql)
        explanation = result.get("explanation", "")
        confidence = result.get("confidence", 0.0)

        print(f"Fixed SQL: {fixed_sql}")
        print(f"Explanation: {explanation}")
        print(f"Confidence: {confidence}")

        current_tokens = state.get("tokens_used", 0) or 0

        return {
            **state,
            "candidate_sql": fixed_sql,
            "retry_count": retry_count + 1,
            "validation": None,
            "tokens_used": current_tokens + tokens_used,
        }

    except Exception as e:
        print(f"\nError in critique: {str(e)}")
        print("Keeping original SQL")

        return {
            **state,
            "retry_count": retry_count + 1,
        }


if __name__ == "__main__":
    from datetime import datetime

    test_cases = [
        {
            "sql": "SELECT username FROM users;",
            "errors": ["Schema: References non-existent names: ['username']"],
            "description": "hallucinated column username"
        },
        {
            "sql": "SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY dep;",
            "errors": ["Schema: References non-existent names: ['dep']"],
            "description": "wrong column name in GROUP BY"
        },
        {
            "sql": "SELECT name, sales FROM customers ORDER BY sales DESC;",
            "errors": ["Schema: References non-existent names: ['sales']"],
            "description": "hallucinated column sales"
        },
    ]

    print("=" * 70)
    print("M4 - Critique SQL Node Test")
    print("=" * 70)

    for tc in test_cases:
        print(f"\n### {tc['description']} ###")

        state: NL2SQLState = {
            "question": "测试问题",
            "session_id": "test",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": tc["sql"],
            "execution": None,
            "schema": None,
            "validation": {
                "ok": False,
                "errors": tc["errors"],
                "syntax_ok": True,
                "schema_ok": False,
                "safety_ok": True,
            },
            "retry_count": 0,
        }

        from graphs.nodes.schema_loader import schema_loader_node
        state = schema_loader_node(state)

        result = critique_sql_node(state)
        print(f"\nOriginal:  {tc['sql']}")
        print(f"Fixed:     {result.get('candidate_sql', 'N/A')}")
        print(f"Retries:   {result.get('retry_count', 0)}")

    print("\n" + "=" * 70)
    print("Test Complete!")
    print("=" * 70)
