from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Transaction:
    product_id: int
    transaction_type: str
    quantity: int
    note: str = ""
    timestamp: str = field(
        default_factory=lambda: datetime.now(
            timezone.utc
        ).isoformat()
    )
    id: Optional[int] = None

    def __post_init__(self):
        self.transaction_type = (
            self.transaction_type.strip().upper()
        )
        self.note = self.note.strip()

        if self.product_id <= 0:
            raise ValueError("Invalid product ID")

        if self.transaction_type not in ("IN", "OUT"):
            raise ValueError("Transaction type must be IN or OUT")

        if type(self.quantity) is not int or self.quantity <= 0:
            raise ValueError("Quantity must be a positive integer")

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "transaction_type": self.transaction_type,
            "quantity": self.quantity,
            "note": self.note,
            "timestamp": self.timestamp
        }