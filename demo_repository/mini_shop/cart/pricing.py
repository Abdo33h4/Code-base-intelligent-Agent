"""Price calculation. All amounts are integer cents."""
from ..config import FREE_SHIPPING_THRESHOLD, SHIPPING_FEE, TAX_PERCENT


def subtotal(items, products):
    return sum(products.require(pid).price * qty for pid, qty in items.items())


def apply_discount(amount, code):
    rates = {"WELCOME10": 10, "SALE20": 20}
    return amount - amount * rates.get(code, 0) // 100


def shipping_fee(amount):
    return 0 if amount >= FREE_SHIPPING_THRESHOLD else SHIPPING_FEE


def order_total(items, products, code=None):
    amount = apply_discount(subtotal(items, products), code)
    tax = amount * TAX_PERCENT // 100
    return amount + tax + shipping_fee(amount)
