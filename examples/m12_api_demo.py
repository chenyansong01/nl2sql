"""
M12 Web API 使用示例
演示如何通过 API 与 NL2SQL 系统交互
"""
import sys
import os
import json
import time
import uuid
from pathlib import Path

import requests

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

API_BASE_URL = os.getenv("NL2SQL_API_URL", "http://localhost:8000")


def check_api_health():
    """检查 API 健康状态"""
    print("\n=== 检查 API 健康状态 ===")
    
    response = requests.get(f"{API_BASE_URL}/health")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ API 状态: {data['status']}")
        print(f"   版本: {data['version']}")
        print(f"   组件: {data['components']}")
        return True
    else:
        print(f"❌ API 不可用: {response.status_code}")
        return False


def create_query(question: str, session_id: str = None, **options):
    """创建查询请求"""
    print(f"\n=== 创建查询 ===")
    print(f"问题: {question}")
    
    payload = {
        "question": question,
        "session_id": session_id or str(uuid.uuid4())[:8],
        "enable_rag": options.get("enable_rag", True),
        "enable_dialog": options.get("enable_dialog", False),
        "enable_join": options.get("enable_join", True),
    }
    
    response = requests.post(
        f"{API_BASE_URL}/api/v1/query",
        json=payload
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 查询成功")
        print(f"   会话 ID: {data['session_id']}")
        print(f"   追踪 ID: {data['trace_id']}")
        print(f"   状态: {data['status']}")
        print(f"   执行时间: {data['execution_time_ms']:.1f}ms")
        print(f"   Token 使用: {data['tokens_used']}")
        
        if data.get("sql"):
            print(f"\n   生成的 SQL:")
            print(f"   {data['sql']}")
        
        if data.get("answer"):
            print(f"\n   回答:")
            print(f"   {data['answer'].get('conclusion', 'N/A')}")
        
        return data
    else:
        print(f"❌ 查询失败: {response.status_code}")
        print(f"   错误: {response.text}")
        return None


def get_session_history(session_id: str):
    """获取会话历史"""
    print(f"\n=== 获取会话历史 ===")
    print(f"会话 ID: {session_id}")
    
    response = requests.get(
        f"{API_BASE_URL}/api/v1/sessions/{session_id}/history"
    )
    
    if response.status_code == 200:
        history = response.json()
        print(f"✅ 找到 {len(history)} 条历史记录")
        
        for i, item in enumerate(history, 1):
            status = "✅" if item["status"] == "completed" else "❌"
            print(f"\n   [{i}] {status} {item['question']}")
            if item.get("sql"):
                print(f"       SQL: {item['sql']}")
            print(f"       时间: {item['execution_time_ms']:.1f}ms")
        
        return history
    else:
        print(f"❌ 获取历史失败: {response.status_code}")
        return None


def get_session_traces(session_id: str):
    """获取会话追踪信息"""
    print(f"\n=== 获取会话追踪 ===")
    print(f"会话 ID: {session_id}")
    
    response = requests.get(
        f"{API_BASE_URL}/api/v1/sessions/{session_id}/traces"
    )
    
    if response.status_code == 200:
        traces = response.json()
        print(f"✅ 找到 {len(traces)} 条追踪记录")
        
        for trace in traces:
            status = "✅" if not trace.get("error") else "❌"
            print(f"\n   {status} [{trace['node_name']}] {trace['message']}")
            print(f"      时间: {trace['timestamp'][:19]}")
            print(f"      执行时间: {trace['execution_time']:.3f}s")
        
        return traces
    else:
        print(f"❌ 获取追踪失败: {response.status_code}")
        return None


def analyze_session(session_id: str):
    """分析会话性能"""
    print(f"\n=== 分析会话性能 ===")
    print(f"会话 ID: {session_id}")
    
    response = requests.get(
        f"{API_BASE_URL}/api/v1/sessions/{session_id}/analyze"
    )
    
    if response.status_code == 200:
        analysis = response.json()
        overview = analysis.get("overview", {})
        
        print(f"✅ 分析完成")
        print(f"   总事件数: {overview.get('total_events', 0)}")
        print(f"   总执行时间: {overview.get('total_execution_time', 0):.2f}s")
        print(f"   错误率: {overview.get('error_rate', 0):.1f}%")
        print(f"   成功率: {overview.get('success_rate', 0):.1f}%")
        
        recommendations = analysis.get("recommendations", [])
        if recommendations:
            print(f"\n   💡 优化建议:")
            for rec in recommendations:
                print(f"      [{rec['priority']}] {rec['issue']}")
                print(f"         建议: {rec['recommendation']}")
        
        return analysis
    else:
        print(f"❌ 分析失败: {response.status_code}")
        return None


def get_performance_metrics():
    """获取性能指标"""
    print(f"\n=== 获取性能指标 ===")
    
    response = requests.get(
        f"{API_BASE_URL}/api/v1/observability/performance"
    )
    
    if response.status_code == 200:
        metrics = response.json()
        print(f"✅ 性能指标")
        print(f"   总查询数: {metrics['total_queries']}")
        print(f"   成功率: {metrics['success_rate']:.1f}%")
        print(f"   平均执行时间: {metrics['avg_execution_time_ms']:.1f}ms")
        print(f"   平均 Token: {metrics['avg_tokens_per_query']:.1f}")
        
        return metrics
    else:
        print(f"❌ 获取指标失败: {response.status_code}")
        return None


def list_sessions(limit: int = 10):
    """列出所有会话"""
    print(f"\n=== 列出会话 ===")
    
    response = requests.get(
        f"{API_BASE_URL}/api/v1/sessions",
        params={"limit": limit}
    )
    
    if response.status_code == 200:
        sessions = response.json()
        print(f"✅ 找到 {len(sessions)} 个会话")
        
        for session in sessions:
            print(f"\n   会话: {session['session_id']}")
            print(f"   查询次数: {session['query_count']}")
            print(f"   最后活动: {session['last_activity'][:19]}")
        
        return sessions
    else:
        print(f"❌ 获取会话列表失败: {response.status_code}")
        return None


def export_session(session_id: str):
    """导出会话数据"""
    print(f"\n=== 导出会话数据 ===")
    print(f"会话 ID: {session_id}")
    
    response = requests.get(
        f"{API_BASE_URL}/api/v1/observability/export/{session_id}"
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 导出成功")
        print(f"   总事件数: {data['total_events']}")
        print(f"   导出时间: {data['export_time']}")
        
        output_file = f"logs/exported_session_{session_id}.json"
        os.makedirs("logs", exist_ok=True)
        
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"   保存到: {output_file}")
        
        return data
    else:
        print(f"❌ 导出失败: {response.status_code}")
        return None


def run_demo():
    """运行完整演示"""
    print("\n" + "=" * 60)
    print("M12 Web API 使用示例")
    print("=" * 60)
    
    if not check_api_health():
        print("\n❌ API 服务不可用，请先启动 API 服务:")
        print("   python scripts/start_api.sh")
        print("   或")
        print("   python -m uvicorn api.main:app --reload")
        return
    
    test_questions = [
        "查询所有客户的信息",
        "统计每个员工的销售总额",
        "找出销售额最高的前5个产品",
    ]
    
    session_ids = []
    
    for question in test_questions:
        result = create_query(question)
        if result:
            session_ids.append(result["session_id"])
        time.sleep(0.5)
    
    if session_ids:
        first_session = session_ids[0]
        
        get_session_history(first_session)
        
        get_session_traces(first_session)
        
        analyze_session(first_session)
        
        export_session(first_session)
    
    get_performance_metrics()
    
    list_sessions()
    
    print("\n" + "=" * 60)
    print("演示完成!")
    print("=" * 60)


if __name__ == "__main__":
    run_demo()
