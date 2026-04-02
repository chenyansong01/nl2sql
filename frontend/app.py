"""
M12 Streamlit Frontend
Interactive web interface for NL2SQL system with real-time monitoring
"""
import sys
import os
import time
import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

API_BASE_URL = os.getenv("NL2SQL_API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="NL2SQL 智能查询系统",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #2c3e50;
        margin-bottom: 0.5rem;
    }
    .sql-box {
        background-color: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
        padding: 1rem;
        font-family: 'Courier New', monospace;
        font-size: 0.9rem;
    }
    .status-success {
        color: #28a745;
        font-weight: bold;
    }
    .status-error {
        color: #dc3545;
        font-weight: bold;
    }
    .status-pending {
        color: #ffc107;
        font-weight: bold;
    }
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 1rem;
        text-align: center;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #6c757d;
    }
</style>
""", unsafe_allow_html=True)


def api_request(method: str, endpoint: str, **kwargs) -> Optional[Dict[str, Any]]:
    try:
        url = f"{API_BASE_URL}{endpoint}"
        response = requests.request(method, url, **kwargs)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"API 请求失败: {str(e)}")
        return None


def check_api_health() -> bool:
    try:
        result = api_request("GET", "/health")
        return result is not None and result.get("status") == "healthy"
    except Exception:
        return False


def render_sidebar():
    with st.sidebar:
        st.markdown("### ⚙️ 系统设置")
        
        st.markdown("---")
        
        st.markdown("### 🔗 API 状态")
        if check_api_health():
            st.success("✅ API 服务正常")
        else:
            st.error("❌ API 服务不可用")
        
        st.markdown(f"**API 地址:** `{API_BASE_URL}`")
        
        st.markdown("---")
        
        st.markdown("### 📦 缓存状态")
        try:
            cache_stats = api_request("GET", "/api/v1/cache/stats")
            if cache_stats:
                hit_rate = cache_stats.get("hit_rate", 0)
                st.metric("缓存命中率", f"{hit_rate:.1f}%")
                st.caption(f"缓存条目: {cache_stats.get('size', 0)}/{cache_stats.get('max_size', 100)}")
                st.caption(f"命中: {cache_stats.get('hits', 0)} | 未命中: {cache_stats.get('misses', 0)}")
        except Exception:
            st.caption("缓存状态不可用")
        
        st.markdown("---")
        
        st.markdown("### 📚 快速链接")
        st.markdown(f"- [OpenAPI 规范]({API_BASE_URL}/openapi.json)")
        st.markdown(f"- [健康检查]({API_BASE_URL}/health)")
        
        return {
            "enable_rag": True,
            "enable_dialog": True,
            "enable_join": True,
        }


def render_query_page(options: Dict[str, bool]):
    st.markdown('<p class="main-header">🔍 NL2SQL 智能查询系统</p>', unsafe_allow_html=True)
    st.markdown("将自然语言问题转换为 SQL 查询，并返回可读的分析结果。")
    
    st.markdown("---")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown('<p class="sub-header">📝 输入问题</p>', unsafe_allow_html=True)
        
        if "question_input" not in st.session_state:
            st.session_state["question_input"] = ""
        
        if "example_question" in st.session_state:
            st.session_state["question_input"] = st.session_state["example_question"]
            del st.session_state["example_question"]
        
        question = st.text_area(
            "请输入您的自然语言问题:",
            value=st.session_state["question_input"],
            height=100,
            placeholder="例如: 查询最近一个月的销售总额是多少？",
            key="question_input",
        )
        
        session_id = st.text_input(
            "会话 ID (可选):",
            value=str(uuid.uuid4())[:8],
            help="用于追踪和关联查询",
        )
        
        col_btn1, col_btn2 = st.columns(2)
        
        with col_btn1:
            submit_btn = st.button("🚀 执行查询", type="primary", use_container_width=True)
        
        with col_btn2:
            clear_btn = st.button("🗑️ 清空", use_container_width=True)
    
    with col2:
        st.markdown('<p class="sub-header">💡 示例问题</p>', unsafe_allow_html=True)
        
        example_questions = [
            "查询所有客户的信息",
            "统计每个员工的销售总额",
            "找出销售额最高的前5个产品",
            "查询最近一个月的订单数量",
            "分析各地区的销售分布",
        ]
        
        for eq in example_questions:
            if st.button(eq, key=f"example_{hash(eq)}"):
                st.session_state["example_question"] = eq
                st.rerun()
    
    if clear_btn:
        st.session_state["question_input"] = ""
        if "last_result" in st.session_state:
            del st.session_state["last_result"]
        st.rerun()
    
    if submit_btn and question:
        with st.spinner("正在处理查询..."):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            status_text.text("📤 发送查询请求...")
            progress_bar.progress(10)
            
            payload = {
                "question": question,
                "session_id": session_id,
                "enable_rag": options["enable_rag"],
                "enable_dialog": options["enable_dialog"],
                "enable_join": options["enable_join"],
            }
            
            status_text.text("🔄 处理中...")
            progress_bar.progress(30)
            
            result = api_request("POST", "/api/v1/query", json=payload)
            
            progress_bar.progress(100)
            status_text.text("✅ 查询完成!")
            
            if result:
                if result.get("needs_clarification"):
                    st.session_state["needs_clarification"] = True
                    st.session_state["clarification_question"] = result.get("clarification_question")
                    st.session_state["clarification_type"] = result.get("clarification_type")
                    st.session_state["session_id"] = session_id
                    st.session_state["pending_question"] = question
                else:
                    st.session_state["last_result"] = result
                    st.session_state["session_id"] = session_id
    
    if "needs_clarification" in st.session_state and st.session_state["needs_clarification"]:
        render_clarification()
    
    if "last_result" in st.session_state:
        render_result(st.session_state["last_result"])


def render_clarification():
    st.markdown("---")
    st.markdown('<p class="sub-header">🤔 需要澄清</p>', unsafe_allow_html=True)
    
    clarification_question = st.session_state.get("clarification_question", "")
    clarification_type = st.session_state.get("clarification_type", "")
    session_id = st.session_state.get("session_id", "")
    pending_question = st.session_state.get("pending_question", "")
    
    st.info(f"**问题:** {pending_question}")
    st.markdown(f"**{clarification_question}**")
    
    clarification_response = st.text_input(
        "请输入您的选择:",
        key="clarification_input",
        placeholder="输入数字或具体描述..."
    )
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("✅ 提交澄清", type="primary"):
            if clarification_response:
                with st.spinner("处理中..."):
                    payload = {
                        "question": pending_question,
                        "session_id": session_id,
                        "clarification_response": clarification_response,
                        "enable_rag": True,
                        "enable_dialog": True,
                        "enable_join": True,
                    }
                    
                    result = api_request("POST", "/api/v1/query", json=payload)
                    
                    if result:
                        st.session_state["last_result"] = result
                        st.session_state["needs_clarification"] = False
                        del st.session_state["clarification_question"]
                        del st.session_state["clarification_type"]
                        del st.session_state["pending_question"]
                        st.rerun()
    
    with col2:
        if st.button("⏭️ 跳过澄清"):
            st.session_state["needs_clarification"] = False
            payload = {
                "question": pending_question,
                "session_id": session_id,
                "enable_rag": True,
                "enable_dialog": False,
                "enable_join": True,
            }
            result = api_request("POST", "/api/v1/query", json=payload)
            if result:
                st.session_state["last_result"] = result
                st.rerun()


def render_result(result: Dict[str, Any]):
    st.markdown("---")
    st.markdown('<p class="sub-header">📊 查询结果</p>', unsafe_allow_html=True)
    
    status = result.get("status", "unknown")
    
    if status == "completed":
        st.success(f"✅ 查询成功完成")
    elif status == "failed":
        st.error(f"❌ 查询失败: {result.get('error', '未知错误')}")
    else:
        st.warning(f"⏳ 查询状态: {status}")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("执行时间", f"{result.get('execution_time_ms', 0):.1f} ms")
    
    with col2:
        st.metric("Token 使用", f"{result.get('tokens_used', 0)}")
    
    with col3:
        st.metric("会话 ID", result.get("session_id", "N/A")[:8])
    
    with col4:
        st.metric("追踪 ID", result.get("trace_id", "N/A")[:8])
    
    sql = result.get("sql")
    if sql:
        st.markdown("#### 📝 生成的 SQL")
        st.code(sql, language="sql")
    
    validation = result.get("validation")
    if validation:
        st.markdown("#### ✅ SQL 验证")
        if validation.get("ok"):
            st.success("SQL 验证通过")
        else:
            st.error("SQL 验证失败")
            for err in validation.get("errors", []):
                st.warning(f"- {err}")
    
    execution = result.get("execution")
    if execution:
        st.markdown("#### 📈 执行结果")
        
        if execution.get("ok"):
            cols = execution.get("columns", [])
            rows = execution.get("rows", [])
            row_count = execution.get("row_count", 0)
            
            st.info(f"返回 {row_count} 行数据")
            
            if rows:
                df = pd.DataFrame(rows, columns=cols if cols else None)
                st.dataframe(df, use_container_width=True)
                
                csv = df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    "📥 下载 CSV",
                    csv,
                    f"query_result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    "text/csv",
                )
        else:
            st.error(f"执行失败: {execution.get('error', '未知错误')}")
    
    answer = result.get("answer")
    if answer:
        st.markdown("#### 💬 自然语言回答")
        
        conclusion = answer.get("conclusion", "")
        if conclusion:
            st.markdown(f"**{conclusion}**")
        
        summary = answer.get("summary", "")
        if summary:
            st.markdown(summary)
        
        key_values = answer.get("key_values", [])
        if key_values:
            st.markdown("**关键数据:**")
            for kv in key_values[:5]:
                label = kv.get("label", "")
                value = kv.get("value", "")
                unit = kv.get("unit", "")
                st.markdown(f"- {label}: **{value}** {unit}")
        
        data_highlights = answer.get("data_highlights", [])
        if data_highlights:
            st.markdown("**数据亮点:**")
            for highlight in data_highlights[:3]:
                st.markdown(f"- {highlight}")
    
    evaluation = result.get("evaluation")
    if evaluation:
        st.markdown("#### 📊 查询评估")
        
        score = evaluation.get("overall_score", evaluation.get("score", 0))
        st.metric("综合评分", f"{score:.1%}")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("SQL 有效", "✅" if evaluation.get("sql_ok", evaluation.get("sql_valid")) else "❌")
        with col2:
            st.metric("SQL 可执行", "✅" if evaluation.get("exec_ok", evaluation.get("sql_executable")) else "❌")
        with col3:
            st.metric("有结果", "✅" if evaluation.get("has_results") else "❌")


def render_history_page():
    st.markdown('<p class="main-header">📜 查询历史</p>', unsafe_allow_html=True)
    
    sessions_result = api_request("GET", "/api/v1/sessions", params={"limit": 50})
    
    if not sessions_result:
        st.info("暂无查询历史")
        return
    
    st.markdown(f"共找到 **{len(sessions_result)}** 个会话")
    
    for session in sessions_result:
        with st.expander(
            f"📅 {session.get('session_id', 'N/A')[:8]} - {session.get('query_count', 0)} 次查询",
            expanded=False
        ):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("查询次数", session.get("query_count", 0))
            
            with col2:
                st.metric("总执行时间", f"{session.get('total_execution_time', 0):.1f} ms")
            
            with col3:
                st.metric("Token 使用", session.get("total_tokens", 0))
            
            history_result = api_request(
                "GET", 
                f"/api/v1/sessions/{session.get('session_id')}/history"
            )
            
            if history_result:
                for item in history_result:
                    status_icon = "✅" if item.get("status") == "completed" else "❌"
                    st.markdown(f"{status_icon} **{item.get('question', 'N/A')}**")
                    if item.get("sql"):
                        st.code(item.get("sql"), language="sql")
                    st.caption(f"执行时间: {item.get('execution_time_ms', 0):.1f}ms")


def render_monitor_page():
    st.markdown('<p class="main-header">📊 实时监控</p>', unsafe_allow_html=True)
    
    metrics_result = api_request("GET", "/api/v1/observability/performance")
    
    if metrics_result:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("总查询数", metrics_result.get("total_queries", 0))
        
        with col2:
            st.metric("成功率", f"{metrics_result.get('success_rate', 0):.1f}%")
        
        with col3:
            st.metric("平均执行时间", f"{metrics_result.get('avg_execution_time_ms', 0):.1f} ms")
        
        with col4:
            st.metric("平均 Token", f"{metrics_result.get('avg_tokens_per_query', 0):.1f}")
    
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📈 性能趋势")
        
        sessions_result = api_request("GET", "/api/v1/sessions", params={"limit": 20})
        
        if sessions_result:
            df = pd.DataFrame(sessions_result)
            
            if not df.empty and "total_execution_time" in df.columns:
                fig = px.bar(
                    df,
                    x=df.index,
                    y="total_execution_time",
                    title="会话执行时间分布",
                    labels={"index": "会话", "total_execution_time": "执行时间 (ms)"},
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("暂无足够数据生成图表")
    
    with col2:
        st.markdown("#### ❌ 错误分析")
        
        errors_result = api_request("GET", "/api/v1/observability/errors")
        
        if errors_result and errors_result.get("has_errors"):
            st.warning(f"发现 {errors_result.get('total_errors', 0)} 个错误")
            
            patterns = errors_result.get("error_patterns", [])
            if patterns:
                for pattern in patterns[:5]:
                    st.markdown(f"- **{pattern.get('node_name')}**: {pattern.get('error_count')} 次错误")
        else:
            st.success("✅ 暂无错误记录")
    
    st.markdown("---")
    
    st.markdown("#### 🔄 会话追踪")
    
    session_id_input = st.text_input("输入会话 ID 进行追踪:", key="monitor_session_id")
    
    if session_id_input:
        traces_result = api_request(
            "GET",
            f"/api/v1/sessions/{session_id_input}/traces"
        )
        
        if traces_result:
            for trace in traces_result:
                status_icon = "✅" if not trace.get("error") else "❌"
                with st.expander(
                    f"{status_icon} {trace.get('node_name')} - {trace.get('timestamp', '')[:19]}",
                    expanded=False
                ):
                    st.markdown(f"**消息:** {trace.get('message')}")
                    st.markdown(f"**级别:** {trace.get('level')}")
                    st.markdown(f"**执行时间:** {trace.get('execution_time', 0):.3f}s")
                    st.markdown(f"**Token 使用:** {trace.get('tokens_used', 0)}")
                    
                    if trace.get("error"):
                        st.error(f"错误: {trace.get('error')}")
                    
                    if trace.get("node_input"):
                        with st.expander("输入数据"):
                            st.json(trace.get("node_input"))
                    
                    if trace.get("node_output"):
                        with st.expander("输出数据"):
                            st.json(trace.get("node_output"))


def render_analysis_page():
    st.markdown('<p class="main-header">🔬 性能分析</p>', unsafe_allow_html=True)
    
    session_id_input = st.text_input("输入会话 ID 进行分析:", key="analysis_session_id")
    
    if session_id_input:
        analysis_result = api_request(
            "GET",
            f"/api/v1/sessions/{session_id_input}/analyze"
        )
        
        if analysis_result:
            overview = analysis_result.get("overview", {})
            st.markdown("#### 📊 会话概览")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("总事件数", overview.get("total_events", 0))
            
            with col2:
                st.metric("总执行时间", f"{overview.get('total_execution_time', 0):.2f}s")
            
            with col3:
                st.metric("错误率", f"{overview.get('error_rate', 0):.1f}%")
            
            with col4:
                st.metric("成功率", f"{overview.get('success_rate', 0):.1f}%")
            
            st.markdown("---")
            
            st.markdown("#### ⚠️ 瓶颈分析")
            
            bottlenecks = analysis_result.get("bottlenecks", {})
            
            time_bottlenecks = bottlenecks.get("time_bottlenecks", [])
            if time_bottlenecks:
                st.markdown("**时间瓶颈:**")
                for bn in time_bottlenecks:
                    severity = "🔴" if bn.get("severity") == "high" else "🟡"
                    st.markdown(f"{severity} **{bn.get('node_name')}**: 平均 {bn.get('avg_execution_time', 0):.3f}s")
            
            error_bottlenecks = bottlenecks.get("error_bottlenecks", [])
            if error_bottlenecks:
                st.markdown("**错误瓶颈:**")
                for bn in error_bottlenecks:
                    severity = "🔴" if bn.get("severity") == "high" else "🟡"
                    st.markdown(f"{severity} **{bn.get('node_name')}**: 错误率 {bn.get('error_rate', 0):.1f}%")
            
            token_bottlenecks = bottlenecks.get("token_bottlenecks", [])
            if token_bottlenecks:
                st.markdown("**Token 瓶颈:**")
                for bn in token_bottlenecks:
                    severity = "🔴" if bn.get("severity") == "high" else "🟡"
                    st.markdown(f"{severity} **{bn.get('node_name')}**: 平均 {bn.get('avg_tokens', 0)} tokens")
            
            st.markdown("---")
            
            recommendations = analysis_result.get("recommendations", [])
            if recommendations:
                st.markdown("#### 💡 优化建议")
                
                for rec in recommendations:
                    priority = rec.get("priority", "medium")
                    priority_icon = "🔴" if priority == "high" else "🟡" if priority == "medium" else "🟢"
                    
                    with st.expander(
                        f"{priority_icon} [{rec.get('category')}] {rec.get('issue')}",
                        expanded=priority == "high"
                    ):
                        st.markdown(f"**建议:** {rec.get('recommendation')}")


def main():
    options = render_sidebar()
    
    page = st.sidebar.radio(
        "导航",
        ["🔍 查询", "📜 历史", "📊 监控", "🔬 分析"],
        label_visibility="collapsed",
    )
    
    if page == "🔍 查询":
        render_query_page(options)
    elif page == "📜 历史":
        render_history_page()
    elif page == "📊 监控":
        render_monitor_page()
    elif page == "🔬 分析":
        render_analysis_page()


if __name__ == "__main__":
    main()
