import pytest

from ..auth.login import login
from ..auth.register import register_user
from ..cart.cart import Cart
from ..main import build_app
from ..utils.errors import AuthenticationError, OutOfStockError, ValidationError


@pytest.fixture
def app():
    app = build_app()
    register_user(app["users"], "a@shop.test", "secret123", "A")
    return app


def test_login_and_wrong_password(app):
    token = login(app["users"], app["sessions"], "A@shop.test", "secret123")
    assert app["sessions"].require_user_id(token) == 1
    with pytest.raises(AuthenticationError):
        login(app["users"], app["sessions"], "a@shop.test", "wrongpass1")


def test_duplicate_registration(app):
    with pytest.raises(ValidationError):
        register_user(app["users"], "a@shop.test", "secret123", "A")


def test_checkout_and_cancel(app):
    item = app["catalogue"].add_product("Mouse", 25_000, 5)
    cart = Cart(1, app["inventory"])
    cart.add(item.id, 2)
    order = app["orders"].checkout(cart)
    assert (order.status, order.total, item.stock) == ("paid", 57_000, 3)
    app["orders"].cancel(order.id)
    assert item.stock == 5


def test_cart_respects_stock(app):
    item = app["catalogue"].add_product("Pad", 1_000, 1)
    with pytest.raises(OutOfStockError):
        Cart(1, app["inventory"]).add(item.id, 2)
