from datetime import date

from src.utils.date_utils import settlement_date


class HoldingEngine:

    def __init__(self, transactions, holidays=None):

        self.transactions = transactions
        self.holidays = holidays or set()

    def calculate_holding(
        self,
        shareholder_id,
        record_date,
        opening_balance=0
    ):

        balance = opening_balance

        if opening_balance < 0:
            raise ValueError("Opening balance cannot be negative")

        settled_transactions = []

        for transaction in self.transactions:

            if transaction.shareholder_id != shareholder_id:
                continue

            settlement = settlement_date(
                transaction.trade_date,
                self.holidays
            )

            if settlement <= record_date:
                settled_transactions.append(
                    (settlement, transaction)
                )

        # Process transactions in settlement-date order.
        settled_transactions.sort(
            key=lambda item: item[0]
        )

        for settlement, transaction in settled_transactions:

            if transaction.transaction_type == "BUY":

                balance += transaction.quantity

            elif transaction.transaction_type == "SELL":

                balance -= transaction.quantity

                if balance < 0:
                    raise ValueError(
                        f"Insufficient holdings for "
                        f"{shareholder_id} on {settlement}"
                    )

        return balance