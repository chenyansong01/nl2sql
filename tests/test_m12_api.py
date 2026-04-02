"""
M12 API Test Suite
Comprehensive tests for FastAPI backend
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
from httpx import AsyncClient, ASGITransport
import asyncio

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from api.main import app, get_trace_manager, query_history, session_info, active_queries
from api.models import (
    QueryRequest,
    QueryResponse,
    QueryStatus,
    QueryStatusEnum,
    SessionInfo,
    HealthResponse,
    ErrorResponse,
)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def mock_trace_manager():
    manager = MagicMock()
    manager.set_current_session = MagicMock()
    manager.get_session_summary = MagicMock(return_value={
        "session_id": "test_session",
        "total_events": 5,
        "start_time": "2024-01-01T00:00:00",
        "end_time": "2024-01-01T00:01:00",
        "total_execution_time": 1.5,
        "total_tokens_used": 500,
        "error_count": 0,
        "success_rate": 100.0,
        "nodes_involved": ["parse_intent", "generate_sql"],
        "node_count": 2,
    })
    manager.get_traces_by_session = MagicMock(return_value=[])
    manager.get_all_sessions = MagicMock(return_value=["test_session"])
    return manager


class TestHealthEndpoint:
    def test_health_check_returns_healthy(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data
        assert "components" in data


class TestQueryEndpoints:
    def test_create_query_success(self, client, mock_trace_manager):
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            with patch("graphs.base_graph.build_graph") as mock_build_graph:
                mock_graph = MagicMock()
                mock_graph.invoke = MagicMock(return_value={
                    "question": "测试问题",
                    "candidate_sql": "SELECT * FROM test",
                    "validation": {"ok": True, "errors": []},
                    "execution": {"ok": True, "rows": [], "row_count": 0},
                    "answer": {"conclusion": "测试回答"},
                    "evaluation": {"score": 0.9},
                    "tokens_used": 100,
                })
                mock_build_graph.return_value = mock_graph
                
                response = client.post(
                    "/api/v1/query",
                    json={
                        "question": "测试问题",
                        "session_id": "test_session_001",
                        "enable_rag": True,
                        "enable_dialog": False,
                        "enable_join": True,
                    }
                )
                
                assert response.status_code == 200
                data = response.json()
                assert "session_id" in data
                assert "trace_id" in data
                assert data["question"] == "测试问题"
                assert data["status"] == QueryStatusEnum.COMPLETED.value
    
    def test_create_query_with_empty_question_fails(self, client):
        response = client.post(
            "/api/v1/query",
            json={
                "question": "",
                "session_id": "test_session",
            }
        )
        assert response.status_code == 422
    
    def test_create_query_with_long_question_fails(self, client):
        long_question = "a" * 2001
        response = client.post(
            "/api/v1/query",
            json={
                "question": long_question,
                "session_id": "test_session",
            }
        )
        assert response.status_code == 422
    
    def test_get_query_status_not_found(self, client):
        response = client.get("/api/v1/query/status/nonexistent_session")
        assert response.status_code == 404
    
    def test_get_query_result_not_found(self, client):
        response = client.get("/api/v1/query/result/nonexistent_session")
        assert response.status_code == 404


class TestSessionEndpoints:
    def test_list_sessions_empty(self, client):
        session_info.clear()
        response = client.get("/api/v1/sessions")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_list_sessions_with_data(self, client):
        session_info["test_session_001"] = SessionInfo(
            session_id="test_session_001",
            created_at="2024-01-01T00:00:00",
            last_activity="2024-01-01T00:01:00",
            query_count=1,
        )
        
        response = client.get("/api/v1/sessions")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
    
    def test_get_session_not_found(self, client):
        response = client.get("/api/v1/sessions/nonexistent_session")
        assert response.status_code == 404
    
    def test_get_session_history_empty(self, client):
        query_history.pop("test_session_empty", None)
        response = client.get("/api/v1/sessions/test_session_empty/history")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestObservabilityEndpoints:
    def test_get_performance_metrics(self, client, mock_trace_manager):
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            response = client.get("/api/v1/observability/performance")
            assert response.status_code == 200
            data = response.json()
            assert "total_queries" in data
            assert "success_rate" in data
            assert "avg_execution_time_ms" in data
    
    def test_analyze_error_patterns(self, client, mock_trace_manager):
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            with patch("api.main.LogAnalyzer") as mock_analyzer_class:
                mock_analyzer = MagicMock()
                mock_analyzer.analyze_error_patterns = MagicMock(return_value={
                    "has_errors": False,
                    "message": "No errors found"
                })
                mock_analyzer_class.return_value = mock_analyzer
                
                response = client.get("/api/v1/observability/errors")
                assert response.status_code == 200
                data = response.json()
                assert "has_errors" in data
    
    def test_replay_session_not_found(self, client, mock_trace_manager):
        mock_trace_manager.replay_session = MagicMock(return_value=[])
        
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            response = client.post("/api/v1/observability/replay/nonexistent_session")
            assert response.status_code == 200
    
    def test_export_session_not_found(self, client, mock_trace_manager):
        mock_trace_manager.get_traces_by_session = MagicMock(return_value=[])
        
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            response = client.get("/api/v1/observability/export/nonexistent_session")
            assert response.status_code == 404


class TestErrorHandling:
    def test_404_error_returns_json(self, client):
        response = client.get("/nonexistent_endpoint")
        assert response.status_code == 404
    
    def test_validation_error_returns_json(self, client):
        response = client.post(
            "/api/v1/query",
            json={"invalid_field": "value"}
        )
        assert response.status_code == 422


class TestModels:
    def test_query_request_validation(self):
        request = QueryRequest(
            question="测试问题",
            session_id="test_session",
            enable_rag=True,
            enable_dialog=False,
            enable_join=True,
        )
        assert request.question == "测试问题"
        assert request.enable_rag is True
    
    def test_query_request_defaults(self):
        request = QueryRequest(question="测试问题")
        assert request.enable_rag is True
        assert request.enable_dialog is False
        assert request.enable_join is True
    
    def test_query_response_model(self):
        response = QueryResponse(
            session_id="test_session",
            trace_id="test_trace",
            question="测试问题",
            sql="SELECT * FROM test",
            status=QueryStatusEnum.COMPLETED,
        )
        assert response.session_id == "test_session"
        assert response.status == QueryStatusEnum.COMPLETED
    
    def test_health_response_model(self):
        response = HealthResponse(
            status="healthy",
            version="1.0.0",
            components={"api": "ok"}
        )
        assert response.status == "healthy"
        assert "api" in response.components
    
    def test_error_response_model(self):
        response = ErrorResponse(
            error="TestError",
            message="测试错误信息",
            detail="详细错误信息",
        )
        assert response.error == "TestError"
        assert response.message == "测试错误信息"


class TestIntegration:
    def test_full_query_flow(self, client, mock_trace_manager):
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            with patch("graphs.base_graph.build_graph") as mock_build_graph:
                mock_graph = MagicMock()
                mock_graph.invoke = MagicMock(return_value={
                    "question": "完整流程测试",
                    "candidate_sql": "SELECT 1",
                    "validation": {"ok": True},
                    "execution": {"ok": True, "rows": [{"1": 1}], "row_count": 1},
                    "answer": {"conclusion": "结果"},
                    "evaluation": {"score": 1.0},
                    "tokens_used": 80,
                })
                mock_build_graph.return_value = mock_graph
                
                response = client.post(
                    "/api/v1/query",
                    json={
                        "question": "完整流程测试",
                        "enable_rag": True,
                    }
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["status"] == QueryStatusEnum.COMPLETED.value
                
                session_id = data["session_id"]
                
                history_response = client.get(f"/api/v1/sessions/{session_id}/history")
                assert history_response.status_code == 200


@pytest.mark.asyncio
class TestAsyncEndpoints:
    async def test_async_query_flow(self, mock_trace_manager):
        from api.main import app
        
        with patch("api.main.get_trace_manager", return_value=mock_trace_manager):
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as ac:
                response = await ac.get("/health")
                assert response.status_code == 200


def run_tests():
    pytest.main([__file__, "-v", "--tb=short"])


if __name__ == "__main__":
    run_tests()
