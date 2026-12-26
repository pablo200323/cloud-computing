from fastapi.testclient import TestClient

from app.main import app, settings


def test_health_is_ok_when_the_database_responds():
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"estado": "ok"}


def test_health_is_503_when_there_is_no_database(monkeypatch):
    # Nothing listens on port 1, so the connection is refused
    monkeypatch.setattr(
        settings,
        "database_url",
        "postgresql://user:pass@localhost:1/notificaciones",
    )

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["error"]["codigo"] == "BD_NO_DISPONIBLE"
