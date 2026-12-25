from datetime import date
from decimal import Decimal

from src.models.shareholder import Shareholder
from src.engines.dividend_engine import DividendEngine


RECORD_DATE = date(2027, 1, 15)
FY = "2026-27"


def make_resident(pan="VALID", **kwargs):

    return Shareholder(
        shareholder_id="SH001",
        name="Test Shareholder",
        pan_status=pan,
        residency_status="RESIDENT",
        **kwargs
    )


def test_resident_valid_pan_tds():

    engine = DividendEngine()
    shareholder = make_resident()

    result = engine.process_dividend(
        shareholder, 600, 1000,
        RECORD_DATE, FY
    )

    assert result.gross_paise == 600000
    assert result.tds_paise == 60000
    assert result.net_paise == 540000

def test_dividend_exactly_5000_no_tds():

    engine = DividendEngine()
    shareholder = make_resident()

    result = engine.process_dividend(
        shareholder, 500, 1000,
        RECORD_DATE, FY
    )

    assert result.gross_paise == 500000
    assert result.tds_paise == 0


def test_cumulative_threshold_crossing():

    engine = DividendEngine()
    shareholder = make_resident()

    # First dividend: Rs. 4000

    first = engine.process_dividend(
        shareholder, 400, 1000,
        RECORD_DATE, FY
    )

    # Second dividend: Rs. 2000
    # Cumulative: Rs. 6000

    second = engine.process_dividend(
        shareholder, 200, 1000,
        RECORD_DATE, FY
    )

    assert first.tds_paise == 0

    # TDS on entire current dividend only.

    assert second.tds_paise == 20000


def test_inoperative_pan_tds():

    engine = DividendEngine()

    shareholder = make_resident(
        pan="INOPERATIVE"
    )

    # First cross the threshold.

    engine.cumulative_dividends[
        ("SH001", FY)
    ] = 500001

    result = engine.process_dividend(
        shareholder, 100, 1000,
        RECORD_DATE, FY
    )

    assert result.tds_paise == 20000


def test_form_15g_exemption_with_inoperative_pan():

    engine = DividendEngine()

    shareholder = make_resident(
        pan="INOPERATIVE",
        form_15g_valid=True
    )

    engine.cumulative_dividends[
        ("SH001", FY)
    ] = 600000

    result = engine.process_dividend(
        shareholder, 100, 1000,
        RECORD_DATE, FY
    )

    assert result.tds_paise == 0


def test_non_resident_treaty_rate():

    engine = DividendEngine()

    shareholder = Shareholder(
        shareholder_id="SH002",
        name="Foreign Shareholder",
        pan_status="VALID",
        residency_status="NON_RESIDENT",
        trc_on_file=True,
        treaty_rate=Decimal("10")
    )

    result = engine.process_dividend(
        shareholder, 100, 1000,
        RECORD_DATE, FY
    )

    assert result.tds_paise == 10000


def test_lower_tds_certificate():

    engine = DividendEngine()

    shareholder = Shareholder(
        shareholder_id="SH003",
        name="Certificate Holder",
        pan_status="VALID",
        residency_status="NON_RESIDENT",
        lower_tds_rate=Decimal("5"),
        certificate_limit_paise=40000
    )

    result = engine.process_dividend(
        shareholder, 100, 1000,
        RECORD_DATE, FY
    )

    # First Rs. 400 covered at 5%.
    # Remaining Rs. 600 covered at 20.8%.

    assert result.tds_paise == 2000 + 12480


def test_payout_date():

    engine = DividendEngine()
    shareholder = make_resident()

    result = engine.process_dividend(
        shareholder, 100, 1000,
        RECORD_DATE, FY
    )

    assert result.payout_date == date(2027, 2, 14)