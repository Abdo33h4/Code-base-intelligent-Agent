"""FAISS exact search. الـ embeddings بتيجي من برا (الموديل في خطوة 3.1)."""
import numpy as np


class VectorStore:
    def __init__(self, ids: list[str], vectors: np.ndarray):
        import faiss
        vectors = np.array(vectors, dtype="float32")        # نسخة عشان منعدلش الأصل
        if vectors.ndim != 2 or len(ids) != len(vectors) or not ids:
            raise ValueError("need one vector per id")
        faiss.normalize_L2(vectors)                          # inner product = cosine
        self.ids = list(ids)
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    def search(self, query: np.ndarray, k: int = 10) -> list[tuple[str, float]]:
        import faiss
        query = np.array(query, dtype="float32").reshape(1, -1)
        faiss.normalize_L2(query)
        scores, positions = self.index.search(query, min(k, len(self.ids)))
        return [(self.ids[p], float(s)) for p, s in zip(positions[0], scores[0])]
