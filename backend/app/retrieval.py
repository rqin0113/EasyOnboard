"""Local hybrid retriever: BM25 + sparse TF-IDF cosine similarity, exposed as a LangChain retriever."""
from collections import Counter
import math
import os
import re

TOKEN_RE = re.compile(r"[a-z0-9]+")
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "before", "can", "do", "does",
    "for", "from", "get", "how", "i", "if", "in", "is", "it", "me", "my", "of",
    "on", "or", "should", "the", "this", "to", "what", "when", "where", "which",
    "according", "correct", "definitely", "document", "every", "tell", "with", "you", "your",
}

def tokens(text: str) -> list[str]:
    return [token for token in TOKEN_RE.findall(text.lower()) if token not in STOP_WORDS]

def _bm25(query: list[str], documents: list[str]) -> list[float]:
    corpus = [tokens(text) for text in documents]
    avg_len = sum(map(len, corpus)) / max(len(corpus), 1)
    df = Counter(term for doc in corpus for term in set(doc))
    scores = []
    for doc in corpus:
        counts = Counter(doc)
        score = 0.0
        for term in set(query):
            freq = counts[term]
            if freq:
                idf = math.log(1 + (len(corpus) - df[term] + 0.5) / (df[term] + 0.5))
                score += idf * (freq * 2.2) / (freq + 1.2 * (0.25 + 0.75 * len(doc) / max(avg_len, 1)))
        scores.append(score)
    maximum = max(scores, default=0.0)
    return [score / maximum if maximum else 0.0 for score in scores]

def _tfidf_cosine(query: list[str], documents: list[str]) -> list[float]:
    corpus = [tokens(text) for text in documents]
    df = Counter(term for doc in corpus for term in set(doc))
    def vector(terms: list[str]) -> dict[str, float]:
        counts = Counter(terms)
        return {term: (1 + math.log(count)) * (math.log(1 + len(corpus) / (1 + df[term]))) for term, count in counts.items()}
    q = vector(query)
    qn = math.sqrt(sum(v * v for v in q.values())) or 1
    result = []
    for terms in corpus:
        d = vector(terms)
        dn = math.sqrt(sum(v * v for v in d.values())) or 1
        result.append(sum(value * d.get(term, 0) for term, value in q.items()) / (qn * dn))
    return result

def retrieve(question: str, documents: list[dict], tool_id: str | None = None, limit: int = 5) -> list[dict]:
    selected = [d for d in documents if not tool_id or d["tool_id"] == tool_id]
    if not selected:
        return []
    texts = [f'{d["title"]} {d["tool_id"]} {d["category"]} {d["content"]}' for d in selected]
    query = tokens(question)
    bm_weight = float(os.getenv("BM25_WEIGHT", "0.65"))
    vec_weight = float(os.getenv("VECTOR_WEIGHT", "0.35"))
    total = max(bm_weight + vec_weight, 1e-9)
    bm, vec = _bm25(query, texts), _tfidf_cosine(query, texts)
    ranked = []
    for document, b, v in zip(selected, bm, vec):
        item = dict(document)
        item["score"] = (bm_weight * b + vec_weight * v) / total
        query_terms = set(query)
        doc_terms = set(tokens(f'{document["title"]} {document["category"]} {document["content"]}'))
        item["query_coverage"] = len(query_terms & doc_terms) / len(query_terms) if query_terms else 0.0
        ranked.append(item)
    return sorted(ranked, key=lambda item: item["score"], reverse=True)[:limit]


# --- LangChain integration -------------------------------------------------
from langchain_core.callbacks import CallbackManagerForRetrieverRun  # noqa: E402
from langchain_core.documents import Document  # noqa: E402
from langchain_core.retrievers import BaseRetriever  # noqa: E402


class HybridRetriever(BaseRetriever):
    """LangChain retriever over the local BM25 + TF-IDF hybrid ranker.

    Scores and query coverage are kept in each Document's metadata so callers
    can apply evidence thresholds before generating an answer.
    """

    documents: list[dict]
    tool_id: str | None = None
    k: int = 5

    def _get_relevant_documents(self, query: str, *, run_manager: CallbackManagerForRetrieverRun) -> list[Document]:
        return [
            Document(page_content=doc["content"], metadata={key: value for key, value in doc.items() if key != "content"})
            for doc in retrieve(query, self.documents, self.tool_id, self.k)
        ]
