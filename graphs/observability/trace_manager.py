import json
import os
import threading
import time
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from functools import wraps
import logging

from .models import TraceEvent, LogLevel


_global_trace_manager: ContextVar[Optional["TraceManager"]] = ContextVar("trace_manager", default=None)


def set_global_trace_manager(tm: "TraceManager") -> None:
    """设置全局 TraceManager 实例"""
    _global_trace_manager.set(tm)


def get_global_trace_manager() -> Optional["TraceManager"]:
    """获取全局 TraceManager 实例"""
    return _global_trace_manager.get()


class TraceManager:
    def __init__(
        self,
        log_dir: str = "logs/observability",
        max_cache_size: int = 10000,
        enable_file_logging: bool = True,
    ):
        self.log_dir = Path(log_dir)
        self.max_cache_size = max_cache_size
        self.enable_file_logging = enable_file_logging
        
        self._traces: List[TraceEvent] = []
        self._traces_by_session: Dict[str, List[TraceEvent]] = {}
        self._traces_by_id: Dict[str, TraceEvent] = {}
        self._lock = threading.RLock()
        
        self._current_session_id: Optional[str] = None
        self._current_trace_id: Optional[str] = None
        
        if self.enable_file_logging:
            self._setup_file_logging()
        
        self._logger = logging.getLogger("observability")
        self._logger.setLevel(logging.INFO)
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            self._logger.addHandler(handler)
    
    def _setup_file_logging(self):
        try:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            self._log_file = self.log_dir / f"trace_{datetime.now().strftime('%Y%m%d')}.jsonl"
        except Exception as e:
            print(f"Warning: Failed to setup file logging: {e}")
            self._log_file = None
    
    def set_current_session(self, session_id: str):
        with self._lock:
            self._current_session_id = session_id
    
    def get_current_session(self) -> Optional[str]:
        return self._current_session_id
    
    def set_current_trace(self, trace_id: str):
        with self._lock:
            self._current_trace_id = trace_id
    
    def get_current_trace(self) -> Optional[str]:
        return self._current_trace_id
    
    def record_event(
        self,
        event: TraceEvent,
    ) -> None:
        with self._lock:
            self._traces.append(event)
            
            if event.session_id not in self._traces_by_session:
                self._traces_by_session[event.session_id] = []
            self._traces_by_session[event.session_id].append(event)
            
            self._traces_by_id[event.trace_id] = event
            
            if len(self._traces) > self.max_cache_size:
                oldest_event = self._traces.pop(0)
                if oldest_event.trace_id in self._traces_by_id:
                    del self._traces_by_id[oldest_event.trace_id]
                
                oldest_session = self._traces_by_session.get(oldest_event.session_id)
                if oldest_session:
                    if oldest_event in oldest_session:
                        oldest_session.remove(oldest_event)
                    if not oldest_session:
                        del self._traces_by_session[oldest_event.session_id]
        
        if self.enable_file_logging:
            self._write_to_file(event)
    
    def _write_to_file(self, event: TraceEvent) -> None:
        try:
            with open(self._log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(event.to_dict(), ensure_ascii=False) + "\n")
        except Exception as e:
            self._logger.error(f"Failed to write trace event to file: {e}")
    
    def log_node_entry(
        self,
        node_name: str,
        session_id: Optional[str] = None,
        input_data: Optional[Dict[str, Any]] = None,
        parent_trace_id: Optional[str] = None,
    ) -> str:
        session_id = session_id or self._current_session_id or "unknown"
        trace_id = parent_trace_id or str(uuid.uuid4())
        
        event = TraceEvent.create(
            node_name=node_name,
            session_id=session_id,
            level=LogLevel.DEBUG,
            message=f"Node {node_name} started",
            data={"status": "started"},
            node_input=input_data or {},
            parent_trace_id=parent_trace_id,
        )
        event.trace_id = trace_id
        
        self.record_event(event)
        return trace_id
    
    def log_node_exit(
        self,
        node_name: str,
        session_id: str,
        trace_id: str,
        output_data: Optional[Dict[str, Any]] = None,
        execution_time: float = 0.0,
        tokens_used: int = 0,
        error: Optional[str] = None,
        level: LogLevel = LogLevel.INFO,
    ):
        event = TraceEvent.create(
            node_name=node_name,
            session_id=session_id,
            level=level,
            message=f"Node {node_name} {'failed' if error else 'completed'}",
            data={"status": "failed" if error else "completed"},
            execution_time=execution_time,
            tokens_used=tokens_used,
            error=error,
            node_output=output_data or {},
            parent_trace_id=trace_id,
        )
        event.trace_id = trace_id
        
        self.record_event(event)
    
    def get_trace_by_id(self, trace_id: str) -> Optional[TraceEvent]:
        with self._lock:
            return self._traces_by_id.get(trace_id)
    
    def get_traces_by_session(
        self,
        session_id: str,
        node_name: Optional[str] = None,
        level: Optional[LogLevel] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[TraceEvent]:
        with self._lock:
            traces = self._traces_by_session.get(session_id, []).copy()
        
        if node_name:
            traces = [t for t in traces if t.node_name == node_name]
        
        if level:
            traces = [t for t in traces if t.level == level.value]
        
        if start_time:
            traces = [
                t for t in traces
                if datetime.fromisoformat(t.timestamp) >= start_time
            ]
        
        if end_time:
            traces = [
                t for t in traces
                if datetime.fromisoformat(t.timestamp) <= end_time
            ]
        
        return sorted(traces, key=lambda x: x.timestamp)
    
    def get_all_sessions(self) -> List[str]:
        with self._lock:
            return list(self._traces_by_session.keys())
    
    def replay_session(self, session_id: str, verbose: bool = True) -> List[Dict[str, Any]]:
        traces = self.get_traces_by_session(session_id)
        
        if not traces:
            self._logger.warning(f"No traces found for session: {session_id}")
            return []
        
        if verbose:
            print(f"\n{'='*80}")
            print(f"Replaying Session: {session_id}")
            print(f"Total Events: {len(traces)}")
            print(f"Start Time: {traces[0].timestamp}")
            print(f"End Time: {traces[-1].timestamp}")
            print(f"{'='*80}\n")
        
        replay_data = []
        for trace in traces:
            if verbose:
                status = "❌" if trace.error else "✅"
                print(f"{status} [{trace.timestamp}] {trace.node_name}: {trace.message}")
                if trace.execution_time > 0:
                    print(f"   ⏱️  Execution Time: {trace.execution_time:.3f}s")
                if trace.tokens_used > 0:
                    print(f"   💰 Tokens Used: {trace.tokens_used}")
                if trace.error:
                    print(f"   🚨 Error: {trace.error}")
                print()
            
            replay_data.append(trace.to_dict())
        
        return replay_data
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        traces = self.get_traces_by_session(session_id)
        
        if not traces:
            return {"error": "Session not found"}
        
        total_execution_time = sum(t.execution_time for t in traces)
        total_tokens = sum(t.tokens_used for t in traces)
        error_count = sum(1 for t in traces if t.error)
        
        nodes = list(set(t.node_name for t in traces))
        
        return {
            "session_id": session_id,
            "total_events": len(traces),
            "start_time": traces[0].timestamp,
            "end_time": traces[-1].timestamp,
            "total_execution_time": total_execution_time,
            "total_tokens_used": total_tokens,
            "error_count": error_count,
            "success_rate": (len(traces) - error_count) / len(traces) * 100 if traces else 0,
            "nodes_involved": nodes,
            "node_count": len(nodes),
        }
    
    def clear_cache(self):
        with self._lock:
            self._traces.clear()
            self._traces_by_session.clear()
            self._traces_by_id.clear()
    
    def export_session(self, session_id: str, output_path: str) -> bool:
        traces = self.get_traces_by_session(session_id)
        
        if not traces:
            return False
        
        try:
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "session_id": session_id,
                        "export_time": datetime.now().isoformat(),
                        "total_events": len(traces),
                        "events": [t.to_dict() for t in traces],
                    },
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
            return True
        except Exception as e:
            self._logger.error(f"Failed to export session: {e}")
            return False


