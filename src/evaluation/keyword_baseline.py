"""قياس BM25 لوحده على أسئلة MiniShop: python -m src.evaluation.keyword_baseline"""
import json
from pathlib import Path

from src.pipeline import index_repository
from src.storage.metadata_store import MetadataStore

ROOT = Path(__file__).parents[2]


def evaluate(k: int = 5) -> dict:
    store = MetadataStore()
    index_repository(ROOT / "demo_repository/mini_shop", store)
    by_id = {c.chunk_id: c for c in store.chunks()}
    questions = json.loads((ROOT / "benchmark/questions.json").read_text(encoding="utf-8"))
    evidence = json.loads((ROOT / "benchmark/expected_evidence.json").read_text(encoding="utf-8"))
    results = {}
    for q in questions:
        expected = evidence[q["id"]]
        if not expected:
            continue
        hits = [by_id[i] for i, _ in store.keyword_search(q["question"], k)]

        def matches(chunk, item):   # نفس الملف والسطور متقاطعة (ونفس الـ symbol لو محدد)
            return chunk.path == item["file"] and (item["symbol"] is None or (
                chunk.symbol == item["symbol"] or (chunk.symbol or "").startswith(item["symbol"] + ".")))

        recall = sum(any(matches(c, e) for c in hits) for e in expected) / len(expected)
        rank = next((i for i, c in enumerate(hits, 1) if any(matches(c, e) for e in expected)), 0)
        results[q["id"]] = {"split": q["split"], "recall": recall, "rr": 1 / rank if rank else 0.0}
    return results


if __name__ == "__main__":
    results = evaluate()
    for key, value in results.items():
        print(key, value["split"], f"recall@5={value['recall']:.2f} rr={value['rr']:.2f}")
    n = len(results)
    print(f"MEAN over {n}: recall@5={sum(r['recall'] for r in results.values())/n:.3f} "
          f"MRR@5={sum(r['rr'] for r in results.values())/n:.3f}")
