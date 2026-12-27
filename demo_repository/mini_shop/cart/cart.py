"""Shopping cart."""
from ..utils.errors import OutOfStockError
from ..utils.validators import validate_quantity


class Cart:
    def __init__(self, user_id, inventory):
        self.user_id = user_id
        self.inventory = inventory
        self.items = {}

    def add(self, product_id, quantity=1):
        validate_quantity(quantity)
        total = self.items.get(product_id, 0) + quantity
        if not self.inventory.available(product_id, total):
            raise OutOfStockError("requested quantity is not available")
        self.items[product_id] = total

    def remove(self, product_id):
        self.items.pop(product_id, None)

    def is_empty(self):
        return not self.items

    def clear(self):
        self.items.clear()
