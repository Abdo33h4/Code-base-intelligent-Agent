from dataclasses import dataclass


@dataclass
class Member:
    id: int
    name: str
    role: str = "student"
    channel: str = "email"
    unpaid_fines: int = 0
