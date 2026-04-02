import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graphs.observability.trace_manager import TraceManager
from graphs.observability.log_analyzer import LogAnalyzer
from graphs.observability.models import LogLevel


class ObservabilityCLI:
    def __init__(self, log_dir: str = "logs/observability"):
        self.trace_manager = TraceManager(log_dir=log_dir)
        self.log_analyzer = LogAnalyzer(self.trace_manager)
        self._setup_logging()
    
    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
        self.logger = logging.getLogger("observability_cli")
    
    def query_logs(
        self,
        session_id: Optional[str] = None,
        node_name: Optional[str] = None,
        level: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        limit: int = 100,
        output_format: str = "table",
    ):
        if session_id:
            traces = self.trace_manager.get_traces_by_session(
                session_id=session_id,
                node_name=node_name,
                level=LogLevel(level) if level else None,
                start_time=datetime.fromisoformat(start_time) if start_time else None,
                end_time=datetime.fromisoformat(end_time) if end_time else None,
            )
        else:
            all_sessions = self.trace_manager.get_all_sessions()
            traces = []
            for sid in all_sessions:
                traces.extend(self.trace_manager.get_traces_by_session(sid))
            traces = traces[-limit:]
        
        traces = traces[:limit]
        
        if output_format == "json":
            print(json.dumps([t.to_dict() for t in traces], indent=2, ensure_ascii=False))
        else:
            self._print_table(traces)
    
    def _print_table(self, traces):
        if not traces:
            print("No traces found")
            return
        
        print(f"\n{'='*120}")
        print(f"{'Timestamp':<25} {'Node':<20} {'Level':<8} {'Message':<40} {'Time(s)':<10} {'Tokens':<8}")
        print(f"{'='*120}")
        
        for trace in traces:
            status = "❌" if trace.error else "✅"
            print(
                f"{trace.timestamp:<25} "
                f"{trace.node_name:<20} "
                f"{trace.level:<8} "
                f"{trace.message[:38]:<40} "
                f"{trace.execution_time:<10.3f} "
                f"{trace.tokens_used:<8}"
            )
            if trace.error:
                print(f"  {' '*25} 🚨 Error: {trace.error[:80]}")
        
        print(f"{'='*120}\n")
        print(f"Total: {len(traces)} traces\n")
    
    def replay_session(self, session_id: str, verbose: bool = True):
        print(f"\n🔍 Replaying session: {session_id}\n")
        replay_data = self.trace_manager.replay_session(session_id, verbose=verbose)
        
        if not replay_data:
            print(f"Session '{session_id}' not found")
            return
        
        summary = self.trace_manager.get_session_summary(session_id)
        print("\n📊 Session Summary:")
        print(f"  Total Events: {summary['total_events']}")
        print(f"  Duration: {summary['total_execution_time']:.3f}s")
        print(f"  Tokens Used: {summary['total_tokens_used']}")
        print(f"  Error Count: {summary['error_count']}")
        print(f"  Success Rate: {summary['success_rate']:.2f}%")
        print(f"  Nodes Involved: {', '.join(summary['nodes_involved'])}")
    
    def analyze_session(self, session_id: str, output_path: Optional[str] = None):
        print(f"\n📈 Analyzing session: {session_id}\n")
        
        analysis = self.log_analyzer.analyze_session(session_id)
        
        if "error" in analysis:
            print(f"Error: {analysis['error']}")
            return
        
        print("📊 Overview:")
        overview = analysis["overview"]
        print(f"  Total Events: {overview['total_events']}")
        print(f"  Time Range: {overview['start_time']} to {overview['end_time']}")
        print(f"  Total Execution Time: {overview['total_execution_time']:.3f}s")
        print(f"  Total Tokens: {overview['total_tokens_used']}")
        print(f"  Error Rate: {overview['error_rate']:.2f}%")
        
        print("\n⚡ Performance Metrics:")
        perf = analysis["performance_metrics"]
        if perf["by_node"]:
            print("  By Node:")
            for node_name, metrics in perf["by_node"].items():
                print(f"    {node_name}:")
                print(f"      Avg Time: {metrics['avg_time']:.3f}s")
                print(f"      Max Time: {metrics['max_time']:.3f}s")
                print(f"      Calls: {metrics['call_count']}")
        
        print("\n🚨 Error Analysis:")
        errors = analysis["error_analysis"]
        if errors["has_errors"]:
            print(f"  Total Errors: {errors['error_count']}")
            print(f"  Error Rate: {errors['error_rate']:.2f}%")
            if errors.get("errors_by_node"):
                print("  Errors by Node:")
                for node, count in errors["errors_by_node"].items():
                    print(f"    {node}: {count}")
        else:
            print("  No errors found ✅")
        
        print("\n🔍 Bottlenecks:")
        bottlenecks = analysis["bottlenecks"]
        if bottlenecks["time_bottlenecks"]:
            print("  Time Bottlenecks:")
            for bn in bottlenecks["time_bottlenecks"][:3]:
                print(f"    {bn['node_name']}: {bn['avg_execution_time']:.3f}s ({bn['severity']})")
        if bottlenecks["error_bottlenecks"]:
            print("  Error Bottlenecks:")
            for bn in bottlenecks["error_bottlenecks"][:3]:
                print(f"    {bn['node_name']}: {bn['error_rate']:.2f}% ({bn['severity']})")
        if not bottlenecks["time_bottlenecks"] and not bottlenecks["error_bottlenecks"]:
            print("  No significant bottlenecks found ✅")
        
        print("\n💡 Recommendations:")
        if analysis["recommendations"]:
            for rec in analysis["recommendations"][:5]:
                print(f"  [{rec['priority'].upper()}] {rec['category']}: {rec['recommendation']}")
        else:
            print("  No recommendations at this time ✅")
        
        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(analysis, f, ensure_ascii=False, indent=2)
            print(f"\n💾 Analysis saved to: {output_path}")
    
    def generate_report(
        self,
        output_path: str = "logs/observability/performance_report.json",
        session_ids: Optional[list] = None,
    ):
        print(f"\n📊 Generating performance report...\n")
        
        report = self.log_analyzer.generate_performance_report(
            session_ids=session_ids,
            output_path=output_path,
        )
        
        print("📈 Overall Statistics:")
        stats = report["overall_statistics"]
        print(f"  Total Sessions: {stats['total_sessions']}")
        print(f"  Total Events: {stats['total_events']}")
        print(f"  Overall Error Rate: {stats['overall_error_rate']:.2f}%")
        print(f"  Total Execution Time: {stats['total_execution_time']:.3f}s")
        print(f"  Total Tokens Used: {stats['total_tokens_used']}")
        print(f"\n💾 Report saved to: {output_path}")
    
    def export_session(self, session_id: str, output_path: str):
        print(f"\n💾 Exporting session: {session_id}\n")
        
        success = self.trace_manager.export_session(session_id, output_path)
        
        if success:
            print(f"✅ Session exported to: {output_path}")
        else:
            print(f"❌ Failed to export session. Session '{session_id}' not found.")
    
    def list_sessions(self):
        sessions = self.trace_manager.get_all_sessions()
        
        print(f"\n📋 Available Sessions ({len(sessions)}):\n")
        print(f"{'Session ID':<40} {'Events':<10} {'Duration(s)':<15} {'Errors':<10}")
        print(f"{'-'*80}")
        
        for session_id in sessions:
            summary = self.trace_manager.get_session_summary(session_id)
            print(
                f"{session_id:<40} "
                f"{summary['total_events']:<10} "
                f"{summary['total_execution_time']:<15.3f} "
                f"{summary['error_count']:<10}"
            )
        
        print()
    
    def analyze_errors(self, session_id: Optional[str] = None):
        print(f"\n🔍 Analyzing error patterns...\n")
        
        analysis = self.log_analyzer.analyze_error_patterns(session_id)
        
        if not analysis["has_errors"]:
            print("✅ No errors found")
            return
        
        print(f"Total Errors: {analysis['total_errors']}\n")
        print("Error Patterns:")
        print(f"{'Node':<30} {'Count':<10} {'Unique':<10} {'Sessions':<10}")
        print(f"{'-'*70}")
        
        for pattern in analysis["error_patterns"]:
            print(
                f"{pattern['node_name']:<30} "
                f"{pattern['error_count']:<10} "
                f"{pattern['unique_errors']:<10} "
                f"{pattern['affected_sessions']:<10}"
            )


