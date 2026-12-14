"""Bounded troubleshooting workflow built as a LangGraph state machine.

Each user turn is one graph invocation. A router picks the next node from the
persisted state (intake → diagnose → resolve | escalate), and an in-memory
checkpointer keyed by session id carries state between turns. Every step is
taken from the documented troubleshooting guides; no external system is queried.
"""
import operator
import re
from typing import Annotated, Literal, TypedDict
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from .data import get_tool, infer_tool, load_documents

MAX_STEPS = 3
DOCS = {doc["id"]: doc for doc in load_documents()}
RESOLVED = re.compile(r"\b(resolved|fixed|works now|working now|that worked|it works)\b")
NEGATIVE = re.compile(r"\b(no|not|still|fail(ed|s|ing)?|error|doesn'?t|didn'?t|can'?t|nope)\b")

# Documented diagnostic steps per tool, each grounded in a troubleshooting guide.
PLAYBOOK = {
    "loadrunner": {
        "doc": "lr-troubleshoot", "support_doc": "lr-support",
        "steps": [
            "Confirm **Sandbox** is selected in the LoadRunner profile, not Shared or Production. Did that change anything?",
            "Run **Help > Validate Configuration** and read the local result. If it says the results path is read-only, choose a writable folder in your user directory. Is it working now?",
        ],
    },
    "test-environment": {
        "doc": "env-troubleshoot", "support_doc": "env-support",
        "steps": [
            "Re-copy the **Sandbox Alpha** endpoint from the environment catalog, check the spelling, and reload once. Does the landing page open?",
            "If you see *access denied*, the documented prerequisite is **Environment-Viewer** access. I can't inspect your account, so check whether it has been requested. Still blocked?",
        ],
    },
    "source-control": {
        "doc": "sc-troubleshoot", "support_doc": "sc-support",
        "steps": [
            "Verify the exact **Sample Onboarding** repository path and that your demo account is signed in. Does the clone work now?",
            "For *permission denied*, the documented prerequisite is the **Developer-Reader** role, requested from Repository Services. Has it been requested? Is it still failing?",
        ],
    },
}


class TroubleshootState(TypedDict, total=False):
    tool_id: str
    issue: str
    step: int
    status: Literal["active", "resolved", "escalated"]
    last_message: str
    reply: str
    citations: list[dict]
    escalated: bool
    history: Annotated[list[str], operator.add]


def _cite(*doc_ids: str) -> list[dict]:
    return [
        {"index": i, "document_id": d, "title": DOCS[d]["title"], "section": DOCS[d]["section"],
         "path": DOCS[d]["path"], "tool_id": DOCS[d]["tool_id"], "excerpt": DOCS[d]["content"][:240]}
        for i, d in enumerate(doc_ids, start=1)
    ]


# --- nodes -------------------------------------------------------------------
def intake(state: TroubleshootState) -> dict:
    tool_id = infer_tool(state["issue"]) or "test-environment"
    tool = get_tool(tool_id)
    return {
        "tool_id": tool_id, "step": 0, "status": "active", "escalated": False,
        "reply": f"Let's work through the documented **{tool['name']}** checks one at a time. First: is the fictional office **VPN** indicator showing connected?",
        "citations": _cite(PLAYBOOK[tool_id]["doc"]),
    }


def diagnose(state: TroubleshootState) -> dict:
    step = state["step"] + 1
    play = PLAYBOOK[state["tool_id"]]
    vpn_down = state["step"] == 0 and NEGATIVE.search(state["last_message"].lower())
    reply = (
        "Every guide lists the VPN as a prerequisite. Connect to the fictional office **VPN** first, then retry. What happens now?"
        if vpn_down else play["steps"][min(step - 1, len(play["steps"]) - 1)]
    )
    return {"step": step, "reply": reply, "citations": _cite(play["doc"]), "escalated": False}


def resolve(state: TroubleshootState) -> dict:
    return {
        "status": "resolved", "escalated": False, "citations": [],
        "reply": "Glad that's resolved. Note that I only tracked your answers; I didn't verify connectivity or account state.",
    }


def escalate(state: TroubleshootState) -> dict:
    tool = get_tool(state["tool_id"])
    play = PLAYBOOK[state["tool_id"]]
    return {
        "step": min(state["step"] + 1, MAX_STEPS), "status": "escalated", "escalated": True,
        "citations": _cite(play["support_doc"], play["doc"]),
        "reply": f"The documented self-service checks didn't resolve this. The next step is the **{tool['support_route']}**. Draft an access request with the exact error and the steps you tried; nothing is sent automatically.",
    }


def closed(state: TroubleshootState) -> dict:
    return {"reply": "This workflow has ended. Start a new troubleshooting session if you still need help.", "citations": []}


def route(state: TroubleshootState) -> str:
    if not state.get("status"):
        return "intake"
    if state["status"] != "active":
        return "closed"
    text = state.get("last_message", "").lower()
    if RESOLVED.search(text):
        return "resolve"
    next_step = state["step"] + 1
    if next_step >= MAX_STEPS or (NEGATIVE.search(text) and next_step >= 2):
        return "escalate"
    return "diagnose"


def build_graph(checkpointer=None):
    graph = StateGraph(TroubleshootState)
    for name, node in {"intake": intake, "diagnose": diagnose, "resolve": resolve, "escalate": escalate, "closed": closed}.items():
        graph.add_node(name, node)
        graph.add_edge(name, END)
    graph.add_conditional_edges(START, route, ["intake", "diagnose", "resolve", "escalate", "closed"])
    return graph.compile(checkpointer=checkpointer or InMemorySaver())


GRAPH = build_graph()


def _response(session_id: str, state: dict) -> dict:
    tool = get_tool(state["tool_id"])
    return {
        "session_id": session_id, "tool_id": state["tool_id"], "tool_name": tool["name"],
        "step": state["step"], "max_steps": MAX_STEPS, "status": state["status"],
        "message": state["reply"], "citations": state.get("citations", []), "escalated": state.get("escalated", False),
    }


def _config(session_id: str) -> dict:
    return {"configurable": {"thread_id": session_id}}


def start(message: str) -> dict:
    session_id = str(uuid4())
    state = GRAPH.invoke({"issue": message, "history": [message]}, _config(session_id))
    return _response(session_id, state)


def message(session_id: str, user_message: str) -> dict:
    if not GRAPH.get_state(_config(session_id)).values:
        return {"error": "Troubleshooting session not found. Start a new session."}
    state = GRAPH.invoke({"last_message": user_message, "history": [user_message]}, _config(session_id))
    return _response(session_id, state)


def reset(session_id: str) -> None:
    GRAPH.checkpointer.delete_thread(session_id)
