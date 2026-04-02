"""
State definition for NL2SQL LangGraph system.
"""
from typing import TypedDict, Optional, List, Dict, Any
from datetime import datetime


class NL2SQLState(TypedDict):
    """
    Base state for  NL2SQL graph.

    This state will be extended in future modules with:
    - normalized_question (M7)
    - schema (M3)
    - rag_evidence (M6)
    - candidate_sql (M1)
    - validation (M4)
    - execution (M2)
    - answer (M9)
    - trace (M11)
    """
    # User input
    question: str

    # Metadata
    timestamp: Optional[str]
    session_id: Optional[str]

    # Intent parsing (M0 baseline)
    intent: Optional[Dict[str, Any]]

    # SQL generation (M1)
    candidate_sql: Optional[str]

    # SQL validation (M4)
    validation: Optional[Dict[str, Any]]

    # SQL execution (M2)
    execution: Optional[Dict[str, Any]]

    # Schema ingestion (M3)
    schema: Optional[str]

    # Retry counter for self-repair loop (M4)
    retry_count: Optional[int]

    # SQL execution log (M5)
    execution_log: Optional[Dict[str, Any]]

    # RAG evidence (M6)
    rag_evidence: Optional[Dict[str, Any]]

    # M7: Dialog and clarification
    ambiguity_detection: Optional[Dict[str, Any]]
    question_classification: Optional[str]
    needs_clarification: Optional[bool]
    clarification_question: Optional[str]
    clarification_type: Optional[str]
    clarification_response: Optional[str]
    normalized_question: Optional[str]
    extracted_intent: Optional[Dict[str, Any]]
    dialog_manager: Optional[Any]
    dialog_round: Optional[int]

    # M8: Multi-table join
    table_analysis: Optional[Dict[str, Any]]
    relations: Optional[List[Dict[str, Any]]]
    relation_graph: Optional[Dict[str, List[str]]]
    join_path: Optional[Dict[str, Any]]
    table_aliases: Optional[Dict[str, str]]
    join_statements: Optional[List[str]]
    join_plan: Optional[Dict[str, Any]]
    multi_table_need: Optional[bool]

    # M9: Answer generation
    answer: Optional[Dict[str, Any]]
    answered_at: Optional[str]

    # M10: Evaluation
    evaluation: Optional[Dict[str, Any]]

    # M11: Observability
    tokens_used: Optional[int]
