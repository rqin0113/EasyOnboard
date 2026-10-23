from fastapi.testclient import TestClient
from app.main import app
from app.data import load_documents
from app.retrieval import retrieve
from app.workflows import SESSIONS

client = TestClient(app)

def test_health_tools_and_document_citations():
    assert client.get("/api/health").json()["status"] == "ok"
    assert len(client.get("/api/tools").json()) == 3
    response = client.post("/api/chat", json={"question": "How do I set up LoadRunner?"})
    body = response.json()
    assert response.status_code == 200
    assert body["citations"]
    assert all(citation["document_id"].startswith("lr-") for citation in body["citations"])
    assert body["citations"][0]["document_id"] in {doc["id"] for doc in load_documents()}
    assert client.get(f"/api/documents/{body['citations'][0]['document_id']}").status_code == 200

def test_abstains_for_unrelated_question():
    body = client.post("/api/chat", json={"question": "Tell me private employee passwords"}).json()
    assert body["abstained"] is True
    assert body["citations"] == []

def test_flags_conflicting_documentation():
    body = client.post("/api/chat", json={"question": "Which sandbox endpoint is definitely correct according to every document?"}).json()
    assert body["uncertain"] is True
    assert "conflict" in body["answer"].lower()
    assert "uncertain-conflict" in {citation["document_id"] for citation in body["citations"]}

def test_validation_and_not_found_responses():
    assert client.post("/api/chat", json={"question": "x"}).status_code == 422
    assert client.get("/api/tools/not-a-tool").status_code == 404
    assert client.patch("/api/onboarding/not-a-step", json={"completed": True}).status_code == 404
    assert client.patch("/api/onboarding/lr-install", json={"completed": "yes"}).status_code == 422

def test_onboarding_persists_and_can_be_reverted():
    endpoint = "/api/onboarding/lr-install"
    assert client.patch(endpoint, json={"completed": True}).json()["completed"] is True
    assert next(item for item in client.get("/api/onboarding").json()["items"] if item["id"] == "lr-install")["completed"]
    client.patch(endpoint, json={"completed": False})

def test_workflow_progresses_and_escalates_boundedly():
    result = client.post("/api/troubleshooting/start", json={"message": "Can't connect to test environment"}).json()
    session_id = result["session_id"]
    assert result["status"] == "active" and "VPN" in result["message"]
    first = client.post(f"/api/troubleshooting/{session_id}/message", json={"message": "Yes, VPN is connected"}).json()
    assert first["step"] == 1
    second = client.post(f"/api/troubleshooting/{session_id}/message", json={"message": "Still failing"}).json()
    assert second["status"] == "escalated"
    assert second["escalated"] is True
    assert second["step"] <= second["max_steps"]
    assert client.post("/api/troubleshooting/missing/message", json={"message": "No"}).status_code == 404
    SESSIONS.pop(session_id, None)

def test_access_request_is_draft_only_and_validated():
    response = client.post("/api/access-requests/draft", json={
        "tool_id": "loadrunner", "environment": "Sandbox Alpha", "problem_summary": "Controller unavailable",
        "error_message": "Timeout", "steps_attempted": ["VPN checked"], "requested_access": "Performance-Tester"
    })
    assert response.status_code == 200
    assert response.json()["submitted"] is False
    assert "Fictional Performance Enablement queue" in response.json()["draft"]
    assert client.post("/api/access-requests/draft", json={"tool_id": "bad"}).status_code == 422

def test_hybrid_retrieval_returns_relevant_doc():
    result = retrieve("LoadRunner controller unavailable connection troubleshooting", load_documents())
    assert result
    assert result[0]["id"] == "lr-troubleshoot"
