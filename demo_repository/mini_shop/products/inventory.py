"""Stock reservation."""
from ..utils.errors import OutOfStockError


class Inventory:
    def __init__(self, products):
        self.products = products

    def available(self, product_id, quantity):
        return self.products.require(product_id).stock >= quantity

    def reserve(self, product_id, quantity):
        product = self.products.require(product_id)
        if product.stock < quantity:
            raise OutOfStockError(f"not enough stock for {product.name}")
        product.stock -= quantity
        self.products.save(product)

    def release(self, product_id, quantity):
        product = self.products.require(product_id)
        product.stock += quantity
        self.products.save(product)
