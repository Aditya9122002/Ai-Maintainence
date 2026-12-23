import pytest
from fastapi.testclient import TestClient

from maintenance_agent import api
from maintenance_agent.llm import LLMError
from maintenance_agent.versions import Result

ENGINEER, APPROVER = {"X-API-Key": "test-engineer"}, {"X-API-Key": "test-approver"}
DRAFT = {"equipment_id": "CH6", "problem": "low flow", "action": "check the pump"}


@pytest.fixture
def client(conn, monkeypatch):
    monkeypatch.setenv("API_KEYS", "ravi:engineer:test-engineer,meera:approver:test-approver")
    api._recent.clear()
    api.app.dependency_overrides[api.database] = lambda: conn
    api.app.dependency_overrides[api.get_agent] = lambda: (
        lambda q: Result("the pump", True, ["records"])
    )
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_a_wrong_key_is_refused(client):
    assert (
        client.post("/ask", json={"question": "Why?"}, headers={"X-API-Key": "x"}).status_code
        == 401
    )


def test_ask_returns_sources_and_is_audited(client, conn):
    body = client.post("/ask", json={"question": "Why?"}, headers=ENGINEER).json()
    assert (body["answer"], body["sources"]) == ("the pump", ["records"])
    query = "SELECT actor, event FROM audit_log ORDER BY id DESC LIMIT 1"
    assert conn.execute(query).fetchone() == ("ravi", "question")


def test_a_broken_model_becomes_a_refusal(client):
    def broken(_):
        raise LLMError("timeout")

    api.app.dependency_overrides[api.get_agent] = lambda: broken
    response = client.post("/ask", json={"question": "Why?"}, headers=ENGINEER)
    assert response.status_code == 200
    assert response.json()["enough_evidence"] is False


def test_draft_and_approval(client):
    draft_id = client.post("/drafts", json=DRAFT, headers=ENGINEER).json()["draft_id"]
    url, yes = f"/drafts/{draft_id}/decision", {"approve": True}
    assert client.post(url, json=yes, headers=ENGINEER).status_code == 403
    assert client.post(url, json=yes, headers=APPROVER).json()["status"] == "approved"
    assert client.post(url, json=yes, headers=APPROVER).status_code == 409


def test_rate_limit(client):
    codes = [client.get("/drafts", headers=ENGINEER).status_code for _ in range(api.RATE_LIMIT + 1)]
    assert codes[-2:] == [200, 429]


def test_the_page_loads_without_a_key_but_its_data_does_not(client):
    assert "Maintenance" in client.get("/").text
    assert client.get("/app.js").status_code == 200
    assert client.get("/equipment", headers={"X-API-Key": "x"}).status_code == 401


def test_me_and_equipment(client):
    assert client.get("/me", headers=APPROVER).json() == {"name": "meera", "role": "approver"}
    assert {"id": "CH6", "name": "Chiller 6"} in client.get("/equipment", headers=ENGINEER).json()
