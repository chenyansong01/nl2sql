import json
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import logging

from .models import TraceEvent, LogLevel
from .trace_manager import TraceManager


class LogAnalyzer:
    def __init__(self, trace_manager: TraceManager):
        self.trace_manager = trace_manager
        self._logger = logging.getLogger("observability.analyzer")
    
    def analyze_session(self, session_id: str) -> Dict[str, Any]:
        traces = self.trace_manager.get_traces_by_session(session_id)
        
        if not traces:
            return {"error": "Session not found"}
        
        analysis = {
            "session_id": session_id,
            "overview": self._generate_overview(traces),
            "performance_metrics": self._analyze_performance(traces),
            "error_analysis": self._analyze_errors(traces),
            "bottlenecks": self._identify_bottlenecks(traces),
            "recommendations": [],
        }
        
        analysis["recommendations"] = self._generate_recommendations(analysis)
        
        return analysis
    
    def _generate_overview(self, traces: List[TraceEvent]) -> Dict[str, Any]:
        total_time = sum(t.execution_time for t in traces)
        total_tokens = sum(t.tokens_used for t in traces)
        errors = [t for t in traces if t.error]
        
        return {
            "total_events": len(traces),
            "start_time": traces[0].timestamp if traces else None,
            "end_time": traces[-1].timestamp if traces else None,
            "total_execution_time": total_time,
            "total_tokens_used": total_tokens,
            "error_count": len(errors),
            "error_rate": len(errors) / len(traces) * 100 if traces else 0,
            "success_rate": (len(traces) - len(errors)) / len(traces) * 100 if traces else 0,
            "unique_nodes": len(set(t.node_name for t in traces)),
        }
    
    def _analyze_performance(self, traces: List[TraceEvent]) -> Dict[str, Any]:
        node_times: Dict[str, List[float]] = defaultdict(list)
        node_tokens: Dict[str, List[int]] = defaultdict(list)
        
        for trace in traces:
            if trace.execution_time > 0:
                node_times[trace.node_name].append(trace.execution_time)
            if trace.tokens_used > 0:
                node_tokens[trace.node_name].append(trace.tokens_used)
        
        performance_by_node = {}
        for node_name, times in node_times.items():
            performance_by_node[node_name] = {
                "avg_time": statistics.mean(times),
                "max_time": max(times),
                "min_time": min(times),
                "median_time": statistics.median(times),
                "std_dev": statistics.stdev(times) if len(times) > 1 else 0,
                "call_count": len(times),
                "total_time": sum(times),
            }
        
        token_stats = {}
        for node_name, tokens in node_tokens.items():
            token_stats[node_name] = {
                "avg_tokens": statistics.mean(tokens),
                "total_tokens": sum(tokens),
                "max_tokens": max(tokens),
                "call_count": len(tokens),
            }
        
        return {
            "by_node": performance_by_node,
            "token_usage": token_stats,
            "overall": {
                "avg_execution_time": statistics.mean([t.execution_time for t in traces if t.execution_time > 0]) if any(t.execution_time > 0 for t in traces) else 0,
                "total_execution_time": sum(t.execution_time for t in traces),
                "total_tokens": sum(t.tokens_used for t in traces),
            },
        }
    
    def _analyze_errors(self, traces: List[TraceEvent]) -> Dict[str, Any]:
        error_traces = [t for t in traces if t.error]
        
        if not error_traces:
            return {"has_errors": False, "error_count": 0}
        
        error_by_node: Dict[str, int] = defaultdict(int)
        error_by_type: Dict[str, int] = defaultdict(int)
        error_details = []
        
        for trace in error_traces:
            error_by_node[trace.node_name] += 1
            error_type = type(trace.error).__name__ if trace.error else "Unknown"
            error_by_type[error_type] += 1
            
            error_details.append({
                "timestamp": trace.timestamp,
                "node_name": trace.node_name,
                "error": trace.error,
                "trace_id": trace.trace_id,
            })
        
        error_rate_by_node = {}
        node_counts: Dict[str, int] = defaultdict(int)
        for trace in traces:
            node_counts[trace.node_name] += 1
        
        for node_name, error_count in error_by_node.items():
            error_rate_by_node[node_name] = {
                "error_count": error_count,
                "total_count": node_counts[node_name],
                "error_rate": error_count / node_counts[node_name] * 100,
            }
        
        return {
            "has_errors": True,
            "error_count": len(error_traces),
            "error_rate": len(error_traces) / len(traces) * 100,
            "errors_by_node": error_by_node,
            "error_rate_by_node": error_rate_by_node,
            "error_types": dict(error_by_type),
            "error_details": error_details[:10],
        }
    
    def _identify_bottlenecks(
        self,
        traces: List[TraceEvent],
        time_threshold: float = 1.0,
        error_rate_threshold: float = 10.0,
        token_threshold: int = 1000,
    ) -> Dict[str, Any]:
        bottlenecks = {
            "time_bottlenecks": [],
            "error_bottlenecks": [],
            "token_bottlenecks": [],
        }
        
        node_times: Dict[str, List[float]] = defaultdict(list)
        node_errors: Dict[str, int] = defaultdict(int)
        node_counts: Dict[str, int] = defaultdict(int)
        node_tokens: Dict[str, List[int]] = defaultdict(list)
        
        for trace in traces:
            node_counts[trace.node_name] += 1
            if trace.execution_time > 0:
                node_times[trace.node_name].append(trace.execution_time)
            if trace.error:
                node_errors[trace.node_name] += 1
            if trace.tokens_used > 0:
                node_tokens[trace.node_name].append(trace.tokens_used)
        
        for node_name, times in node_times.items():
            avg_time = statistics.mean(times)
            if avg_time > time_threshold:
                bottlenecks["time_bottlenecks"].append({
                    "node_name": node_name,
                    "avg_execution_time": avg_time,
                    "max_execution_time": max(times),
                    "call_count": len(times),
                    "severity": "high" if avg_time > time_threshold * 3 else "medium",
                })
        
        for node_name, error_count in node_errors.items():
            error_rate = error_count / node_counts[node_name] * 100
            if error_rate > error_rate_threshold:
                bottlenecks["error_bottlenecks"].append({
                    "node_name": node_name,
                    "error_rate": error_rate,
                    "error_count": error_count,
                    "total_calls": node_counts[node_name],
                    "severity": "high" if error_rate > error_rate_threshold * 2 else "medium",
                })
        
        for node_name, tokens in node_tokens.items():
            avg_tokens = statistics.mean(tokens)
            if avg_tokens > token_threshold:
                bottlenecks["token_bottlenecks"].append({
                    "node_name": node_name,
                    "avg_tokens": avg_tokens,
                    "max_tokens": max(tokens),
                    "total_tokens": sum(tokens),
                    "severity": "high" if avg_tokens > token_threshold * 2 else "medium",
                })
        
        bottlenecks["time_bottlenecks"].sort(key=lambda x: x["avg_execution_time"], reverse=True)
        bottlenecks["error_bottlenecks"].sort(key=lambda x: x["error_rate"], reverse=True)
        bottlenecks["token_bottlenecks"].sort(key=lambda x: x["avg_tokens"], reverse=True)
        
        return bottlenecks
    
    def _generate_recommendations(self, analysis: Dict[str, Any]) -> List[Dict[str, str]]:
        recommendations = []
        
        if analysis["overview"]["error_rate"] > 5:
            recommendations.append({
                "priority": "high",
                "category": "reliability",
                "issue": f"错误率较高 ({analysis['overview']['error_rate']:.2f}%)",
                "recommendation": "检查错误日志，识别常见错误模式并添加适当的错误处理",
            })
        
        for bottleneck in analysis["bottlenecks"]["time_bottlenecks"]:
            if bottleneck["severity"] == "high":
                recommendations.append({
                    "priority": "high",
                    "category": "performance",
                    "issue": f"节点 {bottleneck['node_name']} 执行时间过长 (平均 {bottleneck['avg_execution_time']:.3f}s)",
                    "recommendation": "考虑优化该节点的逻辑，添加缓存机制，或异步处理",
                })
        
        for bottleneck in analysis["bottlenecks"]["token_bottlenecks"]:
            if bottleneck["severity"] == "high":
                recommendations.append({
                    "priority": "medium",
                    "category": "cost",
                    "issue": f"节点 {bottleneck['node_name']} Token 使用量过高 (平均 {bottleneck['avg_tokens']} tokens)",
                    "recommendation": "优化 prompt 长度，考虑使用更高效的模型，或添加响应长度限制",
                })
        
        if analysis["overview"]["total_execution_time"] > 10:
            recommendations.append({
                "priority": "medium",
                "category": "performance",
                "issue": f"会话总执行时间过长 ({analysis['overview']['total_execution_time']:.2f}s)",
                "recommendation": "考虑并行化独立节点，或优化整体流程设计",
            })
        
        return recommendations
    
    def analyze_error_patterns(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        if session_id:
            traces = self.trace_manager.get_traces_by_session(session_id)
        else:
            all_sessions = self.trace_manager.get_all_sessions()
            traces = []
            for sid in all_sessions:
                traces.extend(self.trace_manager.get_traces_by_session(sid))
        
        error_traces = [t for t in traces if t.error]
        
        if not error_traces:
            return {"has_errors": False, "message": "No errors found"}
        
        error_patterns = defaultdict(list)
        for trace in error_traces:
            error_key = trace.node_name
            error_patterns[error_key].append({
                "error": trace.error,
                "timestamp": trace.timestamp,
                "session_id": trace.session_id,
                "trace_id": trace.trace_id,
            })
        
        pattern_summary = []
        for pattern, errors in error_patterns.items():
            pattern_summary.append({
                "node_name": pattern,
                "error_count": len(errors),
                "unique_errors": len(set(e["error"] for e in errors)),
                "first_occurrence": min(e["timestamp"] for e in errors),
                "last_occurrence": max(e["timestamp"] for e in errors),
                "affected_sessions": len(set(e["session_id"] for e in errors)),
            })
        
        pattern_summary.sort(key=lambda x: x["error_count"], reverse=True)
        
        return {
            "has_errors": True,
            "total_errors": len(error_traces),
            "error_patterns": pattern_summary,
            "detailed_errors": dict(error_patterns),
        }
    
    def generate_performance_report(
        self,
        session_ids: Optional[List[str]] = None,
        output_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        if session_ids is None:
            session_ids = self.trace_manager.get_all_sessions()
        
        reports = []
        for session_id in session_ids:
            analysis = self.analyze_session(session_id)
            reports.append(analysis)
        
        overall_stats = self._calculate_overall_stats(reports)
        
        final_report = {
            "report_generated_at": datetime.now().isoformat(),
            "total_sessions": len(session_ids),
            "overall_statistics": overall_stats,
            "session_reports": reports,
        }
        
        if output_path:
            try:
                output_file = Path(output_path)
                output_file.parent.mkdir(parents=True, exist_ok=True)
                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(final_report, f, ensure_ascii=False, indent=2)
                self._logger.info(f"Performance report saved to {output_path}")
            except Exception as e:
                self._logger.error(f"Failed to save report: {e}")
        
        return final_report
    
    def _calculate_overall_stats(self, reports: List[Dict[str, Any]]) -> Dict[str, Any]:
        total_sessions = len(reports)
        total_errors = sum(r["overview"]["error_count"] for r in reports)
        total_events = sum(r["overview"]["total_events"] for r in reports)
        total_time = sum(r["overview"]["total_execution_time"] for r in reports)
        total_tokens = sum(r["overview"]["total_tokens_used"] for r in reports)
        
        return {
            "total_sessions": total_sessions,
            "total_events": total_events,
            "total_errors": total_errors,
            "overall_error_rate": total_errors / total_events * 100 if total_events else 0,
            "total_execution_time": total_time,
            "avg_execution_time_per_session": total_time / total_sessions if total_sessions else 0,
            "total_tokens_used": total_tokens,
            "avg_tokens_per_session": total_tokens / total_sessions if total_sessions else 0,
        }
