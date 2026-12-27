"""مقارنة طرق البحث على MiniShop: python -m src.evaluation.retrieval_benchmark"""
import json
import time
from pathlib import Path

from src.evaluation.retrieval_metrics import score
from src.pipeline import index_repository
from src.retrieval.embeddings import load_embedder, load_reranker
from src.retrieval.hybrid_search import Retriever
from src.storage.metadata_store import MetadataStore

ROOT = Path(__file__).parents[2]
EMBEDDERS = {
    "qwen3-0.6b": ("Qwen/Qwen3-Embedding-0.6B", None),
    "bge-small": ("BAAI/bge-small-en-v1.5", "Represent this sentence for searching relevant passages: "),
}
RERANKERS = {"minilm": "cross-encoder/ms-marco-MiniLM-L6-v2", "bge-base": "BAAI/bge-reranker-base"}


def run(search, retriever, questions, evidence) -> dict:
    rows = {}
    for q in questions:
        if not evidence[q["id"]]:
            continue                                   # الـ unanswerable بيتقيم في الإجابة
        start = time.perf_counter()
        ids = search(q["question"])[:10]
        ms = (time.perf_counter() - start) * 1000
        rows[q["id"]] = score([retriever.chunks[i] for i in ids], evidence[q["id"]]) | {"ms": ms, "split": q["split"]}
    summary = {}
    for split in ("tune", "test"):
        part = [r for r in rows.values() if r["split"] == split]
        summary[split] = {m: round(sum(r[m] for r in part) / len(part), 3) for m in part[0] if m != "split"}
    summary["zero_recall@5"] = [i for i, r in rows.items() if r["recall@5"] == 0]
    return summary


def main(embedders=EMBEDDERS, rerankers=RERANKERS, load_e=load_embedder, load_r=load_reranker):
    store = MetadataStore()
    graph, _ = index_repository(ROOT / "demo_repository/mini_shop", store)
    questions = json.loads((ROOT / "benchmark/questions.json").read_text(encoding="utf-8"))
    evidence = json.loads((ROOT / "benchmark/expected_evidence.json").read_text(encoding="utf-8"))
    base = Retriever(store, graph)
    results = {"bm25": run(base.keyword, base, questions, evidence)}
    for name, (model_id, prompt) in embedders.items():
        r = Retriever(store, graph, embedder=load_e(model_id, prompt))
        results[f"{name}/vector"] = run(r.dense, r, questions, evidence)
        results[f"{name}/hybrid"] = run(r.hybrid, r, questions, evidence)
        results[f"{name}/hybrid+graph"] = run(lambda q: r.expand(r.hybrid(q)), r, questions, evidence)
        for short, reranker_id in rerankers.items():
            r.reranker = load_r(reranker_id)
            ranked = lambda q: r.rerank(q, r.hybrid(q))
            results[f"{name}/hybrid+{short}"] = run(ranked, r, questions, evidence)
            results[f"{name}/hybrid+{short}+graph"] = run(lambda q: r.expand(ranked(q)), r, questions, evidence)
    return results


if __name__ == "__main__":
    results = main()
    Path("retrieval_results.json").write_text(json.dumps(results, indent=1))
    print("=== FINAL ===")
    for name, summary in results.items():
        print(name, json.dumps(summary))
