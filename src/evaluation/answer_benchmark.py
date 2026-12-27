"""يشغّل كل الأسئلة على الـ agent: python -m src.evaluation.answer_benchmark"""
import json
import time
from pathlib import Path

from config import retrieval_config as cfg
from src.agents.workflow import CodebaseAgent
from src.evaluation.retrieval_metrics import matches
from src.llm.generator import QwenGenerator
from src.pipeline import index_repository
from src.retrieval.embeddings import load_embedder, load_reranker
from src.retrieval.hybrid_search import Retriever
from src.storage.metadata_store import MetadataStore
from src.verification.citations import cited_ids

ROOT = Path(__file__).parents[2]
SHOP = ROOT / "demo_repository/mini_shop"


def run(agent) -> list[dict]:
    questions = json.loads((ROOT / "benchmark/questions.json").read_text(encoding="utf-8"))
    evidence = json.loads((ROOT / "benchmark/expected_evidence.json").read_text(encoding="utf-8"))
    rows = []
    for q in questions:
        start = time.time()
        state = agent.ask(q["question"])
        cited = [state["evidence"][i] for i in cited_ids(state["answer"]) if i in state["evidence"]]
        expected = evidence[q["id"]]
        rows.append({
            "id": q["id"], "intent": state["intent"], "status": state["status"],
            "cited_recall": round(sum(any(matches(c, e) for c in cited) for e in expected) / len(expected), 2)
            if expected else None,
            "problems": state.get("problems", []), "seconds": round(time.time() - start, 1),
            "answer": state["answer"], "sources": state["sources"],
        })
    return rows


if __name__ == "__main__":
    llm = QwenGenerator()
    store = MetadataStore()
    graph, _ = index_repository(SHOP, store)
    retriever = Retriever(store, graph, load_embedder(cfg.EMBEDDER_ID, cfg.EMBEDDER_QUERY_PROMPT),
                          load_reranker(cfg.RERANKER_ID))
    rows = run(CodebaseAgent(retriever, SHOP, llm))
    Path("answer_results.json").write_text(json.dumps(rows, indent=1))
    print("=== SUMMARY ===")
    for r in rows:
        print(json.dumps({k: v for k, v in r.items() if k not in ("answer", "sources")}))
    print("=== ANSWERS ===")
    for r in rows:
        if r["id"] in ("Q3", "B1", "B3", "N1", "N2") or r["status"] != "answered":
            print(f"\n--- {r['id']} ({r['status']}) ---\n{r['answer']}\n{r['sources']}")
