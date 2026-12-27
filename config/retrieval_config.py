"""إعداد البحث المختار على أسئلة tune (خطوة 3.1)."""
EMBEDDER_ID = "BAAI/bge-small-en-v1.5"
EMBEDDER_QUERY_PROMPT = "Represent this sentence for searching relevant passages: "
RERANKER_ID = "cross-encoder/ms-marco-MiniLM-L6-v2"
CANDIDATES = 20
