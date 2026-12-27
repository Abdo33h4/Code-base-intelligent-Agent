"""Mock payment gateway. No real money is involved."""
from ..config import CARD_LIMIT
from ..utils.errors import PaymentError


class MockGateway:
    def __init__(self):
        self.charges = []

    def charge_card(self, amount):
        if amount > CARD_LIMIT:
            raise PaymentError("card declined: limit exceeded")
        self.charges.append(("card", amount))
        return f"card-{len(self.charges)}"

    def charge_wallet(self, amount):
        self.charges.append(("wallet", amount))
        return f"wallet-{len(self.charges)}"
