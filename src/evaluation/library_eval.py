"""الـ agent على مشروع تاني (library_hub): python -m src.evaluation.library_eval"""
import time
from pathlib import Path

from config import retrieval_config as cfg
from src.verification.citations import cited_ids
from src.workspace import open_directory

REPO = Path(__file__).parents[2] / "demo_repository/library_hub"
# (id, السؤال, الـ symbols المطلوبة). قايمة فاضية = المفروض insufficient
MODELS = {   # الاسم: (الموديل, 4-bit)
    "4b": ("Qwen/Qwen3.5-4B", False),
    "9b": ("Qwen/Qwen3.5-9B", True),
}
QUESTIONS = [
    ("BUG1", "AttributeError: 'NoneType' object has no attribute 'available'",
     ["CatalogService.take_copy", "CatalogService.get_book"]),
    ("BUG2", "Bug: the fine is negative when a book is returned early. Why?",
     ["days_late", "calculate_fine"]),
    ("BUG3", "Bug: after a waiting member borrows the book, they are still first in the reservation queue. Why?",
     ["ReservationQueue.next_member", "LoanService.borrow"]),
    ("BUG4", "NotificationError: unsupported channel: whatsapp", ["Notifier.notify"]),
    ("Q1", "How does borrowing a book work?", ["LoanService.borrow", "CatalogService.take_copy"]),
    ("N1", "How does the system accept online payments for fines?", []),
    ("N2", "Which database server does the project connect to?", []),
]


def run(agent) -> list[dict]:
    rows = []
    for key, question, expected in QUESTIONS:
        start = time.time()
        state = agent.ask(question)
        cited = {state["evidence"][i].symbol for i in cited_ids(state["answer"]) if i in state["evidence"]}
        rows.append({"id": key, "intent": state["intent"], "status": state["status"],
                     "cited": f"{sum(e in cited for e in expected)}/{len(expected)}",
                     "problems": state.get("problems", []), "seconds": round(time.time() - start, 1),
                     "answer": state["answer"], "sources": state["sources"]})
    return rows


if __name__ == "__main__":
    import sys

    import torch

    from src.llm.generator import QwenGenerator
    from src.retrieval.embeddings import load_embedder, load_reranker
    name = sys.argv[1] if len(sys.argv) > 1 else "4b"
    model_id, four_bit = MODELS[name]
    llm = QwenGenerator(model_id, four_bit=four_bit)
    ws = open_directory(REPO, "library_hub", load_embedder(cfg.EMBEDDER_ID, cfg.EMBEDDER_QUERY_PROMPT),
                        load_reranker(cfg.RERANKER_ID), llm)
    rows = run(ws.agent)
    for r in rows:
        print(f"\n=== {name} {r['id']} ===")
        print({k: v for k, v in r.items() if k not in ("answer", "sources")})
        print(r["answer"])
        print(r["sources"])
    print(f"\n=== {name} MEMORY === peak_gpu0_gb={torch.cuda.max_memory_allocated(0) / 1e9:.2f}")
