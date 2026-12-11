from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


def test_api_key_is_required_when_set(monkeypatch):
    monkeypatch.setattr(settings, "api_key", "secret")
    with TestClient(app) as client:
        assert client.get("/documents/nope").status_code == 401
        assert client.get("/documents/nope", headers={"X-API-Key": "wrong"}).status_code == 401
        assert client.get("/documents/nope", headers={"X-API-Key": "secret"}).status_code == 404
