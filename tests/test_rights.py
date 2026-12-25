
from datetime import date

import pytest

from src.engines.rights_engine import (
    RightsEngine,
    RETrade,
    RightsApplication
)


CLOSE_DATE = date(2026, 2, 16)
ALLOTMENT_DATE = date(2026, 2, 20)


def make_engine(holidays=None):

    return RightsEngine(
        numerator=1,
        denominator=4,
        issue_price_paise=10000,
        issue_close_date=CLOSE_DATE,
        allotment_date=ALLOTMENT_DATE,
        holidays=holidays
    )


def test_basic_entitlement():

    engine = make_engine()

    result = engine.calculate_entitlements({
        "A": 100,
        "B": 200
    })

    assert result == {
        "A": 25,
        "B": 50
    }


def test_fractional_entitlement_rounds_down():

    engine = make_engine()

    result = engine.calculate_entitlements({
        "A": 7
    })

    assert result["A"] == 1


def test_zero_holding():

    engine = make_engine()

    result = engine.calculate_entitlements({
        "A": 0
    })

    assert result["A"] == 0


def test_invalid_holding():

    engine = make_engine()

    with pytest.raises(ValueError):

        engine.calculate_entitlements({
            "A": -10
        })


def test_trading_cutoff():

    engine = make_engine()

    # Three working days before Monday 16 Feb.
    assert engine.trading_cutoff_date == date(2026, 2, 11)


def test_trade_on_cutoff_accepted():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100,
        "B": 0
    })

    result = engine.process_trades([
        RETrade(
            "T1", "A", "B", 10,
            date(2026, 2, 11)
        )
    ])

    assert result[0].status == "ACCEPTED"
    assert engine.re_balances["A"] == 15
    assert engine.re_balances["B"] == 10


def test_trade_after_cutoff_rejected():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100,
        "B": 0
    })

    result = engine.process_trades([
        RETrade(
            "T1", "A", "B", 10,
            date(2026, 2, 12)
        )
    ])

    assert result[0].status == "REJECTED"
    assert engine.re_balances["A"] == 25


def test_insufficient_re_trade_rejected():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100,
        "B": 0
    })

    result = engine.process_trades([
        RETrade(
            "T1", "A", "B", 30,
            date(2026, 2, 11)
        )
    ])

    assert result[0].status == "REJECTED"


def test_partial_application():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100
    })

    result = engine.process_applications([
        RightsApplication(
            "A", 15, 0,
            date(2026, 2, 10)
        )
    ])

    assert result["A"].total_shares_allotted == 15
    assert result["A"].lapsed_res == 10


def test_full_application():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100
    })

    result = engine.process_applications([
        RightsApplication(
            "A", 25, 0,
            date(2026, 2, 10)
        )
    ])

    assert result["A"].total_shares_allotted == 25
    assert result["A"].lapsed_res == 0


def test_application_exceeding_re_balance():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100
    })

    with pytest.raises(ValueError):

        engine.process_applications([
            RightsApplication(
                "A", 30, 0,
                date(2026, 2, 10)
            )
        ])


def test_re_transfer_then_application():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100,
        "B": 0
    })

    engine.process_trades([
        RETrade(
            "T1", "A", "B", 10,
            date(2026, 2, 11)
        )
    ])

    result = engine.process_applications([
        RightsApplication(
            "B", 10, 0,
            date(2026, 2, 12)
        )
    ])

    assert result["B"].total_shares_allotted == 10
    assert result["A"].lapsed_res == 15


def test_additional_allocation():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 400 * 4,
        "B": 300 * 4,
        "C": 200 * 4,
        "D": 100 * 4
    })

    result = engine.process_applications([
        RightsApplication("A", 400, 100, date(2026, 2, 10)),
        RightsApplication("B", 200, 100, date(2026, 2, 10)),
        RightsApplication("C", 200, 100, date(2026, 2, 10)),
        RightsApplication("D", 100, 0, date(2026, 2, 10))
    ])

    assert result["A"].additional_allocated == 33
    assert result["B"].additional_allocated == 33
    assert result["C"].additional_allocated == 33


def test_rights_cost_basis():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100
    })

    result = engine.process_applications([
        RightsApplication(
            "A", 25, 0,
            date(2026, 2, 10)
        )
    ])

    assert result["A"].cost_basis_paise == 10000
    assert result["A"].amount_payable_paise == 250000


def test_unapplied_res_lapse():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100
    })

    result = engine.process_applications([])

    assert result["A"].lapsed_res == 25
    assert result["A"].total_shares_allotted == 0


def test_issue_price_must_be_positive():

    with pytest.raises(ValueError):

        RightsEngine(
            1, 4, 0,
            CLOSE_DATE,
            ALLOTMENT_DATE
        )


def test_application_after_issue_close():

    engine = make_engine()

    engine.calculate_entitlements({
        "A": 100
    })

    with pytest.raises(ValueError):

        engine.process_applications([
            RightsApplication(
                "A", 25, 0,
                date(2026, 2, 17)
            )
        ])
