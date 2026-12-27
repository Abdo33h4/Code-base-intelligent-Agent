
"""BM25 + vector + RRF، ومعاهم reranking و graph expansion اختياريين."""
from src.retrieval.fusion import interleave, query_variants, rrf
from src.retrieval.vector_store import VectorStore


class Retriever:
    def __init__(self, store, graph, embedder=None, reranker=None):
        self.store, self.graph, self.reranker = store, graph, reranker
        self.chunks = {c.chunk_id: c for c in store.chunks()}
        self.vectors = None

        if embedder:
            documents, self.embed_query = embedder
            texts = [f"{c.header}\n{c.text}" for c in self.chunks.values()]
            self.vectors = VectorStore(list(self.chunks), documents(texts))

        self.by_node = {}
        for c in self.chunks.values():
            if c.symbol:
                self.by_node.setdefault(
                    f"{c.path}::{c.symbol}", []
                ).append(c.chunk_id)

    def keyword(self, query, k=20):
        return [i for i, _ in self.store.keyword_search(query, k)]

    def dense(self, query, k=20):
        return [
            i for i, _ in self.vectors.search(self.embed_query(query), k)
        ]

    def hybrid(self, query, k=20):
        return rrf([
            self.keyword(query, k),
            self.dense(query, k)
        ])[:k]

    def rerank(self, query, ids):
        scores = self.reranker(
            query,
            [
                f"{self.chunks[i].header}\n{self.chunks[i].text}"
                for i in ids
            ]
        )
        return [
            i for _, i in sorted(
                zip(scores, ids),
                key=lambda pair: -pair[0]
            )
        ]

    def expand(self, ids, seeds=3, per_seed=2):
        """يحط جيران أول النتايج (callees ثم callers) بعدها على طول."""
        neighbours = []

        code = [
            i for i in ids
            if self.chunks[i].kind in ("function", "method")
        ]

        first = code[:seeds]

        for chunk_id in first:
            c = self.chunks[chunk_id]
            node = f"{c.path}::{c.symbol}" if c.symbol else c.path

            if node not in self.graph.graph:
                continue

            graph = self.graph.graph

            linked = [
                t for _, t, d in graph.out_edges(node, data=True)
                if d["kind"] == "calls"
                and d["confidence"] != "uncertain"
            ]

            linked += [
                s for s, _, d in graph.in_edges(node, data=True)
                if d["kind"] == "calls"
            ]

            fresh = [
                i for n in linked
                for i in self.by_node.get(n, [])
                if i not in first and i not in neighbours
            ]

            neighbours += fresh[:per_seed]

        module = [
            i for i in ids
            if self.chunks[i].kind == "module"
            and i not in neighbours
        ]

        rest = [
            i for i in ids
            if i not in first and i not in module
        ]

        return list(dict.fromkeys(
            first + neighbours + rest + module
        ))

    def search(self, query, k=8):
        """بحث متعدد الجوانب، ثم rerank لكل جانب، ثم graph expansion."""
        variants = query_variants(query)
        rankings = []

        for variant in variants:
            ids = (
                self.hybrid(variant)
                if self.vectors
                else self.keyword(variant)
            )

            print(f"\nQUERY: {variant}")

            print(
                "PUT_BACK IN RAW RESULTS:",
                [
                    (i, self.chunks[i].symbol)
                    for i in ids
                    if "put_back" in (self.chunks[i].symbol or "")
                ]
            )

            if self.reranker and ids:
                ids = self.rerank(variant, ids)

            rankings.append(ids)

            # Keep the complete question results first.
            # Then add unique results from the query variants.
            ids = list(dict.fromkeys(
                rankings[0] + interleave(rankings[1:])
            ))

        print(
            "\nPUT_BACK BEFORE EXPANSION:",
            [
                (i, self.chunks[i].symbol)
                for i in ids
                if "put_back" in (self.chunks[i].symbol or "")
            ]
        )

        expanded = self.expand(ids)

        print(
            "\nPUT_BACK AFTER EXPANSION:",
            [
                (i, self.chunks[i].symbol)
                for i in expanded
                if "put_back" in (self.chunks[i].symbol or "")
            ]
        )

        # Check the exact position of put_back after expansion
        put_back_id = next(
            (
                i for i in expanded
                if "put_back" in (self.chunks[i].symbol or "")
            ),
            None
        )

        if put_back_id:
            print(
                "\nPUT_BACK POSITION AFTER EXPANSION:",
                expanded.index(put_back_id) + 1
            )

            print(
                "PUT_BACK IN FINAL TOP K:",
                put_back_id in expanded[:k]
            )
        else:
            print("\nPUT_BACK NOT FOUND AFTER EXPANSION")

        print("\nFINAL TOP K:")
        for rank, chunk_id in enumerate(expanded[:k], 1):
            print(
                rank,
                self.chunks[chunk_id].symbol,
                chunk_id
            )

        return [
            self.chunks[i]
            for i in expanded[:k]
        ]
