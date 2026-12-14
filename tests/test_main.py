import pytest
from fastapi.testclient import TestClient
import main

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "test-key")
    main.request_history.clear()
    main.RATE_LIMIT = 5
    return TestClient(main.app)

def test_health(client):
    assert client.get("/health").status_code == 200

def test_authentication(client):
    response = client.post("/ask", json={"question": "Hello AI"})
    assert response.status_code == 401

def test_primary_model(client, monkeypatch):
    async def fake_model(question, model):
        return "Primary response"
    monkeypatch.setattr(main, "call_model", fake_model)
    response = client.post(
        "/ask",
        headers={"X-API-Key": "test-key"},
        json={"question": "Hello AI"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "success"

def test_fallback(client, monkeypatch):
    async def fake_model(question, model):
        if model == main.PRIMARY_MODEL:
            raise RuntimeError("Primary unavailable")
        return "Fallback response"
    monkeypatch.setattr(main, "call_model", fake_model)
    response = client.post(
        "/ask",
        headers={"X-API-Key": "test-key"},
        json={"question": "Hello AI"}
    )
    assert response.json()["status"] == "fallback"

def test_graceful_degradation(client, monkeypatch):
    async def fake_model(question, model):
        raise RuntimeError("Model unavailable")
    monkeypatch.setattr(main, "call_model", fake_model)
    response = client.post(
        "/ask",
        headers={"X-API-Key": "test-key"},
        json={"question": "Hello AI"}
    )
    assert response.json()["status"] == "degraded"

def test_rate_limit(client, monkeypatch):
    async def fake_model(question, model):
        return "OK"
    monkeypatch.setattr(main, "call_model", fake_model)
    monkeypatch.setattr(main, "RATE_LIMIT", 1)
    headers = {"X-API-Key": "test-key"}
    client.post("/ask", headers=headers, json={"question": "First"})
    response = client.post("/ask", headers=headers, json={"question": "Second"})
    assert response.status_code == 429
