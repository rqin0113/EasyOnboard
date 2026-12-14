import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env or the repo-root .env before modules read configuration.
for env_file in (Path(__file__).resolve().parents[1] / ".env", Path(__file__).resolve().parents[2] / ".env"):
    load_dotenv(env_file, override=False)

from fastapi import FastAPI, HTTPException, Query  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from sqlalchemy import select  # noqa: E402

from . import llm  # noqa: E402
from .assistant import answer  # noqa: E402
from .data import TOOLS, ONBOARDING, get_tool, load_documents  # noqa: E402
from .db import Base, engine, SessionLocal, ChecklistState  # noqa: E402
from .schemas import ChatRequest, TroubleshootingStart, TroubleshootingMessage, AccessRequestDraft, OnboardingUpdate  # noqa: E402
from .retrieval import retrieve  # noqa: E402
from .workflows import start as start_workflow, message as workflow_message  # noqa: E402

Base.metadata.create_all(engine)
app = FastAPI(title="EasyOnboard API", version="1.0.0", description="Documentation-grounded onboarding assistant API (synthetic demo data)")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","), allow_methods=["*"], allow_headers=["*"])
DOCS = load_documents()

@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "openai" if llm.enabled() else "extractive", "model": llm.model_name() if llm.enabled() else None, "documents": len(DOCS)}

@app.get("/api/tools")
def tools():
    return TOOLS

@app.get("/api/tools/{tool_id}")
def tool_detail(tool_id: str):
    tool = get_tool(tool_id)
    if not tool:
        raise HTTPException(404, "Tool not found")
    return {**tool, "documents": [d for d in DOCS if d["tool_id"] == tool_id]}

@app.get("/api/documents")
def documents(q: str = Query(default="", max_length=300), tool_id: str | None = None, limit: int = Query(default=20, ge=1, le=100)):
    if tool_id and tool_id not in {tool["id"] for tool in TOOLS}:
        raise HTTPException(404, "Tool not found")
    found = retrieve(q, DOCS, tool_id, limit) if q else [d for d in DOCS if not tool_id or d["tool_id"] == tool_id]
    return [{"id": d["id"], "title": d["title"], "tool_id": d["tool_id"], "category": d["category"], "section": d["section"], "path": d["path"], "score": d.get("score", 0)} for d in found[:limit]]

@app.get("/api/documents/{document_id}")
def document_detail(document_id: str):
    document = next((doc for doc in DOCS if doc["id"] == document_id), None)
    if not document:
        raise HTTPException(404, "Document not found")
    return document

@app.post("/api/chat")
def chat(payload: ChatRequest):
    if payload.tool_id and not get_tool(payload.tool_id):
        raise HTTPException(404, "Tool not found")
    return answer(payload.question, DOCS, payload.tool_id)

@app.post("/api/troubleshooting/start")
def troubleshoot_start(payload: TroubleshootingStart):
    return start_workflow(payload.message)

@app.post("/api/troubleshooting/{session_id}/message")
def troubleshoot_message(session_id: str, payload: TroubleshootingMessage):
    result = workflow_message(session_id, payload.message)
    if "error" in result:
        raise HTTPException(404, result["error"])
    return result

@app.get("/api/onboarding")
def onboarding():
    with SessionLocal() as db:
        states = {s.item_id: s.completed for s in db.scalars(select(ChecklistState)).all()}
    items = [{**item, "completed": states.get(item["id"], False)} for item in ONBOARDING]
    total = len(items)
    return {"items": items, "completed": sum(item["completed"] for item in items), "total": total, "progress": round(100 * sum(item["completed"] for item in items) / total) if total else 0}

@app.patch("/api/onboarding/{item_id}")
def update_onboarding(item_id: str, payload: OnboardingUpdate):
    if item_id not in {item["id"] for item in ONBOARDING}:
        raise HTTPException(404, "Checklist item not found")
    completed = payload.completed
    with SessionLocal() as db:
        state = db.get(ChecklistState, item_id)
        if state is None:
            state = ChecklistState(item_id=item_id, completed=completed)
            db.add(state)
        else:
            state.completed = completed
        db.commit()
    return {"id": item_id, "completed": completed}

@app.post("/api/access-requests/draft")
def access_request(payload: AccessRequestDraft):
    tool = get_tool(payload.tool_id)
    if not tool:
        raise HTTPException(404, "Tool not found")
    attempted = "\n".join(f"- {step}" for step in payload.steps_attempted) or "- None recorded"
    draft = (f"Access request — {tool['name']}\nEnvironment: {payload.environment}\n"
             f"Problem: {payload.problem_summary}\nError observed: {payload.error_message or 'Not provided'}\n"
             f"Steps attempted:\n{attempted}\nRequested access: {payload.requested_access}\n"
             f"Route: {tool['support_route']}\n\nThis is a draft only; no request has been submitted.")
    return {"draft": draft, "support_route": tool["support_route"], "submitted": False}