def trace_node(
    node_name: str,
    log_input: bool = True,
    log_output: bool = True,
    capture_exceptions: bool = True,
):
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            from .models import TraceEvent, LogLevel
            import time
            import uuid
            import traceback
            
            trace_manager = kwargs.get("trace_manager")
            if not trace_manager:
                trace_manager = get_global_trace_manager()
            if not trace_manager:
                return func(*args, **kwargs)
            
            session_id = kwargs.get("session_id")
            if not session_id:
                session_id = trace_manager.get_current_session()
            if not session_id:
                session_id = "unknown"
            parent_trace_id = kwargs.get("parent_trace_id")
            
            input_data = {}
            if log_input:
                try:
                    input_data = {
                        k: str(v)[:500] if isinstance(v, (str, int, float, bool)) else type(v).__name__
                        for k, v in kwargs.items()
                        if k not in ["trace_manager", "session_id", "parent_trace_id"]
                    }
                except Exception:
                    pass
            
            trace_id = trace_manager.log_node_entry(
                node_name=node_name,
                session_id=session_id,
                input_data=input_data,
                parent_trace_id=parent_trace_id,
            )
            
            start_time = time.time()
            error = None
            output_data = {}
            level = LogLevel.INFO
            
            try:
                result = func(*args, **kwargs)
                
                if log_output and result:
                    try:
                        if isinstance(result, dict):
                            output_data = {
                                k: str(v)[:500] if isinstance(v, (str, int, float, bool)) else type(v).__name__
                                for k, v in result.items()
                            }
                        else:
                            output_data = {"result": str(result)[:500]}
                    except Exception:
                        pass
                
                return result
                
            except Exception as e:
                error = str(e)
                level = LogLevel.ERROR
                if capture_exceptions:
                    error_details = traceback.format_exc()
                    output_data = {"exception": error_details}
                raise
                
            finally:
                execution_time = time.time() - start_time
                
                tokens_used = 0
                if "llm_response" in kwargs and hasattr(kwargs["llm_response"], "usage"):
                    try:
                        usage = kwargs["llm_response"].usage
                        tokens_used = usage.total_tokens if hasattr(usage, "total_tokens") else 0
                    except Exception:
                        pass
                
                trace_manager.log_node_exit(
                    node_name=node_name,
                    session_id=session_id,
                    trace_id=trace_id,
                    output_data=output_data,
                    execution_time=execution_time,
                    tokens_used=tokens_used,
                    error=error,
                    level=level,
                )
        
        return wrapper
    
    return decorator


import uuid
