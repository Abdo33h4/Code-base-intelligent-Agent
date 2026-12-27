"""Chooses how to charge the customer."""
from ..utils.errors import PaymentError


class PaymentProcessor:
    def __init__(self, gateway):
        self.gateway = gateway

    def process_payment(self, amount, method):
        if amount <= 0:
            raise PaymentError("amount must be positive")
        handler = getattr(self.gateway, f"charge_{method}", None)
        if handler is None:
            raise PaymentError(f"unsupported payment method: {method}")
        return handler(amount)
