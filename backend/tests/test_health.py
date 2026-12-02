from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_liveness_returns_ok() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_database_health_does_not_expose_connection_details_when_unconfigured(monkeypatch) -> None:
    from app.api import health

    monkeypatch.setattr(health, "engine", None)
    response = client.get("/api/v1/health/database")
    assert response.status_code == 200
    assert response.json() == {"status": "not_configured", "database": "neon_postgresql"}
