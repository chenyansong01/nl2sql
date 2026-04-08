"""
M12 API Data Models
Pydantic models for request/response validation
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class QueryStatusEnum(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class QueryRequest(BaseModel):
    question: str = Field(..., description="Natural language question to convert to SQL", min_length=1, max_length=2000)
    session_id: Optional[str] = Field(None, description="Optional session ID for tracking")
    clarification_response: Optional[str] = Field(None, description="User's response to clarification question")
    enable_rag: bool = Field(True, description="Enable RAG enhancement")
    enable_dialog: bool = Field(True, description="Enable multi-turn dialog")
    enable_join: bool = Field(True, description="Enable multi-table join optimization")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "question": "查询最近的销售数据",
                    "session_id": "session_001"
                }
            ]
        }
    }


class QueryStatus(BaseModel):
    session_id: str = Field(..., description="Session ID")
    trace_id: str = Field(..., description="Trace ID for observability")
    status: QueryStatusEnum = Field(..., description="Current query status")
    progress: int = Field(0, ge=0, le=100, description="Progress percentage")
    current_node: Optional[str] = Field(None, description="Current processing node")
    message: str = Field("", description="Status message")
    timestamp: str = Field(default="", description="Timestamp")


class QueryResponse(BaseModel):
    session_id: str = Field(..., description="Session ID")
    trace_id: str = Field(..., description="Trace ID for observability")
    question: str = Field(..., description="Original question")
    sql: Optional[str] = Field(None, description="Generated SQL query")
    validation: Optional[Dict[str, Any]] = Field(None, description="SQL validation result")
    execution: Optional[Dict[str, Any]] = Field(None, description="SQL execution result")
    answer: Optional[Dict[str, Any]] = Field(None, description="Natural language answer")
    evaluation: Optional[Dict[str, Any]] = Field(None, description="Query evaluation result")
    execution_time_ms: float = Field(0.0, description="Total execution time in milliseconds")
    tokens_used: int = Field(0, description="Total tokens used")
    status: QueryStatusEnum = Field(QueryStatusEnum.COMPLETED, description="Query status")
    error: Optional[str] = Field(None, description="Error message if failed")
    timestamp: str = Field(default="", description="Response timestamp")
    needs_clarification: bool = Field(False, description="Whether clarification is needed")
    clarification_question: Optional[str] = Field(None, description="Clarification question for user")
    clarification_type: Optional[str] = Field(None, description="Type of clarification needed")
    normalized_question: Optional[str] = Field(None, description="Normalized question after clarification")


class SessionInfo(BaseModel):
    session_id: str = Field(..., description="Session ID")
    created_at: str = Field(..., description="Session creation time")
    last_activity: str = Field(..., description="Last activity time")
    query_count: int = Field(0, description="Number of queries in session")
    status: str = Field("active", description="Session status")
    total_execution_time: float = Field(0.0, description="Total execution time")
    total_tokens: int = Field(0, description="Total tokens used")


class TraceInfo(BaseModel):
    trace_id: str = Field(..., description="Trace ID")
    session_id: str = Field(..., description="Session ID")
    node_name: str = Field(..., description="Node name")
    level: str = Field(..., description="Log level")
    message: str = Field(..., description="Log message")
    timestamp: str = Field(..., description="Event timestamp")
    execution_time: float = Field(0.0, description="Execution time in seconds")
    tokens_used: int = Field(0, description="Tokens used")
    error: Optional[str] = Field(None, description="Error message")
    node_input: Optional[Dict[str, Any]] = Field(None, description="Node input data")
    node_output: Optional[Dict[str, Any]] = Field(None, description="Node output data")


class HealthResponse(BaseModel):
    status: str = Field("healthy", description="Service health status")
    version: str = Field("1.0.0", description="API version")
    timestamp: str = Field(default="", description="Response timestamp")
    components: Dict[str, str] = Field(default_factory=dict, description="Component status")


class ErrorResponse(BaseModel):
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    trace_id: Optional[str] = Field(None, description="Trace ID for debugging")
    timestamp: str = Field(default="", description="Error timestamp")


class QueryHistoryItem(BaseModel):
    session_id: str = Field(..., description="Session ID")
    trace_id: str = Field(..., description="Trace ID")
    question: str = Field(..., description="Original question")
    sql: Optional[str] = Field(None, description="Generated SQL")
    status: QueryStatusEnum = Field(..., description="Query status")
    execution_time_ms: float = Field(0.0, description="Execution time")
    timestamp: str = Field(..., description="Query timestamp")
    error: Optional[str] = Field(None, description="Error message if failed")


class PerformanceMetrics(BaseModel):
    total_queries: int = Field(0, description="Total number of queries")
    successful_queries: int = Field(0, description="Number of successful queries")
    failed_queries: int = Field(0, description="Number of failed queries")
    success_rate: float = Field(0.0, description="Success rate percentage")
    avg_execution_time_ms: float = Field(0.0, description="Average execution time")
    total_tokens_used: int = Field(0, description="Total tokens used")
    avg_tokens_per_query: float = Field(0.0, description="Average tokens per query")
    node_performance: Dict[str, Dict[str, float]] = Field(default_factory=dict, description="Performance by node")


class SessionSummary(BaseModel):
    session_id: str = Field(..., description="Session ID")
    total_events: int = Field(0, description="Total number of events")
    start_time: Optional[str] = Field(None, description="Session start time")
    end_time: Optional[str] = Field(None, description="Session end time")
    total_execution_time: float = Field(0.0, description="Total execution time")
    total_tokens_used: int = Field(0, description="Total tokens used")
    error_count: int = Field(0, description="Number of errors")
    success_rate: float = Field(0.0, description="Success rate percentage")
    nodes_involved: List[str] = Field(default_factory=list, description="Nodes involved")


class AnalysisResult(BaseModel):
    session_id: str = Field(..., description="Session ID")
    overview: Dict[str, Any] = Field(default_factory=dict, description="Session overview")
    performance_metrics: Dict[str, Any] = Field(default_factory=dict, description="Performance metrics")
    error_analysis: Dict[str, Any] = Field(default_factory=dict, description="Error analysis")
    bottlenecks: Dict[str, Any] = Field(default_factory=dict, description="Identified bottlenecks")
    recommendations: List[Dict[str, str]] = Field(default_factory=list, description="Recommendations")
