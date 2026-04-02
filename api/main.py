"""
M12 FastAPI Main Application
RESTful API for NL2SQL system with M11 observability integration
"""
import sys
import os
import uuid
import time
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Path as PathParam, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from api.models import (
    QueryRequest,
    QueryResponse,
    QueryStatus,
    QueryStatusEnum,
    SessionInfo,
    TraceInfo,
    HealthResponse,
    ErrorResponse,
    QueryHistoryItem,
    PerformanceMetrics,
    SessionSummary,
    AnalysisResult,
)
from graphs.observability import TraceManager, LogAnalyzer, set_global_trace_manager, get_global_trace_manager
from graphs.observability.models import TraceEvent, LogLevel
from api.cache import get_query_cache, get_schema_cache, get_llm_cache


trace_manager: Optional[TraceManager] = None
query_history: Dict[str, List[QueryHistoryItem]] = {}
session_info: Dict[str, SessionInfo] = {}
active_queries: Dict[str, QueryStatus] = {}


def get_trace_manager() -> TraceManager:
    global trace_manager
    if trace_manager is None:
        trace_manager = TraceManager(
            log_dir="logs/observability",
            max_cache_size=50000,
            enable_file_logging=True
        )
        set_global_trace_manager(trace_manager)
    return trace_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        get_trace_manager()
    except Exception as e:
        print(f"Warning: Failed to initialize trace manager: {e}")
    yield
    global trace_manager
    if trace_manager:
        try:
            trace_manager.clear_cache()
        except Exception:
            pass


