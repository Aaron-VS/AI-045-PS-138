
from datetime import date
from fractions import Fraction

import pytest

from src.engines.bonus_engine import BonusEngine


ALLOTMENT_DATE = date(2027, 2, 1)


def test_basic_bonus_calculation():

    engine = BonusEngine()

    results = engine.process_bonus(
        {"SH001": 100},
        1,
        1,
        10000,
        ALLOTMENT_DATE
    )

    assert results["SH001"].bonus_shares == 100
    assert results["SH001"].fractional_entitlement == 0


def test_fractional_bonus_7_shares():

    engine = BonusEngine()

    results = engine.process_bonus(
        {"SH001": 7},
        1,
        2,
        10000,
        ALLOTMENT_DATE
    )

    result = results["SH001"]

    assert result.bonus_shares == 3
    assert result.fractional_entitlement == Fraction(1, 2)


def test_multiple_shareholders_fraction_aggregation():

    engine = BonusEngine()

    holdings = {
        "SH001": 7,
        "SH002": 5,
        "SH003": 3
    }

    results = engine.process_bonus(
        holdings,
        1,
        2,
        10000,
        ALLOTMENT_DATE
    )

    total_fraction = sum(
        (
            result.fractional_entitlement
            for result in results.values()
        ),
        Fraction(0)
    )

    assert total_fraction == Fraction(3, 2)


def test_trustee_proceeds_distribution():

    engine = BonusEngine()

    results = engine.process_bonus(
        {"SH001": 7},
        1,
        2,
        10000,
        ALLOTMENT_DATE
    )

    assert results["SH001"].fractional_proceeds_paise == 5000


def test_pro_rata_distribution():

    engine = BonusEngine()

    results = engine.process_bonus(
        {
            "SH001": 7,
            "SH002": 7
        },
        1,
        2,
        10000,
        ALLOTMENT_DATE
    )

    assert results["SH001"].fractional_proceeds_paise == 5000
    assert results["SH002"].fractional_proceeds_paise == 5000


def test_bonus_cost_basis_is_zero():

    engine = BonusEngine()

    results = engine.process_bonus(
        {"SH001": 100},
        1,
        1,
        10000,
        ALLOTMENT_DATE
    )

    assert results["SH001"].cost_basis_paise == 0


def test_bonus_acquisition_date():

    engine = BonusEngine()

    results = engine.process_bonus(
        {"SH001": 100},
        1,
        1,
        10000,
        ALLOTMENT_DATE
    )

    assert results["SH001"].acquisition_date == ALLOTMENT_DATE


def test_zero_holding():

    engine = BonusEngine()

    results = engine.process_bonus(
        {"SH001": 0},
        1,
        2,
        10000,
        ALLOTMENT_DATE
    )

    assert results["SH001"].bonus_shares == 0
    assert results["SH001"].fractional_entitlement == 0


def test_invalid_bonus_ratio():

    engine = BonusEngine()

    with pytest.raises(ValueError):

        engine.process_bonus(
            {"SH001": 100},
            0,
            2,
            10000,
            ALLOTMENT_DATE
        )


def test_negative_holding():

    engine = BonusEngine()

    with pytest.raises(ValueError):

        engine.process_bonus(
            {"SH001": -10},
            1,
            2,
            10000,
            ALLOTMENT_DATE
        )


def test_fractional_payouts_reconcile():

    engine = BonusEngine()

    results = engine.process_bonus(
        {
            "SH001": 7,
            "SH002": 5,
            "SH003": 3
        },
        1,
        2,
        10001,
        ALLOTMENT_DATE
    )

    total_paid = sum(
        result.fractional_proceeds_paise
        for result in results.values()
    )

    assert total_paid == 15002
