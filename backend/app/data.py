from pathlib import Path
import json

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
        "prerequisites": ["Demo account with Performance-Tester role", "Fictional office VPN connected", "Test environment approved"],
        "support_route": "Fictional Performance Enablement queue",
        "request_template": "Request LoadRunner access for the {environment} environment.",
    },
    {
        "id": "test-environment", "name": "Test Environment", "category": "Infrastructure",
        "description": "Synthetic shared environment for non-production test runs.",
        "prerequisites": ["Fictional office VPN connected", "Environment access approved", "Correct sandbox endpoint selected"],
        "support_route": "Fictional Developer Platform queue",
        "request_template": "Request access to the {environment} test environment.",
    },
    {
        "id": "source-control", "name": "Source Control", "category": "Developer tools",
        "description": "Mock hosted repository service for onboarding exercises.",
        "prerequisites": ["Demo account provisioned", "Developer-Reader role assigned", "Fictional office VPN connected"],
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