def main():
    parser = argparse.ArgumentParser(
        description="NL2SQL Observability CLI - 日志查询和分析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    query_parser = subparsers.add_parser("query", help="查询日志")
    query_parser.add_argument("--session", type=str, help="会话 ID")
    query_parser.add_argument("--node", type=str, help="节点名称")
    query_parser.add_argument("--level", type=str, choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"], help="日志级别")
    query_parser.add_argument("--start", type=str, help="开始时间 (ISO 格式)")
    query_parser.add_argument("--end", type=str, help="结束时间 (ISO 格式)")
    query_parser.add_argument("--limit", type=int, default=100, help="返回结果数量限制")
    query_parser.add_argument("--format", type=str, choices=["table", "json"], default="table", help="输出格式")
    
    replay_parser = subparsers.add_parser("replay", help="回放会话")
    replay_parser.add_argument("session_id", type=str, help="会话 ID")
    replay_parser.add_argument("--quiet", action="store_true", help="静默模式，只显示摘要")
    
    analyze_parser = subparsers.add_parser("analyze", help="分析会话")
    analyze_parser.add_argument("session_id", type=str, help="会话 ID")
    analyze_parser.add_argument("--output", type=str, help="输出文件路径")
    
    report_parser = subparsers.add_parser("report", help="生成性能报告")
    report_parser.add_argument("--output", type=str, default="logs/observability/performance_report.json", help="输出文件路径")
    report_parser.add_argument("--sessions", type=str, nargs="+", help="指定会话 ID 列表")
    
    export_parser = subparsers.add_parser("export", help="导出会话")
    export_parser.add_argument("session_id", type=str, help="会话 ID")
    export_parser.add_argument("--output", type=str, required=True, help="输出文件路径")
    
    list_parser = subparsers.add_parser("list", help="列出所有会话")
    
    errors_parser = subparsers.add_parser("errors", help="分析错误模式")
    errors_parser.add_argument("--session", type=str, help="会话 ID (可选)")
    
    args = parser.parse_args()
    
    cli = ObservabilityCLI()
    
    if args.command == "query":
        cli.query_logs(
            session_id=args.session,
            node_name=args.node,
            level=args.level,
            start_time=args.start,
            end_time=args.end,
            limit=args.limit,
            output_format=args.format,
        )
    elif args.command == "replay":
        cli.replay_session(args.session_id, verbose=not args.quiet)
    elif args.command == "analyze":
        cli.analyze_session(args.session_id, output_path=args.output)
    elif args.command == "report":
        session_ids = args.sessions if hasattr(args, "sessions") else None
        cli.generate_report(output_path=args.output, session_ids=session_ids)
    elif args.command == "export":
        cli.export_session(args.session_id, output_path=args.output)
    elif args.command == "list":
        cli.list_sessions()
    elif args.command == "errors":
        cli.analyze_errors(session_id=args.session)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
