# EasyOnboard

EasyOnboard is a demo engineering-onboarding assistant built entirely on fictional documentation and mock data. It combines cited knowledge search, guided troubleshooting, tool support routing, and a persistent onboarding checklist.

## Run locally

Requirements: Python 3.10+ and Node.js 18+.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL (usually http://localhost:5173). The backend API and interactive Swagger docs are at http://localhost:8000 and http://localhost:8000/docs.

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript] --> API[FastAPI]
  API --> RET[Hybrid local retrieval]
  RET --> DOCS[(Synthetic Markdown knowledge base)]
  API --> WF[Bounded troubleshooting state machine]
  API --> DB[(SQLite demo state)]
```

## Included in this MVP

- Documentation chat with deterministic demo answers, source/section citations, a minimum-evidence abstention threshold, and suggested follow-up questions.
- Local hybrid-style retrieval: BM25 ranking blended with sparse TF-IDF cosine similarity, tunable using `BM25_WEIGHT` and `VECTOR_WEIGHT`. This local lexical-vector implementation has no external embedding service, reranker, or hosted LLM; it is not represented as one.
- Stateful troubleshooting sessions with a VPN diagnostic, step-by-step documented checks, explicit resolution confirmation, a three-step limit, and support escalation.
- Fictional catalog for LoadRunner, Test Environment, and Source Control, including access prerequisites, mock support queues, and access-request drafts.
- Checklist status stored in SQLite for the shared `demo-user` session.
- Thirty synthetic evaluation questions and a JSONL evaluation runner. It reports retrieval recall@5 and latency; other metrics requiring human/LLM review are explicitly marked unavailable.

## Configuration and limitations

Set `BM25_WEIGHT`, `VECTOR_WEIGHT`, `MIN_EVIDENCE_SCORE`, or `DATABASE_URL` in the backend process environment to tune settings; `.env.example` lists the supported values but is not auto-loaded. No API key is needed: responses use deterministic demo mode. Documents are synthetic and marked as such. No connectivity, account, permission, or external-system check is performed; support queues are fictional placeholders. Troubleshooting sessions are held in process memory and reset when the backend restarts, while checklist progress persists in `backend/easyonboard.db`.

This MVP does not include PostgreSQL/pgvector, LangChain, LangGraph, external LLM calls, an MCP server, authentication, or production-grade multi-user isolation. The troubleshooting state machine implements the requested bounded workflow without adding those dependencies. Do not add real company information or credentials.

## Tests and evaluation

```bash
cd backend
pip install -r requirements.txt
pytest
python -m app.evaluation.run
```

The evaluation output is written to `backend/evaluation-results.jsonl`; results are reproducible local retrieval measurements, not human-judged answer-quality claims. To run frontend checks/build:

```bash
cd frontend
npm install
npm run build
```

## API

- `GET /api/health`
- `GET /api/tools` and `GET /api/tools/{tool_id}`
- `GET /api/documents?q=&tool_id=`
- `POST /api/chat`
- `POST /api/troubleshooting/start` and `POST /api/troubleshooting/{session_id}/message`
- `GET /api/onboarding` and `PATCH /api/onboarding/{item_id}`
- `POST /api/access-requests/draft`
