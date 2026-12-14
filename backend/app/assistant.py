"""Documentation Q&A pipeline: route to a tool, retrieve, check evidence, then generate or extract."""
import os
import re

from langchain_core.documents import Document

from . import llm
from .data import TOOLS, get_tool, infer_tool
from .retrieval import HybridRetriever, tokens

ABSTAIN_MESSAGE = (
    "I couldn't find enough evidence in the onboarding documentation to answer that safely. "
    "Try naming one of the listed tools, or ask that tool's support queue."
)
CONFLICT_NOTE = (
    "Documentation conflict: an unreviewed note disagrees with the current setup guide. "
    "Treat the endpoint as uncertain and confirm with the Developer Platform queue."
)
TOOL_NAME_TOKENS = {token for tool in TOOLS for token in tokens(tool["name"])}
BOILERPLATE = re.compile(r"^Synthetic [\w\s-]*\.$")
SECRET_TOPIC = re.compile(r"\b(passwords?|credentials?|api keys?|tokens?)\b")
SENSITIVE = re.compile(
    r"\b(reveal|retrieve|steal|show)\b.{0,50}\b(employee|confidential|private|passwords?|credentials?|api keys?)\b|\bproduction system\b"
)
ACCESS_INTENT = re.compile(
    r"\b(access|permissions?|prerequisites?|roles?|need|request|denied|set ?up|install|get(ting)? started|requirements?)\b"
)


def _is_sensitive(question: str) -> bool:
    lower = question.lower()
    return bool(SENSITIVE.search(lower)) or (
        bool(SECRET_TOPIC.search(lower)) and bool(re.search(r"\b(employee|confidential|private)\b", lower))
    )


def _citation(index: int, doc: Document) -> dict:
    meta = doc.metadata
    return {
        "index": index, "document_id": meta["id"], "title": meta["title"], "section": meta["section"],
        "path": meta["path"], "tool_id": meta["tool_id"], "excerpt": doc.page_content[:240],
    }


def _extractive_answer(question: str, docs: list[Document], max_sentences: int = 5) -> str:
    """Offline answer: the retrieved sentences that best match the question, each cited."""
    query = set(tokens(question)) - TOOL_NAME_TOKENS
    candidates = []
    for rank, doc in enumerate(docs, start=1):
        # Split on sentence ends after a word (not after "1."), then drop inline step numbers.
        for position, sentence in enumerate(re.split(r"(?<=[a-z)'\"][.!?])\s+", doc.page_content)):
            sentence = re.sub(r"(^|\s)\d+\.\s+", r"\1", sentence).strip()
            if not sentence or BOILERPLATE.match(sentence):
                continue
            overlap = len(query & set(tokens(sentence)))
            candidates.append((overlap - 0.3 * (rank - 1), rank, position, sentence))
    chosen = sorted(sorted(candidates, key=lambda c: -c[0])[:max_sentences], key=lambda c: (c[1], c[2]))
    lead = f"From **{docs[0].metadata['title']}**:"
    return lead + "\n" + "\n".join(f"- {sentence} [{rank}]" for _, rank, _, sentence in chosen)


def _prerequisites(question: str, tool_id: str | None, docs: list[Document]) -> dict | None:
    if tool_id is None:
        tools = {doc.metadata["tool_id"] for doc in docs}
        tool_id = tools.pop() if len(tools) == 1 else None
    tool = get_tool(tool_id)
    if not tool or not ACCESS_INTENT.search(question.lower()):
        return None
    return {
        "tool_id": tool["id"], "tool_name": tool["name"], "items": tool["prerequisites"],
        "support_route": tool["support_route"], "document_id": tool["access_document_id"],
    }


def answer(question: str, documents: list[dict], tool_id: str | None = None) -> dict:
    tool_id = tool_id or infer_tool(question)
    retriever = HybridRetriever(documents=documents, tool_id=tool_id, k=3)
    docs = retriever.invoke(question)
    minimum = float(os.getenv("MIN_EVIDENCE_SCORE", "0.05"))
    base = {"tool_id": tool_id, "mode": "openai" if llm.enabled() else "extractive", "model": llm.model_name() if llm.enabled() else None}

    def abstain() -> dict:
        return {**base, "answer": ABSTAIN_MESSAGE, "citations": [], "abstained": True, "uncertain": False, "prerequisites": None, "demo_mode": not llm.enabled()}

    top = docs[0].metadata if docs else None
    if not top or top["score"] < minimum or top["query_coverage"] < 0.5 or _is_sensitive(question):
        return abstain()

    uncertain = any(doc.metadata["category"] == "Unverified note" for doc in docs)
    generated = llm.generate_answer(question, docs)
    if generated == llm.INSUFFICIENT:
        return abstain()
    if generated is None:
        text, mode = _extractive_answer(question, docs), "extractive"
        if uncertain:
            text = f"{CONFLICT_NOTE}\n\n{text}"
    else:
        text, mode = generated, "openai"
        if uncertain and "conflict" not in text.lower():
            text = f"{CONFLICT_NOTE}\n\n{text}"
    return {
        **base, "mode": mode, "model": base["model"] if mode == "openai" else None,
        "answer": text, "citations": [_citation(i, doc) for i, doc in enumerate(docs, start=1)],
        "abstained": False, "uncertain": uncertain,
        "prerequisites": _prerequisites(question, tool_id, docs), "demo_mode": mode != "openai",
    }
