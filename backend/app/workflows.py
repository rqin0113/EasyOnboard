"""Explicit, bounded troubleshooting workflow; no external systems are queried."""
from uuid import uuid4
from .data import TOOLS, load_documents
from .retrieval import retrieve

SESSIONS: dict[str, dict] = {}
MAX_STEPS = 3

def start(message: str) -> dict:
    lower = message.lower()
    tool_id = "loadrunner" if "loadrunner" in lower else "source-control" if any(x in lower for x in ("source control", "repository", "git")) else "test-environment"
    session_id = str(uuid4())
    state = {"tool_id": tool_id, "step": 0, "history": [message], "status": "active"}
    SESSIONS[session_id] = state
    return _reply(session_id, state, "Let's diagnose this using documented steps. Are you connected to the fictional office VPN?")

def message(session_id: str, user_message: str) -> dict:
    state = SESSIONS.get(session_id)
    if not state:
        return {"error": "Troubleshooting session not found. Start a new session."}
    if state["status"] != "active":
        return _reply(session_id, state, "This workflow has ended. Start a new troubleshooting session if you still need help.")
    state["history"].append(user_message)
    lower = user_message.lower()
    if any(word in lower for word in ("resolved", "fixed", "works now")):
        state["status"] = "resolved"
        return _reply(session_id, state, "Glad that's resolved. I only tracked your response; I did not verify connectivity or account state.")
    state["step"] += 1
    docs = retrieve(f'{state["tool_id"]} connection setup troubleshooting VPN {user_message}', load_documents(), state["tool_id"])
    citations = [_citation(doc) for doc in docs[:2]]
    if state["step"] >= MAX_STEPS or any(word in lower for word in ("no", "still", "failed", "error")) and state["step"] >= 2:
        state["status"] = "escalated"
        tool = next(t for t in TOOLS if t["id"] == state["tool_id"])
        return _reply(session_id, state, f"Documented self-service steps did not resolve this. The documented route is **{tool['support_route']}**. Create an access-request draft with the details you observed.", citations, escalated=True)
    step = "Confirm the sandbox environment is selected, then reopen its landing page." if state["step"] == 1 else "Check that the documented access prerequisite for this tool has been requested; I cannot inspect your account."
    return _reply(session_id, state, step, citations)

def _citation(doc: dict) -> dict:
    return {"document_id": doc["id"], "title": doc["title"], "section": doc["section"], "path": doc["path"], "excerpt": doc["content"][:220]}

def _reply(session_id: str, state: dict, text: str, citations: list | None = None, escalated: bool = False) -> dict:
    return {"session_id": session_id, "tool_id": state["tool_id"], "step": state["step"], "max_steps": MAX_STEPS, "status": state["status"], "message": text, "citations": citations or [], "escalated": escalated}
