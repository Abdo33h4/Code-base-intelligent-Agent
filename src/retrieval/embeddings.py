"""تحميل الـ embedder والـ reranker. المكتبات بتتحمل بس وقت الاستخدام."""


def _device_kwargs():
    import torch
    big = torch.cuda.is_available() and (torch.cuda.device_count() > 1
           or torch.cuda.get_device_properties(0).total_memory > 8e9)
    if big:                                  # كارت صغير: نسيبه للـ LLM
        return f"cuda:{torch.cuda.device_count() - 1}", {"dtype": torch.float16}  # GPU 0 للـ LLM
    return "cpu", {}                       # CPU fallback


def load_embedder(model_id: str, query_prompt: str | None = None):
    """يرجّع (embed_documents, embed_query)."""
    from sentence_transformers import SentenceTransformer
    device, kwargs = _device_kwargs()
    model = SentenceTransformer(model_id, device=device, model_kwargs=kwargs)

    def documents(texts):
        return model.encode(texts, batch_size=16, normalize_embeddings=True)

    def query(text):
        extra = {"prompt": query_prompt} if query_prompt else \
            ({"prompt_name": "query"} if "query" in model.prompts else {})
        return model.encode([text], normalize_embeddings=True, **extra)[0]

    return documents, query


def load_reranker(model_id: str):
    """يرجّع function تدي score لكل (query, text)."""
    from sentence_transformers import CrossEncoder
    device, kwargs = _device_kwargs()
    model = CrossEncoder(model_id, device=device, model_kwargs=kwargs, max_length=512)
    return lambda query, texts: [float(s) for s in model.predict([(query, t) for t in texts])]
