"""Checkout and order history."""
from ..cart.pricing import order_total
from ..db.base import BaseRepository
from ..utils.errors import ValidationError
from .models import Order


class OrderRepository(BaseRepository):
    table_name = "orders"

    def for_user(self, user_id):
        return [order for order in self.all() if order.user_id == user_id]


class OrderService:
    def __init__(self, orders, products, inventory, payments):
        self.orders = orders
        self.products = products
        self.inventory = inventory
        self.payments = payments

    def checkout(self, cart, method="card", code=None):
        if cart.is_empty():
            raise ValidationError("cart is empty")
        total = order_total(cart.items, self.products, code)
        for product_id, quantity in cart.items.items():
            self.inventory.reserve(product_id, quantity)
        order = self.orders.save(Order(cart.user_id, dict(cart.items), total))
        order.payment_reference = self.payments.process_payment(total, method)
        order.status = "paid"
        self.orders.save(order)
        cart.clear()
        return order

    def cancel(self, order_id):
        order = self.orders.require(order_id)
        if order.status == "cancelled":
            return order
        for product_id, quantity in order.items.items():
            self.inventory.release(product_id, quantity)
        order.status = "cancelled"
        return self.orders.save(order)

    def history(self, user_id):
        return self.orders.for_user(user_id)
