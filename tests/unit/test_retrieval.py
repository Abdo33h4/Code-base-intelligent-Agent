import zlib

import numpy as np

from src.chunking.code_chunker import Chunk
from src.evaluation import retrieval_benchmark
from src.evaluation.retrieval_metrics import score
from src.retrieval.fusion import rrf
from src.retrieval.tokenizer import code_tokens


def fake_embedder(model_id, prompt):
    """bag-of-words وهمي: بيتأكد من التوصيل بس، مش من الجودة."""
    def one(text):
        vector = np.zeros(64)
        for token in code_tokens(text):
            vector[zlib.crc32(token.encode()) % 64] += 1
        return vector
    return (lambda texts: np.array([one(t) for t in texts])), one


def fake_reranker(model_id):
    return lambda query, texts: [len(set(code_tokens(query)) & set(code_tokens(t))) for t in texts]


def test_rrf_prefers_items_in_both_lists():
    assert rrf([["a", "b"], ["b", "c"]])[0] == "b"
    assert rrf([[], []]) == []


def test_metrics_by_hand():
    def chunk(symbol):
        return Chunk("x", "a.py", symbol, "function", 1, 2, "", "")
    expected = [{"file": "a.py", "symbol": "f"}, {"file": "a.py", "symbol": "g"}]
    result = score([chunk("zzz"), chunk("f"), chunk("f")], expected)
    assert (result["recall@5"], result["mrr"], result["precision@5"]) == (0.5, 0.5, 0.4)
    assert 0 < result["ndcg@10"] < 1


def test_benchmark_runs_end_to_end_with_fakes():
    results = retrieval_benchmark.main({"fake": ("x", None)}, {"r": "y"}, fake_embedder, fake_reranker)
    assert set(results) == {"bm25", "fake/vector", "fake/hybrid", "fake/hybrid+graph",
                            "fake/hybrid+r", "fake/hybrid+r+graph"}
    assert all(0 <= s["test"]["recall@5"] <= 1 for s in results.values())


def test_default_search_works_without_models():
    from pathlib import Path

    from src.pipeline import index_repository
    from src.retrieval.hybrid_search import Retriever
    from src.storage.metadata_store import MetadataStore

    store = MetadataStore()
    graph, _ = index_repository(Path(__file__).parents[2] / "demo_repository/mini_shop", store)
    hits = Retriever(store, graph).search("register_user", k=5)
    assert hits[0].symbol == "register_user" and len(hits) <= 5


def test_payment_flow_reaches_checkout_without_models():
    from pathlib import Path

    from src.pipeline import index_repository
    from src.retrieval.hybrid_search import Retriever
    from src.storage.metadata_store import MetadataStore

    store = MetadataStore()
    graph, _ = index_repository(Path(__file__).parents[2] / "demo_repository/mini_shop", store)
    hits = Retriever(store, graph).search("Explain the complete payment flow", k=8)
    assert "OrderService.checkout" in [c.symbol for c in hits]



def test_multi_aspect_query_retrieves_each_library_flow_part():
    from pathlib import Path

    from src.pipeline import index_repository
    from src.retrieval.hybrid_search import Retriever
    from src.storage.metadata_store import MetadataStore

    root = Path(__file__).parents[2] / "demo_repository/library_hub"
    store = MetadataStore()
    graph, _ = index_repository(root, store)
    hits = Retriever(store, graph).search("Explain borrowing, returning and fines", k=8)
    symbols = {chunk.symbol for chunk in hits}
    assert {"LoanService.borrow", "LoanService.return_book", "calculate_fine"} <= symbols