def create_app() -> FastAPI:
    application = FastAPI(
        title="NL2SQL API",
        description="Natural Language to SQL conversion API with observability",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    return application


app = create_app()


async def update_query_status(
    session_id: str,
    trace_id: str,
    status: QueryStatusEnum,
    progress: int = 0,
    current_node: Optional[str] = None,
    message: str = ""
):
    global active_queries
    active_queries[session_id] = QueryStatus(
        session_id=session_id,
        trace_id=trace_id,
        status=status,
        progress=progress,
        current_node=current_node,
        message=message,
        timestamp=datetime.now().isoformat(),
    )


async def run_nl2sql_query(
    request: QueryRequest,
    trace_id: str,
    session_id: str,
):
    tm = get_trace_manager()
    start_time = time.time()
    tokens_used = 0
    error = None
    
    try:
        await update_query_status(
            session_id, trace_id, QueryStatusEnum.PROCESSING, 10, "parse_intent", "Parsing intent..."
        )
        
        tm.set_current_session(session_id)
        tm.set_current_trace(trace_id)
        
        tm.record_event(TraceEvent.create(
            node_name="api_query_start",
            session_id=session_id,
            level=LogLevel.INFO,
            message=f"Query started: {request.question[:100]}",
            data={"enable_rag": request.enable_rag, "enable_dialog": request.enable_dialog, "enable_join": request.enable_join, "has_clarification": request.clarification_response is not None},
            parent_trace_id=trace_id,
        ))
        
        cache = get_query_cache()
        cached_result = cache.get(
            request.question,
            enable_rag=request.enable_rag,
            enable_dialog=request.enable_dialog,
            enable_join=request.enable_join,
            clarification_response=request.clarification_response,
        )
        
        if cached_result and not request.clarification_response:
            execution_time_ms = (time.time() - start_time) * 1000
            
            tm.record_event(TraceEvent.create(
                node_name="api_query_cache_hit",
                session_id=session_id,
                level=LogLevel.INFO,
                message="Query result served from cache",
                data={"original_execution_time_ms": cached_result.get("execution_time_ms", 0)},
                execution_time=execution_time_ms / 1000,
                parent_trace_id=trace_id,
            ))
            
            return QueryResponse(
                session_id=session_id,
                trace_id=trace_id,
                question=request.question,
                sql=cached_result.get("sql"),
                validation=cached_result.get("validation"),
                execution=cached_result.get("execution"),
                answer=cached_result.get("answer"),
                evaluation=cached_result.get("evaluation"),
                execution_time_ms=execution_time_ms,
                tokens_used=0,
                status=QueryStatusEnum.COMPLETED,
                timestamp=datetime.now().isoformat(),
            )
        
        from graphs.base_graph import build_graph
        
        graph = build_graph(
            enable_rag=request.enable_rag,
            enable_dialog=request.enable_dialog,
            enable_join=request.enable_join
        )
        
        initial_state = {
            "question": request.question,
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
            "clarification_response": request.clarification_response,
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
            "evaluation": None,
            "tokens_used": 0,
        }
        
        await update_query_status(
            session_id, trace_id, QueryStatusEnum.PROCESSING, 30, "schema_loader", "Loading schema..."
        )
        
        graph_start = time.time()
        result = graph.invoke(initial_state)
        graph_time = time.time() - graph_start
        
        if request.enable_dialog and result.get("needs_clarification") and not request.clarification_response:
            execution_time_ms = (time.time() - start_time) * 1000
            
            return QueryResponse(
                session_id=session_id,
                trace_id=trace_id,
                question=request.question,
                execution_time_ms=execution_time_ms,
                tokens_used=result.get("tokens_used", 0),
                status=QueryStatusEnum.PROCESSING,
                needs_clarification=True,
                clarification_question=result.get("clarification_question"),
                clarification_type=result.get("clarification_type"),
                timestamp=datetime.now().isoformat(),
            )
        
        await update_query_status(
            session_id, trace_id, QueryStatusEnum.PROCESSING, 90, "answer_builder", "Building answer..."
        )
        
        execution_time_ms = (time.time() - start_time) * 1000
        
        tokens_used = result.get("tokens_used", 0)
        
        tm.record_event(TraceEvent.create(
            node_name="api_query_complete",
            session_id=session_id,
            level=LogLevel.INFO,
            message="Query completed successfully",
            data={
                "sql": result.get("candidate_sql", "")[:500] if result.get("candidate_sql") else None,
                "has_answer": result.get("answer") is not None,
                "has_execution": result.get("execution") is not None,
            },
            execution_time=graph_time,
            tokens_used=tokens_used,
            parent_trace_id=trace_id,
        ))
        
        history_item = QueryHistoryItem(
            session_id=session_id,
            trace_id=trace_id,
            question=request.question,
            sql=result.get("candidate_sql"),
            status=QueryStatusEnum.COMPLETED,
            execution_time_ms=execution_time_ms,
            timestamp=datetime.now().isoformat(),
        )
        
        if session_id not in query_history:
            query_history[session_id] = []
        query_history[session_id].append(history_item)
        
        cache.set(
            request.question,
            {
                "sql": result.get("candidate_sql"),
                "validation": result.get("validation"),
                "execution": result.get("execution"),
                "answer": result.get("answer"),
                "evaluation": result.get("evaluation"),
                "execution_time_ms": execution_time_ms,
            },
            enable_rag=request.enable_rag,
            enable_dialog=request.enable_dialog,
            enable_join=request.enable_join,
        )
        
        await update_query_status(
            session_id, trace_id, QueryStatusEnum.COMPLETED, 100, None, "Query completed successfully"
        )
        
        return QueryResponse(
            session_id=session_id,
            trace_id=trace_id,
            question=request.question,
            sql=result.get("candidate_sql"),
            validation=result.get("validation"),
            execution=result.get("execution"),
            answer=result.get("answer"),
            evaluation=result.get("evaluation"),
            execution_time_ms=execution_time_ms,
            tokens_used=tokens_used,
            status=QueryStatusEnum.COMPLETED,
            timestamp=datetime.now().isoformat(),
        )
        
    except Exception as e:
        error = str(e)
        execution_time_ms = (time.time() - start_time) * 1000
        
        tm.record_event(TraceEvent.create(
            node_name="api_query_error",
            session_id=session_id,
            level=LogLevel.ERROR,
            message=f"Query failed: {error[:200]}",
            data={"error_type": type(e).__name__},
            error=error,
            parent_trace_id=trace_id,
        ))
        
        history_item = QueryHistoryItem(
            session_id=session_id,
            trace_id=trace_id,
            question=request.question,
            sql=None,
            status=QueryStatusEnum.FAILED,
            execution_time_ms=execution_time_ms,
            timestamp=datetime.now().isoformat(),
            error=error,
        )
        
        if session_id not in query_history:
            query_history[session_id] = []
        query_history[session_id].append(history_item)
        
        await update_query_status(
            session_id, trace_id, QueryStatusEnum.FAILED, 0, None, f"Query failed: {error}"
        )
        
        return QueryResponse(
            session_id=session_id,
            trace_id=trace_id,
            question=request.question,
            execution_time_ms=execution_time_ms,
            tokens_used=tokens_used,
            status=QueryStatusEnum.FAILED,
            error=error,
            timestamp=datetime.now().isoformat(),
        )


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.now().isoformat(),
        components={
            "api": "ok",
            "trace_manager": "ok" if trace_manager else "not_initialized",
            "database": "ok",
        }
    )


