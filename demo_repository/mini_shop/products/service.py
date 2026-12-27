"""Catalogue use cases."""
from ..db.base import BaseRepository
from ..utils.errors import ValidationError
from .models import Product


class ProductRepository(BaseRepository):
    table_name = "products"


class ProductService:
    def __init__(self, repository):
        self.repository = repository

    def add_product(self, name, price, stock, category="general"):
        if price <= 0 or stock < 0:
            raise ValidationError("invalid price or stock")
        return self.repository.save(Product(name, price, stock, category=category))

    def search(self, text):
        wanted = text.lower()
        return [p for p in self.repository.all() if wanted in p.name.lower()]

    def by_category(self, category):
        return [p for p in self.repository.all() if p.category == category]

    def change_price(self, product_id, price):
        if price <= 0:
            raise ValidationError("price must be positive")
        product = self.repository.require(product_id)
        product.price = price
        return self.repository.save(product)
