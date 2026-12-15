from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID

from fastapi.testclient import TestClient

import app.main as main
from app.core.config import Settings
from app.main import create_app
from app.services.chat import ChatService


def test_health_check(monkeypatch) -> None:
    graph = SimpleNamespace(checkpointer=object())
    monkeypatch.setattr(main, "create_agent_runtime", lambda: graph)

    with TestClient(create_app()) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["service"] == "LeadIntel AI"
    assert data["version"] == "0.1.0"


def test_lifespan_configures_and_cleans_up_chat_service(monkeypatch) -> None:
    settings = Settings(
        _env_file=None,
        business_id=UUID("11111111-1111-4111-8111-111111111111"),
        minimum_budget=Decimal("7500000"),
        business_currency="USD",
        supported_locations=["Boston"],
        maximum_timeline_days=45,
    )
    graph = SimpleNamespace(checkpointer=object())
    monkeypatch.setattr(main, "settings", settings)
    monkeypatch.setattr(main, "create_agent_runtime", lambda: graph)
    application = create_app()

    with TestClient(application):
        service = application.state.chat_service
        assert isinstance(service, ChatService)
        assert application.state.agent_graph is graph
        assert service.graph is graph
        assert service.business_id == settings.business_id
        assert service.rules.minimum_budget == Decimal("7500000")
        assert service.rules.currency == "USD"
        assert service.rules.supported_locations == ["Boston"]
        assert service.rules.maximum_timeline_days == 45

    assert not hasattr(application.state, "chat_service")
    assert not hasattr(application.state, "agent_graph")
