from fastapi.testclient import TestClient

from app.main import create_app


def test_health_check() -> None:

    with TestClient(create_app()) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["service"] == "LeadIntel AI"
    assert data["version"] == "0.1.0"
