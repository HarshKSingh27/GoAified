"""Phase 1 tests: Health endpoint and configuration."""

from fastapi.testclient import TestClient
from app.main import app
from app.core.config import get_settings


client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    """GET /api/health returns 200 OK with expected fields."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "HR/IT Helpdesk AI Agent"
    assert "timestamp" in data


def test_settings_defaults_and_cors() -> None:
    """Settings parse CORS origins and enforce threshold bounds."""
    settings = get_settings()
    assert len(settings.cors_origins_list) >= 1
    assert 0.0 <= settings.rag_similarity_threshold <= 1.0
