"""يتأكد إن المشاكل المزروعة موجودة، وإن ملف الأدلة مطابق للكود."""
import json
import sys
from pathlib import Path

import pytest

from benchmark.build_evidence import build_evidence

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "demo_repository"))

from mini_shop.auth.login import login            # noqa: E402
from mini_shop.cart.cart import Cart              # noqa: E402
from mini_shop.main import build_app              # noqa: E402
from mini_shop.utils.errors import PaymentError   # noqa: E402


def test_planted_bug_unknown_user():
    app = build_app()
    with pytest.raises(AttributeError, match="password"):
        login(app["users"], app["sessions"], "nobody@shop.test", "secret123")


def test_planted_bug_stock_not_released():
    app = build_app()
    item = app["catalogue"].add_product("TV", 600_000, 2)
    cart = Cart(1, app["inventory"])
    cart.add(item.id, 1)
    with pytest.raises(PaymentError):
        app["orders"].checkout(cart)
    assert item.stock == 1 and app["orders"].history(1)[0].status == "pending"


def test_expected_evidence_is_current():
    saved = json.loads((ROOT / "benchmark/expected_evidence.json").read_text(encoding="utf-8"))
    assert saved == build_evidence()
