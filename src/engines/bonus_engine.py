
from dataclasses import dataclass
from datetime import date
from fractions import Fraction


@dataclass
class BonusAllocation:
    shareholder_id: str
    bonus_shares: int
    fractional_entitlement: Fraction
    fractional_proceeds_paise: int
    cost_basis_paise: int
    acquisition_date: date


class BonusEngine:

    def __init__(self):
        self.allocations = {}

    @staticmethod
    def calculate_entitlement(
        holding: int,
        numerator: int,
        denominator: int
    ):
        if holding < 0:
            raise ValueError("Holding cannot be negative")

        if numerator <= 0 or denominator <= 0:
            raise ValueError("Bonus ratio must be positive")

        exact_entitlement = Fraction(
            holding * numerator,
            denominator
        )

        whole_shares = (
            exact_entitlement.numerator
            // exact_entitlement.denominator
        )

        fractional_shares = (
            exact_entitlement - whole_shares
        )

        return whole_shares, fractional_shares

    @staticmethod
    def _round_fraction(value: Fraction) -> int:
        """Round non-negative fractions to nearest paise."""
        quotient, remainder = divmod(
            value.numerator,
            value.denominator
        )

        if remainder * 2 >= value.denominator:
            quotient += 1

        return quotient

    def process_bonus(
        self,
        holdings: dict[str, int],
        numerator: int,
        denominator: int,
        trustee_price_paise: int,
        allotment_date: date
    ):

        if numerator <= 0 or denominator <= 0:
            raise ValueError("Invalid bonus ratio")

        if trustee_price_paise < 0:
            raise ValueError("Trustee price cannot be negative")

        if any(
            not isinstance(shares, int) or isinstance(shares, bool)
            or shares < 0
            for shares in holdings.values()
        ):
            raise ValueError("Holdings must be non-negative integers")

        # Step 1: Calculate each shareholder's entitlement.

        entitlements = {}

        for shareholder_id, holding in sorted(holdings.items()):

            whole, fraction = self.calculate_entitlement(
                holding,
                numerator,
                denominator
            )

            entitlements[shareholder_id] = {
                "whole": whole,
                "fraction": fraction
            }

        # Step 2: Aggregate fractional entitlements.

        total_fraction = sum(
            (
                item["fraction"]
                for item in entitlements.values()
            ),
            Fraction(0)
        )

        # Step 3: Calculate trustee sale proceeds.

        total_proceeds = self._round_fraction(
            total_fraction * trustee_price_paise
        )

        # Step 4: Distribute proceeds pro-rata.
        # Largest remainder method ensures total paise reconcile.

        payouts = {}
        remainders = {}
        allocated_total = 0

        for shareholder_id, item in entitlements.items():

            exact_payout = (
                Fraction(total_proceeds)
                * item["fraction"]
                / total_fraction
                if total_fraction else Fraction(0)
            )

            payout = (
                exact_payout.numerator
                // exact_payout.denominator
            )

            payouts[shareholder_id] = payout

            remainders[shareholder_id] = (
                exact_payout - payout
            )

            allocated_total += payout

        remaining_paise = total_proceeds - allocated_total

        for shareholder_id in sorted(
            remainders,
            key=lambda sid: (-remainders[sid], sid)
        )[:remaining_paise]:

            payouts[shareholder_id] += 1

        # Step 5: Build final allocations.

        results = {}

        for shareholder_id, item in entitlements.items():

            results[shareholder_id] = BonusAllocation(
                shareholder_id=shareholder_id,
                bonus_shares=item["whole"],
                fractional_entitlement=item["fraction"],
                fractional_proceeds_paise=payouts[shareholder_id],
                cost_basis_paise=0,
                acquisition_date=allotment_date
            )

        self.allocations = results

        return results
