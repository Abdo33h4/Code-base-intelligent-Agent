"""Wires the services together and runs a demo purchase."""
from .auth.login import login
from .auth.register import register_user
from .auth.sessions import SessionStore
from .cart.cart import Cart
from .db.connection import connect
from .orders.service import OrderRepository, OrderService
from .payments.gateway import MockGateway
from .payments.processor import PaymentProcessor
from .products.inventory import Inventory
from .products.service import ProductRepository, ProductService
from .users.repository import UserRepository
from .users.service import UserService


def build_app():
    database = connect()
    products = ProductRepository(database)
    inventory = Inventory(products)
    return {
        "users": UserService(UserRepository(database)),
        "sessions": SessionStore(),
        "catalogue": ProductService(products),
        "inventory": inventory,
        "orders": OrderService(OrderRepository(database), products, inventory,
                               PaymentProcessor(MockGateway())),
    }


def main():
    app = build_app()
    register_user(app["users"], "demo@shop.test", "secret123", "Demo")
    token = login(app["users"], app["sessions"], "demo@shop.test", "secret123")
    mouse = app["catalogue"].add_product("Mouse", 25_000, 5)
    cart = Cart(app["sessions"].require_user_id(token), app["inventory"])
    cart.add(mouse.id, 2)
    order = app["orders"].checkout(cart)
    print(order.status, order.total)


if __name__ == "__main__":
    main()
