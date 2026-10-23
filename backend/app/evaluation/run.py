import json
import time
from pathlib import Path
from ..data import load_documents
from ..retrieval import retrieve

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = Path(__file__).with_name("questions.json")
OUTPUT = ROOT / "evaluation-results.jsonl"

def run() -> dict:
    docs = load_documents()
    cases = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    rows = []
    recalls = []
    latencies = []
    for case in cases:
        started = time.perf_counter()
        results = retrieve(case["question"], docs, limit=5)
        latency_ms = (time.perf_counter() - started) * 1000
        ids = [doc["id"] for doc in results]
        expected = case["expected"]
        recall = len(set(ids) & set(expected)) / len(expected) if expected else None
        if recall is not None:
            recalls.append(recall)
        latencies.append(latency_ms)
        rows.append({"question": case["question"], "expected": expected, "retrieved": ids, "recall_at_5": recall, "latency_ms": round(latency_ms, 3)})
    metrics = {
        "question_count": len(rows),
        "retrieval_recall_at_5": round(sum(recalls) / len(recalls), 4) if recalls else None,
        "mean_latency_ms": round(sum(latencies) / len(latencies), 3) if latencies else None,
        "citation_correctness": "not measured; requires human review",
        "answer_faithfulness": "not measured; requires human or LLM judge",
        "abstention_accuracy": "not measured; requires answer-level evaluation",
        "troubleshooting_completion": "not measured; requires scenario execution and review",
        "escalation_rate": "not measured; requires scenario execution and review"
    }
    OUTPUT.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows) + json.dumps({"metrics": metrics}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    print(f"Wrote {OUTPUT}")
    return metrics

if __name__ == "__main__":
    run()
