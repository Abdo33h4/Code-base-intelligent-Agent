"""Product entity."""
from dataclasses import dataclass


@dataclass
class Product:
    name: str
    price: int
    stock: int
    id: int | None = None
    category: str = "general"
