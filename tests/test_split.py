
from datetime import date
from fractions import Fraction

import pytest

from src.engines.split_engine import SplitEngine, SplitLot


def make_lot(
    quantity=100,
    cost=5000000,
    shareholder="SH001",
    acquisition_date=date(2026, 1, 10)
):
    return SplitLot(
        shareholder_id=shareholder,
        quantity=quantity,
        total_cost_basis_paise=cost,
        acquisition_date=acquisition_date
    )


def test_basic_split():

    engine = SplitEngine()

    result = engine.process_split(
        [make_lot()],
        1000,
        200
    )

    assert result[0].quantity == 500


def test_cost_basis_per_share():

    engine = SplitEngine()

    result = engine.process_split(
        [make_lot()],
        1000,
        200
    )

    assert result[0].cost_per_share_paise == 10000


def test_total_cost_basis_unchanged():

    engine = SplitEngine()

    original = make_lot()

    result = engine.process_split(
        [original],
        1000,
        200
    )

    assert result[0].total_cost_basis_paise == 5000000


def test_acquisition_date_preserved():

    engine = SplitEngine()

    original_date = date(2025, 5, 10)

    result = engine.process_split(
        [make_lot(acquisition_date=original_date)],
        1000,
        200
    )

    assert result[0].acquisition_date == original_date


def test_multiple_acquisition_lots():

    engine = SplitEngine()

    lots = [
        make_lot(100, 5000000),
        make_lot(50, 3000000, acquisition_date=date(2026, 2, 10))
    ]

    result = engine.process_split(
        lots,
        1000,
        200
    )

    assert result[0].quantity == 500
    assert result[1].quantity == 250

    assert result[0].total_cost_basis_paise == 5000000
    assert result[1].total_cost_basis_paise == 3000000


def test_zero_holding():

    engine = SplitEngine()

    result = engine.process_split(
        [make_lot(quantity=0, cost=0)],
        1000,
        200
    )

    assert result[0].quantity == 0


def test_invalid_face_value():

    engine = SplitEngine()

    with pytest.raises(ValueError):

        engine.process_split(
            [make_lot()],
            0,
            200
        )


def test_invalid_split_factor():

    engine = SplitEngine()

    with pytest.raises(ValueError):

        engine.process_split(
            [make_lot()],
            1000,
            300
        )


def test_negative_quantity():

    engine = SplitEngine()

    with pytest.raises(ValueError):

        engine.process_split(
            [make_lot(quantity=-10)],
            1000,
            200
        )


def test_cost_per_share_uses_exact_fraction():

    engine = SplitEngine()

    result = engine.process_split(
        [make_lot(quantity=3, cost=10000)],
        1000,
        200
    )

    assert result[0].cost_per_share_paise == Fraction(2000, 3)
