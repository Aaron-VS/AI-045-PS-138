from datetime import date

import pytest

from src.engines.holding_engine import HoldingEngine
from src.models.transaction import Transaction


def test_buy_before_record_date():

    transactions = [
        Transaction(
            "T001", "SH001",
            date(2027, 1, 7), "BUY", 100
        )
    ]

    engine = HoldingEngine(transactions)

    result = engine.calculate_holding(
        "SH001",
        date(2027, 1, 8)
    )

    assert result == 100


def test_buy_on_ex_date_not_eligible():

    transactions = [
        Transaction(
            "T001", "SH001",
            date(2027, 1, 8), "BUY", 100
        )
    ]

    engine = HoldingEngine(transactions)

    result = engine.calculate_holding(
        "SH001",
        date(2027, 1, 8)
    )

    assert result == 0


def test_sell_before_record_date():

    transactions = [
        Transaction(
            "T001", "SH001",
            date(2027, 1, 6), "BUY", 100
        ),
        Transaction(
            "T002", "SH001",
            date(2027, 1, 7), "SELL", 40
        )
    ]

    engine = HoldingEngine(transactions)

    result = engine.calculate_holding(
        "SH001",
        date(2027, 1, 8)
    )

    assert result == 60


def test_buy_on_previous_working_day():

    transactions = [
        Transaction(
            "T001", "SH001",
            date(2027, 1, 7), "BUY", 50
        )
    ]

    engine = HoldingEngine(transactions)

    result = engine.calculate_holding(
        "SH001",
        date(2027, 1, 8)
    )

    assert result == 50


def test_insufficient_holding():

    transactions = [
        Transaction(
            "T001", "SH001",
            date(2027, 1, 7), "SELL", 50
        )
    ]

    engine = HoldingEngine(transactions)

    with pytest.raises(ValueError):

        engine.calculate_holding(
            "SH001",
            date(2027, 1, 8),
            opening_balance=20
        )

def test_buy_after_record_date():

    transactions = [
        Transaction(
            "T001", "SH001",
            date(2027, 1, 11), "BUY", 100
        )
    ]

    engine = HoldingEngine(transactions)

    result = engine.calculate_holding(
        "SH001",
        date(2027, 1, 8)
    )

    assert result == 0


def test_zero_holding_on_record_date():

    transactions = [
        Transaction(
            "T001", "SH001",
            date(2027, 1, 5), "BUY", 100
        ),
        Transaction(
            "T002", "SH001",
            date(2027, 1, 7), "SELL", 100
        ),
        Transaction(
            "T003", "SH001",
            date(2027, 1, 11), "BUY", 50
        )
    ]

    engine = HoldingEngine(transactions)

    result = engine.calculate_holding(
        "SH001",
        date(2027, 1, 8)
    )

    assert result == 0