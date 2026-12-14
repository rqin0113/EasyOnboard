from pathlib import Path
import json
import re

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "seed_docs"

def load_documents() -> list[dict]:
    documents = []
    for path in sorted(DATA_DIR.glob("*.json")):
        documents.extend(json.loads(path.read_text(encoding="utf-8")))
    return documents

TOOLS = [
    {
        "id": "loadrunner", "name": "LoadRunner", "category": "Performance testing",
        "description": "Fictional load testing workstation and controller.",
        "prerequisites": ["Performance-Tester demo role", "Fictional office VPN connected", "Approved sandbox profile"],
        "access_document_id": "lr-access", "keywords": ["loadrunner", "load runner", "controller", "performance test", "workload"],
        "support_route": "Fictional Performance Enablement queue",
        "request_template": "Request LoadRunner access for the {environment} environment.",
    },
    {
        "id": "test-environment", "name": "Test Environment", "category": "Infrastructure",
        "description": "Synthetic shared environment for non-production test runs.",
        "prerequisites": ["Environment-Viewer access", "Fictional office VPN connected", "Supported browser"],
        "access_document_id": "env-access", "keywords": ["test environment", "sandbox", "endpoint", "landing page", "environment"],
        "support_route": "Fictional Developer Platform queue",
        "request_template": "Request access to the {environment} test environment.",
    },
    {
        "id": "source-control", "name": "Source Control", "category": "Developer tools",
        "description": "Mock hosted repository service for onboarding exercises.",
        "prerequisites": ["Demo account", "Developer-Reader role", "Fictional office VPN connected"],
        "access_document_id": "sc-access", "keywords": ["source control", "repository", "repo", "git", "clone", "readme"],
        "support_route": "Fictional Repository Services queue",
        "request_template": "Request Source Control access for the {environment} environment.",
    },
]

ONBOARDING = [
    {"id": "lr-install", "tool_id": "loadrunner", "title": "Install the LoadRunner demo client", "description": "Install the signed sample package and confirm the launcher opens.", "document_id": "lr-setup", "order": 1},
    {"id": "lr-configure", "tool_id": "loadrunner", "title": "Configure a sandbox profile", "description": "Select the sandbox profile and verify the test-data path.", "document_id": "lr-setup", "order": 2},
    {"id": "env-vpn", "tool_id": "test-environment", "title": "Connect to the fictional VPN", "description": "Confirm the demo VPN indicator before opening the sandbox.", "document_id": "env-setup", "order": 1},
    {"id": "env-health", "tool_id": "test-environment", "title": "Open the sandbox landing page", "description": "Use the documented sandbox URL and check the expected banner.", "document_id": "env-setup", "order": 2},
    {"id": "sc-checkout", "tool_id": "source-control", "title": "Clone the sample repository", "description": "Use the sample repository path and verify the README is present.", "document_id": "sc-setup", "order": 1},
]


def infer_tool(text: str) -> str | None:
    """Return the tool whose keywords best match the text, or None."""
    lower = text.lower()
    scores = {tool["id"]: sum(1 for kw in tool["keywords"] if re.search(rf"\b{re.escape(kw)}\b", lower)) for tool in TOOLS}
    best = max(scores, key=scores.get)
    return best if scores[best] else None


def get_tool(tool_id: str | None) -> dict | None:
    return next((tool for tool in TOOLS if tool["id"] == tool_id), None)
