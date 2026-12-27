# Retrieval comparison on MiniShop (Kaggle T4, run by the user)

8 tune and 8 test questions. Selection used tune; test is a check.

| Method | tune R@5 | tune MRR | tune NDCG@10 | test R@5 | test MRR | test NDCG@10 | test ms |
|---|---|---|---|---|---|---|---|
| BM25 | 0.483 | 0.607 | 0.483 | 0.509 | 0.587 | 0.535 | 0.2 |
| Qwen3-0.6B vector | 0.350 | 0.576 | 0.369 | 0.611 | 0.681 | 0.595 | 50 |
| bge-small vector | 0.350 | 0.714 | 0.428 | 0.704 | 0.889 | 0.725 | 11 |
| bge-small hybrid | 0.379 | 0.706 | 0.504 | 0.676 | 0.652 | 0.608 | 10 |
| bge-small hybrid+graph | 0.567 | 0.690 | 0.548 | 0.815 | 0.657 | 0.685 | 11 |
| bge-small hybrid+MiniLM | 0.531 | 0.814 | 0.572 | 0.667 | 0.847 | 0.752 | 27 |
| **bge-small hybrid+MiniLM+graph** | 0.586 | 0.804 | 0.602 | 0.815 | 0.861 | 0.792 | 26 |
| bge-small hybrid+bge-base+graph | 0.376 | 0.544 | 0.421 | 0.796 | 0.759 | 0.741 | 47 |

**Chosen:** bge-small + MiniLM + graph expansion. It ties Qwen3 on tune with the same
reranker and graph, is smaller and was faster.

**Caveats:** tiny benchmark written together with the demo repo; B1 (NoneType traceback)
is still missed at top 5; bge-small and MiniLM read at most 512 tokens, not yet tested on
long code; expansion settings were not tuned.

## Later change: graph expansion seeds (keyword-only mode, measured locally)

Expansion now starts from functions and methods, and import-only chunks rank last.

| Split | R@5 before | R@5 after | R@10 before | R@10 after | MRR before | MRR after |
|---|---|---|---|---|---|---|
| tune | 0.567 | 0.662 | 0.662 | 0.710 | 0.594 | 0.873 |
| test | 0.704 | 0.741 | 0.880 | 0.917 | 0.615 | 0.731 |

The table with embeddings and reranker above was measured before this change and has not
been rerun.
