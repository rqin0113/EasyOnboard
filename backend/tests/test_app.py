import pytest
from fastapi.testclient import TestClient
from langchain_core.runnables import RunnableLambda
from app import llm
from app.main import app
from app.data import load_documents
from app.retrieval import HybridRetriever, retrieve
from app.workflows import reset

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
    reset(session_id)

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


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Tests never call OpenAI unless they install a fake chain."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(llm, "_chain", None)


def fake_llm(monkeypatch, reply):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    seen = {}
    def run(inputs):
        seen.update(inputs)
        if isinstance(reply, Exception):
            raise reply
        return reply
    monkeypatch.setattr(llm, "_get_chain", lambda: RunnableLambda(run))
    return seen

def test_offline_mode_is_extractive_with_numbered_citations():
    body = client.post("/api/chat", json={"question": "How do I set up LoadRunner?"}).json()
    assert body["mode"] == "extractive" and body["demo_mode"] is True
    assert [c["index"] for c in body["citations"]] == [1, 2, 3]
    assert "[1]" in body["answer"]

def test_openai_answer_is_grounded_in_retrieved_context(monkeypatch):
    seen = fake_llm(monkeypatch, "Install the signed sample package [1]. Select Sandbox [1][9].")
    body = client.post("/api/chat", json={"question": "How do I set up LoadRunner?"}).json()
    assert body["mode"] == "openai" and body["abstained"] is False
    assert "[1] LoadRunner" in seen["context"] and seen["question"] == "How do I set up LoadRunner?"
    assert "[9]" not in body["answer"], "citations to sources that were not provided are stripped"

def test_openai_can_abstain(monkeypatch):
    fake_llm(monkeypatch, llm.INSUFFICIENT)
    body = client.post("/api/chat", json={"question": "How do I set up LoadRunner?"}).json()
    assert body["abstained"] is True and body["citations"] == []

def test_openai_failure_falls_back_to_extractive(monkeypatch):
    fake_llm(monkeypatch, RuntimeError("rate limited"))
    body = client.post("/api/chat", json={"question": "How do I set up LoadRunner?"}).json()
    assert body["mode"] == "extractive" and body["citations"]

def test_identifies_documented_access_prerequisites():
    body = client.post("/api/chat", json={"question": "What access do I need for Source Control?"}).json()
    prereqs = body["prerequisites"]
    assert prereqs["tool_id"] == "source-control"
    assert "Developer-Reader role" in prereqs["items"]
    assert prereqs["support_route"] == "Fictional Repository Services queue"

def test_tool_filter_and_unknown_tool():
    body = client.post("/api/chat", json={"question": "How do I request access?", "tool_id": "test-environment"}).json()
    assert all(c["tool_id"] == "test-environment" for c in body["citations"])
    assert client.post("/api/chat", json={"question": "How do I request access?", "tool_id": "nope"}).status_code == 404

def test_langgraph_workflow_resolves_and_closes():
    start = client.post("/api/troubleshooting/start", json={"message": "git clone timeout"}).json()
    assert start["tool_id"] == "source-control" and start["citations"][0]["document_id"] == "sc-troubleshoot"
    sid = start["session_id"]
    done = client.post(f"/api/troubleshooting/{sid}/message", json={"message": "It works now, fixed"}).json()
    assert done["status"] == "resolved"
    after = client.post(f"/api/troubleshooting/{sid}/message", json={"message": "hello?"}).json()
    assert after["status"] == "resolved" and "ended" in after["message"]
    reset(sid)

def test_langgraph_workflow_handles_vpn_down_then_escalates_at_limit():
    sid = client.post("/api/troubleshooting/start", json={"message": "LoadRunner controller unavailable"}).json()["session_id"]
    first = client.post(f"/api/troubleshooting/{sid}/message", json={"message": "No, VPN is off"}).json()
    assert first["step"] == 1 and "VPN" in first["message"] and first["status"] == "active"
    second = client.post(f"/api/troubleshooting/{sid}/message", json={"message": "ok connected, tried sandbox"}).json()
    assert second["step"] == 2 and second["status"] == "active"
    third = client.post(f"/api/troubleshooting/{sid}/message", json={"message": "ok tried that"}).json()
    assert third["status"] == "escalated" and third["step"] == 3
    assert "Performance Enablement" in third["message"]
    reset(sid)

def test_langchain_retriever_wraps_hybrid_ranker():
    docs = HybridRetriever(documents=load_documents(), tool_id="test-environment", k=2).invoke("sandbox timeout")
    assert len(docs) == 2
    assert all(d.metadata["tool_id"] == "test-environment" for d in docs)
    assert docs[0].metadata["score"] >= docs[1].metadata["score"]
