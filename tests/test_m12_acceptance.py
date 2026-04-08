"""
M12 Acceptance Test
验证 M12 Web API 和 UI 接口的完整功能
"""
import sys
import os
import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, Any
from unittest.mock import Mock, patch, MagicMock

import pytest
from fastapi.testclient import TestClient

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


class TestM12Acceptance:
    """M12 验收测试套件"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        from api.main import app, query_history, session_info, active_queries
        
        self.client = TestClient(app)
        self.app = app
        
        query_history.clear()
        session_info.clear()
        active_queries.clear()
    
    def test_01_health_endpoint(self):
        """测试健康检查端点"""
        response = self.client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data
        assert "components" in data
        
        print("✅ 健康检查端点正常")
    
    def test_02_api_documentation(self):
        """测试 API 文档端点"""
        docs_response = self.client.get("/docs")
        assert docs_response.status_code == 200
        
        redoc_response = self.client.get("/redoc")
        assert redoc_response.status_code == 200
        
        openapi_response = self.client.get("/openapi.json")
        assert openapi_response.status_code == 200
        
        openapi_spec = openapi_response.json()
        assert "openapi" in openapi_spec
        assert "paths" in openapi_spec
        
        print("✅ API 文档端点正常")
    
    def test_03_query_request_validation(self):
        """测试查询请求验证"""
        response = self.client.post(
            "/api/v1/query",
            json={"question": ""}
        )
        assert response.status_code == 422
        
        response = self.client.post(
            "/api/v1/query",
            json={"question": "a" * 2001}
        )
        assert response.status_code == 422
        
        response = self.client.post(
            "/api/v1/query",
            json={}
        )
        assert response.status_code == 422
        
        print("✅ 请求验证正常")
    
    def test_04_query_endpoint_success(self):
        """测试查询端点成功场景"""
        mock_trace_manager = MagicMock()
        mock_trace_manager.set_current_session = MagicMock()
        mock_trace_manager.get_session_summary = MagicMock(return_value={
            "session_id": "test",
            "total_events": 1,
            "total_execution_time": 0.1,
            "total_tokens_used": 100,
            "error_count": 0,
            "success_rate": 100.0,
            "nodes_involved": [],
            "node_count": 0,
        })
        
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            with patch("graphs.base_graph.build_graph") as mock_build_graph:
                mock_graph = MagicMock()
                mock_graph.invoke = MagicMock(return_value={
                    "question": "测试查询",
                    "candidate_sql": "SELECT * FROM test",
                    "validation": {"ok": True, "errors": []},
                    "execution": {"ok": True, "rows": [], "row_count": 0},
                    "answer": {"conclusion": "查询完成"},
                    "evaluation": {"score": 0.95},
                    "tokens_used": 100,
                })
                mock_build_graph.return_value = mock_graph
                
                response = self.client.post(
                    "/api/v1/query",
                    json={
                        "question": "测试查询",
                        "session_id": "test_session_001",
                        "enable_rag": True,
                        "enable_dialog": False,
                        "enable_join": True,
                    }
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["status"] == "completed"
                assert data["sql"] == "SELECT * FROM test"
                assert data["session_id"] == "test_session_001"
                assert "trace_id" in data
                assert "execution_time_ms" in data
        
        print("✅ 查询端点正常")
    
    def test_05_session_management(self):
        """测试会话管理"""
        from api.main import session_info
        from api.models import SessionInfo
        
        session_info["test_session"] = SessionInfo(
            session_id="test_session",
            created_at="2024-01-01T00:00:00",
            last_activity="2024-01-01T00:01:00",
            query_count=3,
        )
        
        response = self.client.get("/api/v1/sessions")
        assert response.status_code == 200
        sessions = response.json()
        assert isinstance(sessions, list)
        
        response = self.client.get("/api/v1/sessions/test_session")
        assert response.status_code == 200
        session = response.json()
        assert session["session_id"] == "test_session"
        assert session["query_count"] == 3
        
        response = self.client.get("/api/v1/sessions/nonexistent")
        assert response.status_code == 404
        
        print("✅ 会话管理正常")
    
    def test_06_query_history(self):
        """测试查询历史"""
        from api.main import query_history
        from api.models import QueryHistoryItem
        
        query_history["history_session"] = [
            QueryHistoryItem(
                session_id="history_session",
                trace_id="trace_001",
                question="历史查询1",
                sql="SELECT 1",
                status="completed",
                execution_time_ms=100.0,
                timestamp="2024-01-01T00:00:00",
            )
        ]
        
        response = self.client.get("/api/v1/sessions/history_session/history")
        assert response.status_code == 200
        history = response.json()
        assert len(history) == 1
        assert history[0]["question"] == "历史查询1"
        
        print("✅ 查询历史正常")
    
    def test_07_observability_integration(self):
        """测试 M11 可观测性集成"""
        mock_trace_manager = MagicMock()
        mock_trace_manager.get_all_sessions = MagicMock(return_value=["session_1", "session_2"])
        mock_trace_manager.get_session_summary = MagicMock(return_value={
            "session_id": "session_1",
            "total_events": 5,
            "total_execution_time": 1.0,
            "total_tokens_used": 200,
            "error_count": 0,
            "success_rate": 100.0,
            "nodes_involved": ["node1", "node2"],
            "node_count": 2,
        })
        mock_trace_manager.get_traces_by_session = MagicMock(return_value=[])
        
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            response = self.client.get("/api/v1/observability/performance")
            assert response.status_code == 200
            metrics = response.json()
            assert "total_queries" in metrics
            assert "success_rate" in metrics
            
            with patch("api.main.LogAnalyzer") as mock_analyzer_class:
                mock_analyzer = MagicMock()
                mock_analyzer.analyze_error_patterns = MagicMock(return_value={
                    "has_errors": False,
                    "total_errors": 0,
                })
                mock_analyzer_class.return_value = mock_analyzer
                
                response = self.client.get("/api/v1/observability/errors")
                assert response.status_code == 200
        
        print("✅ M11 可观测性集成正常")
    
    def test_08_trace_id_support(self):
        """测试 TraceID 支持"""
        mock_trace_manager = MagicMock()
        mock_trace_manager.set_current_session = MagicMock()
        mock_trace_manager.get_session_summary = MagicMock(return_value={
            "session_id": "trace_test",
            "total_events": 1,
            "total_execution_time": 0.1,
            "total_tokens_used": 50,
            "error_count": 0,
            "success_rate": 100.0,
            "nodes_involved": [],
            "node_count": 0,
        })
        
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            with patch("graphs.base_graph.build_graph") as mock_build_graph:
                mock_graph = MagicMock()
                mock_graph.invoke = MagicMock(return_value={
                    "question": "TraceID测试",
                    "candidate_sql": "SELECT 1",
                    "tokens_used": 50,
                })
                mock_build_graph.return_value = mock_graph
                
                response = self.client.post(
                    "/api/v1/query",
                    json={"question": "TraceID测试"}
                )
                
                assert response.status_code == 200
                data = response.json()
                assert "trace_id" in data
                assert data["trace_id"] is not None
                
                trace_id = data["trace_id"]
                try:
                    uuid.UUID(trace_id)
                    is_valid_uuid = True
                except ValueError:
                    is_valid_uuid = False
                
                assert is_valid_uuid, "TraceID 应该是有效的 UUID"
        
        print("✅ TraceID 支持正常")
    
    def test_09_error_handling(self):
        """测试错误处理"""
        response = self.client.get("/api/v1/sessions/nonexistent_session")
        assert response.status_code == 404
        error_data = response.json()
        assert "error" in error_data or "detail" in error_data
        
        response = self.client.get("/api/v1/query/status/nonexistent")
        assert response.status_code == 404
        
        print("✅ 错误处理正常")
    
    def test_10_cors_headers(self):
        """测试 CORS 配置"""
        response = self.client.options(
            "/api/v1/query",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            }
        )
        
        assert response.status_code == 200
        
        print("✅ CORS 配置正常")
    
    def test_11_response_models(self):
        """测试响应模型"""
        from api.models import (
            QueryRequest,
            QueryResponse,
            QueryStatus,
            SessionInfo,
            HealthResponse,
            ErrorResponse,
            QueryHistoryItem,
            PerformanceMetrics,
        )
        
        request = QueryRequest(question="测试")
        assert request.question == "测试"
        assert request.enable_rag is True
        
        response = QueryResponse(
            session_id="test",
            trace_id="trace",
            question="测试",
            status="completed",
        )
        assert response.session_id == "test"
        
        health = HealthResponse(status="healthy", version="1.0.0")
        assert health.status == "healthy"
        
        error = ErrorResponse(error="TestError", message="测试错误")
        assert error.error == "TestError"
        
        print("✅ 响应模型正常")
    
    def test_12_full_integration_flow(self):
        """测试完整集成流程"""
        mock_trace_manager = MagicMock()
        mock_trace_manager.set_current_session = MagicMock()
        mock_trace_manager.get_session_summary = MagicMock(return_value={
            "session_id": "integration_test",
            "total_events": 3,
            "total_execution_time": 0.5,
            "total_tokens_used": 150,
            "error_count": 0,
            "success_rate": 100.0,
            "nodes_involved": ["parse", "generate", "execute"],
            "node_count": 3,
        })
        mock_trace_manager.get_traces_by_session = MagicMock(return_value=[])
        mock_trace_manager.get_all_sessions = MagicMock(return_value=["integration_test"])
        
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            with patch("graphs.base_graph.build_graph") as mock_build_graph:
                mock_graph = MagicMock()
                mock_graph.invoke = MagicMock(return_value={
                    "question": "集成测试查询",
                    "candidate_sql": "SELECT * FROM integration_test",
                    "validation": {"ok": True},
                    "execution": {"ok": True, "rows": [], "row_count": 0},
                    "answer": {"conclusion": "集成测试完成"},
                    "evaluation": {"overall_score": 0.95},
                    "tokens_used": 150,
                })
                mock_build_graph.return_value = mock_graph
                
                response = self.client.post(
                    "/api/v1/query",
                    json={
                        "question": "集成测试查询",
                        "session_id": "integration_test_session",
                    }
                )
                
                assert response.status_code == 200
                query_result = response.json()
                assert query_result["status"] == "completed"
                
                session_id = query_result["session_id"]
                
                history_response = self.client.get(f"/api/v1/sessions/{session_id}/history")
                assert history_response.status_code == 200
                
                with patch("api.main.LogAnalyzer") as mock_analyzer_class:
                    mock_analyzer = MagicMock()
                    mock_analyzer.analyze_session = MagicMock(return_value={
                        "session_id": session_id,
                        "overview": {"total_events": 3},
                        "performance_metrics": {},
                        "error_analysis": {},
                        "bottlenecks": {},
                        "recommendations": [],
                    })
                    mock_analyzer_class.return_value = mock_analyzer
                    
                    analyze_response = self.client.get(f"/api/v1/sessions/{session_id}/analyze")
                    assert analyze_response.status_code == 200
        
        print("✅ 完整集成流程正常")


def run_acceptance_tests():
    """运行验收测试"""
    print("\n" + "=" * 70)
    print("M12 Web API 和 UI 接口验收测试")
    print("=" * 70 + "\n")
    
    pytest.main([__file__, "-v", "--tb=short", "-s"])
    
    print("\n" + "=" * 70)
    print("M12 验收测试完成!")
    print("=" * 70)


if __name__ == "__main__":
    run_acceptance_tests()
