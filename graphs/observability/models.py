from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from enum import Enum
from datetime import datetime
import uuid


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class TraceEvent:
    timestamp: str
    trace_id: str
    node_name: str
    session_id: str
    level: str
    message: str
    data: Dict[str, Any] = field(default_factory=dict)
    execution_time: float = 0.0
    tokens_used: int = 0
    error: Optional[str] = None
    node_input: Dict[str, Any] = field(default_factory=dict)
    node_output: Dict[str, Any] = field(default_factory=dict)
    parent_trace_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "trace_id": self.trace_id,
            "node_name": self.node_name,
            "session_id": self.session_id,
            "level": self.level,
            "message": self.message,
            "data": self.data,
            "execution_time": self.execution_time,
            "tokens_used": self.tokens_used,
            "error": self.error,
            "node_input": self.node_input,
            "node_output": self.node_output,
            "parent_trace_id": self.parent_trace_id,
        }
    
    @classmethod
    def create(
        cls,
        node_name: str,
        session_id: str,
        level: LogLevel = LogLevel.INFO,
        message: str = "",
        data: Optional[Dict[str, Any]] = None,
        execution_time: float = 0.0,
        tokens_used: int = 0,
        error: Optional[str] = None,
        node_input: Optional[Dict[str, Any]] = None,
        node_output: Optional[Dict[str, Any]] = None,
        parent_trace_id: Optional[str] = None,
    ) -> "TraceEvent":
        return cls(
            timestamp=datetime.now().isoformat(),
            trace_id=str(uuid.uuid4()),
            node_name=node_name,
            session_id=session_id,
            level=level.value,
            message=message,
            data=data or {},
            execution_time=execution_time,
            tokens_used=tokens_used,
            error=error,
            node_input=node_input or {},
            node_output=node_output or {},
            parent_trace_id=parent_trace_id,
        )