@app.post("/api/v1/query", response_model=QueryResponse, tags=["Query"])
async def create_query(
    request: QueryRequest,
    background_tasks: BackgroundTasks,
):
    session_id = request.session_id or str(uuid.uuid4())
    trace_id = str(uuid.uuid4())
    
    tm = get_trace_manager()
    tm.set_current_session(session_id)
    
    if session_id not in session_info:
        session_info[session_id] = SessionInfo(
            session_id=session_id,
            created_at=datetime.now().isoformat(),
            last_activity=datetime.now().isoformat(),
            query_count=0,
        )
    else:
        session_info[session_id].last_activity = datetime.now().isoformat()
    
    await update_query_status(
        session_id, trace_id, QueryStatusEnum.PENDING, 0, None, "Query received"
    )
    
    result = await run_nl2sql_query(request, trace_id, session_id)
    
    session_info[session_id].query_count += 1
    session_info[session_id].total_execution_time += result.execution_time_ms
    session_info[session_id].total_tokens += result.tokens_used
    
    return result


@app.post("/api/v1/query/async", response_model=QueryStatus, tags=["Query"])
async def create_async_query(
    request: QueryRequest,
    background_tasks: BackgroundTasks,
):
    session_id = request.session_id or str(uuid.uuid4())
    trace_id = str(uuid.uuid4())
    
    tm = get_trace_manager()
    tm.set_current_session(session_id)
    
    if session_id not in session_info:
        session_info[session_id] = SessionInfo(
            session_id=session_id,
            created_at=datetime.now().isoformat(),
            last_activity=datetime.now().isoformat(),
            query_count=0,
        )
    
    await update_query_status(
        session_id, trace_id, QueryStatusEnum.PENDING, 0, None, "Query queued"
    )
    
    background_tasks.add_task(run_nl2sql_query, request, trace_id, session_id)
    
    return active_queries[session_id]


@app.get("/api/v1/query/status/{session_id}", response_model=QueryStatus, tags=["Query"])
async def get_query_status(
    session_id: str = PathParam(..., description="Session ID")
):
    if session_id not in active_queries:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    
    return active_queries[session_id]


@app.get("/api/v1/query/result/{session_id}", response_model=QueryResponse, tags=["Query"])
async def get_query_result(
    session_id: str = PathParam(..., description="Session ID")
):
    if session_id not in query_history or not query_history[session_id]:
        raise HTTPException(status_code=404, detail=f"No query result found for session {session_id}")
    
    latest = query_history[session_id][-1]
    
    tm = get_trace_manager()
    summary = tm.get_session_summary(session_id)
    
    return QueryResponse(
        session_id=session_id,
        trace_id=latest.trace_id,
        question=latest.question,
        sql=latest.sql,
        status=latest.status,
        execution_time_ms=latest.execution_time_ms,
        error=latest.error,
        timestamp=datetime.now().isoformat(),
    )


