# EasyOnboard

AI onboarding assistant that answers setup questions straight from internal docs.

New hires lose days digging through scattered documentation to figure out tool setup and access prerequisites, and generic chatbots hallucinate answers that aren't grounded in the company's actual docs. EasyOnboard answers only from the documentation it retrieves, cites every source, says so when the docs don't cover a question, and calls out the documented access prerequisites for each tool.

> All documentation, tools, and support queues in this repo are **synthetic demo data**. No real company information or systems are involved.

## Features

- **Grounded Q&A with citations.** A RAG pipeline retrieves the most relevant guide sections, and the OpenAI API (via LangChain) writes an answer that cites each claim as `[n]`. Citations to sources the model wasn't given are stripped.
- **Hybrid retrieval.** BM25 blended with TF-IDF cosine similarity, with configurable weights (`BM25_WEIGHT`, `VECTOR_WEIGHT`) and tool-specific filtering. Exposed as a LangChain `BaseRetriever`.
- **Graceful fallback.** The assistant abstains when retrieval evidence is weak, the question asks for secrets, or the model reports insufficient evidence. Without an API key, or if the OpenAI call fails, it falls back to an offline extractive answer built from the best-matching cited sentences.
- **Conflict detection.** Unreviewed notes that contradict the setup guides are flagged, so the user knows to verify.
- **Access prerequisites.** Questions about setup or access return the documented roles, VPN, and approvals for the tool, plus its support route.
- **LangGraph troubleshooting.** A bounded `StateGraph` (intake → diagnose → resolve/escalate) walks through documented checks for each tool, one at a time, with checkpointed per-session state. After at most three steps it escalates to the documented support queue and prefills a copyable access-request draft.
- **Onboarding checklist** persisted in SQLite, plus a tool directory.

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript] --> API[FastAPI]
  API --> ROUTE[Tool routing]
  ROUTE --> RET[HybridRetriever<br/>BM25 + TF-IDF]
  RET --> DOCS[(Internal docs)]
  RET --> GATE{Evidence<br/>threshold}
  GATE -- weak --> ABSTAIN[Abstain]
  GATE -- ok --> LLM[LangChain prompt → OpenAI]
  LLM -- no key / error --> EXTRACT[Extractive fallback]
  API --> GRAPH[LangGraph troubleshooting<br/>StateGraph + checkpointer]
  API --> DB[(SQLite checklist)]
```

| Path | Purpose |
| --- | --- |
| `backend/app/retrieval.py` | Hybrid BM25 + TF-IDF ranker and the LangChain `HybridRetriever` |
| `backend/app/llm.py` | Grounded prompt, `ChatOpenAI` chain, citation sanitising |
| `backend/app/assistant.py` | Q&A pipeline: routing, evidence checks, generation or extraction, prerequisites |
| `backend/app/workflows.py` | LangGraph troubleshooting graph |
| `backend/app/data.py` | Tool catalog, checklist, doc loading |
| `frontend/src` | React UI (`pages/`, `components/`, typed `api.ts`) |

## Run locally

Requirements: Python 3.10+ and Node.js 18+.

```bash
cp .env.example .env          # optional: add OPENAI_API_KEY for generated answers
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The API runs on http://localhost:8000, with Swagger docs at `/docs`. The sidebar shows whether the assistant is running with OpenAI (and which model) or in offline mode.

## Configuration

Set these in `.env` (repo root or `backend/`). All are optional.

| Variable | Default | |
| --- | --- | --- |
| `OPENAI_API_KEY` | (unset) | Enables generated answers. Without it, answers are extractive. |
| `OPENAI_MODEL` | `gpt-4.1-mini` | Any chat model available to your key |
| `BM25_WEIGHT` / `VECTOR_WEIGHT` | `0.65` / `0.35` | Hybrid ranking weights |
| `MIN_EVIDENCE_SCORE` | `0.05` | Below this top score, the assistant abstains |
| `DATABASE_URL` | `sqlite:///./easyonboard.db` | Checklist storage |
| `CORS_ORIGINS` | `http://localhost:5173,…` | Comma-separated allowed origins |

## Tests and evaluation

```bash
cd backend
pytest                        # API, retrieval, LLM path (with a fake model), fallback, LangGraph workflow
python -m app.evaluation.run  # retrieval recall@5 and latency over 30 labelled questions
```

The tests never call OpenAI; the LLM path is exercised with a stubbed chain. Evaluation results are written to `backend/evaluation-results.jsonl`. Current retrieval recall@5 is 0.89. Answer faithfulness and citation correctness need human or LLM-judge review and are reported as not measured.

## API

- `GET /api/health`: status, answer mode, model, document count
- `POST /api/chat` `{question, tool_id?}`: answer, numbered citations, abstained/uncertain flags, prerequisites
- `POST /api/troubleshooting/start` and `POST /api/troubleshooting/{session_id}/message`
- `GET /api/tools`, `GET /api/tools/{tool_id}`
- `GET /api/documents?q=&tool_id=`, `GET /api/documents/{id}`
- `GET /api/onboarding`, `PATCH /api/onboarding/{item_id}`
- `POST /api/access-requests/draft`: copyable draft; nothing is submitted

## Limitations

Troubleshooting sessions live in an in-memory checkpointer and reset when the backend restarts. There is no authentication or multi-user isolation; the checklist is shared by everyone who runs the demo. EasyOnboard never checks real connectivity, accounts, or permissions. It only reports what the docs say.
