"""قياس المراجع على جمل عارفين إجابتها: python -m src.evaluation.judge_eval (محتاج GROQ_API_KEY)"""
import os
from pathlib import Path

from src.llm.api import ApiGenerator
from src.pipeline import index_repository
from src.storage.metadata_store import MetadataStore
from src.verification.judge import JUDGE_MODEL, review

SHOP = Path(__file__).parents[2] / "demo_repository/mini_shop"
SYMBOLS = ["OrderService.checkout", "PaymentProcessor.process_payment", "MockGateway.charge_card",
           "MockGateway.charge_wallet", "login", "UserService.get_user", "Inventory.available"]
CLAIMS = [   # (الجملة, صح ولا غلط)
    ("`checkout` reserves inventory before it processes the payment.", True),
    ("`checkout` releases the reserved stock when the payment fails.", False),
    ("`charge_card` raises `PaymentError` when the amount exceeds `CARD_LIMIT`.", True),
    ("Both `charge_card` and `charge_wallet` raise `PaymentError` on failure.", False),
    ("`process_payment` picks the gateway method using `getattr`.", True),
    ("`process_payment` accepts a negative amount without raising.", False),
    ("`login` reads `user.password` without checking whether `user` is `None`.", True),
    ("`login` checks that the user exists before reading the password.", False),
    ("`get_user` returns whatever `find_by_email` returns.", True),
    ("`get_user` raises `NotFoundError` when the email is unknown.", False),
    ("`available` returns a boolean, not the stock count.", True),
    ("`available` returns the number of items left in stock.", False),
]


def run(judge) -> dict:
    store = MetadataStore()
    index_repository(SHOP, store)
    chunks = [c for name in SYMBOLS for c in store.find_symbol(name) if c.symbol and c.symbol.endswith(name)]
    evidence = {f"E{n}": c for n, c in enumerate(chunks, 1)}
    flagged = {f["claim"] for f in review(judge, [c for c, _ in CLAIMS], evidence)}
    wrong = [c for c, ok in CLAIMS if not ok]
    return {"caught": sum(c in flagged for c in wrong), "wrong_total": len(wrong),
            "false_alarms": sum(c in flagged for c, ok in CLAIMS if ok),
            "missed": [c for c in wrong if c not in flagged]}


if __name__ == "__main__":
    print(run(ApiGenerator(os.environ["GROQ_API_KEY"], JUDGE_MODEL)))