@app.get("/api/v1/sessions", response_model=List[SessionInfo], tags=["Session"])
async def list_sessions(
    limit: int = Query(10, ge=1, le=100, description="Maximum number of sessions to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
):
    sessions = list(session_info.values())
    sessions.sort(key=lambda x: x.last_activity, reverse=True)
    return sessions[offset:offset + limit]


@app.get("/api/v1/sessions/{session_id}", response_model=SessionInfo, tags=["Session"])
async def get_session(
    session_id: str = PathParam(..., description="Session ID")
):
    if session_id not in session_info:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    
    return session_info[session_id]


@app.get("/api/v1/sessions/{session_id}/history", response_model=List[QueryHistoryItem], tags=["Session"])
async def get_session_history(
    session_id: str = PathParam(..., description="Session ID")
):
    if session_id not in query_history:
        return []
    
    return query_history[session_id]


@app.get("/api/v1/sessions/{session_id}/summary", response_model=SessionSummary, tags=["Session"])
async def get_session_summary(
    session_id: str = PathParam(..., description="Session ID")
):
    tm = get_trace_manager()
    summary = tm.get_session_summary(session_id)
    
    if "error" in summary:
        raise HTTPException(status_code=404, detail=summary["error"])
    
    return SessionSummary(**summary)


@app.get("/api/v1/sessions/{session_id}/traces", response_model=List[TraceInfo], tags=["Observability"])
async def get_session_traces(
    session_id: str = PathParam(..., description="Session ID"),
    node_name: Optional[str] = Query(None, description="Filter by node name"),
    level: Optional[str] = Query(None, description="Filter by log level"),
):
    tm = get_trace_manager()
    
    level_enum = None
    if level:
        try:
            level_enum = LogLevel(level.upper())
        except ValueError:
            pass
    
    traces = tm.get_traces_by_session(
        session_id,
        node_name=node_name,
        level=level_enum,
    )
    
    return [
        TraceInfo(
            trace_id=t.trace_id,
            session_id=t.session_id,
            node_name=t.node_name,
            level=t.level,
            message=t.message,
            timestamp=t.timestamp,
            execution_time=t.execution_time,
            tokens_used=t.tokens_used,
            error=t.error,
            node_input=t.node_input,
            node_output=t.node_output,
        )
        for t in traces
    ]


@app.get("/api/v1/sessions/{session_id}/analyze", response_model=AnalysisResult, tags=["Observability"])
async def analyze_session(
    session_id: str = PathParam(..., description="Session ID")
):
    tm = get_trace_manager()
    analyzer = LogAnalyzer(tm)
    
    analysis = analyzer.analyze_session(session_id)
    
    if "error" in analysis:
        raise HTTPException(status_code=404, detail=analysis["error"])
    
    return AnalysisResult(**analysis)


@app.get("/api/v1/observability/errors", response_model=Dict[str, Any], tags=["Observability"])
async def analyze_error_patterns(
    session_id: Optional[str] = Query(None, description="Filter by session ID")
):
    tm = get_trace_manager()
    analyzer = LogAnalyzer(tm)
    
    return analyzer.analyze_error_patterns(session_id)


@app.get("/api/v1/observability/performance", response_model=PerformanceMetrics, tags=["Observability"])
async def get_performance_metrics():
    tm = get_trace_manager()
    all_sessions = tm.get_all_sessions()
    
    total_queries = 0
    successful_queries = 0
    failed_queries = 0
    total_execution_time = 0.0
    total_tokens = 0
    node_performance: Dict[str, Dict[str, float]] = {}
    
    for sid in all_sessions:
        summary = tm.get_session_summary(sid)
        total_queries += summary.get("total_events", 0)
        total_execution_time += summary.get("total_execution_time", 0)
        total_tokens += summary.get("total_tokens_used", 0)
        error_count = summary.get("error_count", 0)
        failed_queries += error_count
        successful_queries += summary.get("total_events", 0) - error_count
    
    return PerformanceMetrics(
        total_queries=total_queries,
        successful_queries=successful_queries,
        failed_queries=failed_queries,
        success_rate=(successful_queries / total_queries * 100) if total_queries > 0 else 0,
        avg_execution_time_ms=(total_execution_time / total_queries * 1000) if total_queries > 0 else 0,
        total_tokens_used=total_tokens,
        avg_tokens_per_query=(total_tokens / total_queries) if total_queries > 0 else 0,
        node_performance=node_performance,
    )


@app.post("/api/v1/observability/replay/{session_id}", response_model=List[Dict[str, Any]], tags=["Observability"])
async def replay_session(
    session_id: str = PathParam(..., description="Session ID"),
    verbose: bool = Query(False, description="Include verbose output")
):
    tm = get_trace_manager()
    return tm.replay_session(session_id, verbose=verbose)


@app.get("/api/v1/observability/export/{session_id}", tags=["Observability"])
async def export_session(
    session_id: str = PathParam(..., description="Session ID")
):
    tm = get_trace_manager()
    traces = tm.get_traces_by_session(session_id)
    
    if not traces:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    
    return JSONResponse(
        content={
            "session_id": session_id,
            "export_time": datetime.now().isoformat(),
            "total_events": len(traces),
            "events": [t.to_dict() for t in traces],
        }
    )


@app.get("/api/v1/cache/stats", tags=["Cache"])
async def get_cache_stats():
    query_cache = get_query_cache()
    return query_cache.stats()


@app.delete("/api/v1/cache", tags=["Cache"])
async def clear_cache():
    query_cache = get_query_cache()
    schema_cache = get_schema_cache()
    llm_cache = get_llm_cache()
    
    query_cache.clear()
    schema_cache.clear()
    llm_cache.clear()
    
    return {"message": "All caches cleared", "timestamp": datetime.now().isoformat()}


@app.get("/api/v1/cache/performance", tags=["Cache"])
async def get_performance_summary():
    from api.cache import performance_monitor
    return performance_monitor.get_all_stats()


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content=jsonable_encoder(ErrorResponse(
            error="HTTPException",
            message=str(exc.detail),
            trace_id=str(uuid.uuid4()),
            timestamp=datetime.now().isoformat(),
        ))
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content=jsonable_encoder(ErrorResponse(
            error="InternalServerError",
            message="An unexpected error occurred",
            detail=str(exc),
            trace_id=str(uuid.uuid4()),
            timestamp=datetime.now().isoformat(),
        ))
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
