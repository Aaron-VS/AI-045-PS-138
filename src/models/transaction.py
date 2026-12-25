from dataclasses import dataclass
from datetime import date


@dataclass
class Transaction:

    transaction_id: str
    shareholder_id: str
    trade_date: date
    transaction_type: str
    quantity: int

    def __post_init__(self):

        self.transaction_type = self.transaction_type.upper()

        if self.transaction_type not in ("BUY", "SELL"):
            raise ValueError("Transaction type must be BUY or SELL")

        if self.quantity <= 0:
            raise ValueError("Quantity must be positive")