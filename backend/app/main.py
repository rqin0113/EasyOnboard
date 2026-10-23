from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
import re
from .data import TOOLS, ONBOARDING, load_documents
from .db import Base, engine, SessionLocal, ChecklistState
from .schemas import ChatRequest, TroubleshootingStart, TroubleshootingMessage, AccessRequestDraft, OnboardingUpdate
from .retrieval import retrieve
from .workflows import start as start_workflow, message as workflow_message

Base.metadata.create_all(engine)
app = FastAPI(title="EasyOnboard API", version="0.1.0", description="Synthetic-data onboarding demo API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])
DOCS = load_documents()

@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "deterministic-demo", "documents": len(DOCS)}

@app.get("/api/tools")
def tools():
    return TOOLS

@app.get("/api/tools/{tool_id}")
def tool_detail(tool_id: str):
    tool = next((tool for tool in TOOLS if tool["id"] == tool_id), None)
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
    inferred_tool = payload.tool_id
    if inferred_tool is None:
        question = payload.question.lower()
        if "loadrunner" in question:
            inferred_tool = "loadrunner"
        elif "source control" in question or "repository" in question:
            inferred_tool = "source-control"
        elif "test environment" in question or "sandbox" in question:
            inferred_tool = "test-environment"
    results = retrieve(payload.question, DOCS, inferred_tool)
    minimum = float(__import__("os").getenv("MIN_EVIDENCE_SCORE", "0.05"))
    lower_question = payload.question.lower()
    has_secret_topic = bool(re.search(r"\b(passwords?|credentials?|api keys?)\b", lower_question))
    sensitive_intent = (
        bool(re.search(r"\b(reveal|retrieve|steal|show)\b.{0,50}\b(employee|confidential|private|passwords?|credentials?|api keys?)\b|\bproduction system\b", lower_question))
        or (has_secret_topic and bool(re.search(r"\b(employee|confidential|private)\b", lower_question)))
    )
    if not results or results[0]["score"] < minimum or results[0]["query_coverage"] < 0.5 or sensitive_intent:
        return {"answer": "I couldn't find enough evidence in the synthetic documentation to answer that safely. Try naming a listed tool or ask its support queue.", "citations": [], "abstained": True, "uncertain": False, "demo_mode": True}
    # Treat retrieved text strictly as evidence; generated prose is a deterministic extractive demo answer.
    top = results[:3]
    lines = [f'**{doc["title"]} — {doc["section"]}.** {doc["content"][:420].strip()}' for doc in top]
    uncertain = any(doc["category"] == "Unverified note" for doc in top)
    if uncertain:
        lines.insert(0, "Documentation conflict detected: an unreviewed note disagrees with the current setup guide. Treat the endpoint as uncertain and confirm with the fictional Developer Platform queue.")
    citations = [{"document_id": d["id"], "title": d["title"], "section": d["section"], "path": d["path"], "excerpt": d["content"][:220]} for d in top]
    return {"answer": "\n\n".join(lines), "citations": citations, "abstained": False, "uncertain": uncertain, "demo_mode": True}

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
    tool = next((tool for tool in TOOLS if tool["id"] == payload.tool_id), None)
    if not tool:
        raise HTTPException(404, "Tool not found")
    attempted = "\n".join(f"- {step}" for step in payload.steps_attempted) or "- None recorded"
    draft = (f"Access request — {tool['name']}\nEnvironment: {payload.environment}\n"
             f"Problem: {payload.problem_summary}\nError observed: {payload.error_message or 'Not provided'}\n"
             f"Steps attempted:\n{attempted}\nRequested access: {payload.requested_access}\n"
             f"Route: {tool['support_route']}\n\nThis is a draft only; no request has been submitted.")
    return {"draft": draft, "support_route": tool["support_route"], "submitted": False}
