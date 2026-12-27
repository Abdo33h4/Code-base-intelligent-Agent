"""User entity."""
from dataclasses import dataclass


@dataclass
class User:
    email: str
    password: str
    name: str
    id: int | None = None
    active: bool = True
