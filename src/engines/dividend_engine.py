from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP


# Financial constants

PAISE_PER_RUPEE = 100

DIVIDEND_THRESHOLD = 500000  # Rs. 5000

RESIDENT_TDS_VALID_PAN = Decimal("10")
RESIDENT_TDS_INVALID_PAN = Decimal("20")

NON_RESIDENT_TDS = Decimal("20")
CESS_RATE = Decimal("4")


@dataclass
class DividendResult:

    shareholder_id: str
    gross_paise: int
    tds_paise: int
    net_paise: int
    payout_date: date


class DividendEngine:

    def __init__(self):

        # Cumulative dividends for each shareholder
        # in each financial year.

        self.cumulative_dividends = {}

        # Amount of certificate limit already consumed.

        self.certificate_used = {}

    @staticmethod
    def calculate_tax(amount_paise, rate):

        tax = (
            Decimal(amount_paise)
            * rate
            / Decimal("100")
        )

        return int(
            tax.quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP
            )
        )

    def get_resident_rate(self, shareholder):

        if shareholder.pan_status == "VALID":
            return RESIDENT_TDS_VALID_PAN

        return RESIDENT_TDS_INVALID_PAN

    def get_non_resident_rate(self, shareholder):

        normal_rate = (
            NON_RESIDENT_TDS
            + CESS_RATE * NON_RESIDENT_TDS / Decimal("100")
        )

        if (
            shareholder.trc_on_file
            and shareholder.treaty_rate is not None
        ):

            normal_rate = min(
                normal_rate,
                shareholder.treaty_rate
            )

        return normal_rate

    def calculate_tds(
        self,
        shareholder,
        gross_paise,
        financial_year
    ):

        key = (
            shareholder.shareholder_id,
            financial_year
        )

        previous_dividend = self.cumulative_dividends.get(
            key, 0
        )

        current_cumulative = (
            previous_dividend + gross_paise
        )

        # Update cumulative dividend regardless of TDS.

        self.cumulative_dividends[key] = current_cumulative

        # Resident shareholder rules.

        if shareholder.residency_status == "RESIDENT":

            # Assumption: valid declaration takes precedence
            # over the PAN-based rate.

            if (
                shareholder.form_15g_valid
                or shareholder.form_15h_valid
            ):
                return 0

            # TDS is nil up to and including Rs. 5000.

            if current_cumulative <= DIVIDEND_THRESHOLD:
                return 0

            rate = self.get_resident_rate(shareholder)

            return self.calculate_tax(gross_paise, rate)

        # Non-resident shareholder rules.

        normal_rate = self.get_non_resident_rate(
            shareholder
        )

        certificate_key = (
            shareholder.shareholder_id,
            financial_year
        )

        certificate_used = self.certificate_used.get(
            certificate_key, 0
        )

        certificate_remaining = max(
            0,
            shareholder.certificate_limit_paise
            - certificate_used
        )

        certificate_amount = min(
            gross_paise,
            certificate_remaining
        )

        normal_amount = gross_paise - certificate_amount

        certificate_tax = 0

        if (
            certificate_amount > 0
            and shareholder.lower_tds_rate is not None
        ):

            certificate_tax = self.calculate_tax(
                certificate_amount,
                shareholder.lower_tds_rate
            )

            self.certificate_used[certificate_key] = (
                certificate_used + certificate_amount
            )

        normal_tax = self.calculate_tax(
            normal_amount,
            normal_rate
        )

        return certificate_tax + normal_tax

    def process_dividend(
        self,
        shareholder,
        shares,
        dividend_per_share_paise,
        record_date,
        financial_year
    ):

        if shares < 0 or dividend_per_share_paise < 0:
            raise ValueError("Shares and dividend rate cannot be negative")

        gross_paise = shares * dividend_per_share_paise

        tds_paise = self.calculate_tds(
            shareholder,
            gross_paise,
            financial_year
        )

        net_paise = gross_paise - tds_paise

        payout_date = record_date + timedelta(days=30)

        return DividendResult(
            shareholder_id=shareholder.shareholder_id,
            gross_paise=gross_paise,
            tds_paise=tds_paise,
            net_paise=net_paise,
            payout_date=payout_date
        )