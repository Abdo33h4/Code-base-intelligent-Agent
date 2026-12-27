"""Order entity."""
from dataclasses import dataclass, field


@dataclass
class Order:
    user_id: int
    items: dict = field(default_factory=dict)
    total: int = 0
    id: int | None = None
    status: str = "pending"
    payment_reference: str | None = None
