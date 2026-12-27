from dataclasses import dataclass
from datetime import date


@dataclass
class Loan:
    id: int
    member_id: int
    isbn: str
    due: date
    returned: bool = False
